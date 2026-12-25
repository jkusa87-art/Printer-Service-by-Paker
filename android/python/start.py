# SPDX-License-Identifier: AGPL-3.0-or-later
"""Wejście wersji Android: okno (WebView) woła te same metody Api co na Windows."""
import json
import logging
import os

API = None
MOST = None


def start(most, dane, silnik, pobrane, jezyk):
    global API, MOST
    os.environ.update(PAKER_DANE=dane, PAKER_SILNIK=silnik, PAKER_POBRANE=pobrane, LC_ALL=jezyk)
    logging.basicConfig(level=logging.INFO)
    import usb_android
    usb_android.podlacz(most)
    import folder
    from api import Api
    MOST = most
    folder.OTWORZ = lambda d: most.pokazFolder(d)
    API = Api()


def wywolaj(nazwa, argumenty):
    if nazwa.startswith("_") or not callable(getattr(API, nazwa, None)):
        raise ValueError(nazwa)
    if nazwa == "link":
        return "true"  # odnośniki otwiera Kotlin
    return json.dumps(getattr(API, nazwa)(*json.loads(argumenty)), ensure_ascii=False)


def samotest():
    """Pełne zerowanie na symulatorze w prawdziwym Androidzie; używa go kompilacja."""
    import folder
    import usb_android
    from drukarka import Drukarka, szukaj_sieci, szukaj_usb
    b = bytes(range(256))
    assert bytes(MOST.proba(b)) == b, "bajty"
    w = Drukarka({"typ": "test", "id": "test"}).zeruj(folder.gotowy())
    assert w["zmienione"] and not any(x["surowy"] for x in w["po"]), "zerowanie"
    assert list(folder.gotowy().glob("*")), "kopia"
    assert usb_android.AndroidTransport.available() and isinstance(szukaj_usb(), list)
    szukaj_sieci()
    return "OK " + str(folder.gotowy())
