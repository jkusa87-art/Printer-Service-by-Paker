"""Test okna: prawdziwe Api + interfejs w Chromium. Użycie: python tests/okno.py [folder na zrzuty]"""
import os
import sys
import tempfile
from pathlib import Path

T = Path(tempfile.mkdtemp())
os.environ["PAKER_DANE"] = str(T / "dane")
R = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R / "desktop"), str(R / "tests")]
import folder  # noqa: E402
from api import Api  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

folder.zapisz(dir=str(T / "kopie"))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
api = Api()
METODY = [m for m in dir(api) if not m.startswith("_")]


def strona(b, w, h, jezyk="pl-PL", motyw="light"):
    c = b.new_context(viewport={"width": w, "height": h}, locale=jezyk, color_scheme=motyw)
    p = c.new_page()
    p.bledy = []
    p.on("pageerror", lambda e: p.bledy.append(str(e)))
    p.expose_function("_api", lambda m, a: getattr(api, m)(*a))
    p.add_init_script("window.pywebview={api:Object.fromEntries(%r.map(m=>[m,(...a)=>window._api(m,a)]))}" % METODY)
    p.goto((R / "web" / "index.html").as_uri())
    p.wait_for_timeout(500)
    return p


def zrzut(p, n):
    if OUT:
        OUT.mkdir(exist_ok=True, parents=True)
        p.screenshot(path=str(OUT / f"{n}.png"))


def miesci_sie(p, opis):
    zle = p.evaluate("""()=>{const o=[];if(document.documentElement.scrollHeight>innerHeight+1||document.documentElement.scrollWidth>innerWidth+1)o.push('strona');
      document.querySelectorAll('button,h1,h2,h3,dd,dt,section').forEach(e=>{if(e.offsetWidth&&!e.closest('#paker-ad')&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).display!=='inline')o.push(e.id||e.tagName+':'+e.textContent.slice(0,30))});return o}""")
    assert not zle, (opis, zle)
    assert not p.bledy, (opis, p.bledy)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None)
    p = strona(b, 1100, 720)
    zrzut(p, "1-start")
    miesci_sie(p, "start")
    p.click("#demo")
    p.wait_for_selector("#view:not([hidden])")
    p.click("#maint button:first-child")
    p.click("#yes")
    p.wait_for_selector("#msg:not(.bad):not([hidden])")
    p.click("#maint button:nth-child(2)")
    p.click("#yes")
    p.wait_for_selector("#msg.bad")
    p.click("#msg button")
    assert "100" in p.inner_text("#waste")
    zrzut(p, "2-drukarka")
    p.click("#reset")
    assert p.is_disabled("#yes")
    zrzut(p, "3-pytanie")
    p.keyboard.press("Escape")
    p.wait_for_timeout(200)
    assert "100" in p.inner_text("#waste") and not api.kopie()
    p.click("#reset")
    p.check("#pads")
    p.click("#yes")
    p.wait_for_function("document.querySelector('#waste').innerText.includes('0%')&&!document.querySelector('#waste').innerText.includes('100')")
    p.wait_for_timeout(300)
    zrzut(p, "4-po-zerowaniu")
    assert len(api.kopie()) == 1
    p.click("#backups button")
    p.click("#yes")
    p.wait_for_function("document.querySelector('#waste').innerText.includes('100')")
    for _ in range(3):
        p.click("#backup")
        p.wait_for_selector("#busy", state="hidden")
        p.wait_for_timeout(200)
    assert p.locator(".bk").count() == 3 and p.is_visible("#more")
    p.click("#more")
    p.wait_for_timeout(200)
    assert p.locator(".bk").count() == 5
    p.fill("#model", "L120")
    p.press("#model", "Tab")
    p.wait_for_timeout(400)
    assert p.is_disabled("#reset") and "L3210" in p.inner_text("#note")
    p.fill("#ip", "999.1.1.1")
    p.press("#ip", "Enter")
    p.wait_for_selector("#msg.bad")
    p.click("#paker-settings")
    p.wait_for_timeout(300)
    assert "kopie" in p.inner_text("#paker-set")
    zrzut(p, "5-ustawienia")
    # inna marka: udawany odczyt SNMP i lista poleceń HP
    import inne
    p.keyboard.press("Escape")
    inne.snmp = lambda *x, **k: {inne.O_NAZWA: b"HP ENVY Photo 7800 series", inne.O_SERIAL: b"TH1234", inne.O_STAN: 3, inne.O_BLEDY: b"\0",
                                 **{f"{inne.O_MATER}.{c}.1.{i}": v for i, (n, l) in enumerate([(b"black ink", 60), (b"tri-color ink", 25)], 1)
                                    for c, v in ((6, n), (8, 100), (9, l), (4, 3))}}
    inne.hp_operacje = lambda ip: {"dysze": "x", "czyszczenie": "y", "mocne": "z", "raport": "r"}
    inne.hp_licznik = lambda ip: [{"n": "Strony razem", "v": 12345}, {"n": "Zacięcia papieru", "v": 7}]
    p.fill("#ip", "192.168.1.50")
    p.press("#ip", "Enter")
    p.wait_for_function("document.querySelector('#pname').innerText.includes('HP ENVY')")
    assert p.locator("#maint button").count() == 4 and "12" in p.inner_text("#data") and not p.is_visible("#reset")
    zrzut(p, "7-hp")
    miesci_sie(p, "hp")
    p.click("#maint button:nth-child(2)")
    assert p.is_visible("#hpPass")
    p.keyboard.press("Escape")
    # Canon G1010 po kablu: stan, płukanie dopiero po potwierdzeniu pełnych zbiorników
    import epson_usb.backends as eb
    import test_inne
    usb = test_inne.CanonUsb([("idle",), ("processing",)])
    prawdziwy, eb.open_transport = eb.open_transport, lambda **k: usb
    inne.Inna.CZEKAJ = 0
    import api as am
    szukaj, am.szukaj_usb = am.szukaj_usb, lambda: [{"typ": "usbinne", "id": "x", "marka": "Canon", "nazwa": "Canon G1010 series",
                                                     "opis": "04a9:183c", "id1284": test_inne.ID_G1010}]
    p.click("#scanUsb")
    p.wait_for_function("document.querySelector('#pname').innerText.includes('G1010')")
    assert p.locator("#maint button").count() == 7
    miesci_sie(p, "canon")
    zrzut(p, "11-canon")
    p.click("#maint button:nth-child(5)")
    assert p.is_disabled("#yes") and "górnej kreski" in p.inner_text("#dlg label")
    zrzut(p, "12-canon-tusz")
    p.check("#pads")
    p.click("#yes")
    p.wait_for_selector("#msg:not(.bad):not([hidden])")
    assert b"inkcounterreset" in b"".join(usb.zadania)
    p.click("#refresh")
    p.wait_for_function("document.querySelector('#state').innerText==='pracuje'")
    eb.open_transport, am.szukaj_usb = prawdziwy, szukaj
    p.click("#guide")
    p.click("details summary")
    zrzut(p, "8-instrukcje")
    p.keyboard.press("Escape")
    # diagnoza: grupy, szukanie słowa i kodu, odstęp śladów
    p.click("#diag")
    assert p.locator("#diagList details").count() > 10 and p.locator("#diagList svg").count() > 10
    p.click("#diagList summary")
    zrzut(p, "13-diagnoza")
    p.fill("#diagQ", "5b00")
    assert "Pochłaniacz tuszu pełny" in p.inner_text("#diagList")
    zrzut(p, "14-kod")
    p.fill("#diagQ", "duch")
    assert "duch" in p.inner_text("#diagList")
    p.fill("#diagQ", "qqqq")
    assert "Nic nie znaleziono" in p.inner_text("#diagList")
    p.fill("#diagQ", "")
    p.click("#diagTabs button:last-child")
    p.select_option("#diagList select", "3")
    p.fill("#diagList input", "94")
    assert "bęben" in p.inner_text("#sladyWynik")
    zrzut(p, "15-slady")
    p.keyboard.press("Escape")
    # sterowniki i oprogramowanie: instalacja dopiero po zgodzie
    import oprogramowanie as opr
    opr.sterowniki = lambda: [{"n": "EPSON L3150 Series", "s": "EPSON L3150 Series", "w": "3.1.0.0", "p": "EPSON", "port": "USB001", "stan": "Normal", "zadania": 2}]
    opr.hp_stan = lambda *a: {"stan": "available", "nowa": "AB2", "postep": "", "blad": ""}
    akcje = []
    opr.hp_akcja = lambda hp, ip, a, h: akcje.append((a, h))
    p.fill("#ip", "192.168.1.50")
    p.press("#ip", "Enter")
    p.wait_for_function("document.querySelector('#pname').innerText.includes('HP ENVY')")
    p.click("#soft")
    p.wait_for_selector("#softs[open]")
    assert "AB2" in p.inner_text("#softTxt") and "3.1.0.0" in p.inner_text("#softList") and p.is_disabled("#softActs .primary")
    miesci_sie(p, "soft")
    zrzut(p, "16-oprogramowanie")
    p.fill("#softPass", "tajne")
    p.check("#softOk")
    p.click("#softActs .primary")
    p.wait_for_selector("#msg:not(.bad):not([hidden])")
    assert akcje == [("start", "tajne")]
    druki = []
    opr.podajniki = lambda n: ["Kaseta 1"]
    opr.drukuj = lambda *a: druki.append(a)
    for j in "en pl de fr es it pt nl cs sk uk ru tr zh".split():
        for w, h in ((1100, 720), (430, 780)):
            q = strona(b, w, h, j, "dark" if w == 430 else "light")
            miesci_sie(q, (j, w, "start"))
            q.click("#diag")
            miesci_sie(q, (j, w, "diagnoza"))
            q.keyboard.press("Escape")
            q.click("#demo")
            q.wait_for_selector("#view:not([hidden])")
            miesci_sie(q, (j, w))
            q.click("#soft")
            q.wait_for_selector("#softs[open]")
            miesci_sie(q, (j, w, "soft"))
            if j == "pl":
                zrzut(q, f"17-soft-{w}")
            q.keyboard.press("Escape")
            druki.clear()
            q.click("#tests")
            q.wait_for_selector("#testd[open]")
            q.wait_for_function("document.querySelectorAll('#tTray option').length===2")
            miesci_sie(q, (j, w, "testy"))
            if j == "pl":
                zrzut(q, f"18-testy-{w}")
            q.fill("#tN", "3")
            q.click("#tPapier")
            q.wait_for_selector("#msg:not(.bad):not([hidden])")
            assert druki[0][:4] == ("papier", "EPSON L3150 Series", 3, ""), druki
            q.click("#msg button")
            q.click("#mem")
            q.wait_for_selector("#memd[open]", timeout=60000)
            assert "030  " in q.inner_text("#memHex") and q.is_disabled("#mGo")
            miesci_sie(q, (j, w, "pamiec"))
            if j == "pl":
                zrzut(q, f"19-pamiec-{w}")
            q.fill("#mA", "1F0")
            q.fill("#mB", "12 34")
            q.check("#mOk")
            q.click("#mGo")
            q.wait_for_selector("#msg:not(.bad):not([hidden])")
            assert "12 34" in q.inner_text("#msg")
            q.click("#report")
            q.wait_for_function("document.querySelector('#msg').innerText.includes('.txt')")
            q.click("#msg button")
            q.select_option("#maintMore", "silne")
            q.wait_for_selector("#dlg[open]")
            miesci_sie(q, (j, w, "silne"))
            q.keyboard.press("Escape")
            if j in ("pl", "de"):
                zrzut(q, f"6-{j}-{w}")
            q.context.close()
    # szukanie licznika na nieznanym modelu
    import drukarka
    c0 = drukarka._symulator()
    c0.device_id = b"MDL:L99999 Series;"
    c0.eeprom.update({a: 0 for a in range(512) if a not in c0.eeprom})
    c0.eeprom[48] = 100
    sym = drukarka._symulator
    drukarka._symulator = lambda *a: c0
    for j, w, h in (("pl-PL", 1100, 720), ("de-DE", 360, 740)):
        q = strona(b, w, h, j)
        q.click("#demo")
        q.wait_for_selector("#find:visible")
        miesci_sie(q, ("nieznany", j))
        q.click("#find")
        for krok in range(3):
            if krok:
                q.click("#findClean")
                q.wait_for_selector("#findNext:visible")
                e = api._d.p.usb.transport.printer.config.eeprom
                e[48] = (e[48] + 3) % 200
            q.click("#findNext")
            q.wait_for_selector("#finds[open]", timeout=60000)
        assert "0x30" in q.inner_text("#findList"), (q.inner_text("#finds"), q.inner_text("#msg"))
        assert q.locator("#findList button").count()
        miesci_sie(q, ("licznik", j))
        zrzut(q, "9-licznik-" + j)
        q.click("#findList button")
        q.wait_for_function("!document.querySelector('#reset').disabled")
        # śledzenie innego programu: sama pamięć, bez sterownika
        q.evaluate("document.querySelector('#trace').hidden=false")
        q.click("#trace")
        assert q.is_visible("#traceGet")
        miesci_sie(q, ("slad brak", j))
        zrzut(q, "20-sterownik-" + j)
        import slad
        z, r0 = slad.zainstaluj, slad.do_restartu
        slad.zainstaluj, slad.do_restartu = (lambda: None), (lambda: True)
        q.click("#traceGet")
        q.wait_for_function("document.querySelector('#traces').open&&document.querySelector('#traceGet').hidden")
        zrzut(q, "21-restart-" + j)
        slad.zainstaluj, slad.do_restartu = z, r0
        q.keyboard.press("Escape")
        q.click("#trace")
        q.wait_for_selector("#traceGet:visible")
        miesci_sie(q, ("slad", j))
        q.click("#traceGo")
        q.wait_for_function("document.querySelector('#traces').open&&document.querySelector('#traceGo').textContent==='Stop'", timeout=60000)
        api._d.p.usb.transport.printer.config.eeprom[0x123] ^= 0x55
        q.click("#traceGo")
        q.wait_for_function("document.querySelector('#traceList').innerText.includes('0x123')", timeout=60000)
        miesci_sie(q, ("slad wynik", j))
        zrzut(q, "10-slad-" + j)
        q.keyboard.press("Escape")
        q.context.close()
    drukarka._symulator = sym
    b.close()
rap = sorted((T / "kopie").glob("Raport_*.txt"))
assert rap and any("L3210" in x.read_text("utf-8-sig") and "100" in x.read_text("utf-8-sig") for x in rap)
if OUT:
    (OUT / "raport.txt").write_bytes(max(rap, key=lambda x: x.stat().st_size).read_bytes())
print("okno: OK")
