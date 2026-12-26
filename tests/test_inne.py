import hashlib
import http.server
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "desktop"))
import api as api_mod  # noqa: E402
import canon  # noqa: E402
import drukarka as dr  # noqa: E402
import inne  # noqa: E402
import usbwin  # noqa: E402
import modele  # noqa: E402


# ───── Canon ─────
@pytest.mark.parametrize("slowo,pol,wynik", [
    ("DB3BD200", canon.WYBOR, "3A8A9570EAFFC2752999E0A22162CE06A32BFB00"),
    ("DB3BD200", canon.PYTANIE, "3A8A957026FFC275299CE0A22162E4EFA32BFBE2"),
    ("E49BF700", canon.WYBOR, "16B2ADF46E761DA42EA91A781C0C71F242CA826A"),
    ("E49BF700", canon.ZERUJ, "16B2ADF4CFE01DA42EB41A781C0C5B8F42CA8288")])
def test_szyfr_canon_wektory(slowo, pol, wynik):
    k = canon.klucz(bytes.fromhex(slowo))
    s = canon.szyfruj(pol, k)
    assert s.hex().upper() == wynik
    assert canon.odszyfruj(s, k)[:4] == b"\x00\x12\x01" + pol[3:4]


class PortCanon:
    """Udaje drukarkę G6000 w trybie serwisowym."""

    def __init__(self, model="G6000", procent="98.5", potwierdza=True, fw="1.050"):
        self.fw = fw
        self.model, self.procent, self.potwierdza = model, procent, potwierdza
        self.slowo, self.kolejka, self.zapisy = b"\xdb\x3b\xd2", [], 0
        self.k = canon.klucz(self.slowo)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def wyslij(self, r):
        if r[0] == 0x81:
            return
        assert r[:3] == b"\x85\0\0"
        for p in (canon.WYBOR, canon.PYTANIE, canon.ZERUJ):
            if r[3:] == canon.szyfruj(p, self.k):
                break
        else:
            raise AssertionError("nieznana ramka")
        if p == canon.PYTANIE:
            t = (f"{self.model} SN=ABC123 EUR V{self.fw} ST=2020/10/15-11:58\nD={self.procent}\nDL=06612\nER(ER0=5B00,2026/01/02-10:00)\n"
                 "PC(T=124 D=000 C=002)\nTPAGE(TTL=0000001854 COPY=0000000040)\n").encode()
            t += b" " * (-len(t) % 20)
            self.kolejka += [canon._mieszaj(t[i:i + 20], self.k, True) for i in range(0, len(t), 20)]
        else:
            odp = b"\x10\0\0" if p == canon.WYBOR else (b"\x0d\0\0" if self.potwierdza else b"\xff\xff\xff")
            if p == canon.ZERUJ:
                self.zapisy += 1
                self.procent = "0.0"
            self.kolejka.append(canon._mieszaj((b"\x00\x12\x01" + odp + bytes(20))[:20], self.k, True))

    def odbierz(self, naglowek, ile=64):
        if naglowek[0] == 0x82:
            return self.slowo
        return self.kolejka.pop(0) if self.kolejka else b""


def serwis(port):
    return inne.Inna({"typ": "canonserwis", "id": "x", "marka": "Canon", "port": lambda: port}, dr.Blad)


def test_canon_odczyt_i_zerowanie(tmp_path):
    p = PortCanon()
    d = serwis(p)
    r = d.czytaj()
    assert r["liczniki"][0]["procent"] == 98.5 and r["zerowanie"] and p.zapisy == 0
    w = d.zeruj(tmp_path)
    assert p.zapisy == 1 and "98.5" in (tmp_path / w["plik"]).read_text("utf-8")
    assert d.czytaj()["liczniki"][0]["procent"] == 0


def test_canon_inny_model_nie_jest_zapisywany(tmp_path):
    p = PortCanon(model="G5000")
    assert not serwis(p).czytaj()["zerowanie"]
    with pytest.raises(dr.Blad):
        serwis(p).zeruj(tmp_path)
    assert p.zapisy == 0


def test_canon_g7000_tylko_sprawdzone_oprogramowanie(tmp_path):
    r = serwis(PortCanon(model="G7000")).czytaj()
    assert r["zerowanie"] and r["serial"] == "ABC123" and r["firmware"] == "1.050"
    assert {"n": "Strony razem", "v": 1854} in r["strony"] and any("5B00" in str(x["v"]) for x in r["strony"])
    p = PortCanon(model="G7000", fw="1.060")
    assert not serwis(p).czytaj()["zerowanie"]
    with pytest.raises(dr.Blad):
        serwis(p).zeruj(tmp_path)
    assert p.zapisy == 0


def test_canon_brak_potwierdzenia_to_blad(tmp_path):
    with pytest.raises(dr.Blad) as e:
        serwis(PortCanon(potwierdza=False)).zeruj(tmp_path)
    assert e.value.kod == "operacja"


def test_canon_konserwacja():
    m = canon.model("G3010 series")
    assert canon.operacje(m) == ["dysze", "czyszczenie", "mocne", "rolki", "platen"]
    z = canon.zadanie(m, "dysze", "20260101000000", "1")
    assert b"<ivec:type>nozzle_check</ivec:type>" in z and z.count(b"<?xml") == 4
    # wzorzec porównany bajt w bajt z ivec.c z canon-universal-driver
    assert hashlib.sha256(z).hexdigest()[:16] == "0f3983be42a85f2e"
    assert canon.model("G9999") is None and canon.operacje(None) == []


# ───── inne ─────
def test_id_1284():
    d = usbwin.rozbij_id("MFG:Canon;CMD:BJRaster3,IVEC;MDL:G3010 series;CLS:PRINTER;")
    assert (d["marka"], d["model"], d["polecenia"]) == ("Canon", "G3010 series", "BJRaster3,IVEC")


def test_brother():
    dane = bytes.fromhex("63010400000001" "1101040000052c" "4101040000 22c4".replace(" ", "") + "6f010400001900" "ff")
    assert inne.brother_pola(dane, inne.BR_KONS, True) == [{"n": "Bęben", "v": 89}, {"n": "Toner/tusz czarny", "v": 64}]
    assert inne.brother_pola(bytes.fromhex("a101020414a201020c14"), inne.BR_KONS, True) == []
    assert inne.brother_pola(None, inne.BR_LICZ, False) == []


def test_marka():
    assert inne.marka_z("HP LaserJet Pro M404") == "HP" and inne.marka_z("Hewlett-Packard X") == "HP"
    assert inne.marka_z("Brother HL-L2350DW") == "Brother" and inne.marka_z("Router") == ""


@pytest.mark.skipif(not shutil.which("snmpd"), reason="brak snmpd")
def test_snmp_na_zywo(tmp_path):
    c = tmp_path / "snmpd.conf"
    M = ".1.3.6.1.2.1.43"
    c.write_text("\n".join([
        "agentAddress udp:127.0.0.1:161", "rocommunity public 127.0.0.1",
        'override .1.3.6.1.2.1.25.3.2.1.3.1 octet_str "KYOCERA ECOSYS M2040dn"',
        f'override {M}.5.1.1.17.1 octet_str "VR12345678"', f"override {M}.10.2.1.4.1.1 counter 54321",
        "override .1.3.6.1.2.1.25.3.5.1.1.1 integer 3", "override .1.3.6.1.2.1.25.3.5.1.2.1 octet_str 0x20",
        f'override {M}.11.1.1.6.1.1 octet_str "TK-1170 Black"', f"override {M}.11.1.1.8.1.1 integer 7200",
        f"override {M}.11.1.1.9.1.1 integer 1800", f"override {M}.11.1.1.4.1.1 integer 3",
        f'override {M}.16.5.1.2.1.1 octet_str "Toner low"']) + "\n")
    p = subprocess.Popen(["snmpd", "-f", "-Lo", "-C", "-c", str(c), "-p", str(tmp_path / "pid")], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        assert p.poll() is None
        a = api_mod.Api()
        r = a.polacz("ip", "127.0.0.1")
        assert "ok" in r, r
        r = r["ok"]
        assert (r["marka"], r["serial"], r["typ"]) == ("Kyocera", "VR12345678", "snmp")
        assert r["strony"][0]["v"] == 54321 and r["tusze"][0]["poziom"] == 25
        assert r["gotowa"] and r["blad"] == "mało tonera lub tuszu" and r["stan"] == "Toner low"
        assert a.zeruj(True)["kod"] == "brak_zerowania" and a.kopia()["kod"] == "brak_zerowania"
        assert a.konserwuj("czyszczenie")["kod"] == "brak_operacji"
    finally:
        p.terminate()
        p.wait()


def test_hp(monkeypatch):
    poszlo = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _daj(self, kod, t=""):
            self.send_response(kod)
            if kod == 401:
                self.send_header("WWW-Authenticate", 'Digest realm="hp", nonce="abc", qop="auth"')
            self.send_header("Content-Length", str(len(t)))
            self.end_headers()
            self.wfile.write(t.encode())

        def do_GET(self):
            if "Cap" in self.path:
                self._daj(200, "<a:Cap><a:JobType>cleaningPage</a:JobType><a:JobType>pqDiagnosticsPage</a:JobType></a:Cap>")
            else:
                self._daj(200, "<pudyn:TotalImpressions PEID='5'>777</pudyn:TotalImpressions>")

        def do_POST(self):
            t = self.rfile.read(int(self.headers["Content-Length"]))
            if "Digest" not in self.headers.get("Authorization", ""):
                return self._daj(401)
            poszlo.append(t)
            self._daj(201)

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    ip = f"127.0.0.1:{s.server_port}"
    monkeypatch.setattr(inne, "snmp", lambda *a, **k: {inne.O_NAZWA: b"HP ENVY Photo 7800"})
    d = inne.Inna({"typ": "snmp", "id": ip, "marka": "HP"}, dr.Blad)
    r = d.czytaj()
    assert r["konserwacja"] == ["dysze", "czyszczenie"] and r["strony"] == [{"n": "Strony razem", "v": 777}]
    with pytest.raises(dr.Blad) as e:
        d.konserwuj("czyszczenie")
    assert e.value.kod == "haslo" and not poszlo
    d.konserwuj("czyszczenie", "tajne")
    assert b"<ipdyn:JobType>cleaningPage</ipdyn:JobType>" in poszlo[0]
    with pytest.raises(dr.Blad):
        d.konserwuj("mocne", "tajne")
    s.shutdown()


# ───── Epson: konserwacja i nowe modele ─────
def test_strumienie_epson():
    glowa = "0000001B0140454A4C20313238342E340A40454A4C20202020200A1B401B401B285208000052454D4F544531"
    assert dr.strumien("dysze").hex().upper() == glowa + "5649020000004E43020000104E4302000000" + "1B0000001B000C1B001B00"
    assert dr.strumien("czyszczenie").hex().upper() == glowa + "434802000000" + "1B0000001B000C1B001B00"


def test_czyszczenie_przy_pelnych_poduszkach_jest_blokowane(tmp_path):
    d = dr.Drukarka({"typ": "test", "id": "t"})
    d.konserwuj("dysze")
    with pytest.raises(dr.Blad) as e:
        d.konserwuj("czyszczenie")
    assert e.value.kod == "pelne_poduszki"
    d.zeruj(tmp_path)
    d.konserwuj("czyszczenie")


def test_bez_stanu_nic_nie_wysylamy(monkeypatch):
    d = dr.Drukarka({"typ": "test", "id": "t"})
    monkeypatch.setattr(d.p, "get_printer_status", lambda: None)
    with pytest.raises(dr.Blad):
        d.konserwuj("dysze")


def test_strumien_idzie_przez_usb(monkeypatch):
    import epson_usb.backends as b
    d = dr.Drukarka({"typ": "test", "id": "t"})
    d.cel, d.sciezka, wyslane = {"typ": "usb"}, ("mock", "x"), []

    class T:
        def write(self, x, ms):
            wyslane.append(x[:20])
            return len(x[:20])

        def close(self):
            wyslane.append(None)
    monkeypatch.setattr(b, "open_transport", lambda **k: T())
    d.konserwuj("dysze")
    assert wyslane.pop() is None and b"".join(wyslane) == dr.strumien("dysze")


def test_modele_z_minimum_i_plyta():
    assert modele.komorki("R280")[30] == 0x89 and modele.komorki("R280")[31] == 0x07 and modele.mozna_zerowac("R280")
    assert not modele.mozna_zerowac("RX600")
    plyta = [n for n, w in modele.BAZA.items() if w.get("plyta")]
    assert "L7180" in plyta and all(modele.BAZA[n]["parm"].get("raw_waste_reset") for n in plyta)


def test_badanie_nieznanego_modelu(tmp_path):
    c = dr._symulator()
    c.device_id = b"MDL:L99999 Series;"
    d = dr.Drukarka({"typ": "test", "id": "t", "config": c})
    assert d.czytaj()["model"] is None
    przed = dict(d.p.usb.transport.printer.config.eeprom)
    w = d.zbadaj()
    assert d.model is None and d.p.usb.transport.printer.config.eeprom == przed
    r = next(x for x in w if "L3210" in x["modele"])
    assert r["liczniki"][0]["procent"] == 100 and all(tuple(modele.BAZA[x["model"]]["parm"]["read_key"]) == (74, 54) for x in w)
    d.ustaw_model(r["model"])
    d.zeruj(tmp_path)
    assert d._liczniki()[0]["surowy"] == 0


def test_badanie_zablokowanej_nic_nie_znajduje():
    c = dr._symulator(zablokowana=True)
    c.device_id = b"MDL:L99999 Series;"
    assert dr.Drukarka({"typ": "test", "id": "t", "config": c}).zbadaj() == []


def test_brother_czyszczenie_przez_siec(monkeypatch):
    import socket
    odebrane = []
    s = socket.create_server(("127.0.0.1", 0))

    def f():
        for _ in range(2):
            c, _a = s.accept()
            b = b""
            while x := c.recv(1024):
                b += x
            odebrane.append(b)
    w = threading.Thread(target=f, daemon=True)
    w.start()
    monkeypatch.setattr(inne, "BR_PORT", s.getsockname()[1])
    nazwa = [b"Brother DCP-T720DW"]
    monkeypatch.setattr(inne, "snmp", lambda *a, **k: {inne.O_NAZWA: nazwa[0], inne.O_STAN: 3, inne.O_BLEDY: b"\0"})
    d = inne.Inna({"typ": "snmp", "id": "127.0.0.1", "marka": "Brother"}, dr.Blad)
    assert d.czytaj()["konserwacja"] == ["dysze", "czyszczenie", "mocne", "najmocniejsze"]
    d.konserwuj("dysze")
    d.konserwuj("mocne")
    w.join(5)
    assert odebrane == [b"\x1b%-12345X@PJL EXECUTE PINCHKPRINT\r\n\x1b%-12345X", b"\x1b%-12345X@PJL EXECUTE POWERPURGE=ALL\r\n\x1b%-12345X"]
    nazwa[0] = b"Brother HL-L2350DW"  # laserowa nie ma głowicy
    assert not d.czytaj()["konserwacja"]
    with pytest.raises(dr.Blad):
        d.konserwuj("czyszczenie")


def _nieznany(eeprom=None):
    c = dr._symulator()
    c.device_id = b"MDL:L99999 Series;"
    c.eeprom.update({a: 0 for a in range(512) if a not in c.eeprom})
    c.eeprom.update(eeprom or {})
    d = dr.Drukarka({"typ": "test", "id": "t", "config": c})
    d.czytaj()
    return d, d.p.usb.transport.printer.config.eeprom


def test_szukanie_licznika(tmp_path):
    d, e = _nieznany({48: 0xF0, 49: 1, 200: 5, 210: 50, 220: 7, 300: 9})
    assert d.szukaj_licznika(True, tmp_path) == {"krok": 1}
    e.update({48: 0x05, 49: 2, 200: 6, 210: 40, 300: 10})  # 48 przekręca się, 200 rośnie raz, 210 maleje
    assert d.szukaj_licznika(False, tmp_path) == {"krok": 2}
    e.update({48: 0x20, 210: 30, 300: 12})
    przed = dict(e)
    w = d.szukaj_licznika(False, tmp_path)
    assert e == przed and [k["adres"] for k in w["kandydaci"]] == [48, 300]
    assert w["kandydaci"][0]["wartosci"] == [0x1F0, 0x205, 0x220] and not w["kandydaci"][1]["rodziny"]
    r = next(x for x in w["kandydaci"][0]["rodziny"] if "L3210" in x["modele"])
    assert (tmp_path / w["plik"]).exists() and d.model is None and not dr.kopie(tmp_path)
    d.ustaw_model(r["model"])
    d.zeruj(tmp_path)
    assert e[48] == 0 == e[49]


def test_szukanie_licznika_bez_klucza(tmp_path):
    c = dr._symulator(zablokowana=True)
    c.device_id = b"MDL:L99999 Series;"
    with pytest.raises(dr.Blad) as x:
        dr.Drukarka({"typ": "test", "id": "t", "config": c}).szukaj_licznika(True, tmp_path)
    assert x.value.kod == "brak_klucza"
