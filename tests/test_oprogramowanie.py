"""Oprogramowanie drukarki i sterowniki: udawany HP (LEDM i CDM), Brother, spis Windows."""
import http.server
import io
import json
import socket
import sys
import threading
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import api  # noqa: E402
import drukarka as dr  # noqa: E402
import inne  # noqa: E402
import oprogramowanie as opr  # noqa: E402

FW = ('<f:FirmwareUpdate xmlns:f="x"><f:State><f:Status>available</f:Status><f:TargetFWVersion><f:Revision>AB2</f:Revision>'
      "<f:Date>2026-01-01</f:Date></f:TargetFWVersion><f:ProgressPercentage>0</f:ProgressPercentage></f:State></f:FirmwareUpdate>")
LEDM = {"/DevMgmt/InternalPrintCap.xml": "<a:Cap><a:JobType>cleaningPage</a:JobType></a:Cap>", opr.HP_FW: FW,
        "/Calibration/State": "<CalibrationState>CalibrationRequired</CalibrationState>"}
CDM = {"/cdm/system/v1/identity": {"serialNumber": "SN1", "firmwareVersion": "LWP1"},
       "/cdm/supply/v1/suppliesPublic": {"suppliesList": [{"supplyColorCode": "CMY"}, {"supplyColorCode": "K", "percentLifeDisplay": 80}]},
       "/cdm/deviceUsage/v1/lifetimeCounters": {"printUsage": {"impressions": {"total": 10531, "color": 722}}},
       "/cdm/deviceUsage/v1/serviceCounters": {"hardwareEvents": {"jamEventCount": 4}},
       "/cdm/report/v1/reports": {"reports": [{"reportId": "cleaningPage", "printable": "true"}, {"reportId": "configurationReport", "printable": "false"}]},
       "/cdm/calibration/v1/calibrations": {"calibrations": [{"calibrationType": "penAlignSemiauto"}]},
       "/cdm/firmwareUpdate/v2/updateCheck": {"state": "idle", "availableVersion": "LWP2"},
       "/cdm/firmwareUpdate/v2/updateStatus": {"state": "idle", "toVersion": "", "downloadProgressPercent": 0}}


@pytest.fixture
def hp(monkeypatch):
    stop = []

    def start(strony):
        poszlo = []

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _daj(self, kod, t=""):
                self.send_response(kod)
                self.send_header("Content-Length", str(len(t)))
                self.end_headers()
                self.wfile.write(t.encode())

            def do_GET(self):
                t = strony.get(self.path)
                self._daj(404) if t is None else self._daj(200, t if isinstance(t, str) else json.dumps(t))

            def _zapis(self):
                poszlo.append((self.command, self.path, self.rfile.read(int(self.headers["Content-Length"])).decode()))
                self._daj(204)
            do_POST = do_PUT = do_PATCH = _zapis

        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        stop.append(s)
        monkeypatch.setattr(inne, "snmp", lambda *a, **k: {inne.O_NAZWA: b"HP Smart Tank 580"})
        d = inne.Inna({"typ": "snmp", "id": f"127.0.0.1:{s.server_port}", "marka": "HP"}, dr.Blad)
        return d, poszlo
    yield start
    for s in stop:
        s.shutdown()


def test_hp_ledm(hp, tmp_path):
    d, poszlo = hp(LEDM)
    assert d.czytaj()["konserwacja"] == ["czyszczenie", "wyrownanie"]
    with pytest.raises(dr.Blad):
        d.aktualizuj("start", "", tmp_path, print)  # najpierw trzeba odczytać stan
    o = d.oprogramowanie()
    assert o["mozna"] and o["nowa"] == "AB2" and o["stan"] == "available" and not poszlo
    d.aktualizuj("start", "", tmp_path, print)
    d.konserwuj("wyrownanie")
    assert poszlo[0][:2] == ("PUT", opr.HP_FW + "/StateAction") and "<fwudyn:UpdateAction>start<" in poszlo[0][2]
    assert poszlo[1][:2] == ("POST", "/Calibration/Session") and "Printing" in poszlo[1][2]
    with pytest.raises(dr.Blad):
        d.aktualizuj("reset", "", tmp_path, print)


def test_hp_cdm(hp, tmp_path):
    d, poszlo = hp(CDM)
    r = d.czytaj()
    assert r["konserwacja"] == ["czyszczenie", "wyrownanie"] and r["serial"] == "SN1" and r["firmware"] == "LWP1"
    assert r["tusze"] == [{"kolor": "czarny", "poziom": 80, "odpad": False}]
    assert {"n": "Strony razem", "v": 10531} in r["strony"] and {"n": "Zacięcia papieru", "v": 4} in r["strony"]
    o = d.oprogramowanie()
    assert o["mozna"] and o["obecna"] == "LWP1" and o["nowa"] == "LWP2" and o["stan"] == "idle"
    d.aktualizuj("start", "", tmp_path, print)
    d.konserwuj("czyszczenie")
    d.konserwuj("wyrownanie")
    assert [x[0] for x in poszlo] == ["PATCH"] * 3
    assert json.loads(poszlo[0][2]) == {"state": "downloading"} and json.loads(poszlo[1][2])["reportId"] == "cleaningPage"
    assert poszlo[2][1].endswith("/penAlignSemiauto")


def test_hp_bez_aktualizacji(hp):
    d, _ = hp({k: v for k, v in LEDM.items() if k != opr.HP_FW})
    d.czytaj()
    assert not d.oprogramowanie()["mozna"]


# ───── Brother ─────
WIERSZE = [b'MODEL="HL-L2350DW series"', b'SPEC="0401"', b'FIRMID="MAIN"', b'FIRMVER="1.10"', b'FIRMID="SUB1"', b'FIRMVER="1.01"']


def odp(kod, adres=""):
    return f"<R><VERSIONCHECK>{kod}</VERSIONCHECK><LATESTVERSION>1.20</LATESTVERSION><PATH>{adres}</PATH></R>".encode()


def test_brother_dane_i_zapytanie():
    d = opr.br_dane(WIERSZE)
    assert d == {"model": "HL-L2350DW series", "spec": "0401", "czesci": [("MAIN", "1.10"), ("SUB1", "1.01")]}
    x = opr.br_zapytanie('A&"<b>', "1", "FIRM", "2")
    opr.ET.fromstring(x)
    assert "<FIRMCATEGORY>MAIN<" in x and "<ID>FIRM<" in x


@pytest.mark.parametrize("url,ok", [("https://update.brother.co.jp/a.djf", True), ("http://brother.com/a", True), ("https://brother.com.zly.pl/a", False),
                                    ("https://zlybrother.com/a", False), ("file:///c:/a", False), ("ftp://brother.com/a", False)])
def test_brother_tylko_wlasne_domeny(url, ok):
    assert opr.br_zaufany(url) is ok


def test_brother_calosc(monkeypatch, tmp_path):
    odpowiedzi = [odp("1"), odp("0", "https://update.brother.co.jp/x.djf")]
    monkeypatch.setattr(opr.urllib.request, "urlopen", lambda r, timeout: io.BytesIO(odpowiedzi.pop(0)))
    monkeypatch.setattr(inne, "snmp", lambda ip, poj, tab=(), limit=2: dict(enumerate(WIERSZE)) if tab else {})
    plik = b"\x1b%-12345X@PJL\r\n" + b"x" * 200_000
    monkeypatch.setattr(opr, "br_pobierz", lambda adres, p, postep: Path(p).write_bytes(plik) and plik)
    g = socket.create_server(("127.0.0.1", 0))
    dostal = []

    def odbierz():
        c, _ = g.accept()
        while b := c.recv(65536):
            dostal.append(b)
    w = threading.Thread(target=odbierz, daemon=True)
    w.start()
    monkeypatch.setattr(inne, "BR_PORT", g.getsockname()[1])
    d = inne.Inna({"typ": "snmp", "id": "127.0.0.1", "marka": "Brother"}, dr.Blad)
    o = d.oprogramowanie()
    assert o["mozna"] and o["nowa"] == "SUB1 1.20" and o["obecna"] == "MAIN 1.10, SUB1 1.01"
    with pytest.raises(dr.Blad):
        d.aktualizuj("check", "", tmp_path, lambda *a: None)
    r = d.aktualizuj("start", "", tmp_path, lambda *a: None)
    w.join(5)
    assert b"".join(dostal) == plik and (tmp_path / r["plik"]).exists()
    with pytest.raises(dr.Blad):
        d.aktualizuj("start", "", tmp_path, lambda *a: None)  # drugi raz dopiero po nowym sprawdzeniu


def test_brother_blad_drukarki_blokuje(monkeypatch, tmp_path):
    monkeypatch.setattr(inne, "snmp", lambda *a, **k: {inne.O_BLEDY: b"\x04"})  # zacięcie papieru
    monkeypatch.setattr(opr, "br_pobierz", lambda *a: pytest.fail("nie wolno pobierać"))
    d = inne.Inna({"typ": "snmp", "id": "127.0.0.1", "marka": "Brother"}, dr.Blad)
    d._fw = {"nr": "MAIN", "nowa": "2", "adres": "https://brother.com/x", "model": "M"}
    with pytest.raises(dr.Blad) as e:
        d.aktualizuj("start", "", tmp_path, lambda *a: None)
    assert e.value.kod == "nie_gotowa"


@pytest.mark.parametrize("dane,dlugosc,ok", [(b"\x1b%-12345X@PJL\nabc", None, True), (b"<html>blad</html>", None, False), (b"@PJL abc", 99, False)])
def test_brother_plik(monkeypatch, tmp_path, dane, dlugosc, ok):
    class O(io.BytesIO):
        headers = {"Content-Length": str(dlugosc or len(dane))}
    monkeypatch.setattr(opr.urllib.request, "build_opener", lambda *a: type("X", (), {"open": lambda s, u, timeout: O(dane)})())
    p = tmp_path / "f"
    if ok:
        assert opr.br_pobierz("https://brother.com/x", p, lambda *a: None) == dane and p.exists()
    else:
        with pytest.raises(OSError):
            opr.br_pobierz("https://brother.com/x", p, lambda *a: None)
        assert not p.exists()


# ───── Windows i Api ─────
def test_spis():
    assert opr.czytaj_spis("") == []
    assert [x["n"] for x in opr.czytaj_spis('[{"n":"EPSON L3150","s":"EPSON L3150 Series"},{"n":"Microsoft Print to PDF","s":"x"},{"n":"Fax","s":"y"}]')] == ["EPSON L3150"]
    assert opr.czytaj_spis('{"n":"A","s":"b"}')[0]["n"] == "A"


def test_api_wymaga_potwierdzenia(monkeypatch):
    a = api.Api()
    monkeypatch.setattr(opr, "wyczysc_kolejke", lambda: True)
    assert a.kolejka(False)["kod"] == "potwierdz" and "kod" not in a.kolejka(True)
    assert a.aktualizuj("start", "", False)["kod"] == "potwierdz"
    assert a.aktualizuj("start", "", True)["kod"] == "aktualizacja"
