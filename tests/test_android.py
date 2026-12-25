"""Silnik wersji Android na zwykłym Pythonie: udawany UsbManager i prawdziwy protokół Epsona z symulatora."""
import json
import os
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent

KOD = r'''
import json, os, sys
from pathlib import Path
import start
from epson_usb.backends.mock import MockTransport

class Epson:
    """Interfejs 0 milczy, odpowiada dopiero 1 – tak zachowuje się L3250."""
    def __init__(s): s.nr = None; s.t = None
    def zajmij(s, nr, alt): s.nr = nr; return True
    def _t(s):
        if s.t is None:
            import drukarka
            s.t = MockTransport(config=CFG); s.t.open()
        return s.t
    def wyslij(s, a, d, c):
        assert a == (1 if s.nr == 0 else 2) and isinstance(d, bytes)
        ZAPIS.append((s.nr, d))
        return len(d) if s.nr == 0 else s._t().write(d, c)
    def odbierz(s, a, ile, c):
        assert a in (0x81, 0x82) and ile == 16384
        return (None if s.nr == 0 else s._t().read(ile, c)) or None
    def zamknij(s): s.t = None

class Canon:
    def __init__(s): s.p = test_inne.PortCanon(model="G7000")
    def zajmij(s, nr, alt): return True
    def steruj(s, typ, zad, wart, ind, dane, ile, czas):
        assert ind == 0 and wart == 0
        if typ == 0x41:
            s.p.wyslij(bytes([zad, 0, 0]) + dane); return b""
        assert typ == 0xC1 and dane is None
        return s.p.odbierz(bytes([zad, 0, 0]), ile)
    def zamknij(s): pass

def koniec(n): return [{"adres": n, "typ": 2, "max": 512}, {"adres": 0x80 | n, "typ": 2, "max": 512}]
class Most:
    def lista(s):
        return json.dumps([
            {"nazwa": "/dev/bus/usb/001/002", "vid": 0x04b8, "pid": 0x1188, "produkt": "L3210 Series", "interfejsy": [
                {"nr": 0, "alt": 0, "klasa": 255, "konce": koniec(1)}, {"nr": 1, "alt": 0, "klasa": 7, "konce": koniec(2)}]},
            {"nazwa": "/dev/bus/usb/001/003", "vid": 0x04a9, "pid": 0x12fe, "produkt": "", "interfejsy": [
                {"nr": 0, "alt": 0, "klasa": 7, "konce": koniec(1)}]},
            {"nazwa": "/dev/bus/usb/001/004", "vid": 0x046d, "pid": 1, "produkt": "Mysz", "interfejsy": []}])
    def otworz(s, n): return None if ODMOWA else (Canon() if n.endswith("3") else Epson())
    def proba(s, b): return b
    def pokazFolder(s, d): OTWARTE.append(d)

ZAPIS, OTWARTE, ODMOWA = [], [], []
T = Path(sys.argv[1])
start.start(Most(), str(T / "dane"), sys.argv[2], str(T / "Pobrane"), "pl")
import drukarka, test_inne
CFG = drukarka._symulator()
W = lambda n, *a: json.loads(start.wywolaj(n, json.dumps(a)))
l = W("szukaj", False)["ok"]
assert [x["typ"] for x in l] == ["usb", "canonserwis"], l
e, c = l
assert e["nazwa"] == "L3210 Series"
r = W("polacz", e["typ"], e["id"]); assert r["ok"]["model"] == "L3210" and r["ok"]["zerowanie"], r
r = W("zeruj", True); assert not any(x["surowy"] for x in r["ok"]["po"]), r
assert (T / "Pobrane/Paker/Serwis Drukarek").is_dir() and W("kopie")
W("folder", "open"); assert OTWARTE
ZAPIS.clear(); r = W("konserwuj", "dysze", ""); assert "ok" in r, r
assert ZAPIS[-1][0] == 1 and drukarka.strumien("dysze") in b"".join(d for n, d in ZAPIS)
r = W("polacz", c["typ"], c["id"]); assert r["ok"]["zerowanie"], r
r = W("zeruj", True); assert "ok" in r, r
ODMOWA.append(1); assert "kod" in W("polacz", e["typ"], e["id"])
ODMOWA.clear(); assert start.samotest().startswith("OK")
assert "webview" not in sys.modules and "usb" not in sys.modules
print("ANDROID OK")
'''


def test_silnik_android(tmp_path):
    subprocess.run([sys.executable, R / "android" / "przygotuj.py"], check=True)
    gen = R / "android" / "gen"
    p = tmp_path / "proba.py"
    p.write_text(KOD, "utf-8")
    # -S: bez bibliotek z komputera, czyli dokładnie to, co trafia do telefonu
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(gen / "python"), str(R / "tests"), str(tmp_path)])}
    (tmp_path / "pytest.py").write_text("fixture = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))\nclass mark:\n    parametrize = staticmethod(lambda *a, **k: (lambda f: f))\n    skipif = parametrize\n")
    r = subprocess.run([sys.executable, "-S", p, tmp_path, gen / "assets" / "silnik"], env=env, capture_output=True, text=True, timeout=300)
    assert "ANDROID OK" in r.stdout, r.stdout + r.stderr


def test_wersja_androida():
    assert "wersja.py" in (R / "android/app/build.gradle").read_text()
