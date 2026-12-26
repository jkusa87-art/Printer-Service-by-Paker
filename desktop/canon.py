# SPDX-License-Identifier: AGPL-3.0-or-later
"""Canon: konserwacja (IVEC) i licznik pochłaniacza serii G6000 i G7000 w trybie serwisowym.

Polecenia IVEC i dane modeli: canon-universal-driver (GPL-3.0).
Seria G1010, płukanie, zerowanie poziomu tuszu i kody błędów: canon-g1010-ivec (MIT).
Protokół serwisowy i szyfr: canon-megatank-reset (zlib, Jess Sullivan) oraz jego
przeróbka na Windows canon-g6000-win (zlib); seria G7000: Fixma Pixma (zlib).
Ten plik to zmieniona wersja tych projektów."""
import json
import re
import time
import uuid
from datetime import datetime

import modele

BAZA = json.loads((modele.SILNIK / "canon.json").read_text("utf-8"))

# ───── IVEC ─────
_D = '<?xml version="1.0" encoding="utf-8" ?>'
_D2 = '<?xml version="1.0" encoding="utf-8"?>'
_I = 'xmlns:ivec="http://www.canon.com/ns/cmd/2008/07/common/"'
_V = 'xmlns:vcn="http://www.canon.com/ns/cmd/2008/07/canon/"'
_K = "</ivec:param_set></ivec:contents></cmd>"
STAN = (f'{_D}<cmd {_I}><ivec:contents><ivec:operation>GetStatus</ivec:operation>'
        f'<ivec:param_set servicetype="print"></ivec:param_set></ivec:contents></cmd>').encode()
OPERACJE = {"dysze": ("TestPrint", "nozzle_check", None), "czyszczenie": ("Cleaning", "regular", "all"),
            "mocne": ("Cleaning", "deep", "all"), "plukanie": ("Cleaning", "choke", "all"),
            "tusz": ("Cleaning", "inkcounterreset", "all"), "rolki": ("RollerCleaning", "roller", None),
            "platen": ("RollerCleaning", "platen", None)}

# G1010 sprawdził autor canon-g1010-ivec; modele z tej samej linii mają ten sam sterownik Canona.
_G1010 = {"model": "G1010 series", "device_id": "", "protocol": 1, "datetime": False, "maint_style": "ivec",
          "maint_datetime": False, "maint_hostenv": False,
          "maint": {"Cleaning": {t: ["all", "group1", "group2"] for t in ("regular", "deep", "choke", "inkcounterreset")},
                    "RollerCleaning": {"roller": [], "platen": []}, "TestPrint": {"nozzle_check": []}}}


def _norm(s):
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"(?i)\b(canon|pixma|maxify|series)\b", "", s).upper())


def model(nazwa, polecenia=""):
    n, jezyki = _norm(nazwa), {x.strip().upper() for x in polecenia.split(",")}
    for m in BAZA:
        mdl = re.search(r"MDL:([^;]+)", m["device_id"] or "")
        if n and n in (_norm(m["model"]), _norm(mdl[1]) if mdl else None):
            return m
    if re.fullmatch(r"G[12]\d\d0", n) and {"BJRASTER3", "IVEC"} <= jezyki and "BJL" not in jezyki:
        return {**_G1010, "model": n + " series"}
    return None


# Kody z instrukcji Canona; reszta pokazuje się samym numerem.
KODY = {"1000": "brak papieru", "1300": "zacięcie papieru", "5B00": "pełny pochłaniacz tuszu", "5B01": "pełny pochłaniacz tuszu",
        "5200": "układ tuszu lub głowica", "5205": "układ tuszu lub głowica", "5206": "układ tuszu lub głowica"}
SZCZEGOLY = {"MediaEmpty": "brak papieru", "MediaJam": "zacięcie papieru", "DoorOpen": "otwarta pokrywa",
             "MarkerSupplyAttention": "sprawdź tusz"}
ZAJETA = {"processing", "printing", "busying", "canceling", "waitingprint"}


def stan(tekst):
    """Ostatni GetStatusResponse z odpowiedzi drukarki albo None."""
    tekst = tekst[:tekst.rfind("</cmd>") + 6] if "</cmd>" in tekst else ""

    def pole(k):
        w = re.findall(rf"<ivec:{k}>([^<]*)</ivec:{k}>", tekst)
        return w[-1].strip() if w else ""
    s, d, kod = pole("status"), pole("status_detail"), pole("current_support_code") or pole("error_code")
    if not s:
        return None
    kod = "" if kod == "0" else kod.upper()
    opis = KODY.get(kod) or SZCZEGOLY.get(d) or ""
    stoi = s in ("stopped", "notready") or d in ("MediaEmpty", "MediaJam", "DoorOpen", "AttentionRequired")
    return {"stoi": stoi, "zajeta": not stoi and s in ZAJETA, "blad": " – ".join(x for x in (kod, opis) if x) or ("wymaga uwagi" if stoi else None)}


def operacje(m):
    if not m:
        return []
    if m["maint_style"] == "bjl":
        return ["dysze", "czyszczenie"]
    out = []
    for k, (op, typ, grupa) in OPERACJE.items():
        g = m["maint"].get(op, {}).get(typ)
        if g is not None and (not grupa or not g or grupa in g):
            out.append(k)
    return out


def _op(vcn, operacja, nr, usluga="print"):
    return (f'{_D}<cmd {_I}{" " + _V if vcn else ""}><ivec:contents><ivec:operation>{operacja}</ivec:operation>'
            f'<ivec:param_set servicetype="{usluga}"><ivec:jobID>{nr}</ivec:jobID>')


def zadanie(m, co, teraz=None, opis=None):
    """Dokładnie te bajty, które wysyła sterownik Canona."""
    if co not in operacje(m):
        raise KeyError(co)
    teraz = teraz or datetime.now().strftime("%Y%m%d%H%M%S")
    opis = str(uuid.uuid4()) if opis is None else opis
    if m["maint_style"] == "bjl":
        nr = "00000001" if m["protocol"] == 1 else "00000002"
        s = _op(True, "StartJob", nr) + "<ivec:bidi>0</ivec:bidi><vcn:forcepmdetection>OFF</vcn:forcepmdetection>"
        if m["protocol"] != 1:
            s += ("<ivec:jobname/><ivec:username/><ivec:computername/>"
                  f"<ivec:job_description><![CDATA[{opis}]]></ivec:job_description>"
                  "<vcn:host_environment>linux</vcn:host_environment>")
        s += _K
        if m["protocol"] != 1 and m["datetime"]:
            s += (f'{_D2}<cmd {_I}><ivec:contents><ivec:operation>SetJobConfiguration</ivec:operation>'
                  f'<ivec:param_set servicetype="print"><ivec:jobID>{nr}</ivec:jobID>'
                  f"<ivec:mismatch_mode>none</ivec:mismatch_mode><ivec:datetime>{teraz}</ivec:datetime>{_K}")
        s += _op(True, "VendorCmd", nr) + "<vcn:ijoperation>ModeShift</vcn:ijoperation><vcn:ijmode>1</vcn:ijmode>" + _K
        linia = {"dysze": "@TestPrint=NozzleCheck", "czyszczenie": "@Cleaning=1ALL"}[co]
        return (s.encode() + b"\x1b[K\x02\x00\x00\x1f" + f"BJLSTART\n{linia}\nBJLEND\n".encode()
                + (_op(False, "EndJob", nr) + _K).encode())
    op, typ, grupa = OPERACJE[co]
    host, nr = m["maint_hostenv"], "00000002"
    s = (_op(host, "StartJob", nr, "maintenance") + "<ivec:bidi>0</ivec:bidi><ivec:jobname/><ivec:username/>"
         f"<ivec:computername/><ivec:job_description><![CDATA[{opis}]]></ivec:job_description>"
         + ("<vcn:host_environment>linux</vcn:host_environment>" if host else "") + _K)
    if m["maint_datetime"]:
        s += _op(True, "SetJobConfiguration", nr, "maintenance") + f"<ivec:datetime>{teraz}</ivec:datetime>" + _K
    s += (f'{_D2}<cmd {_I}><ivec:contents><ivec:operation>{op}</ivec:operation><ivec:param_set servicetype="maintenance">'
          + (f"<ivec:inkgroup>{grupa}</ivec:inkgroup>" if grupa else "") + f"<ivec:type>{typ}</ivec:type>"
          f"<ivec:jobID>{nr}</ivec:jobID>{_K}" + _op(False, "EndJob", nr, "maintenance") + _K)
    return s.encode()


# ───── tryb serwisowy serii G6000 (USB 04a9:12fe) ─────
_KOD, _KOL = bytes.fromhex("4D495300"), (3, 1, 0, 2)
_STALE = bytes.fromhex("E93F0DA1969531 04492D9E6183CF096F".replace(" ", ""))
_INDEKS = [bytes.fromhex(x) for x in (
    "0F03130C010800120705100 40E0602110B0D090A".replace(" ", ""), "081200060F040B0E010A021303051107 0D09100C".replace(" ", ""),
    "040B130907110F020D00010E05030610080A0C12", "120E000F07080B011303110210040D090C060A05",
    "0705080A1103000E1312040109060 20D0F0B0C10".replace(" ", ""))]
_KODY = [bytes.fromhex(x) for x in (
    "0912DD1D4113636B442A17BDAFD288313B71BBE5", "BB412CD2188977454F11056725D37C4ED44A8891",
    "3F03263DCA72894409E2B820A94E2B040C696B25", "6812637F8FDE7040382F096481BB31C51A726D3A",
    "CACC1DE4781C1B7E7F14D518D1CF807B02D319DE", "142722080A9DA7CAE83A4B476B899590236FB2C7",
    "38422F4F6D709BDDE6090507F012A817624C3195")]
_PRZES = [[("=", 0), ("&", 1), ("=", 0), ("=", 0)], [("&", 1), ("=", 1), ("%", 5), ("=", 0)],
          [("&", 1), ("=", 0), ("=", 0), ("=", 2)]]
# tylko polecenia, których używamy: (bajty stałe, pozycje parametrów)
_FUNKCJE = {0x10: (bytes.fromhex("01DD"), (9, 5)), 0x15: (bytes.fromhex("036D"), ()), 0x0D: (bytes.fromhex("0501"), (3, 4))}
WYBOR, PYTANIE, ZERUJ = bytes.fromhex("85000010077C"), bytes.fromhex("85000015"), bytes.fromhex("8500000D0000")


def klucz(slowo):
    s = (slowo + b"\0\0\0\0")[:4]
    return bytes(_KOD[j] ^ s[j] for j in _KOL)


def _mieszaj(dane, k, wysylka):
    ziarno = int.from_bytes(k, "big")
    idx, kody, prz = _INDEKS[ziarno % 5], _KODY[ziarno % 7], _PRZES[ziarno % 3]
    tab = [{"=": d, "&": ziarno & d, "%": ziarno % d if d else 0}[z] for z, d in prz]
    n, out = len(dane), bytearray(len(dane))
    for i in range(n):
        j = idx[i % 20] % n
        x = ((ziarno >> (tab[j % 4] & 31)) ^ kody[j % 20]) & 0xFF
        if wysylka:
            out[i] = dane[j] ^ x
        else:
            out[j] = dane[i] ^ x
    return bytes(out)


def szyfruj(polecenie, k):
    stale, poz = _FUNKCJE[polecenie[3]]
    r = bytearray(b"\x00\x12\x01" + polecenie[3:4] + _STALE)
    r[4 + stale[0]] = stale[1]
    for i, o in enumerate(poz):
        r[4 + o] = polecenie[4 + i]
    return _mieszaj(bytes(r), k, True)


def odszyfruj(blok, k):
    return _mieszaj((blok + bytes(20))[:20], k, False)


# Serie, w których zerowanie potwierdzono na żywej drukarce (G7000 tylko z tym oprogramowaniem).
ZEROWANIE = {"G6000": None, "G7000": "1.050"}


def raport(t):
    """Raport serwisowy Canona -> dane do pokazania."""
    out = []
    for wz, n in ((r"TPAGE\(TTL=(\d+)", "Strony razem"), (r"TPAGE\([^)]*COPY=(\d+)", "Kopie"), (r"SC\(TTL=(\d+)", "Skany"),
                  (r"P_ON\(S=(\d+)", "Włączenia"), (r"D CLR=(\d+)", "Wcześniejsze zerowania")):
        m = re.search(wz, t)
        if m:
            out.append({"n": n, "v": int(m[1])})
    bledy = re.findall(r"ER\d=(\w{4}),(\d{4}/\d\d/\d\d)", t)
    if bledy:
        out.append({"n": "Ostatnie błędy", "v": ", ".join(f"{k} ({d})" for k, d in bledy[:4])})
    return out


class Serwis:
    """Sesja serwisowa. `port` ma metody wyslij(ramka) i odbierz(nagłówek, ile)."""

    def __init__(self, port, czekaj=0.003):
        self.p, self.czekaj = port, czekaj
        port.wyslij(bytes.fromhex("81000003"))
        slowo = port.odbierz(bytes.fromhex("820000"), 16)
        if len(slowo) < 3:
            raise OSError("brak odpowiedzi trybu serwisowego")
        self.k = klucz(slowo)

    def _polecenie(self, p):
        self.p.wyslij(b"\x85\0\0" + szyfruj(p, self.k))

    def _odpowiedz(self):
        for _ in range(300):
            b = self.p.odbierz(b"\x86\0\0", 64)
            if b:
                r = odszyfruj(b, self.k)
                return r[3:] if r[:3] == b"\x00\x12\x01" else r
            time.sleep(self.czekaj)
        return b""

    def czytaj(self):
        self._polecenie(WYBOR)
        self.p.odbierz(b"\x86\0\0", 64)
        self._polecenie(PYTANIE)
        surowe, jawne, puste, koniec = b"", b"", 0, time.monotonic() + 15
        while time.monotonic() < koniec and puste < (120 if b"DL=" in jawne else 400):
            b = self.p.odbierz(b"\x86\0\0", 64)
            if not b:
                puste += 1
                time.sleep(self.czekaj)
                continue
            puste, surowe = 0, surowe + b
            while len(surowe) >= 20:
                jawne, surowe = jawne + odszyfruj(surowe[:20], self.k), surowe[20:]
        t = "".join(chr(x) if 32 <= x < 127 or x == 10 else " " for x in jawne)
        d, dl = re.search(r"\bD=\s*(\d+\.\d+)", t), re.search(r"DL=\s*(\d+)", t)
        m, sn, fw = re.search(r"\bG\d{4}\b", t), re.search(r"SN=(\S+)", t), re.search(r"\bV(\d\.\d{3})\b", t)
        model, fw = m[0] if m else "", fw[1] if fw else None
        wolno = model in ZEROWANIE and bool(d) and ZEROWANIE[model] in (None, fw)
        return {"tekst": t.strip(), "model": model, "serial": sn[1] if sn else None, "firmware": fw, "zerowanie": wolno, "procent": float(d[1]) if d else None,
                "surowy": int(dl[1]) if dl else None}

    def zeruj(self):
        for _ in range(128):  # resztki poprzedniego odczytu
            if not self.p.odbierz(b"\x86\0\0", 64):
                break
        self._polecenie(WYBOR)
        if self._odpowiedz()[:2] != b"\x10\x00":
            return False  # bez zgody na wybór licznika niczego nie zapisujemy
        self._polecenie(ZERUJ)
        return self._odpowiedz()[:2] == b"\x0d\x00"
