"""Funkcje serwisowe: tryb JIG, poziomy czyszczenia, ręczny zapis pamięci, raport i strony testowe."""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import api  # noqa: E402
import drukarka as dr  # noqa: E402
import folder  # noqa: E402
import jig  # noqa: E402
import modele  # noqa: E402
import oprogramowanie as opr  # noqa: E402


class SX110:
    """Transport drukarki, która zna tylko tryb JIG."""

    def __init__(self, zna=True, gubi=()):
        self.m = {532: 0x84, 533: 0x1C, 534: 10, 535: 1, 536: 5, 537: 0}
        self.zna, self.gubi, self.w, self.kolejka, self.zapisy, self.zamkniete = zna, gubi, False, [], [], 0

    def write(self, d, *_):
        if d in jig.D4:
            self.kolejka.append(b"\0\0\0\x08\x01\0\x80\0")
        elif d == jig.WEJSCIE:
            self.w = self.zna
        elif d == jig.WYJSCIE:
            self.w = False
        elif self.w and d[:4] == b"JGPG":
            odp = b"JGPG\x01\0" + bytes([self.m.get(d[6] << 8 | d[7], 0)])
            self.kolejka += [odp[:3], odp[3:]]  # odpowiedź w dwóch kawałkach
        elif self.w and d[:4] == b"JGPS":
            self.zapisy.append((d[6] << 8 | d[7], d[11]))
            if self.zapisy[-1][0] not in self.gubi:
                self.m[d[6] << 8 | d[7]] = d[11]
        return len(d)

    def read(self, *_):
        return self.kolejka.pop(0) if self.kolejka else b""

    def close(self):
        self.zamkniete += 1


@pytest.fixture
def sx(monkeypatch):
    def zrob(**kw):
        t = SX110(**kw)
        c = dr._symulator()
        c.device_id = b"MFG:EPSON;CMD:ESCPL2,BDC,D4;MDL:Stylus SX110;CLS:PRINTER;"
        monkeypatch.setattr(dr.UsbEpson, "surowy", lambda self: (self._koniec_jig(), self.usb.close(), t)[2])
        return dr.Drukarka({"typ": "test", "id": "x", "config": c}), t
    return zrob


def test_jig_ramki():
    assert jig.ramka_odczytu(0x214) == bytes.fromhex("4A4750470500021400 0100")
    assert jig.ramka_zapisu(0x214, 7) == bytes.fromhex("4A475053060002140001 0007")
    assert jig.bajt(b"xxJGPG\x01\0\x84") == 0x84 and jig.bajt(b"JGPG\x01\0") is None and jig.bajt(b"") is None


def test_jig_odczyt_zerowanie_przywracanie(sx, tmp_path):
    d, t = sx()
    assert d.model == "SX110"
    r = d.czytaj()
    assert r["zerowanie"] and not r["tylko_usb"] and not r["eeprom"]
    assert r["liczniki"][0]["procent"] == round(100 * 0x1C84 / 7300, 1)
    w = d.zeruj(tmp_path)
    assert w["zmienione"] == 5 and all(t.m[a] == 0 for a in range(532, 538))
    d.przywroc(tmp_path, w["plik"])
    assert t.m[532] == 0x84
    d.zamknij()
    assert t.zamkniete and not t.w


def test_jig_nieobslugiwany_niczego_nie_zapisuje(sx, tmp_path, monkeypatch):
    zegar = [0]
    monkeypatch.setattr(jig.time, "monotonic", lambda: zegar.__setitem__(0, zegar[0] + .5) or zegar[0])
    d, t = sx(zna=False)
    assert not d.czytaj()["zerowanie"]
    with pytest.raises(dr.Blad):
        d.zeruj(tmp_path)
    assert not t.zapisy


def test_jig_zgubiony_zapis_cofa(sx, tmp_path):
    d, t = sx(gubi=(535,))
    przed = dict(t.m)
    with pytest.raises(dr.Blad) as e:
        d.zeruj(tmp_path)
    assert e.value.kod == "zapis" and t.m == przed


def test_klucz_ma_pierwszenstwo_przed_jig():
    assert modele.BAZA["ME-300"]["parm"]["read_key"] and modele.BAZA["ME-300"]["wzory"]
    assert all(bool(w["parm"]["read_key"]) != bool(w["parm"].get("jig")) for w in modele.BAZA.values())


def test_poziomy_czyszczenia(monkeypatch):
    d = dr.Drukarka({"typ": "test", "id": "x"})
    op = d._operacje()
    assert op[:2] == ["dysze", "czyszczenie"] and {"dysze2", "delikatne", "srednie", "silne", "czarny", "kolor", "mocne"} <= set(op)
    assert "ladowanie" not in op  # w bazie 0xFF: nie wiadomo, co zrobi
    assert dr.serwisowe([40, 9], 3).hex() == "2809847b4203"
    assert dr.strumien_serwisowy(dr.serwisowe([40, 9], 3)).endswith(bytes.fromhex("1b7c0006002809847b4203"))
    with pytest.raises(dr.Blad):
        d.konserwuj("ladowanie")


@pytest.mark.parametrize("odp,usb,wynik", [(b"||:84:OK;", True, "ok"), (b"||:84:NA;", True, "wydruk"), (b"||:84:NA;", False, "operacja"),
                                           (b"||:;", True, "operacja"), (None, True, "operacja")])
def test_polecenie_serwisowe(monkeypatch, odp, usb, wynik):
    d = dr.Drukarka({"typ": "test", "id": "x"})
    d.cel, d.usb, wyslane = {"typ": "usb" if usb else "lan"}, usb, []
    monkeypatch.setattr(d, "_stan", lambda: {"gotowa": True, "blad": None, "stan": None})
    monkeypatch.setattr(d, "_liczniki", lambda: [])
    prawdziwe = d.p.fetch_oid_values
    monkeypatch.setattr(d.p, "fetch_oid_values", lambda oid, label="": [("x", odp)] if label == "czyszczenie" else prawdziwe(oid, label))
    T = type("T", (), {"write": lambda s, b, *_: wyslane.append(bytes(b)) or len(b), "close": lambda s: None})
    monkeypatch.setattr(d.p, "surowy", T)
    if wynik == "operacja":
        with pytest.raises(dr.Blad) as e:
            d.konserwuj("silne")
        assert e.value.kod == "operacja" and not wyslane
    else:
        d.konserwuj("silne")
        assert bool(wyslane) == (wynik == "wydruk")


def test_reczny_zapis(tmp_path):
    d = dr.Drukarka({"typ": "test", "id": "x"})
    e = d.p.usb
    r = d.wpisz(tmp_path, 0x30, "AB cd")
    assert r["przed"] == "CC 18" and r["po"] == "AB CD" and d._bajt(0x31) == 0xCD
    k = json.loads((tmp_path / r["plik"]).read_text("utf-8"))
    assert k["pamiec"]["48"] == 0xCC and e
    for a, h in ((-1, "00"), (0x800, "00"), (1, "0"), (1, "zz"), (1, ""), (1, "00" * 65)):
        with pytest.raises(dr.Blad) as b:
            d.wpisz(tmp_path, a, h)
        assert b.value.kod == "zly_wpis"
    assert len(d.pamiec()) >= 128


def test_api_raport_i_druk(monkeypatch, tmp_path):
    folder.zapisz(dir=str(tmp_path))
    a = api.Api()
    assert a.raport("x")["kod"] == "brak_polaczenia"
    a._d = dr.Drukarka({"typ": "test", "id": "x"})
    n = a.raport("Żółć\nb\n")["ok"]["plik"]
    assert (tmp_path / n).read_bytes() == b"\xef\xbb\xbf" + "Żółć\r\nb\r\n".encode() and a.wpisz(1, "00", False)["kod"] == "potwierdz"
    w = []
    monkeypatch.setattr(opr, "_druk", lambda *x, **k: w.append((x, k)) or "[]")
    assert a.drukuj("papier", "D'x\"; exit", 3, "", "T") == {"ok": {}} and w[0][1]["ile"] == 3
    assert a.drukuj("inne", "D", 1, "", "T")["kod"] == a.drukuj("papier", "D", 99, "", "T")["kod"] == "druk"
    folder.zapisz(dir=None)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
@pytest.mark.parametrize("co,ile", [("kolor", 1), ("papier", 3)])
def test_windows_drukuje(tmp_path, co, ile):
    n = "Microsoft Print to PDF"
    try:
        zrodla = opr.podajniki(n)
    except OSError as e:
        pytest.skip(str(e))
    assert isinstance(zrodla, list)
    p = tmp_path / "t.pdf"
    opr.drukuj(co, n, ile, "", "Test żółw", str(p))
    for _ in range(100):
        if p.exists() and p.read_bytes().rstrip().endswith(b"%%EOF"):
            break
        __import__("time").sleep(.2)
    d = p.read_bytes()
    assert max(map(int, re.findall(rb"/Count (\d+)", d))) == ile
    if __import__("os").environ.get("PAKER_WYDRUKI"):
        Path(__import__("os").environ["PAKER_WYDRUKI"], co + ".pdf").write_bytes(d)
    with pytest.raises(OSError):
        opr.drukuj(co, "nie ma takiej", 1)
