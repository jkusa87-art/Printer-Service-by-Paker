# SPDX-License-Identifier: AGPL-3.0-or-later
"""Połączenie z drukarką i operacje serwisowe.

Zasada: niczego nie zapisujemy bez kopii. Zerowanie najpierw czyta i zapisuje na
dysku pamięć drukarki, potem zapisuje komórki z odczytem kontrolnym, a gdy zapis
urwie się w połowie, przywraca poprzednie wartości."""
import datetime
import json
import logging
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor

import modele
import epson_print_conf as silnik
from epson_usb_bridge import usb_printer

SiecEpson = silnik.EpsonPrinter
UsbEpson = usb_printer(SiecEpson)
PORTY = (9100, 515, 631)
log = logging.getLogger("serwis")


class Blad(Exception):
    """Błąd z kodem, który interfejs tłumaczy na język użytkownika."""

    def __init__(self, kod, szczegoly=""):
        super().__init__(kod)
        self.kod, self.szczegoly = kod, str(szczegoly)


# ───── wyszukiwanie ─────
def szukaj_usb():
    from epson_usb.backends import find_devices
    grupy = {}
    for d in find_devices():
        grupy.setdefault(silnik._usb_device_key(d), []).append(d)
    # Ten sam sprzęt widać przez kilka sterowników; bierzemy pierwszy (na Windows systemowy).
    pierwszy = next(iter(grupy), (None,))[0]
    out = []
    for klucz, urz in grupy.items():
        if klucz[0] != pierwszy:
            continue
        nazwa = next((getattr(u, "product", None) for u in urz if getattr(u, "product", None)), None)
        out.append({"typ": "usb", "id": klucz[1], "nazwa": nazwa or "Epson USB", "opis": silnik._usb_identity(urz[0]),
                    "sciezki": [[u.backend, u.path] for u in urz]})
    return out


def _model_snmp(ip):
    try:
        d = SiecEpson(hostname=ip, timeout=2, retries=1).get_snmp_info("Model")
        return d.get("Model")
    except Exception:
        return None


def _sprawdz_ip(ip):
    for port in PORTY:
        try:
            with socket.create_connection((ip, port), timeout=0.8):
                m = _model_snmp(ip)
                if m and "epson" in m.lower():
                    return {"typ": "lan", "id": ip, "nazwa": m, "opis": ip}
                return None
        except OSError:
            continue
    return None


def _adresy():
    ips = set()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 1))  # niczego nie wysyła, tylko wybiera kartę sieciową
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    try:
        ips.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    # tylko sieci prywatne
    return [i for i in ips if re.match(r"(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)", i)]


def szukaj_sieci():
    cele = {f"{ip.rsplit('.', 1)[0]}.{i}" for ip in _adresy() for i in range(1, 255)}
    with ThreadPoolExecutor(96) as ex:
        return sorted(filter(None, ex.map(_sprawdz_ip, cele)), key=lambda d: [int(x) for x in d["id"].split(".")])


# ───── drukarka testowa ─────
def _symulator(zablokowana=False):
    from epson_usb.backends.mock import MockConfig
    p = modele.BAZA["L3210"]["parm"]
    k = {48: 0xCC, 49: 0x18, 52: 0xCC, 53: 0x18, 50: 0x2C, 51: 0x01, 54: 94, 55: 94, 255: 94, 28: 0}
    return MockConfig(read_key=tuple(p["read_key"]), write_key=bytes(b + 1 for b in p["write_key"]), serial="SYMULATOR1",
                      device_id=b"MFG:EPSON;CMD:ESCPL2,BDC,D4;MDL:L3210 Series;CLS:PRINTER;DES:EPSON L3210 Series;",
                      eeprom={**k, 256: 0x41}, eeprom_locked=zablokowana,
                      status_extras=((0x0F, bytes([3, 1, 0, 62, 3, 1, 48, 5, 2, 35, 4, 3, 71])),))


class Drukarka:
    def __init__(self, cel, model=None, postep=None):
        self.cel, self.postep = cel, postep or (lambda *a: None)
        self.p = None
        self.usb = cel["typ"] != "lan"
        self.nazwa = ""
        self.model = None
        self._otworz()
        self.wykryty = modele.rozpoznaj(self.nazwa)
        self.ustaw_model(model or self.wykryty)

    # ── połączenie ──
    def _nowa(self, **kw):
        return UsbEpson(**kw)

    def _przedstaw(self, p):
        d = p.get_device_identification() or {}
        m = d.get("Model") or d.get("Description") or []
        return m[0] if m else ""

    def _otworz(self):
        t = self.cel["typ"]
        if t == "lan":
            ip = self.cel["id"]
            if not re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", ip) or any(int(x) > 255 for x in ip.split(".")):
                raise Blad("zly_adres")
            self.p = SiecEpson(hostname=ip, timeout=3, retries=2)
            self.nazwa = _model_snmp(ip) or ""
            if not self.nazwa:
                raise Blad("brak_polaczenia", ip)
            return
        if t == "test":
            self.p = self._nowa(backend="mock", usb_options={"config": self.cel.get("config") or _symulator()})
            self.nazwa = self._przedstaw(self.p)
            return
        bledy, zapas = [], None
        for backend, sciezka in self.cel["sciezki"]:
            p = self._nowa(device=sciezka, backend=backend)
            try:
                nazwa = self._przedstaw(p)
            except Exception as e:
                bledy.append(f"{backend} {sciezka}: {e}")
                p.close()
                continue
            # Drukarka ma kilka interfejsów USB i nie każdy czyta pamięć: wolimy ten, który ją czyta.
            m = modele.rozpoznaj(nazwa)
            if m:
                p.model, p.parm = m, modele.BAZA[m]["parm"]
                if self._czyta(p):
                    if zapas:
                        zapas[0].close()
                    self.p, self.nazwa = p, nazwa
                    return
            if nazwa and not zapas:
                zapas = (p, nazwa)
            else:
                p.close()
        if not zapas:
            raise Blad("brak_polaczenia", "\n".join(bledy))
        # Windows wpuszcza do interfejsu jeden program naraz, więc otwieramy go od nowa.
        self.p, self.nazwa = zapas

    @staticmethod
    def _czyta(p):
        try:
            return p.read_eeprom(next(iter(modele._komorki(p.parm)), 0)) is not None
        except Exception:
            return False

    def zamknij(self):
        if self.p is not None and hasattr(self.p, "close"):
            self.p.close()

    def ustaw_model(self, model):
        if model is not None and model not in modele.BAZA:
            raise Blad("nieznany_model", model)
        self.model = model
        self.p.model = model
        self.p.parm = modele.BAZA[model]["parm"] if model else None

    # ── odczyt ──
    def _bajt(self, adres):
        v = self.p.read_eeprom(adres)
        return int(v, 16) if isinstance(v, str) and re.fullmatch(r"[0-9A-Fa-f]{2}", v) else None

    def czytaj(self):
        if not self.model:
            st = self._stan()
            return {**self._opis(), **st, "pamiec": False, "zerowanie": False, "liczniki": []}
        st = self._stan()
        komorki = modele.komorki(self.model)
        self.serial = st["serial"]
        dostep = bool(komorki) and self._czyta(self.p)
        return {**self._opis(), **st, "pamiec": dostep,
                "zerowanie": dostep and modele.mozna_zerowac(self.model),
                "liczniki": self._liczniki() if dostep else []}

    def _opis(self):
        return {"nazwa": self.nazwa, "model": self.model, "wykryty": self.wykryty, "typ": self.cel["typ"],
                "zrodlo": modele.BAZA[self.model]["zrodlo"] if self.model else None}

    def _stan(self):
        try:
            s = self.p.get_printer_status() or {}
        except Exception as e:
            log.info("stan: %s", e)
            s = {}
        serial = s.get("serial_number_info") or s.get("serial")
        if not serial and self.p.parm and "serial_number" in self.p.parm:
            try:
                serial = self.p.get_serial_number()
            except Exception:
                serial = None
        if not isinstance(serial, str) or "?" in serial or not serial.strip():
            serial = None
        try:
            fw = self.p.get_firmware_version()
        except Exception:
            fw = None
        kod = s.get("status")
        return {"serial": serial, "firmware": fw or None, "gotowa": s.get("ready"),
                "stan": kod[1] if isinstance(kod, tuple) else None,
                "blad": s.get("errcode"),
                "tusze": [{"kolor": t[3], "poziom": t[4]} for t in s.get("ink_level", []) if isinstance(t[4], int) and t[4] <= 100]}

    def _liczniki(self):
        wpis, out = modele.BAZA[self.model], []
        for nazwa in modele.LICZNIKI:
            o = wpis["parm"].get(nazwa)
            if not o:
                continue
            b = [self._bajt(a) for a in o["oids"]]
            if None in b:
                continue
            surowy = sum(v << (8 * i) for i, v in enumerate(b))
            procent = round(surowy / o["divider"], 1)
            # Trzeci bajt bywa wspólny dla dwóch liczników; wynik bez sensu pokazujemy jako surową liczbę.
            out.append({"nazwa": nazwa, "surowy": surowy, "procent": procent if procent <= 300 else None,
                        "szacunek": wpis["szacunek"] and wpis.get("zmierzone") != nazwa})
        if not out:
            for para in wpis.get("pary", []):
                b = [self._bajt(a) for a in para]
                if None not in b:
                    out.append({"nazwa": "adres", "adres": para[0], "surowy": b[0] | b[1] << 8, "procent": None, "szacunek": False})
        return out

    # ── kopia ──
    def odczytaj_pamiec(self, zakres=None):
        komorki = modele.komorki(self.model)
        adresy = sorted(set(range(256) if zakres is None else zakres) | set(komorki)
                        | set(self.p.parm.get("waste_reset_commit", {})))
        out = {}
        for i, a in enumerate(adresy):
            out[a] = self._bajt(a)
            self.postep(i + 1, len(adresy))
        brak = [a for a in (*komorki, *self.p.parm.get("waste_reset_commit", {})) if out.get(a) is None]
        if brak:
            raise Blad("odczyt", ", ".join(map(str, brak)))
        return out

    def kopia(self, folder, powod="kopia"):
        if not self.model:
            raise Blad("nieznany_model")
        serial = self._stan()["serial"]
        pamiec = self.odczytaj_pamiec()
        teraz = datetime.datetime.now()
        bezp = lambda s: re.sub(r"[^A-Za-z0-9-]+", "-", s or "bez-numeru").strip("-")
        nazwa = f"{bezp(self.model)}_{bezp(serial)}_{teraz:%Y-%m-%d_%H-%M-%S}"
        plik = folder / f"{nazwa}.json"
        n = 1
        while plik.exists():
            n += 1
            plik = folder / f"{nazwa}_{n}.json"
        dane = {"format": "paker-printer-backup", "wersja": 1, "czas": teraz.isoformat(timespec="seconds"), "powod": powod,
                "model": self.model, "nazwa": self.nazwa, "serial": serial,
                "pamiec": {str(a): v for a, v in pamiec.items()}}
        plik.write_text(json.dumps(dane, ensure_ascii=False, indent=1), "utf-8")
        sprawdz = json.loads(plik.read_text("utf-8"))
        if sprawdz != dane:
            raise Blad("zapis_kopii", plik)
        return plik, pamiec

    # ── zapis ──
    def _zgodny_model(self):
        """Ręcznie wybrany model nie może kłócić się z tym, co mówi sama drukarka."""
        if self.wykryty and self.wykryty != self.model:
            a, b = modele.BAZA[self.wykryty]["parm"], modele.BAZA[self.model]["parm"]
            if modele._komorki(a) != modele._komorki(b) or a["read_key"] != b["read_key"] \
                    or a.get("waste_reset_commit") != b.get("waste_reset_commit"):
                raise Blad("inny_model", self.wykryty)

    def _cofnij(self, pamiec, adresy):
        """Porównuje komórki z kopią i przywraca każdą różnicę, także po zapisie bez odpowiedzi."""
        ok = True
        for a in adresy:
            try:
                if self._bajt(a) != pamiec[a]:
                    ok = self.p.write_eeprom(a, pamiec[a], label="cofnij") and ok
            except Exception as e:
                log.warning("cofanie %s: %s", a, e)
                ok = False
        return ok

    def _adresy_zapisu(self):
        return list(modele.komorki(self.model)) + [a for a in self.p.parm.get("waste_reset_commit", {})
                                                   if a not in modele.komorki(self.model)]

    def _wykonaj(self, operacja, pamiec):
        raport = []
        try:
            ok = operacja(raport)
        except Exception as e:
            log.warning("zapis przerwany: %s", e)
            ok = False
        if not ok:
            raise Blad("zapis" if self._cofnij(pamiec, self._adresy_zapisu()) else "zapis_czesciowy")
        return raport

    def zeruj(self, folder):
        if not self.model or not modele.mozna_zerowac(self.model):
            raise Blad("brak_zerowania")
        self._zgodny_model()
        plik, pamiec = self.kopia(folder, "przed zerowaniem")
        przed = self._liczniki()
        raport = self._wykonaj(lambda r: self.p.reset_waste_ink_levels(report=r), pamiec)
        return {"plik": plik.name, "przed": przed, "po": self._liczniki(), "zmienione": sum(1 for r in raport if r[3])}

    def odblokuj(self):
        """Tymczasowe odblokowanie (do wyłączenia drukarki); nie zmienia pamięci."""
        if not self._stan()["serial"]:
            raise Blad("brak_serialu")
        if not self.p.temporary_reset_waste():
            raise Blad("odblokowanie")
        return {}

    def przywroc(self, folder, plik):
        sciezka = folder / plik
        if sciezka.parent.resolve() != folder.resolve():
            raise Blad("zla_kopia")
        try:
            d = json.loads(sciezka.read_text("utf-8"))
            pamiec = {int(k): v for k, v in d["pamiec"].items()}
            if d.get("format") != "paker-printer-backup":
                raise ValueError
        except (OSError, ValueError, KeyError, AttributeError, TypeError):
            raise Blad("zla_kopia")
        if not self.model or d.get("model") != self.model:
            raise Blad("kopia_inna", d.get("model"))
        self._zgodny_model()
        serial = self._stan()["serial"]
        if not serial or d.get("serial") != serial:
            raise Blad("kopia_inna", d.get("serial"))
        adresy = self._adresy_zapisu()
        if any(type(pamiec.get(a)) is not int or not 0 <= pamiec[a] <= 255 for a in adresy):
            raise Blad("zla_kopia")
        _, teraz = self.kopia(folder, "przed przywróceniem")
        raport = self._wykonaj(lambda r: all(self.p.write_eeprom(a, pamiec[a], label="przywroc", report=r) for a in adresy), teraz)
        return {"zmienione": sum(1 for r in raport if r[3]), "po": self._liczniki()}


def kopie(folder):
    out = []
    for f in folder.glob("*.json") if folder.exists() else []:
        try:
            d = json.loads(f.read_text("utf-8"))
            if d.get("format") == "paker-printer-backup":
                out.append({k: d.get(k) for k in ("czas", "model", "serial", "powod")} | {"plik": f.name})
        except (OSError, ValueError, AttributeError):
            continue
    return sorted(out, key=lambda d: d["czas"] or "", reverse=True)
