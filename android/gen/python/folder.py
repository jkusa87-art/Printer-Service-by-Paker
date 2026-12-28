# SPDX-License-Identifier: AGPL-3.0-or-later
"""Folder zapisu: domyślnie Pulpit/Paker/<nazwa programu>, do zmiany w ustawieniach."""
import json
import locale
import os
import subprocess
import sys
from pathlib import Path

PL, EN = "Serwis Drukarek", "Printer Service"
OTWORZ = None  # Android podstawia swoje otwieranie folderu


def dane():
    if sys.platform == "win32":
        baza = Path(os.environ.get("APPDATA") or Path.home())
    else:
        baza = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return Path(os.environ.get("PAKER_DANE") or baza / "Paker" / "PrinterService")


def _plik():
    return dane() / "ustawienia.json"


def czytaj():
    try:
        o = json.loads(_plik().read_text("utf-8"))
        return o if isinstance(o, dict) else {}
    except (OSError, ValueError):
        return {}


def zapisz(**zmiany):
    o = czytaj()
    for k, v in zmiany.items():
        if v is None:
            o.pop(k, None)
        else:
            o[k] = v
    _plik().parent.mkdir(parents=True, exist_ok=True)
    _plik().write_text(json.dumps(o, ensure_ascii=False), "utf-8")


def pulpit():
    if os.environ.get("PAKER_POBRANE"):  # Android: Pobrane
        return Path(os.environ["PAKER_POBRANE"])
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                return Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
        except OSError:
            pass
    else:
        try:
            p = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=3).stdout.strip()
            if p:
                return Path(p)
        except (OSError, subprocess.SubprocessError):
            pass
    return Path.home() / "Desktop"


def _polski():
    if sys.platform == "win32":
        import ctypes
        return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x15
    return (os.environ.get("LC_ALL") or os.environ.get("LANG") or locale.getlocale()[0] or "").lower().startswith("pl")


def domyslny():
    o = czytaj()
    nazwa = o.get("name")
    if nazwa not in (PL, EN):
        nazwa = PL if _polski() else EN
        zapisz(name=nazwa)
    return pulpit() / "Paker" / nazwa


def biezacy():
    d = czytaj().get("dir")
    return Path(d) if d and Path(d).is_absolute() else domyslny()


def gotowy():
    """Folder gotowy do zapisu; gdy wybrany zniknął, wraca do domyślnego."""
    for d in (biezacy(), domyslny()):
        try:
            d.mkdir(parents=True, exist_ok=True)
            return d
        except OSError:
            continue
    d = dane() / "kopie"
    d.mkdir(parents=True, exist_ok=True)
    return d


def stan():
    return {"dir": str(biezacy()), "standard": biezacy() == domyslny()}


def otworz():
    d = str(gotowy())
    if OTWORZ:
        OTWORZ(d)
        return
    if sys.platform == "win32":
        os.startfile(d)
    else:
        subprocess.Popen(["xdg-open" if sys.platform != "darwin" else "open", d])
