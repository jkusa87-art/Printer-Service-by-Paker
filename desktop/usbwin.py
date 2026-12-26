# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drukarki USB dowolnej marki: na Windows przez systemowy sterownik usbprint, na Androidzie przez UsbManager."""
import re
import sys

WIN = sys.platform == "win32"
BACKEND = "usbprint"
# Android podstawia tu swoje funkcje (usb_android.py)
DOSTAWCA = {}
IOCTL_ID, IOCTL_WYSLIJ, IOCTL_ODBIERZ = 0x220034, 0x220038, 0x22003C
MARKI = {"04b8": "Epson", "04a9": "Canon", "04f9": "Brother", "03f0": "HP", "04e8": "Samsung", "0924": "Xerox",
         "043d": "Lexmark", "0482": "Kyocera", "06bc": "OKI", "05ca": "Ricoh", "132b": "Konica Minolta"}


def rozbij_id(tekst):
    """Identyfikator IEEE 1284: MFG:Canon;MDL:G3010 series;…"""
    d = {}
    for cz in tekst.split(";"):
        k, sep, v = cz.partition(":")
        if sep:
            d[k.strip().upper()] = v.strip()
    return {"marka": d.get("MFG") or d.get("MANUFACTURER") or "", "model": d.get("MDL") or d.get("MODEL") or "",
            "polecenia": d.get("CMD") or d.get("COMMAND SET") or "", "serial": d.get("SN") or d.get("SERN") or d.get("SERIALNUMBER") or "",
            "surowe": tekst}


if WIN:
    import ctypes
    from ctypes import wintypes

    _k = ctypes.WinDLL("kernel32", use_last_error=True)
    _k.CreateFileW.restype = wintypes.HANDLE
    _k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                               wintypes.DWORD, wintypes.HANDLE]
    _k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                   wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    _k.CloseHandle.argtypes = [wintypes.HANDLE]

    def sciezki(klasa=None):
        """Ścieżki interfejsów USBPRINT wszystkich marek. Biblioteka epson-usb podaje tu tylko Epsona."""
        from epson_usb.backends import usbprint_win as w
        s, klasa, out = w._api().setupapi, klasa or w.USBPRINT_GUID, []
        h = s.SetupDiGetClassDevsW(ctypes.byref(klasa), None, None, w.DIGCF_PRESENT | w.DIGCF_DEVICEINTERFACE)
        if not h or h == w.INVALID_HANDLE_VALUE:
            return out
        try:
            while True:
                d = w.SP_DEVICE_INTERFACE_DATA()
                d.cbSize = ctypes.sizeof(d)
                if not s.SetupDiEnumDeviceInterfaces(h, None, ctypes.byref(klasa), len(out), ctypes.byref(d)):
                    return [x for x in out if x]
                out.append(w._device_interface_path(h, d))
        finally:
            s.SetupDiDestroyDeviceInfoList(h)

    class Port:
        def __init__(self, sciezka):
            self.h = _k.CreateFileW(sciezka, 0xC0000000, 3, None, 3, 0, None)
            if self.h in (None, ctypes.c_void_p(-1).value):
                raise OSError(ctypes.get_last_error(), "CreateFile")

        def ioctl(self, kod, dane=b"", ile=0):
            we = ctypes.create_string_buffer(dane, len(dane)) if dane else None
            wy = ctypes.create_string_buffer(ile) if ile else None
            n = wintypes.DWORD()
            if not _k.DeviceIoControl(self.h, kod, we, len(dane), wy, ile, ctypes.byref(n), None):
                raise OSError(ctypes.get_last_error(), "DeviceIoControl")
            return wy.raw[:n.value] if wy else b""

        def wyslij(self, ramka):
            self.ioctl(IOCTL_WYSLIJ, ramka)

        def odbierz(self, naglowek, ile=64):
            return self.ioctl(IOCTL_ODBIERZ, naglowek, ile)

        def zamknij(self):
            _k.CloseHandle(self.h)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.zamknij()


def wpis(sciezka, vid, pid, opis):
    marka = MARKI[vid]
    serwis = vid == "04a9" and pid == "12fe"
    nazwa = " ".join(x for x in (marka, re.sub(rf"(?i)^{marka}\s+", "", opis["model"])) if x)
    return {"typ": "canonserwis" if serwis else "usbinne", "id": sciezka, "marka": marka,
            "nazwa": "Canon – tryb serwisowy" if serwis else nazwa, "opis": f"{vid}:{pid}", "id1284": opis}


def czytaj_id(port):
    """Identyfikator IEEE 1284 z otwartego portu; dwa pierwsze bajty to długość."""
    r = port.ioctl(IOCTL_ID, b"", 1024)
    return rozbij_id(r[2:].split(b"\0")[0].decode("latin-1"))


def otworz(sciezka):
    return DOSTAWCA["port"](sciezka) if "port" in DOSTAWCA else Port(sciezka)


def lista():
    """Wszystkie drukarki USB poza Epsonem (Epsona obsługuje osobny silnik)."""
    if "lista" in DOSTAWCA:
        return [wpis(*x) for x in DOSTAWCA["lista"]()]
    return ze_sciezek(sciezki(), Port) if WIN else []


def ze_sciezek(sc, port):
    out = {}
    for sciezka in sc:
        m = re.search(r"vid_([0-9a-f]{4})&pid_([0-9a-f]{4})", sciezka, re.I)
        vid, pid = (m[1].lower(), m[2].lower()) if m else ("", "")
        if vid == "04b8" or vid not in MARKI:
            continue
        opis = {"marka": MARKI[vid], "model": "", "polecenia": "", "serial": "", "surowe": ""}
        try:
            with port(sciezka) as p:
                opis = czytaj_id(p)
        except OSError:
            pass
        # Urządzenie wielofunkcyjne bywa widoczne kilka razy; zostaje wpis, który się przedstawił.
        klucz = re.sub(r"&mi_[0-9a-f]{2}(#.*?)&[0-9a-f]{4}(?=#)", r"\1", sciezka.lower())
        if klucz not in out or opis["model"] and not out[klucz]["id1284"]["model"]:
            out[klucz] = wpis(sciezka, vid, pid, opis)
    return list(out.values())
