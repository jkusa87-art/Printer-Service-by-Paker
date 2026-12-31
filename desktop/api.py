# SPDX-License-Identifier: AGPL-3.0-or-later
"""Most między oknem programu a silnikiem. Każda metoda zwraca {"ok": …} albo {"kod": …}."""
import json
import logging
import re
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime

import folder
import modele
import oprogramowanie
import slad
from drukarka import Blad, Drukarka, kopie, rozpoznaj_ip, szukaj_sieci, szukaj_usb
from inne import Inna
from wersja import WERSJA

log = logging.getLogger("serwis")


class Api:
    def __init__(self):
        self._blokada = threading.Lock()
        self._d = None
        self._cele = {}
        self._postep = [0, 0]
        self._okno = None
        self._slad = None
        self._cel = None
        self._pyta = False

    def _rob(self, fn):
        if not self._blokada.acquire(blocking=False):
            return {"kod": "zajete"}
        try:
            self._postep = [0, 0]
            return {"ok": fn()}
        except Blad as e:
            log.warning("%s %s", e.kod, e.szczegoly)
            return {"kod": e.kod, "info": e.szczegoly}
        except TimeoutError as e:
            return {"kod": "brak_polaczenia", "info": str(e)}
        except Exception as e:
            log.exception("nieoczekiwany błąd")
            return {"kod": "inny", "info": f"{type(e).__name__}: {e}"}
        finally:
            self._blokada.release()

    def _epson(self):
        if not isinstance(self._wybrana(), Drukarka):
            raise Blad("brak_zerowania")
        return self._d

    def _wybrana(self):
        if not self._d:
            raise Blad("brak_polaczenia")
        return self._d

    # ── aktualizacja otwartego programu (wznowienie.py) ──
    def _zapisz_prace(self):
        """Zgoda na zamknięcie. Trwająca praca z drukarką, śledzenie i wybór folderu = odmowa. Blokada zostaje zajęta, żeby nic nowego nie ruszyło."""
        if self._slad or self._pyta or not self._blokada.acquire(timeout=12):
            return False
        if self._slad or self._pyta:
            self._blokada.release()
            return False
        try:
            folder.dane().mkdir(parents=True, exist_ok=True)
            (folder.dane() / "wznow.json").write_text(json.dumps({"czas": time.time(), "cel": self._cel}), "utf-8")
        except (OSError, TypeError, ValueError):
            log.warning("nie zapamiętano drukarki")  # program wstanie bez niej
        return True

    def wznow(self):
        """Po aktualizacji: drukarka, z którą program był połączony, albo None."""
        p = folder.dane() / "wznow.json"
        try:
            o = json.loads(p.read_text("utf-8"))
            p.unlink()
            c = o["cel"]
            if not c or time.time() - o["czas"] > 86400:
                return None
            self._cele[c["typ"] + ":" + c["id"]] = c
            return {k: c.get(k, "") for k in ("typ", "id", "nazwa", "opis", "marka")}
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def info(self):
        return {"wersja": WERSJA, "system": sys.platform, "modele": modele.lista()}

    def postep(self):
        return self._postep

    def szukaj(self, siec):
        def f():
            lista = szukaj_sieci() if siec else szukaj_usb()
            for c in lista:
                self._cele[c["typ"] + ":" + c["id"]] = c
            return [{k: c[k] for k in ("typ", "id", "nazwa", "opis", "marka")} for c in lista]
        return self._rob(f)

    def polacz(self, typ, ident):
        def f():
            if self._d:
                self._d.zamknij()
                self._d = self._cel = None
            if typ == "test":
                cel = {"typ": typ, "id": ident}
            elif typ == "ip":  # adres wpisany ręcznie: najpierw sprawdzamy markę
                if not re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", str(ident)) or any(int(x) > 255 for x in ident.split(".")):
                    raise Blad("zly_adres")
                cel = rozpoznaj_ip(ident)
            else:
                cel = self._cele.get(f"{typ}:{ident}")
            if not cel:
                raise Blad("brak_polaczenia")
            self._cele[cel["typ"] + ":" + cel["id"]] = cel
            d = Drukarka(cel, postep=self._licz) if cel["typ"] in ("usb", "lan", "test") else Inna(cel, Blad)
            wynik = d.czytaj()
            self._d, self._cel = d, cel
            return {**wynik, "id": cel["id"]}
        return self._rob(f)

    def _licz(self, a, b):
        self._postep = [a, b]

    def zbadaj(self):
        return self._rob(lambda: self._epson().zbadaj())

    def licznik(self, od_nowa):
        return self._rob(lambda: self._epson().szukaj_licznika(od_nowa is True, folder.gotowy()))

    # ── śledzenie innego programu ──
    def slad_stan(self):
        return {"sterownik": slad.gotowy(), "restart": slad.do_restartu(), "trwa": bool(self._slad)}

    def slad_sterownik(self):
        def f():
            try:
                slad.zainstaluj()
            except (OSError, subprocess.SubprocessError) as e:
                raise Blad("sterownik", e)
            return {}
        return self._rob(f)

    def slad_start(self):
        def f():
            d = self._d if isinstance(self._d, Drukarka) else None
            przed = d.zdjecie_pamieci() if d else None
            if d:
                d.pusc()
            nagr = None
            if slad.gotowy():
                try:
                    nagr = slad.Nagranie()
                except OSError as e:
                    raise Blad("slad", e)
            if not nagr and not przed:
                raise Blad("slad")
            self._slad = (nagr, przed, d)
            return {"nagrywa": bool(nagr), "pamiec": bool(przed)}
        return self._rob(f)

    def slad_stop(self):
        def f():
            if not self._slad:
                raise Blad("slad")
            (nagr, przed, d), self._slad = self._slad, None
            f_ = folder.gotowy()
            wynik, plik = [], None
            if nagr:
                plik = nagr.zatrzymaj(f_ / f"Slad_{datetime.now():%Y-%m-%d_%H-%M-%S}.pcap")
                wynik = slad.analiza(plik)
            po = d.zdjecie_pamieci() if przed and d is self._d else None
            zmiany = [{"adres": a, "przed": v, "po": po[a]} for a, v in przed.items() if a in po and po[a] != v] if po else []
            r = slad.zapisz_raport(f_, wynik, zmiany, d.nazwa if d else "")
            return {"drukarki": wynik, "zmiany": zmiany, "porownano": bool(po), "pliki": [r.name] + ([plik.name] if plik else [])}
        return self._rob(f)

    def konserwuj(self, co, haslo=""):
        return self._rob(lambda: self._wybrana().konserwuj(str(co), str(haslo or "")))

    # ── sterowniki i oprogramowanie ──
    def oprogramowanie(self):
        return self._rob(lambda: self._d.oprogramowanie() if isinstance(self._d, Inna) else
                         {"marka": "Epson" if self._d else "", "obecna": self._d.firmware if self._d else None, "mozna": False, "nowa": "", "stan": "", "postep": ""})

    def aktualizuj(self, akcja, haslo, potwierdzone):
        def f():
            if akcja == "start" and potwierdzone is not True:
                raise Blad("potwierdz")
            if not isinstance(self._d, Inna):
                raise Blad("aktualizacja")
            return self._d.aktualizuj(str(akcja), str(haslo or ""), folder.gotowy(), self._licz)
        return self._rob(f)

    def sterowniki(self):
        return self._rob(oprogramowanie.sterowniki)

    def podajniki(self, nazwa):
        def f():
            try:
                return oprogramowanie.podajniki(str(nazwa))
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                raise Blad("druk", e)
        return self._rob(f)

    def drukuj(self, co, nazwa, ile, podajnik, tytul):
        def f():
            try:
                oprogramowanie.drukuj(str(co), str(nazwa), int(ile), str(podajnik or ""), str(tytul)[:80])
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                raise Blad("druk", e)
            return {}
        return self._rob(f)

    def raport(self, tekst):
        """Zapisuje raport ułożony przez interfejs w języku użytkownika."""
        def f():
            d = self._wybrana()
            nazwa = re.sub(r"[^A-Za-z0-9-]+", "-", d.nazwa or "drukarka").strip("-")
            plik = folder.gotowy() / f"Raport_{nazwa}_{datetime.now():%Y-%m-%d_%H-%M-%S}.txt"
            plik.write_text(str(tekst), "utf-8-sig", newline="\r\n")
            return {"plik": plik.name}
        return self._rob(f)

    def pamiec(self):
        return self._rob(lambda: self._epson().pamiec())

    def wpisz(self, adres, hexy, potwierdzone):
        def f():
            if potwierdzone is not True:
                raise Blad("potwierdz")
            return self._epson().wpisz(folder.gotowy(), adres, hexy)
        return self._rob(f)

    def kolejka(self, potwierdzone):
        def f():
            if potwierdzone is not True:
                raise Blad("potwierdz")
            if not oprogramowanie.wyczysc_kolejke():
                raise Blad("kolejka")
            return {}
        return self._rob(f)

    def model(self, nazwa):
        def f():
            self._epson()
            self._wybrana().ustaw_model(nazwa or None)
            return self._d.czytaj()
        return self._rob(f)

    def odswiez(self):
        return self._rob(lambda: self._wybrana().czytaj())

    def kopia(self):
        return self._rob(lambda: {"plik": self._epson().kopia(folder.gotowy())[0].name})

    def zeruj(self, potwierdzone):
        def f():
            if potwierdzone is not True:
                raise Blad("potwierdz")
            return self._wybrana().zeruj(folder.gotowy())
        return self._rob(f)

    def odblokuj(self):
        return self._rob(lambda: self._epson().odblokuj())

    def przywroc(self, plik):
        return self._rob(lambda: self._epson().przywroc(folder.gotowy(), str(plik)))

    def kopie(self):
        return kopie(folder.biezacy())

    def folder(self, co):
        if co == "pick" and self._okno:
            import webview
            typ = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or webview.FOLDER_DIALOG
            self._pyta = True
            try:
                r = self._okno.create_file_dialog(typ, directory=str(folder.gotowy()))
            finally:
                self._pyta = False
            if r:
                folder.zapisz(dir=r[0])
        elif co == "reset":
            folder.zapisz(dir=None)
        elif co == "open":
            folder.otworz()
        return folder.stan()

    def link(self, url):
        if re.match(r"https://(www\.)?(pakersoft\.com|github\.com|desowin\.org|epson\.com|canon-europe\.com|support\.hp\.com|support\.brother\.com|support\.xerox\.com|support\.lexmark\.com|ricoh\.com|oki\.com|pantum\.com|kyoceradocumentsolutions\.com|konicaminolta\.com)/", str(url)):
            webbrowser.open(url)
        return True
