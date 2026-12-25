import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import drukarka as dr  # noqa: E402
import modele  # noqa: E402
from epson_usb.backends.mock import MockTransport  # noqa: E402


def nowa(cfg=None, model=None):
    return dr.Drukarka({"typ": "test", "id": "t", "config": cfg or dr._symulator()}, model=model)


def pamiec(d):
    return d.p.usb.transport.printer.config.eeprom


def test_modele_z_grupy_serwisowej():
    for m in "L1210 L3210 L3250 L3251 L3260 L5290 L120 L130 L220 L310 L360 L365 L380 L385 L485 L1300".split():
        assert modele.mozna_zerowac(m), m


def test_obie_bazy_maja_te_same_klucze():
    import tomllib
    grupy = tomllib.load(open(modele.SILNIK / "epson.toml", "rb"))["EPSON"]
    wspolne = rozne = 0
    for g in grupy:
        for n in g.get("models", []):
            w = modele.BAZA.get(n)
            if w and w["zrodlo"] == "epson_print_conf" and "rkey" in g:
                wspolne += 1
                rozne += w["parm"]["read_key"] != [g["rkey"] & 255, g["rkey"] >> 8]
    assert wspolne > 50
    assert rozne <= wspolne * 0.05, (rozne, wspolne)


def test_rozpoznanie_bez_zgadywania():
    assert modele.rozpoznaj("EPSON L3210 Series") == "L3210"
    assert modele.rozpoznaj("L3250 Series") == "L3250"
    assert modele.rozpoznaj("L99999") is None
    assert modele.rozpoznaj("") is None


def test_odczyt():
    r = nowa().czytaj()
    assert r["model"] == "L3210" and r["serial"] == "SYMULATOR1" and r["zerowanie"]
    assert r["liczniki"][0]["surowy"] == 6348
    assert 99 < r["liczniki"][0]["procent"] < 101
    assert len(r["tusze"]) == 4


def test_zerowanie_i_przywrocenie(tmp_path):
    d = nowa()
    w = d.zeruj(tmp_path)
    assert w["przed"][0]["surowy"] == 6348 and all(x["surowy"] == 0 for x in w["po"])
    kopia = json.loads((tmp_path / w["plik"]).read_text("utf-8"))
    assert kopia["pamiec"]["48"] == 0xCC and len(kopia["pamiec"]) >= 256
    d.przywroc(tmp_path, w["plik"])
    assert d._liczniki()[0]["surowy"] == 6348
    assert len(dr.kopie(tmp_path)) == 2


def test_bez_kopii_nie_ma_zapisu(tmp_path):
    d = nowa()
    przed = dict(pamiec(d))
    with pytest.raises(OSError):
        d.zeruj(tmp_path / "nie-ma")
    assert pamiec(d) == przed


def test_urwany_zapis_wraca_do_stanu_sprzed(tmp_path):
    d = nowa()
    przed = {a: d._bajt(a) for a in modele.komorki("L3210")}
    oryg, licznik = d.p.write_eeprom, []

    def psuj(oid, value, label="", report=None):
        if label != "cofnij":
            licznik.append(oid)
            if len(licznik) > 8:
                if len(licznik) == 9:  # zapis się udał, ale odpowiedź przepadła
                    oryg(oid, value, label=label)
                return False
        return oryg(oid, value, label=label, report=report)
    d.p.write_eeprom = psuj
    with pytest.raises(dr.Blad) as e:
        d.zeruj(tmp_path)
    assert e.value.kod == "zapis"
    assert {a: d._bajt(a) for a in przed} == przed


def test_zablokowana_pamiec_tylko_odblokowanie(tmp_path):
    d = nowa(dr._symulator(zablokowana=True))
    r = d.czytaj()
    assert not r["pamiec"] and not r["zerowanie"]
    with pytest.raises(dr.Blad):
        d.zeruj(tmp_path)
    assert not list(tmp_path.iterdir())
    d.odblokuj()


def test_nieznany_model_nie_zapisuje(tmp_path):
    c = dr._symulator()
    c.device_id = b"MDL:L99999 Series;"
    d = nowa(c)
    assert d.czytaj()["model"] is None
    with pytest.raises(dr.Blad):
        d.zeruj(tmp_path)


def test_zly_model_reczny_jest_blokowany(tmp_path):
    d = nowa(model="L120")
    with pytest.raises(dr.Blad) as e:
        d.zeruj(tmp_path)
    assert e.value.kod == "inny_model"


def test_kopia_z_innej_drukarki(tmp_path):
    d = nowa()
    f = tmp_path / d.zeruj(tmp_path)["plik"]
    o = json.loads(f.read_text("utf-8"))
    o["serial"] = "INNA"
    f.write_text(json.dumps(o), "utf-8")
    with pytest.raises(dr.Blad) as e:
        d.przywroc(tmp_path, f.name)
    assert e.value.kod == "kopia_inna"
    with pytest.raises(dr.Blad):
        d.przywroc(tmp_path, "../x.json")
