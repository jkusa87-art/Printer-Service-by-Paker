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

import inne
import jig
import modele
import usbwin
import epson_print_conf as silnik
from epson_usb_bridge import usb_printer

SiecEpson = silnik.EpsonPrinter


class UsbEpson(usb_printer(SiecEpson)):
    """Silnik przez USB; pamięć drukarek z trybem JIG czyta i zapisuje poza zwykłym protokołem."""
    _jig = _nr = None

    def __init__(self, *a, **kw):
        self._dokad = {k: kw.get(k) for k in ("device", "backend")}
        super().__init__(*a, **kw)

    def surowy(self):
        """Otwarty transport do tego samego interfejsu, na którym drukarka odpowiedziała; na Windows mówi o nim sama ścieżka."""
        from epson_usb.backends import open_transport
        self._koniec_jig()
        t = self.usb.transport
        self._nr = getattr(t.info, "interface", None) if t else self._nr
        kw = {} if self._dokad["backend"] == "usbprint" or self._nr is None else {"interface": self._nr}
        self.usb.close()
        return open_transport(**self._dokad, **kw)

    def _koniec_jig(self):
        s, self._jig = self._jig, None
        if s:
            s.zamknij()

    def _sesja(self):
        if not self._jig:
            self._jig = jig.Sesja(self.surowy())
        return self._jig

    def fetch_oid_values(self, *a, **kw):
        self._koniec_jig()
        return super().fetch_oid_values(*a, **kw)

    def read_eeprom(self, oid, *a, **kw):
        if not (self.parm or {}).get("jig"):
            return super().read_eeprom(oid, *a, **kw)
        v = self._sesja().czytaj(oid)
        return None if v is None else f"{v:02X}"

    def write_eeprom(self, oid, value, *a, **kw):
        if not (self.parm or {}).get("jig"):
            return super().write_eeprom(oid, value, *a, **kw)
        przed = self._sesja().zapisz(oid, value)
        if przed is None:
            return False
        if kw.get("report") is not None:
            kw["report"].append((oid, przed, value, przed != value))
        return True

    def close(self):
        self._koniec_jig()
        super().close()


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
        if not nazwa and usbwin.WIN:
            try:
                with usbwin.Port(urz[0].path) as p:
                    nazwa = usbwin.rozbij_id(p.ioctl(usbwin.IOCTL_ID, b"", 1024)[2:].decode("latin-1"))["model"]
            except OSError:
                pass
        out.append({"typ": "usb", "marka": "Epson", "id": klucz[1], "nazwa": nazwa or "Epson USB", "opis": silnik._usb_identity(urz[0]),
                    "sciezki": [[u.backend, u.path] for u in urz]})
    return out + usbwin.lista()


def _model_snmp(ip):
    try:
        d = SiecEpson(hostname=ip, timeout=2, retries=1).get_snmp_info("Model")
        return d.get("Model")
    except Exception:
        return None


def rozpoznaj_ip(ip):
    try:
        w = inne.przedstaw(ip)
    except Exception as e:
        log.info("snmp %s: %s", ip, e)
        return None
    if not w:
        return None
    marka, nazwa = w
    return {"typ": "lan" if marka == "Epson" else "snmp", "id": ip, "marka": marka, "nazwa": nazwa, "opis": ip}


def _sprawdz_ip(ip):
    for port in PORTY:
        try:
            with socket.create_connection((ip, port), timeout=0.8):
                return rozpoznaj_ip(ip)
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


# ───── konserwacja Epson: strumień sprawdzony na ET-2820 (epson-reset), zgodny z escputil ─────
_WYJSCIE = bytes.fromhex("0000001B01") + b"@EJL 1284.4\n@EJL     \n" + b"\x1b@\x1b@"
_POCZATEK, _KONIEC = b"\x1b(R\x08\0\0REMOTE1", bytes.fromhex("1B0000001B000C1B001B00")
# NC …10 to drugi wzór dysz; CH …01 czyści tylko czarny, CH …02 tylko kolory (Epson-Waste-Reset, epson_escp2).
KONSERWACJA = {"dysze": bytes.fromhex("5649020000004E43020000104E4302000000"),
               "czyszczenie": bytes.fromhex("434802000000"), "dysze2": bytes.fromhex("5649020000004E43020000104E4302000010"),
               "czarny": bytes.fromhex("434802000001"), "kolor": bytes.fromhex("434802000002"), "mocne": bytes.fromhex("434802000010")}
GRUPY = {"czyszczenie": 0, "mocne": 0, "czarny": 1, "kolor": 2}
POZIOMY = ("delikatne", "srednie", "silne", "ladowanie")  # polecenie serwisowe „||” 0x84, bajt poziomu z bazy


def serwisowe(klucz, bajt):
    """Treść polecenia „||” 0x84 (czyszczenie), jak w Epson-Waste-Reset ctrl::FactoryBody."""
    return bytes([*klucz, 0x84, 0x7B, 0x42, bajt])


def strumien_serwisowy(tresc):
    return _WYJSCIE + b"\x1b|\0" + len(tresc).to_bytes(2, "little") + tresc


def strumien(co):
    return _WYJSCIE + _POCZATEK + KONSERWACJA[co] + _KONIEC


STATY = {"Manual cleaning counter": "Czyszczenia ręczne", "Timer cleaning counter": "Czyszczenia automatyczne",
         "Power cleaning counter": "Czyszczenia mocne", "Total print pass counter": "Przebiegi głowicy",
         "Total print page counter": "Strony razem", "Total print page counter - Color": "Strony kolorowe",
         "Total print page counter - Black": "Strony czarno-białe", "Total print page counter - Blank": "Strony puste",
         "Total print page counter - duplex": "Dupleks", "Total scan counter": "Skany", "Total scan counter % (ADF)": "Skany z podajnika"}
STATY2 = {"total_print_page_counter": "Strony razem", "total_print_page_counter_blank": "Strony puste",
          "total_print_page_counter_duplex": "Dupleks", "total_print_pass_counter": "Przebiegi głowicy", "total_scan_counter": "Skany",
          "total_scan_counter_adf": "Skany z podajnika", "manual_cleaning_counter": "Czyszczenia ręczne",
          "timer_cleaning_counter": "Czyszczenia automatyczne", "power_cleaning_counter": "Czyszczenia mocne",
          "maintenance_box_replacement_counter": "Wymiany pojemnika na tusz", "abnormal_power_off_counter": "Nagłe wyłączenia"}
DZIENNIK = {"printer": "Kody błędów drukarki", "scanner": "Kody błędów skanera", "general": "Kody błędów ogólnych"}


class Drukarka:
    def __init__(self, cel, model=None, postep=None):
        self.cel, self.postep = cel, postep or (lambda *a: None)
        self.p = None
        self.usb = cel["typ"] != "lan"
        self.nazwa = ""
        self.model = None
        self.migawki, self.klucz, self.firmware = [], None, None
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
                    self.p, self.nazwa, self.sciezka = p, nazwa, (backend, sciezka)
                    return
            if nazwa and not zapas:
                zapas = (p, nazwa, (backend, sciezka))
            else:
                p.close()
        if not zapas:
            raise Blad("brak_polaczenia", "\n".join(bledy))
        # Windows wpuszcza do interfejsu jeden program naraz, więc otwieramy go od nowa.
        self.p, self.nazwa, self.sciezka = zapas

    def _czyta(self, p):
        if (p.parm or {}).get("jig") and not self.usb:
            return False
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
            return {**self._opis(), **st, "pamiec": False, "zerowanie": False, "liczniki": [], "strony": [],
                    "konserwacja": self._operacje()}
        st = self._stan()
        komorki = modele.komorki(self.model)
        self.serial, self.firmware = st["serial"], st["firmware"]
        dostep = bool(komorki) and self._czyta(self.p)
        return {**self._opis(), **st, "pamiec": dostep, "plyta": bool(modele.BAZA[self.model].get("plyta")),
                "strony": self._strony() if dostep else [], "konserwacja": self._operacje(),
                "eeprom": dostep and bool(self.p.parm.get("write_key")), "tylko_usb": bool(self.p.parm.get("jig")) and not self.usb,
                "zerowanie": dostep and modele.mozna_zerowac(self.model),
                "liczniki": self._liczniki() if dostep else []}

    def _dziennik(self):
        """Ostatnie błędy zapisane w pamięci drukarki; 0 i same FF znaczą puste miejsce."""
        out = []
        for rodzaj, nazwa in DZIENNIK.items():
            kody = []
            for r, _nr, adresy in modele.BAZA[self.model].get("dziennik", []):
                b = [self._bajt(a) for a in adresy] if r == rodzaj else [0]
                if None not in b and any(b) and any(x != 0xFF for x in b):
                    kody.append(f"{int.from_bytes(bytes(b), 'little'):0{2 * len(b)}X}")
            if kody:
                out.append({"n": nazwa, "v": ", ".join(kody)})
        return out

    def _strony(self):
        out = []
        for n, adresy in modele.BAZA[self.model].get("statystyki", {}).items():
            if n in (self.p.parm.get("stats") or {}) or STATY2[n] in (STATY[x] for x in (self.p.parm.get("stats") or {}) if x in STATY):
                continue
            b = [self._bajt(a) for a in adresy]
            if None not in b and any(x != 0xFF for x in b):
                out.append({"n": STATY2[n], "v": int.from_bytes(bytes(b), "little")})
        for n, adresy in (self.p.parm.get("stats") or {}).items():
            if n not in STATY:
                continue
            b = [self._bajt(a) for a in adresy]
            # adresy są podane od najstarszego bajtu
            if None not in b and any(x != 0xFF for x in b):
                out.append({"n": STATY[n], "v": int.from_bytes(bytes(b), "big")})
        g = [self._bajt(a) for a in modele.BAZA[self.model].get("glowica", [])]
        if g and None not in g and any(x not in (0, 0xFF) for x in g):
            out.append({"n": "Identyfikator głowicy", "v": bytes(g).hex().upper()})
        return out + self._dziennik()

    # ── konserwacja ──
    def _operacje(self):
        p = modele.BAZA[self.model].get("poziomy", {}) if self.model else {}
        o = list(KONSERWACJA)
        return o[:2] + [k for k in POZIOMY[:3] if k in p] + o[2:] + [k for k in POZIOMY[3:] if k in p]

    def konserwuj(self, co, haslo=""):
        if co not in self._operacje():
            raise Blad("brak_operacji")
        st = self._stan()
        # Bez odpowiedzi o stanie niczego nie wysyłamy: drukarka mogłaby wydrukować polecenie jako tekst.
        if st["gotowa"] is None:
            raise Blad("brak_polaczenia")
        if not st["gotowa"] or st["blad"]:
            raise Blad("nie_gotowa", st["blad"] or st["stan"])
        if not co.startswith("dysze") and self.model and self._czyta(self.p) and any((x["procent"] or 0) >= 100 for x in self._liczniki()):
            raise Blad("pelne_poduszki")
        if self.cel["typ"] == "test":
            return {}
        dane = strumien(co) if co in KONSERWACJA else None
        if dane is None:
            tresc = serwisowe(self.p.parm["read_key"], modele.BAZA[self.model]["poziomy"][co])
            odp = self.p.fetch_oid_values(self.p.epctrl_snmp_oid("||", tresc), label="czyszczenie")[0][1]
            odp = bytes(odp) if isinstance(odp, (bytes, bytearray)) else b""
            if b":84:OK" in odp:
                return {}
            # NA znaczy „nie wykonano”: wtedy, tylko przez USB, to samo polecenie idzie jeszcze raz jako dane wydruku.
            if b":84:NA" not in odp or not self.usb:
                raise Blad("operacja", odp.decode("latin-1").strip("\0\r\n\x0c"))
            dane = strumien_serwisowy(tresc)
        elif self.cel["typ"] == "lan":
            ok = self.p.print_check_nozzles(1 if co == "dysze2" else 0) if co.startswith("dysze") else \
                self.p.print_clean_nozzles(GRUPY[co], power_clean=co == "mocne")
            if not ok:
                raise Blad("operacja")
            return {}
        t = self.p.surowy()
        try:
            n = 0
            while n < len(dane):
                ile = t.write(dane[n:], 10000)
                if ile <= 0:
                    raise Blad("operacja")
                n += ile
        finally:
            t.close()
        return {}

    def _opis(self):
        return {"nazwa": self.nazwa, "model": self.model, "wykryty": self.wykryty, "typ": self.cel["typ"], "marka": "Epson",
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
        for slot, wzor, limit in wpis.get("wzory", []):
            b = [self._bajt(x[0]) for x in wzor]
            if None not in b:
                v = modele.wartosc(wzor, b)
                out.append({"nazwa": modele.LICZNIKI[[0, 1, 4][slot]] if slot < 3 else "adres", "surowy": v,
                            "procent": round(100 * v / limit, 1), "szacunek": False})
        if out:
            return out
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

    # ── nieznany model ──
    def zbadaj(self):
        """Szuka klucza odczytu wśród znanych. Tylko czyta; o wyborze modelu decyduje człowiek."""
        rodziny = {}
        for n, w in modele.BAZA.items():
            if modele.mozna_zerowac(n) and w["parm"]["read_key"]:
                p = w["parm"]
                k = (tuple(p["read_key"]), bytes(p["write_key"]), tuple(sorted(modele._komorki(p).items())))
                rodziny.setdefault(tuple(p["read_key"]), {}).setdefault(k, []).append(n)
        poprz, out = (self.model, self.p.parm), []
        try:
            for i, (rk, grupy) in enumerate(rodziny.items()):
                self.postep(i + 1, len(rodziny))
                self.p.parm = {"read_key": list(rk)}
                if self._bajt(0) is None:
                    continue
                for nazwy in grupy.values():
                    self.ustaw_model(sorted(nazwy)[0])
                    if self._czyta(self.p):
                        out.append({"model": self.model, "modele": sorted(nazwy), "liczniki": self._liczniki()})
        finally:
            self.model, self.p.parm = poprz
            self.p.model = poprz[0]
        return out

    # ── szukanie licznika (pomysł: Epson-Waste-Reset, --find-addresses) ──
    def szukaj_licznika(self, od_nowa, folder):
        """Trzy odczyty pamięci, między nimi czyszczenia głowicy. Komórki, które rosną za każdym razem, to kandydaci.
        Niczego nie zapisuje w drukarce."""
        if self._stan()["gotowa"] is False and self.migawki and not od_nowa:
            raise Blad("nie_gotowa", "")  # czyszczenie jeszcze trwa
        if od_nowa or not self.migawki:
            self.migawki, self.klucz = [], self._znajdz_klucz()
        poprz = self.p.parm
        self.p.parm = {"read_key": list(self.klucz)}
        try:
            self.migawki.append(self._migawka())
        finally:
            self.p.parm = poprz
        if len(self.migawki) < 3:
            return {"krok": len(self.migawki)}
        m, self.migawki = self.migawki, []
        kand = self._kandydaci(m)
        teraz = datetime.datetime.now()
        plik = folder / f"Licznik_{re.sub(r'[^A-Za-z0-9-]+', '-', self.nazwa or 'Epson').strip('-')}_{teraz:%Y-%m-%d_%H-%M-%S}.txt"
        plik.write_text(json.dumps({"nazwa": self.nazwa, "klucz_odczytu": list(self.klucz), "kandydaci": kand,
                                    "odczyty": [{str(a): v for a, v in x.items()} for x in m]}, ensure_ascii=False, indent=1), "utf-8")
        return {"krok": 3, "kandydaci": kand, "plik": plik.name}

    def zdjecie_pamieci(self):
        """Cała pamięć do porównania przed i po pracy innego programu; None, gdy drukarka jej nie daje."""
        poprz, m = self.p.parm, self.migawki
        try:
            self.klucz = self._znajdz_klucz()
            self.p.parm, self.migawki = {"read_key": list(self.klucz)}, []
            return self._migawka()
        except Blad:
            return None
        finally:
            self.p.parm, self.migawki = poprz, m

    def pusc(self):
        """Zwalnia kabel dla innego programu; następny odczyt otworzy go znowu."""
        if self.cel["typ"] == "usb":
            self.p.close()

    def _znajdz_klucz(self):
        klucze = [tuple(self.p.parm["read_key"])] if self.p.parm and self.p.parm.get("read_key") else []
        klucze += [tuple(w["parm"]["read_key"]) for w in modele.BAZA.values() if w["parm"].get("read_key")]
        klucze = list(dict.fromkeys(klucze))
        poprz = self.p.parm
        try:
            for i, k in enumerate(klucze):
                self.postep(i + 1, len(klucze))
                self.p.parm = {"read_key": list(k)}
                if self._bajt(0) is not None:
                    return k
        finally:
            self.p.parm = poprz
        raise Blad("brak_klucza")

    def _migawka(self):
        out, puste = {}, 0
        for a in range(512):  # wszystkie znane liczniki leżą poniżej 0x180
            self.postep(a + 1, 512)
            v = self._bajt(a)
            if v is None:
                v = self._bajt(a)
            if v is None:
                puste += 1
                if puste >= 8:
                    break  # koniec pamięci albo przerwane połączenie
                continue
            puste = 0
            out[a] = v
        if len(out) < 128 or (self.migawki and len(out) < len(self.migawki[0])):
            raise Blad("odczyt")
        return out

    def _kandydaci(self, m):
        out = []
        for a in sorted(set(m[0]) & set(m[1]) & set(m[2])):
            b = [x[a] for x in m]
            if b[0] == b[1] or b[1] == b[2]:
                continue
            # Młodszy bajt może się przekręcić; wtedy starszy (następny) rośnie.
            w = [x[a] + 256 * x.get(a + 1, 0) for x in m]
            if not w[0] < w[1] < w[2]:
                continue
            grupy = {}
            for n, wpis in modele.BAZA.items():
                p = wpis["parm"]
                if tuple(p.get("read_key") or ()) != tuple(self.klucz) or not modele.mozna_zerowac(n):
                    continue
                if any(p.get(x) and list(p[x]["oids"][:2]) == [a, a + 1] for x in modele.LICZNIKI):
                    k = (bytes(p["write_key"]), tuple(sorted(modele._komorki(p).items())), str(p.get("waste_reset_commit")))
                    grupy.setdefault(k, []).append(n)
            out.append({"adres": a, "wartosci": w, "rodziny": [{"model": sorted(g)[0], "modele": sorted(g)} for g in grupy.values()]})
        return sorted(out, key=lambda k: not k["rodziny"])

    # ── kopia ──
    def odczytaj_pamiec(self, zakres=None):
        komorki = modele.komorki(self.model)
        adresy = sorted(set((() if self.p.parm.get("jig") else range(256)) if zakres is None else zakres) | set(komorki)
                        | set(self.p.parm.get("waste_reset_commit", {})))
        out = {}
        for i, a in enumerate(adresy):
            out[a] = self._bajt(a)
            self.postep(i + 1, len(adresy))
        brak = [a for a in (*komorki, *self.p.parm.get("waste_reset_commit", {})) if out.get(a) is None]
        if brak:
            raise Blad("odczyt", ", ".join(map(str, brak)))
        return out

    def kopia(self, folder, powod="kopia", dodatkowe=()):
        if not self.model:
            raise Blad("nieznany_model")
        serial = self._stan()["serial"]
        pamiec = self.odczytaj_pamiec()
        for a in dodatkowe:
            if pamiec.get(a) is None:
                pamiec[a] = self._bajt(a)
            if pamiec[a] is None:
                raise Blad("odczyt", a)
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

    def _wykonaj(self, operacja, pamiec, adresy=None):
        raport = []
        try:
            ok = operacja(raport)
        except Exception as e:
            log.warning("zapis przerwany: %s", e)
            ok = False
        if not ok:
            raise Blad("zapis" if self._cofnij(pamiec, adresy or self._adresy_zapisu()) else "zapis_czesciowy")
        return raport

    def zeruj(self, folder):
        if not self.model or not modele.mozna_zerowac(self.model):
            raise Blad("brak_zerowania")
        self._zgodny_model()
        plik, pamiec = self.kopia(folder, "przed zerowaniem")
        przed = self._liczniki()
        raport = self._wykonaj(lambda r: self.p.reset_waste_ink_levels(report=r), pamiec)
        return {"plik": plik.name, "przed": przed, "po": self._liczniki(), "zmienione": sum(1 for r in raport if r[3])}

    def pamiec(self):
        """Cała pamięć do obejrzenia; niczego nie zapisuje."""
        if not self.model or not self.p.parm.get("read_key"):
            raise Blad("brak_klucza")
        poprz, self.migawki = self.migawki, []
        try:
            return {str(a): v for a, v in self._migawka().items()}
        finally:
            self.migawki = poprz

    def wpisz(self, folder, adres, hexy):
        """Ręczny zapis kolejnych bajtów od podanego adresu: kopia, zapis ze sprawdzeniem, a przy błędzie powrót."""
        czysty = re.sub(r"\s", "", str(hexy))
        if not re.fullmatch(r"([0-9A-Fa-f]{2}){1,64}", czysty) or type(adres) is not int or not 0 <= adres <= 0x7FF:
            raise Blad("zly_wpis")
        if not self.model or not self.p.parm.get("write_key"):
            raise Blad("brak_zerowania")
        self._zgodny_model()
        nowe = dict(enumerate(bytes.fromhex(czysty), adres))
        plik, pamiec = self.kopia(folder, "przed ręcznym zapisem", nowe)
        self._wykonaj(lambda r: all(self.p.write_eeprom(a, v, label="recznie", report=r) for a, v in nowe.items()), pamiec, nowe)
        return {"plik": plik.name, "przed": " ".join(f"{pamiec[a]:02X}" for a in nowe), "po": " ".join(f"{v:02X}" for v in nowe.values())}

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
