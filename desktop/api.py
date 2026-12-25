# SPDX-License-Identifier: AGPL-3.0-or-later
"""Most między oknem programu a silnikiem. Każda metoda zwraca {"ok": …} albo {"kod": …}."""
import logging
import re
import sys
import threading
import webbrowser

import folder
import modele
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
                self._d = None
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
            self._d = d
            return {**wynik, "id": cel["id"]}
        return self._rob(f)

    def _licz(self, a, b):
        self._postep = [a, b]

    def zbadaj(self):
        return self._rob(lambda: self._epson().zbadaj())

    def konserwuj(self, co, haslo=""):
        return self._rob(lambda: self._wybrana().konserwuj(str(co), str(haslo or "")))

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
            r = self._okno.create_file_dialog(typ, directory=str(folder.gotowy()))
            if r:
                folder.zapisz(dir=r[0])
        elif co == "reset":
            folder.zapisz(dir=None)
        elif co == "open":
            folder.otworz()
        return folder.stan()

    def link(self, url):
        if re.match(r"https://(www\.)?(pakersoft\.com|github\.com)/", str(url)):
            webbrowser.open(url)
        return True
