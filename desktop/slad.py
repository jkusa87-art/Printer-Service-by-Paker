# SPDX-License-Identifier: AGPL-3.0-or-later
"""Śledzenie innego programu: nagranie ruchu USB do drukarki (sterownik USBPcap) i odczytanie z niego poleceń.
Zapisujemy tylko drukarki. Surowe nagranie, w którym są też inne urządzenia, od razu kasujemy."""
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import canon
import modele
import usbwin

INSTALATOR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "sterownik" / "USBPcapSetup-1.5.4.0.exe"
SUMA = "87a7edf9bbbcf07b5f4373d9a192a6770d2ff3add7aa1e276e82e38582ccb622"
LIMIT = 400_000_000
STEROWANIE, MASOWY = 2, 3


# ───── nagrywanie (Windows) ─────
def program():
    for z in ("ProgramW6432", "ProgramFiles"):
        p = Path(os.environ.get(z) or "C:/Program Files") / "USBPcap" / "USBPcapCMD.exe"
        if p.exists():
            return p
    return None


def _koncentratory():
    import ctypes
    b = ctypes.create_unicode_buffer(1024)
    return [f"USBPcap{i}" for i in range(1, 33) if ctypes.windll.kernel32.QueryDosDeviceW(f"USBPcap{i}", b, 1024)]


def gotowy():
    return sys.platform == "win32" and bool(program()) and bool(_koncentratory())


def do_restartu():
    """Sterownik jest zainstalowany, ale zacznie działać dopiero po ponownym uruchomieniu komputera."""
    return sys.platform == "win32" and bool(program()) and not _koncentratory()


def zainstaluj():
    """Dołączony instalator USBPcap, po cichu; Windows pyta o zgodę administratora."""
    if program():
        return
    if hashlib.sha256(INSTALATOR.read_bytes()).hexdigest() != SUMA:
        raise OSError("SHA-256")
    from oprogramowanie import _ps
    r = _ps("$ErrorActionPreference='Stop';$p=Start-Process $env:PAKER_PLIK -ArgumentList '/S' -Verb RunAs -Wait -PassThru;exit $p.ExitCode",
            300, env={**os.environ, "PAKER_PLIK": str(INSTALATOR)})
    if not program():
        raise OSError(f"USBPcap {r.returncode}")


def nagrywaj(folder, pid):
    """Druga kopia programu z prawami administratora; kończy się na znak głównej albo razem z nią."""
    import ctypes
    folder, k = Path(folder), ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    glowny = k.OpenProcess(0x00100000, False, int(pid))
    procesy = [subprocess.Popen([str(program()), "-d", rf"\\.\{n}", "-o", str(folder / f"{n}.pcap"), "-A", "--inject-descriptors"],
                                creationflags=0x08000000) for n in _koncentratory()]
    time.sleep(1.5)
    try:
        if any(p.poll() is None for p in procesy):
            (folder / "gotowe").touch()
            while glowny and k.WaitForSingleObject(glowny, 300) == 0x102 and not (folder / "stop").exists():
                if sum(f.stat().st_size for f in folder.glob("*.pcap")) > LIMIT:
                    break
    finally:
        for p in procesy:
            p.terminate()
        for p in procesy:
            p.wait(5)
        if not glowny or k.WaitForSingleObject(glowny, 0) != 0x102:
            shutil.rmtree(folder, ignore_errors=True)  # główny program zniknął
        else:
            (folder / "koniec").touch()
    return 0


class Nagranie:
    def __init__(self):
        import ctypes
        self.folder = Path(tempfile.mkdtemp(prefix="paker-slad-"))
        arg = ["--nagraj", str(self.folder), str(os.getpid())]
        if not getattr(sys, "frozen", False):
            arg.insert(0, str(Path(__file__).with_name("main.py")))
        w = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, subprocess.list2cmdline(arg), None, 0)
        if w <= 32 or not self._czekaj("gotowe", 20):
            self._znak()
            raise OSError("USBPcap")

    def _czekaj(self, nazwa, sekundy):
        koniec = time.monotonic() + sekundy
        while time.monotonic() < koniec:
            if (self.folder / nazwa).exists():
                return True
            time.sleep(0.2)
        return False

    def _znak(self):
        (self.folder / "stop").touch()

    def zatrzymaj(self, cel):
        """Zatrzymuje i zapisuje w pliku cel same drukarki."""
        self._znak()
        self._czekaj("koniec", 15)
        try:
            return odfiltruj(sorted(self.folder.glob("*.pcap")), cel)
        finally:
            shutil.rmtree(self.folder, ignore_errors=True)


# ───── plik pcap ─────
def pakiety(plik):
    """Kolejne pakiety USBPcap: słownik z polami nagłówka, danymi i surowym zapisem."""
    b = Path(plik).read_bytes()
    if len(b) < 24 or struct.unpack_from("<I", b)[0] != 0xA1B2C3D4 or struct.unpack_from("<I", b, 20)[0] != 249:
        return
    poz = 24
    while poz + 16 <= len(b):
        s, us, n, _ = struct.unpack_from("<4I", b, poz)
        d = b[poz + 16:poz + 16 + n]
        if len(d) < n:
            return  # ucięty koniec
        if n >= 27:
            hl, irp, _st, _fn, info, bus, dev, ep, typ, _dl = struct.unpack_from("<HQIHBHHBBI", d)
            yield {"t": s + us / 1e6, "irp": irp, "wroc": bool(info & 1), "urz": (bus, dev), "ep": ep, "typ": typ,
                   "etap": d[27] if typ == STEROWANIE and hl > 27 else None, "dane": d[hl:], "surowy": b[poz:poz + 16 + n]}
        poz += 16 + n


def drukarki(pakiety_):
    """Adres urządzenia -> VID:PID. Klawiatury i myszy tych samych marek odpadają."""
    out, wejscie = {}, set()
    for p in pakiety_:
        d = p["dane"]
        if p["typ"] != STEROWANIE or not p["wroc"] and p["etap"] != 1:
            continue
        if len(d) >= 18 and d[:2] == b"\x12\x01":
            vid, pid = struct.unpack_from("<HH", d, 8)
            if f"{vid:04x}" in usbwin.MARKI:
                out[p["urz"]] = (f"{vid:04x}", f"{pid:04x}")
            else:
                out.pop(p["urz"], None)
        elif len(d) > 9 and d[:2] == b"\x09\x02":
            klasy, i = set(), 0
            while i + 1 < len(d) and d[i]:
                if d[i + 1] == 4 and i + 5 < len(d):
                    klasy.add(d[i + 5])
                i += d[i]
            if 7 not in klasy and 255 not in klasy:
                wejscie.add(p["urz"])
    return {k: v for k, v in out.items() if k not in wejscie}


def odfiltruj(pliki, cel):
    wszystkie = []
    for f in pliki:
        pp = list(pakiety(f))
        dr = drukarki(pp)
        wszystkie += [p for p in pp if p["urz"] in dr and p["typ"] in (STEROWANIE, MASOWY)]
    wszystkie.sort(key=lambda p: p["t"])
    cel.write_bytes(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 249) + b"".join(p["surowy"] for p in wszystkie))
    return cel


# ───── co wysłał drugi program ─────
_CZYT = re.compile(rb"\|\|(?:\x07\x00(..)A\xbe\xa0(..)|\x06\x00(..)A\xbe\xa0(.))", re.S)
_ZAP = re.compile(rb"\|\|(?:\x10\x00(..)B\xbd\x21(..)(.)(.{8})|\x0f\x00(..)B\xbd\x21(.)(.)(.{8}))", re.S)
_ODP = re.compile(rb"EE:([0-9A-Fa-f]{6}|[0-9A-Fa-f]{4});")
hx = lambda b: " ".join(f"{x:02X}" for x in b)


def _pasuje(komorki, maski, zapisy):
    z = {a: v for a, v in zapisy.items() if a not in maski}
    return bool(z) and all(komorki.get(a) == v for a, v in z.items())


def _epson(wyj, wej):
    linie, zapisy, klucze = [], {}, []
    odczyty = {}
    for m in _ODP.finditer(b"".join(wej)):
        x = m[1].decode()
        odczyty.setdefault(int(x[:-2], 16), int(x[-2:], 16))
    strumien = b"".join(wyj)
    for m in _CZYT.finditer(strumien):
        k = f"read key {hx(m[1] or m[3])}"
        if k not in klucze:
            klucze.append(k)
    rk = None
    for m in _ZAP.finditer(strumien):
        rk, adr, w, wk = (m[1], m[2], m[3], m[4]) if m[1] is not None else (m[5], m[6], m[7], m[8])
        jawny = bytes((x - 1) & 255 for x in wk)
        k = f"write key {jawny.decode('latin-1') if all(32 <= x < 127 for x in jawny) else hx(jawny)}"
        if k not in klucze:
            klucze.append(k)
        a = int.from_bytes(adr, "little")
        zapisy[a] = w[0]
        linie.append(f"EEPROM 0x{a:02X}" + (f": 0x{odczyty[a]:02X}" if a in odczyty else "") + f" → 0x{w[0]:02X}")
    if zapisy:
        znane = [n for n in modele.BAZA if modele.mozna_zerowac(n) and modele.BAZA[n]["parm"]["read_key"] and tuple(modele.BAZA[n]["parm"]["read_key"]) == tuple(rk)
                 and _pasuje(modele.komorki(n), modele.BAZA[n]["parm"].get("waste_reset_commit") or {}, zapisy)]
        if znane:
            linie.append("= " + ", ".join(sorted(znane)))
    if odczyty:
        linie.append(f"EEPROM: {len(odczyty)} × read")
    inne = {}
    for d in wyj:
        for t in (d[6:], d):
            if len(t) >= 4 and re.match(rb"[a-z]{2}", t) and int.from_bytes(t[2:4], "little") == len(t) - 4:
                k = f"{t[:2].decode()} {hx(t[4:])}".strip()
                inne[k] = inne.get(k, 0) + 1
                break
    return klucze + linie + [k + (f"  ×{n}" if n > 1 else "") for k, n in inne.items()]


def _znane_canon():
    k = canon.klucz(b"\1\2\3")
    return {canon.odszyfruj(canon.szyfruj(p, k), k): n for p, n in
            ((canon.WYBOR, "G6000/G7000: select"), (canon.PYTANIE, "G6000/G7000: read"), (canon.ZERUJ, "G6000/G7000: RESET"))}


def _sterujace(pp, marka):
    """Polecenia producenta (0x41/0xC1); u Canona to tryb serwisowy z szyfrem."""
    linie, ost, slowo, znane, otwarte = [], None, None, _znane_canon(), {}

    def dodaj(x):
        nonlocal ost
        if ost and ost[0] == x:
            ost[1] += 1
            linie[-1] = f"{x}  ×{ost[1]}"
        else:
            ost = [x, 1]
            linie.append(x)
    for p in pp:
        if p["etap"] == 0 and len(p["dane"]) >= 8:
            otwarte[p["irp"]] = [p["dane"][:8], p["dane"][8:]]
            typ, zad = p["dane"][0], p["dane"][1]
            if typ & 0x60 != 0x40 or typ & 0x80:
                continue
            _wyslane(p["dane"][:8], p["dane"][8:], marka, slowo, znane, dodaj) if len(p["dane"]) > 8 or not int.from_bytes(p["dane"][6:8], "little") else None
        elif p["irp"] in otwarte and p["dane"]:
            s, _ = otwarte[p["irp"]]
            if s[0] & 0x60 != 0x40:
                continue
            if not s[0] & 0x80:  # stary USBPcap: dane osobno
                _wyslane(s, p["dane"], marka, slowo, znane, dodaj)
                continue
            d = p["dane"]
            if marka == "Canon" and s[1] == 0x82 and len(d) >= 3:
                slowo = d[:4]
            if marka == "Canon" and s[1] == 0x86 and slowo and len(d) == 20:
                dodaj(f"← 86: {hx(canon.odszyfruj(d, canon.klucz(slowo)))}")
            else:
                dodaj(f"← {s[1]:02X}: {hx(d[:40])}")
    return linie


def _wyslane(s, d, marka, slowo, znane, dodaj):
    if marka == "Canon" and s[1] == 0x85 and slowo and len(d) == 20:
        j = canon.odszyfruj(d, canon.klucz(slowo))
        if j[:3] == b"\x00\x12\x01":
            dodaj(f"→ 85: [{j[3]:02X}] {hx(j[4:])}" + (f"  = {znane[j]}" if j in znane else ""))
            return
    dodaj(f"→ {s[1]:02X} {s[3]:02X}{s[2]:02X}: {hx(d[:40])}")


def analiza(plik):
    """Nagranie samych drukarek -> opis dla człowieka, po jednym bloku na drukarkę."""
    pp = list(pakiety(plik))
    out = []
    for urz, (vid, pid) in drukarki(pp).items():
        marka = usbwin.MARKI[vid]
        moje = [p for p in pp if p["urz"] == urz]
        wyj = [p["dane"] for p in moje if p["typ"] == MASOWY and not p["ep"] & 0x80 and not p["wroc"] and p["dane"]]
        wej = [p["dane"] for p in moje if p["typ"] == MASOWY and p["ep"] & 0x80 and p["wroc"] and p["dane"]]
        linie = _epson(wyj, wej) if marka == "Epson" else []
        for op in re.findall(rb"<ivec:operation>(\w+)", b"".join(wyj)):
            linie.append("IVEC " + op.decode())
        linie += _sterujace([p for p in moje if p["typ"] == STEROWANIE], marka)
        if wyj and not linie:
            linie.append(f"→ {sum(map(len, wyj))} B: {hx(b''.join(wyj)[:48])}")
        if linie:
            out.append({"nazwa": f"{marka} {vid}:{pid}", "polecenia": linie})
    return out


def zapisz_raport(folder, wynik, zmiany, nazwa):
    plik = folder / f"Slad_{datetime.now():%Y-%m-%d_%H-%M-%S}.txt"
    t = [f"Serwis Drukarek by Paker – ślad drugiego programu, {datetime.now():%Y-%m-%d %H:%M:%S}", nazwa or "", ""]
    for d in wynik:
        t += [d["nazwa"], *("  " + x for x in d["polecenia"]), ""]
    if zmiany:
        t += ["EEPROM:", *(f"  0x{z['adres']:02X}: 0x{z['przed']:02X} → 0x{z['po']:02X}" for z in zmiany), ""]
    plik.write_text("\n".join(t), "utf-8")
    return plik

