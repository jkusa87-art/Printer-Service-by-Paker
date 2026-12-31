# SPDX-License-Identifier: AGPL-3.0-or-later
"""Standard aktualizacji rodziny Paker (w programach na Electronie: desktop/wznowienie.js).

Menedżer albo instalator prosi otwarty program, żeby się zamknął; po aktualizacji wraca ta sama drukarka.
  <program>.gotowy               – program działa i rozumie prośbę
  <program>-<cokolwiek>.zamknij  – prośba; program kasuje ją, gdy teraz nie może się zamknąć (wtedy nikt go nie zabija)
"""
import logging
import os
import sys
import threading
import time
from pathlib import Path

log = logging.getLogger("serwis")
NAZWA = Path(sys.executable).stem if getattr(sys, "frozen", False) else "PakerPrinterService"


def katalog():
    test = os.environ.get("PAKER_WZNOWIENIE")
    if test:
        return Path(test)
    return Path(os.environ.get("ProgramData") or r"C:\ProgramData") / "Paker" / "aktualizacja" if sys.platform == "win32" else None


class Wznowienie:
    """zapisz(): True, gdy stan jest zapamiętany i można skończyć; zamknij(): zamyka okno."""

    def __init__(self, zapisz, zamknij):
        self._zapisz, self._zamknij = zapisz, zamknij
        self._folder, self._od, self._odmowy, self._koniec = katalog(), time.time(), set(), threading.Event()

    def sluchaj(self):
        if not self._folder:
            return
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            self._gotowy().write_text(str(os.getpid()), "utf-8")
        except OSError:
            return  # brak dostępu: aktualizacja działa jak dawniej
        threading.Thread(target=self._petla, daemon=True).start()

    def stop(self):
        self._koniec.set()
        if self._folder:
            self._usun(self._gotowy())

    def _gotowy(self):
        return self._folder / f"{NAZWA}.gotowy"

    @staticmethod
    def _usun(plik):
        try:
            plik.unlink()
        except OSError:
            pass  # prośba od instalatora z innego konta sama straci ważność

    def _prosba(self):
        for p in self._folder.glob(f"{NAZWA}-*.zamknij"):
            try:
                kiedy = p.stat().st_mtime
            except OSError:
                continue
            if p not in self._odmowy and kiedy >= self._od - 1 and time.time() - kiedy < 120:
                return p
        return None

    def _petla(self):
        while not self._koniec.wait(0.4):
            p = self._prosba()
            if not p:
                continue
            try:
                zgoda = self._zapisz()
            except Exception:
                log.exception("zapis przed aktualizacją")
                zgoda = False
            self._odmowy.add(p)
            self._usun(p)
            if zgoda:
                self.stop()
                self._zamknij()
                return


def jedno_okno(pokaz):
    """Windows: False, gdy program już działa (wtedy pokazuje tamto okno). pokaz() wywoła kolejne uruchomienie."""
    if sys.platform != "win32":
        return True
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    for f, arg in (("CreateMutexW", (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)), ("OpenEventW", (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)),
                   ("CreateEventW", (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR))):
        getattr(k, f).argtypes, getattr(k, f).restype = arg, wintypes.HANDLE
    k.SetEvent.argtypes, k.WaitForSingleObject.argtypes = (wintypes.HANDLE,), (wintypes.HANDLE, wintypes.DWORD)
    znak = "Local\\PakerPrinterService-pokaz"
    k.CreateMutexW(None, False, "Local\\PakerPrinterService")  # uchwyt żyje do końca procesu
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        e = k.OpenEventW(2, False, znak)
        if e:
            k.SetEvent(e)
        return False
    e = k.CreateEventW(None, False, False, znak)

    def czekaj():
        while k.WaitForSingleObject(e, 0xFFFFFFFF) == 0:
            try:
                pokaz()
            except Exception:
                log.exception("pokazanie okna")
    if e:
        threading.Thread(target=czekaj, daemon=True).start()
    return True
