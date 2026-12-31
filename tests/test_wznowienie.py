"""Aktualizacja otwartego programu: prośba o zamknięcie, odmowa w czasie pracy i powrót do tej samej drukarki."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import folder  # noqa: E402
import wznowienie  # noqa: E402
from api import Api  # noqa: E402


def czekaj(warunek, sekundy=16):
    koniec = time.monotonic() + sekundy
    while time.monotonic() < koniec:
        if warunek():
            return True
        time.sleep(0.05)
    return False


def test_wznowienie(tmp_path, monkeypatch):
    monkeypatch.setenv("PAKER_WZNOWIENIE", str(tmp_path / "prosby"))
    monkeypatch.setattr(folder, "dane", lambda: tmp_path / "dane")
    api, zamkniete = Api(), []
    assert api.polacz("test", "test")["ok"]
    w = wznowienie.Wznowienie(api._zapisz_prace, lambda: zamkniete.append(1))
    w.sluchaj()
    gotowy = tmp_path / "prosby" / f"{wznowienie.NAZWA}.gotowy"
    assert gotowy.exists()

    def prosba(n):
        p = tmp_path / "prosby" / f"{wznowienie.NAZWA}-{n}.zamknij"
        p.write_text("")
        return p
    api._slad = (None, None, None)  # trwa śledzenie innego programu
    p = prosba(1)
    assert czekaj(lambda: not p.exists()) and not zamkniete and gotowy.exists()
    api._slad = None
    p = prosba(2)
    assert czekaj(lambda: zamkniete) and not p.exists() and not gotowy.exists()
    assert api.odswiez() == {"kod": "zajete"}  # po zgodzie nic nowego nie rusza

    nowe = Api()
    c = nowe.wznow()
    assert (c["typ"], c["id"]) == ("test", "test") and nowe.polacz(c["typ"], c["id"])["ok"]
    assert nowe.wznow() is None  # tylko raz
