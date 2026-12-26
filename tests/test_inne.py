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
    assert canon.operacje(m) == ["dysze", "czyszczenie", "mocne", "plukanie", "rolki", "platen"]
    z = canon.zadanie(m, "dysze", "20260101000000", "1")
    assert b"<ivec:type>nozzle_check</ivec:type>" in z and z.count(b"<?xml") == 4
    # wzorzec porównany bajt w bajt z ivec.c z canon-universal-driver
    assert hashlib.sha256(z).hexdigest()[:16] == "0f3983be42a85f2e"
    assert canon.model("G9999") is None and canon.operacje(None) == []


ID_G1010 = {"marka": "Canon", "model": "G1010 series", "polecenia": "BJRaster3,IVEC", "serial": "", "surowe": ""}


def test_canon_g1010():
    m = canon.model("G1010 series", "BJRaster3,IVEC")
    assert canon.operacje(m) == ["dysze", "czyszczenie", "mocne", "plukanie", "tusz", "rolki", "platen"]
    assert canon.model("G2010 series", "BJRaster3,NCCe,IVEC")["model"] == "G2010 series"
    assert canon.model("G1010 series") is None and canon.model("G1000 series", "BJL,BJRaster3,IVEC") is None
    assert "tusz" not in canon.operacje(canon.model("G3010 series", "BJRaster3,IVEC"))
    z = canon.zadanie(m, "tusz", opis="1")
    assert b"<ivec:inkgroup>all</ivec:inkgroup><ivec:type>inkcounterreset</ivec:type><ivec:jobID>00000002</ivec:jobID>" in z
    assert b"vcn" not in z and b"datetime" not in z and z.count(b"<?xml") == 3
    assert b"<ivec:type>choke</ivec:type>" in canon.zadanie(m, "plukanie")


def odp_stan(s, d="", k=""):
    return (f"<?xml ?><cmd><ivec:operation>GetStatusResponse</ivec:operation><ivec:status>{s}</ivec:status><ivec:status_detail>{d}"
            f"</ivec:status_detail><ivec:current_support_code>{k}</ivec:current_support_code></cmd>").encode()


def test_canon_stan():
    s = lambda *a: canon.stan(odp_stan(*a).decode())
    assert s("idle") == {"stoi": False, "zajeta": False, "blad": None}
    assert s("stopped", "AttentionRequired", "5200")["blad"] == "5200 – układ tuszu lub głowica"
    assert s("stopped", "", "1234") == {"stoi": True, "zajeta": False, "blad": "1234"}
    assert s("processing")["zajeta"] and canon.stan("<ivec:status>idle</ivec:status>") is None


class CanonUsb:
    """Udaje G1010: na każdy odczyt odpowiada całym dokumentem stanu, pierwszy jest zaległy."""

    def __init__(self, stany):
        self.stany, self.zadania, self.zalegly = stany, [], b""

    def write(self, b, _ms):
        if canon.STAN.startswith(b):
            self.zalegly = odp_stan("idle")
        else:
            self.zadania.append(b)
            if b.endswith(b"</cmd>") and len(self.stany) > 1:
                self.stany.pop(0)
        return len(b)

    def read(self, _n, _ms):
        b, self.zalegly = self.zalegly or odp_stan(*self.stany[0]), b""
        return b

    def close(self):
        pass


def canon_usb(monkeypatch, stany, opis=ID_G1010):
    import epson_usb.backends as b
    u = CanonUsb(stany)
    monkeypatch.setattr(b, "open_transport", lambda **k: u)
    monkeypatch.setattr(inne.Inna, "CZEKAJ", 0)
    return u, inne.Inna({"typ": "usbinne", "id": "x", "marka": "Canon", "nazwa": "Canon G1010 series", "id1284": opis}, dr.Blad)


def test_canon_usb_polecenie_i_stan(monkeypatch):
    u, d = canon_usb(monkeypatch, [("idle",), ("processing",)])
    r = d.czytaj()
    assert r["gotowa"] and r["blad"] is None and "tusz" in r["konserwacja"]
    d.konserwuj("plukanie")
    assert b"<ivec:type>choke</ivec:type>" in b"".join(u.zadania)
    r = d.czytaj()
    assert r["gotowa"] is None and r["stan"] == "pracuje"
    u.zadania.clear()
    with pytest.raises(dr.Blad) as e:  # zajętej drukarce nic nie wysyłamy
        d.konserwuj("czyszczenie")
    assert e.value.kod == "nie_gotowa" and not u.zadania


def test_canon_usb_bledy(monkeypatch):
    u, d = canon_usb(monkeypatch, [("stopped", "AttentionRequired", "5B00")])
    r = d.czytaj()
    assert r["gotowa"] is False and r["blad"].startswith("5B00")
    with pytest.raises(dr.Blad) as e:
        d.konserwuj("czyszczenie")
    assert e.value.kod == "nie_gotowa" and "5B00" in e.value.szczegoly and not u.zadania
    u, d = canon_usb(monkeypatch, [("idle",), ("stopped", "AttentionRequired", "5200")])
    d.czytaj()
    with pytest.raises(dr.Blad) as e:
        d.konserwuj("czyszczenie")
    assert e.value.kod == "operacja" and "5200" in e.value.szczegoly


def test_canon_bez_odpowiedzi_dziala_jak_dawniej(monkeypatch):
    u, d = canon_usb(monkeypatch, [("idle",)])
    monkeypatch.setattr(u, "read", lambda n, ms: time.sleep(0.05) or b"")
    assert d.czytaj()["gotowa"] is None
    d.konserwuj("dysze")
    assert b"nozzle_check" in b"".join(u.zadania)


def test_canon_android_czyta_identyfikator_przy_polaczeniu(monkeypatch):
    class P:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def ioctl(self, *_a):
            return b"\0\x40MFG:Canon;CMD:BJRaster3,IVEC;MDL:G1010 series;SN:77;\0"
    _u, d = canon_usb(monkeypatch, [("idle",)], {**ID_G1010, "polecenia": ""})
    monkeypatch.setattr(usbwin, "otworz", lambda s: P())
    r = d.czytaj()
    assert "plukanie" in r["konserwacja"] and r["serial"] == "77"


# ───── wyszukiwanie USB na Windows ─────
def test_usb_wszystkie_marki():
    g = "{28d78fad-5a12-11d1-ae5b-0000f803a8c2}"
    ids = {"04a9&pid_183c": b"MFG:Canon;MDL:G1010 series;CMD:BJRaster3,IVEC;", "03f0&pid_1111": b"MFG:HP;MDL:HP ENVY 5000;CMD:PCL;"}

    class P:
        def __init__(self, s):
            self.s = s

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def ioctl(self, *_a):
            b = next((v for k, v in ids.items() if k in self.s and "mi_02" not in self.s), None)
            if not b:
                raise OSError("brak")
            return len(b).to_bytes(2, "big") + b + b"\0"
    w = usbwin.ze_sciezek([f"\\\\?\\usb#vid_{x}#{g}" for x in (
        "04b8&pid_118a&mi_01#7&1&0&0001", "04a9&pid_183c&mi_02#7&2&0&0002", "04a9&pid_183c&mi_00#7&2&0&0000", "04a9&pid_183c&mi_00#7&9&0&0000",
        "03f0&pid_1111#abc", "04a9&pid_12fe#5&1", "ffff&pid_0001#1")], P)
    assert [(x["typ"], x["nazwa"]) for x in w] == [
        ("usbinne", "Canon G1010 series"), ("usbinne", "Canon G1010 series"), ("usbinne", "HP ENVY 5000"), ("canonserwis", "Canon – tryb serwisowy")]
    assert "mi_00" in w[0]["id"]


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


# ───── wzory liczników i dziennik błędów (Epson-Waste-Reset) ─────
def test_wzor_licznika():
    w = modele.BAZA["L3250"]["wzory"]
    assert modele.wartosc(w[0][1], [0xCA, 0x18, 0]) == 6346 == w[0][2]
    assert modele.wartosc(w[0][1], [0, 0, 0x35]) == 5 * 254 and modele.wartosc(w[1][1], [1, 0, 0x35]) == 1 + 3 * 379
    for n, m in modele.BAZA.items():  # licznik czyta tylko komórki, które zerowanie czyści
        kom = modele.komorki(n)
        assert all(b[0] in kom and b[1] and b[2] for x in m.get("wzory", []) for b in x[1]) and all(x[2] > 0 for x in m.get("wzory", [])), n
    assert sum(bool(m.get("wzory")) for m in modele.BAZA.values()) > 700


def test_trzeci_bajt_dziennik_i_statystyki(tmp_path):
    c = dr._symulator()
    baza = modele.BAZA["L3210"]
    druk = [f for f in baza["dziennik"] if f[0] == "printer"]
    adr = {a for f in baza["dziennik"] for a in f[2]} | {a for s in baza["statystyki"].values() for a in s}
    c.eeprom.update({a: 0 for a in adr if a not in c.eeprom})
    c.eeprom.update({48: 0, 49: 0x10, 47: 0x12, druk[0][2][0]: 0x97, druk[1][2][0]: 0xFF, **({druk[1][2][1]: 0xFF} if len(druk[1][2]) > 1 else {})})
    d = dr.Drukarka({"typ": "test", "id": "t", "config": c})
    r = d.czytaj()
    assert r["liczniki"][0] == {"nazwa": "main_waste", "surowy": 4096 + 508, "procent": 72.5, "szacunek": False}
    wpis = [x for x in r["strony"] if x["n"] == "Kody błędów drukarki"]
    assert len(wpis) == 1 and wpis[0]["v"].endswith("97") and "," not in wpis[0]["v"]
    d.zeruj(tmp_path)
    assert all(x["surowy"] == 0 for x in d._liczniki())
