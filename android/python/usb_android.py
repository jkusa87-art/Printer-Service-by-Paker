# SPDX-License-Identifier: AGPL-3.0-or-later
"""USB na Androidzie: transport dla epson-usb i kanał serwisowy Canona. Urządzenie otwiera Kotlin (UsbMost.kt)."""
import json
from types import SimpleNamespace

import usbwin
from epson_usb import backends
from epson_usb.backends.base import EPSON_VID, DeviceInfo, Transport
from epson_usb.backends.libusb import candidate_interfaces
from epson_usb.errors import AccessDeniedError, DeviceBusyError, DeviceNotFoundError, TransportError

MOST = None
MAX = 16384  # tyle najwyżej przyjmuje bulkTransfer na starszych Androidach


def _urzadzenia():
    return json.loads(str(MOST.lista()))


def _interfejsy(u):
    out = []
    for i in u["interfejsy"]:
        k = [SimpleNamespace(address=e["adres"], max_packet_size=e["max"]) for e in i["konce"] if e["typ"] == 2]
        out.append(SimpleNamespace(
            number=i["nr"], alternate=i["alt"], interface_class=i["klasa"], is_vendor_specific=i["klasa"] == 0xFF,
            bulk_in=next((e for e in k if e.address & 0x80), None), bulk_out=next((e for e in k if not e.address & 0x80), None)))
    return out


def _kandydaci(u):
    k = candidate_interfaces(_interfejsy(u))
    # D4 Epsona siedzi zwykle w interfejsie producenta, a zwykły wydruk innych marek w klasie drukarek.
    return k if u["vid"] == EPSON_VID else sorted(k, key=lambda x: x[0].interface_class != 7)


def _znajdz(sciezka):
    u = next((u for u in _urzadzenia() if u["nazwa"] == sciezka), None)
    if not u:
        raise DeviceNotFoundError("odłączono " + str(sciezka))
    return u


def _otworz(sciezka):
    p = MOST.otworz(sciezka)
    if p is None:
        raise AccessDeniedError("brak zgody na USB")
    return p


class AndroidTransport(Transport):
    name = "android"

    def __init__(self, path=None, info=None, interface=None, **_):
        super().__init__()
        self.path = path
        self._info = info or DeviceInfo(backend=self.name, path=path or "")
        self._stale, self._nr, self._numery = interface, 0, []
        self._p, self._reszta = None, b""

    @classmethod
    def available(cls):
        return MOST is not None

    @classmethod
    def find(cls, vendor_id=EPSON_VID, **_):
        out = []
        for u in _urzadzenia():
            if vendor_id in (None, u["vid"]):
                k = _kandydaci(u)
                d = DeviceInfo(backend=cls.name, path=u["nazwa"], vendor_id=u["vid"], product_id=u["pid"],
                               interface=k[0][0].number if k else None, extra={"product": u["produkt"]})
                object.__setattr__(d, "product", u["produkt"])
                out.append(d)
        return out

    def open(self):
        if self._opened:
            return
        u = _znajdz(self.path)
        k = [x for x in _kandydaci(u) if self._stale in (None, x[0].number)]
        self._numery = [x[0].number for x in k]
        if self._nr >= len(k):
            raise DeviceNotFoundError("brak interfejsu drukarki")
        i, we, wy = k[self._nr]
        p = _otworz(self.path)
        if not p.zajmij(i.number, i.alternate):
            p.zamknij()
            raise DeviceBusyError(f"interfejs {i.number} jest zajęty")
        self._p, self._we, self._wy, self._reszta, self._opened = p, we.address, wy.address, b"", True
        self._info = DeviceInfo(backend=self.name, path=self.path, vendor_id=u["vid"], product_id=u["pid"],
                                interface=i.number, endpoint_in=we.address, endpoint_out=wy.address)

    def next_candidate(self):
        if self._stale is not None:
            return False
        self.close()
        for n in range(self._nr + 1, len(self._numery)):
            self._nr = n
            try:
                self.open()
                return True
            except TransportError as e:
                self.skipped_candidates.append((self._numery[n], str(e)))
        self._nr = 0
        return False

    def close(self):
        p, self._p, self._opened = self._p, None, False
        if p is not None:
            p.zamknij()

    def _otwarty(self):
        if self._p is None:
            raise TransportError("USB jest zamknięte")
        return self._p

    def write(self, data, timeout_ms=3000):
        n = self._otwarty().wyslij(self._wy, bytes(data[:MAX]), int(timeout_ms))
        if n < 0:
            _znajdz(self.path)
            raise TransportError("drukarka nie przyjmuje danych")
        return n

    def read(self, maxlen=1024, timeout_ms=2000):
        if not self._reszta:
            # Zawsze pełny bufor: krótszy niż pakiet drukarki kończy się utratą danych.
            r = self._otwarty().odbierz(self._we, MAX, max(1, int(timeout_ms)))
            if r is None:  # czas minął albo kabel wypadł
                _znajdz(self.path)
                return b""
            self._reszta = bytes(r)
        out, self._reszta = self._reszta[:maxlen], self._reszta[maxlen:]
        return out


class Port:
    """To samo co usbwin.Port: sterownik Windows zamienia te kody na zwykłe transfery sterujące."""

    def __init__(self, sciezka):
        i = _interfejsy(_znajdz(sciezka))
        self.i = next((x.number for x in i if x.interface_class == 7), i[0].number if i else 0)
        self.p = _otworz(sciezka)
        self.p.zajmij(self.i, 0)

    def _czytaj(self, typ, zad, wart, ile):
        r = self.p.steruj(typ, zad, wart, self.i, None, ile, 5000)
        if r is None:
            raise OSError("USB: brak odpowiedzi")
        return bytes(r)

    def ioctl(self, kod, dane=b"", ile=0):
        if kod == usbwin.IOCTL_ID:
            r = self.p.steruj(0xA1, 0, 0, self.i << 8, None, ile or 1024, 5000)
            if r is None:
                raise OSError("USB: brak odpowiedzi")
            return bytes(r)
        if kod == usbwin.IOCTL_WYSLIJ:
            return self.wyslij(dane)
        if kod == usbwin.IOCTL_ODBIERZ:
            return self.odbierz(dane, ile)
        raise OSError("nieznany kod")

    def wyslij(self, r):
        if self.p.steruj(0x41, r[0], r[1] << 8 | r[2], self.i, bytes(r[3:]), 0, 5000) is None:
            raise OSError("USB: zapis")

    def odbierz(self, n, ile=64):
        return self._czytaj(0xC1, n[0], n[1] << 8 | n[2], ile)

    def zamknij(self):
        self.p.zamknij()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.zamknij()


def _lista():
    out = []
    for u in _urzadzenia():
        vid = f"{u['vid']:04x}"
        if vid in usbwin.MARKI and u["vid"] != EPSON_VID:
            m = u["produkt"] or ""
            out.append((u["nazwa"], vid, f"{u['pid']:04x}",
                        {"marka": usbwin.MARKI[vid], "model": m, "polecenia": "", "serial": "", "surowe": m}))
    return out


def podlacz(most):
    global MOST
    MOST = most
    backends.BACKEND_PATHS["android"] = ("usb_android", "AndroidTransport")
    for s in ("linux", "android"):
        backends.DEFAULT_ORDER[s] = ("android",)
    usbwin.BACKEND = "android"
    usbwin.DOSTAWCA.update(port=Port, lista=_lista)
