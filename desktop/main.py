# SPDX-License-Identifier: AGPL-3.0-or-later
"""Serwis Drukarek by Paker – okno programu."""
import logging
import logging.handlers
import sys
from pathlib import Path

import folder
from api import Api
from wersja import WERSJA

BAZA = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def dziennik():
    folder.dane().mkdir(parents=True, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(folder.dane() / "dziennik.log", maxBytes=300_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[h], format="%(asctime)s %(levelname)s %(name)s %(message)s")


def samotest():
    """Sprawdzian gotowego programu (używa go kompilacja): pełne zerowanie na symulatorze."""
    import tempfile
    from drukarka import Drukarka
    with tempfile.TemporaryDirectory() as t:
        d = Drukarka({"typ": "test", "id": "test"})
        w = d.zeruj(Path(t))
        if not w["zmienione"] or any(x["surowy"] for x in w["po"]) or not (BAZA / "web" / "index.html").exists():
            return 1
    import webview  # noqa: F401
    if sys.platform == "win32":
        import clr  # noqa: F401
        import webview.platforms.winforms  # noqa: F401
        from drukarka import szukaj_usb
        szukaj_usb()
        # Ten sam kod wylicza dyski: komputer bez drukarki też sprawdzi, że wyszukiwanie działa.
        import usbwin
        from epson_usb.backends.usbprint_win import GUID
        dyski = GUID(0x53F56307, 0xB6BF, 0x11D0, (0x94, 0xF2, 0x00, 0xA0, 0xC9, 0x1E, 0xFB, 0x8B))
        if not usbwin.sciezki(dyski):
            return 2
        import skladnik
        skladnik.jest()
        import slad
        slad.gotowy()
        import oprogramowanie
        if not isinstance(oprogramowanie.sterowniki(), list):
            return 3
    return 0


def main():
    if "--wersja" in sys.argv:
        print(WERSJA)
        return 0
    if "--nagraj" in sys.argv:
        import slad
        i = sys.argv.index("--nagraj")
        return slad.nagrywaj(sys.argv[i + 1], sys.argv[i + 2])
    if "--sterownik" in sys.argv:
        import slad
        slad.zainstaluj()
        return 0 if slad.program() else 1
    if "--samotest" in sys.argv:
        return samotest()
    dziennik()
    import wznowienie
    api = Api()

    def pokaz():
        if api._okno:
            api._okno.restore()
            api._okno.show()
    if not wznowienie.jedno_okno(pokaz):
        return 0
    if sys.platform == "win32":
        import skladnik
        if not skladnik.zapewnij():
            return 1
    import webview
    api._okno = webview.create_window("Paker", str(BAZA / "web" / "index.html"), js_api=api,
                                      width=1100, height=760, min_size=(420, 600), background_color="#e9edf3")
    w = wznowienie.Wznowienie(api._zapisz_prace, lambda: api._okno.destroy())
    webview.start(w.sluchaj, private_mode=False, storage_path=str(folder.dane() / "okno"))
    w.stop()
    if api._d:
        api._d.zamknij()
    return 0


if __name__ == "__main__":
    sys.exit(main())
