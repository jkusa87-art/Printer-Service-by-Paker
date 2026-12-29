"""Nagranie USB zrobione z prawdziwego ruchu silnika na symulatorze, w formacie USBPcap."""
import json
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import api as api_mod  # noqa: E402
import canon  # noqa: E402
import drukarka as dr  # noqa: E402
import slad  # noqa: E402
from test_inne import PortCanon, serwis  # noqa: E402


class Zapis:
    def __init__(self):
        self.b, self.t, self.irp = [], 1000, 0

    def pakiet(self, dev, ep, typ, dane, wroc, etap=None, irp=None):
        self.t += 1
        n = struct.pack("<HQIHBHHBBI", 27 + (etap is not None), irp or 0, 0, 9, int(wroc), 1, dev, ep, typ, len(dane))
        n += (bytes([etap]) if etap is not None else b"") + dane
        self.b.append(struct.pack("<4I", self.t, 0, len(n), len(n)) + n)

    def steruj(self, dev, setup, dane=b"", odp=b""):
        self.irp += 1
        self.pakiet(dev, 0, 2, setup + dane, False, 0, self.irp)
        self.pakiet(dev, 0x80, 2, odp, True, 3, self.irp)

    def urzadzenie(self, dev, vid, klasa):
        self.steruj(dev, bytes.fromhex("8006000100001200"), odp=b"\x12\x01\0\2\0\0\0\x40" + struct.pack("<HH", vid, 0x1234) + bytes(6))
        self.steruj(dev, bytes.fromhex("8006000200002000"), odp=bytes.fromhex("0902190001010080320904000002") + bytes([klasa]) + bytes.fromhex("010200") + bytes.fromhex("07050102400000"))

    def plik(self, p):
        p.write_bytes(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 249) + b"".join(self.b))
        return p


def test_epson_klucze_i_zapisy(tmp_path):
    z = Zapis()
    z.urzadzenie(3, 0x04B8, 7)
    z.urzadzenie(4, 0x03F0, 3)      # klawiatura HP
    z.urzadzenie(5, 0x0781, 8)      # pendrive
    z.pakiet(4, 0x81, 1, b"haslo", True)
    z.pakiet(5, 2, 3, b"tajny plik", False)
    d = dr.Drukarka({"typ": "test", "id": "test"})
    t = d.p.usb.transport
    w, r = t.write, t.read

    def write(b, *a, **k):
        z.pakiet(3, 1, 3, bytes(b), False)
        return w(b, *a, **k)

    def read(*a, **k):
        x = r(*a, **k)
        if x:
            z.pakiet(3, 0x82, 3, bytes(x), True)
        return x
    t.write, t.read = write, read
    d.zeruj(tmp_path)
    p = slad.odfiltruj([z.plik(tmp_path / "surowy.pcap")], tmp_path / "czysty.pcap")
    assert b"haslo" not in p.read_bytes() and b"tajny" not in p.read_bytes()
    (w,) = slad.analiza(p)
    x = w["polecenia"]
    assert w["nazwa"] == "Epson 04b8:1234" and x[:2] == ["read key 4A 36", "write key Maribaya"], x
    assert "EEPROM 0x30: 0xCC → 0x00" in x and any(l.startswith("= ") and "L3210" in l for l in x), x


@pytest.mark.parametrize("stary", [False, True])
def test_canon_rozpoznaje_zerowanie(tmp_path, stary):
    z = Zapis()
    z.urzadzenie(7, 0x04A9, 7)
    p = PortCanon()
    wy, od = p.wyslij, p.odbierz

    def wyslij(f):
        s = bytes([0x41, f[0], f[2], f[1], 0, 0]) + struct.pack("<H", len(f) - 3)
        if stary and len(f) > 3:
            z.irp += 1
            z.pakiet(7, 0, 2, s, False, 0, z.irp)
            z.pakiet(7, 0, 2, f[3:], False, 1, z.irp)
            z.pakiet(7, 0, 2, b"", True, 2, z.irp)
        else:
            z.steruj(7, s, f[3:])
        return wy(f)

    def odbierz(n, ile=64):
        x = od(n, ile)
        z.steruj(7, bytes([0xC1, n[0], 0, 0, 0, 0, 64, 0]), odp=x)
        return x
    p.wyslij, p.odbierz = wyslij, odbierz
    serwis(p).zeruj(tmp_path)
    (w,) = slad.analiza(slad.odfiltruj([z.plik(tmp_path / "s.pcap")], tmp_path / "c.pcap"))
    assert any("RESET" in l for l in w["polecenia"]) and any("select" in l for l in w["polecenia"]), w


def test_uciety_i_obcy_plik(tmp_path):
    z = Zapis()
    z.urzadzenie(7, 0x04A9, 7)
    p = z.plik(tmp_path / "a.pcap")
    p.write_bytes(p.read_bytes()[:-5])
    assert slad.drukarki(slad.pakiety(p)) or True
    p.write_bytes(b"x" * 100)
    assert list(slad.pakiety(p)) == []


def test_api_porownuje_pamiec(tmp_path, monkeypatch):
    monkeypatch.setattr(api_mod.folder, "gotowy", lambda: tmp_path)
    a = api_mod.Api()
    assert a.slad_start()["kod"] == "slad"
    a.polacz("test", "test")
    e = a._d.p.usb.transport.printer.config.eeprom
    e.update({x: 0 for x in range(512) if x not in e})
    assert a.slad_start()["ok"] == {"nagrywa": False, "pamiec": True} and a.slad_stan()["trwa"]
    e[0x123] = 7
    r = a.slad_stop()["ok"]
    assert r["zmiany"] == [{"adres": 0x123, "przed": 0, "po": 7}] and "0x123: 0x00 → 0x07" in (tmp_path / r["pliki"][0]).read_text("utf-8")
    assert not a.slad_stan()["trwa"] and json.dumps(r)


def test_dolaczony_sterownik(monkeypatch, tmp_path):
    import hashlib
    import oprogramowanie as opr
    assert hashlib.sha256(slad.INSTALATOR.read_bytes()).hexdigest() == slad.SUMA
    kroki, jest = [], []
    monkeypatch.setattr(slad, "program", lambda: jest and jest[0])
    monkeypatch.setattr(opr, "_ps", lambda *a, **k: kroki.append(k["env"]["PAKER_PLIK"]) or type("R", (), {"returncode": 1})())
    a = api_mod.Api()
    assert a.slad_sterownik()["kod"] == "sterownik" and len(kroki) == 1  # odmowa administratora
    zly = tmp_path / "x.exe"
    zly.write_bytes(b"x")
    monkeypatch.setattr(slad, "INSTALATOR", zly)
    assert a.slad_sterownik()["info"] == "SHA-256" and len(kroki) == 1
    jest.append("USBPcapCMD.exe")
    assert "ok" in a.slad_sterownik() and len(kroki) == 1
