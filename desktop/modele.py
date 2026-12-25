# SPDX-License-Identifier: AGPL-3.0-or-later
"""Baza modeli: epson_print_conf (dokładniejsza, z przelicznikiem na procenty)
uzupełniona o modele z reinkpy (epson.toml). Dane z epson_print_conf mają pierwszeństwo."""
import re
import sys
import tomllib
from pathlib import Path

SILNIK = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "silnik"
if str(SILNIK) not in sys.path:
    sys.path.insert(0, str(SILNIK))

from epson_print_conf import EpsonPrinter  # noqa: E402

LICZNIKI = ("main_waste", "borderless_waste", "first_waste", "second_waste", "third_waste")


def _komorki(parm):
    """Adresy i wartości, które zapisuje zerowanie (tak samo jak silnik)."""
    if parm.get("raw_waste_reset"):
        return dict(parm["raw_waste_reset"])
    out = {}
    for nazwa in ("main_waste", "borderless_waste"):
        for a in parm.get(nazwa, {}).get("oids", []):
            out[a] = 0
    return out


def _wczytaj():
    baza = {}
    p = EpsonPrinter()  # rozwija "alias" i "same-as"
    for nazwa in p.valid_printers:
        baza[nazwa] = {"zrodlo": "epson_print_conf", "parm": p.PRINTER_CONFIG[nazwa], "szacunek": False}

    with open(SILNIK / "epson.toml", "rb") as f:
        grupy = tomllib.load(f)["EPSON"]
    for g in grupy:
        nazwy = g.get("models") or []
        if "rkey" not in g or not nazwy:
            continue
        parm = {"read_key": [g["rkey"] & 0xFF, g["rkey"] >> 8]}
        if g.get("wkey1"):
            parm["write_key"] = g["wkey1"].encode("latin-1")
        elif g.get("wkey"):
            parm["write_key"] = bytes(0 if b == 0 else b - 1 for b in g["wkey"].encode("latin-1"))
        reset, pary = {}, []
        for m in g.get("mem", []):
            if "waste counter" not in m.get("desc", "").lower():
                continue
            adr = m["addr"]
            wart = m.get("reset") or [0] * len(adr)
            if not isinstance(wart, list) or len(wart) != len(adr) or "min" in m:
                reset = {}  # opis, którego nie rozumiemy na pewno: model zostaje bez zerowania
                break
            reset.update(zip(adr, wart))
            if "reset" not in m and len(adr) == 2:
                pary.append(list(adr))
        if reset:
            parm["raw_waste_reset"] = reset
        # Procenty: tylko gdy wszystkie dokładnie opisane modele z tej samej
        # grupy zgadzają się co do przelicznika. Wynik oznaczamy jako szacunek.
        znane = [baza[n]["parm"] for n in nazwy if n in baza and baza[n]["zrodlo"] == "epson_print_conf"]
        szac = {}
        for licz in LICZNIKI:
            opisy = [z[licz] for z in znane if licz in z]
            if opisy and all(o == opisy[0] for o in opisy) and all(a in reset for a in opisy[0]["oids"]):
                szac[licz] = opisy[0]
        parm.update(szac)
        for n in nazwy:
            if n not in baza:
                baza[n] = {"zrodlo": "reinkpy", "parm": parm, "szacunek": bool(szac), "pary": pary}
    return baza


BAZA = _wczytaj()


def komorki(model):
    return _komorki(BAZA[model]["parm"])


def mozna_zerowac(model):
    p = BAZA.get(model, {}).get("parm", {})
    return bool(p.get("write_key") and _komorki(p)) and not p.get("waste_reset_commit_error")


def _norm(s):
    s = re.sub(r"(?i)\b(seiko|epson|series|serie|printer)\b", " ", s or "")
    return re.sub(r"[^A-Z0-9]", "", s.upper())


_INDEKS = {}
for _n in sorted(BAZA):
    _INDEKS.setdefault(_norm(_n), _n)


def rozpoznaj(tekst):
    """Dokładne dopasowanie nazwy podanej przez drukarkę. Bez zgadywania po podobieństwie."""
    return _INDEKS.get(_norm(tekst)) if _norm(tekst) else None


def lista():
    klucz = lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)]
    return [{"n": n, "z": int(mozna_zerowac(n))} for n in sorted(BAZA, key=lambda n: [str(type(x)) + str(x).zfill(6) for x in klucz(n)])]
