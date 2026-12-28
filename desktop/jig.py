# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tryb JIG prostych drukarek Epson z lat 2008-2012 (SX110 i pokrewne): pamięć bez klucza, tylko przez USB.

Protokół według Epson-Waste-Reset (src/protocol/jig.cpp, Apache-2.0), sprawdzony tam na SX110.
Zapis jest możliwy dopiero po poprawnym odczycie, więc drukarka, która tego trybu nie zna, niczego nie zmieni."""
import time

D4 = (b"\0\0\0\x1b\x01@EJL 1284.4\n@EJL\n@EJL\n", bytes.fromhex("0000000801000010"),
      b"\0\0\0\x1b\x01@EJL 1284.4\n@EJL     \n")
WEJSCIE, WYJSCIE = b"\x1b(R\x08\0\0JIGMODE", b"JG\x1b\0\0\0"


def ramka_odczytu(adres):
    return b"JGPG\x05\0" + bytes([adres >> 8, adres & 255, 0, 1, 0])


def ramka_zapisu(adres, wartosc):
    return b"JGPS\x06\0" + bytes([adres >> 8, adres & 255, 0, 1, 0, wartosc])


def bajt(odp):
    i = odp.find(b"JGPG")
    if i < 0 or len(odp) < i + 7 or not 1 <= int.from_bytes(odp[i + 4:i + 6], "little") <= len(odp) - i - 6:
        return None
    return odp[i + 6]


class Sesja:
    """Jedna rozmowa z drukarką. `t` to otwarty transport; zamyka go zamknij()."""

    def __init__(self, t):
        self.t = t
        try:
            if not any([self._pytaj(x, 1.0) for x in D4]):
                raise OSError("JIG: brak odpowiedzi")
            self._wyslij(WEJSCIE)
        except Exception:
            t.close()
            raise

    def _wyslij(self, dane):
        n = 0
        while n < len(dane):
            ile = self.t.write(dane[n:], 5000)
            if ile <= 0:
                raise OSError("JIG: zapis")
            n += ile

    def _pytaj(self, dane, limit, gotowe=bool):
        self._wyslij(dane)
        odp, koniec = b"", time.monotonic() + limit
        while time.monotonic() < koniec and not gotowe(odp):
            czesc = self.t.read(1024, 250)
            if not czesc:
                time.sleep(.01)
            odp += czesc or b""
        return odp

    def czytaj(self, adres):
        return bajt(self._pytaj(ramka_odczytu(adres), 2.0, lambda o: bajt(o) is not None))

    def zapisz(self, adres, wartosc):
        """Zwraca poprzednią wartość albo None, gdy zapis się nie potwierdził."""
        przed = self.czytaj(adres)
        if przed is None:
            return None
        for _ in range(3):
            if self.czytaj(adres) == wartosc:
                return przed
            self._wyslij(ramka_zapisu(adres, wartosc))
        return przed if self.czytaj(adres) == wartosc else None

    def zamknij(self):
        try:
            self._wyslij(WYJSCIE)
        except Exception:
            pass
        self.t.close()
