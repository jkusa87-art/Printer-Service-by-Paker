# SPDX-License-Identifier: AGPL-3.0-or-later
"""Baza modeli: epson_print_conf (dokładniejsza, z przelicznikiem na procenty)
uzupełniona o modele z reinkpy (epson.toml) oraz wzory liczników,
dziennik błędów i statystyki z Epson-Waste-Reset (liczniki.json). Dane z epson_print_conf mają pierwszeństwo."""
import json
import re
import sys
import tomllib
from pathlib import Path

SILNIK = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "silnik"
if str(SILNIK) not in sys.path:
    sys.path.insert(0, str(SILNIK))

from epson_print_conf import EpsonPrinter  # noqa: E402

# Krok kończący zerowanie: kasuje bit 0 pod adresem 0x100. Bez niego część drukarek
# (sprawdzone przez autora epson_print_conf na ET-2814) mimo zer nadal zgłasza pełne poduszki.
KONIEC = {0x100: 0xFE}
# Modele spoza rodziny ET-2810, którym ten sam krok przypisuje Epson-Waste-Reset.
KONIEC_MODELE = ("ET-2850", "L4260", "L4268", "Workforce ST-C2100")
# Limity zmierzone na prawdziwych drukarkach (projekt epson-reset): adresy i wartość 100%.
ZMIERZONE = {"L1800": ([28, 29], 12480), "ET-2870": ([48, 49], 6346),
             **{f"ET-282{i}": ([48, 49], 6346) for i in (0, 1, 2, 3, 4, 5, 6, 8)}}

# Proste Epsony bez klucza: pamięć dostępna tylko w trybie JIG przez USB (jig.py). Limity zna Epson-Waste-Reset dla tych 14.
JIG_ZMIERZONE = {f"{a}{b}" for a, b in (("NX", 110), ("NX", 115), ("SX", 110), ("SX", 115), ("SX", 117), ("SX", 119), *(("TX", x) for x in (110, 111, 112, 113, 114, 115, 117, 119)))}
JIG_WZORY = [[0, [[532, 255, 1], [533, 255, 256]], 7300], [1, [[534, 255, 1], [535, 255, 256]], 38900]]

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
        reset, pary, plyta = {}, [], False
        for m in g.get("mem", []):
            if "waste counter" not in m.get("desc", "").lower():
                continue
            adr = m["addr"]
            wart = m.get("reset") or [0] * len(adr)
            # "min" to najmniejsza dozwolona wartość licznika. Bierzemy model tylko wtedy, gdy podane
            # bajty zapisują dokładnie tę liczbę; inaczej zostaje bez zerowania.
            zgodne = "min" not in m or (isinstance(m.get("reset"), list) and len(adr) == 2 and
                                        m["min"] in (wart[0] | wart[1] << 8, wart[0] << 8 | wart[1]))
            if not isinstance(wart, list) or len(wart) != len(adr) or not zgodne:
                reset = {}
                break
            reset.update(zip(adr, wart))
            if "reset" not in m and len(adr) == 2:
                pary.append(list(adr))
        if not reset and not any("waste counter" in m.get("desc", "").lower() for m in g.get("mem", [])):
            # Modele, w których baza zna tylko licznik płyty (druk bez marginesów).
            for m in g.get("mem", []):
                w = m.get("reset") or [0] * len(m["addr"])
                if "platen" in m.get("desc", "").lower() and "min" not in m and isinstance(w, list) and len(w) == len(m["addr"]):
                    reset.update(zip(m["addr"], w))
            plyta = bool(reset)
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
        opisy = [z.get("stats") for z in znane]
        if opisy and opisy[0] and all(o == opisy[0] for o in opisy):
            parm["stats"] = opisy[0]
        for n in nazwy:
            if n not in baza:
                baza[n] = {"zrodlo": "reinkpy", "parm": parm, "szacunek": bool(szac), "pary": pary, "plyta": plyta}
    # Dopiero teraz modele bez klucza: jeśli nazwa ma już wpis z kluczem, klucz ma pierwszeństwo.
    for g in grupy:
        pary = [m["addr"] for m in g.get("mem", []) if m.get("desc", "").lower().startswith("waste counter")]
        if "rkey" in g or [532, 533] not in pary or [534, 535] not in pary:
            continue
        for n in [*g.get("models", []), *(["NX120"] if "TXNX120" in g.get("models", []) else [])]:
            baza.setdefault(n, {"zrodlo": "reinkpy", "szacunek": False, "pary": [p for p in pary if len(p) == 2],
                                "wzory": JIG_WZORY if n in JIG_ZMIERZONE else [],
                                "parm": {"read_key": [], "jig": True, "raw_waste_reset": {a: 0 for p in pary for a in p}}})
    # Epson-Waste-Reset opisuje te pary jednym wpisem (np. „WorkForce 320/325”).
    for n in (320, 520, 610, 620, 630):
        if f"WorkForce {n}" in baza:
            baza.setdefault(f"WorkForce {n + 5}", dict(baza[f"WorkForce {n}"]))
    # EP-M476T: sprawdzony od początku do końca na prawdziwej drukarce (projekt padzero).
    wzor = baza["ET-4800"]["parm"]
    baza.setdefault("EP-M476T", {"zrodlo": "padzero", "parm": {k: v for k, v in wzor.items() if k != "stats"}, "szacunek": False})

    rodzina = baza["ET-2810"]["parm"]
    for n, w in baza.items():
        p = w["parm"]
        ta_sama = p["read_key"] == rodzina["read_key"] and _komorki(p) == _komorki(rodzina)
        if (ta_sama or n in KONIEC_MODELE) and "waste_reset_commit" not in p:
            w["parm"] = {**p, "waste_reset_commit": dict(KONIEC)}
        if n in ZMIERZONE:
            adr, mx = ZMIERZONE[n]
            if "main_waste" not in p:
                w["parm"] = {**w["parm"], "main_waste": {"oids": adr, "divider": mx / 100}}
            w["zmierzone"] = "main_waste"
    plik = SILNIK / "liczniki.json"
    if plik.exists():
        d = json.loads(plik.read_text("utf-8"))
        for n, i in d["modele"].items():
            g = d["grupy"][i]
            baza[n].update(wzory=g.get("l", []), dziennik=g.get("f", []), statystyki=g.get("s", {}), poziomy=g.get("c", {}), glowica=g.get("h", []))
    return baza


def wartosc(wzor, bajty):
    """Licznik złożony z części bajtów: suma (bajt & maska, bez końcowych zer maski) * waga."""
    return sum((b & maska) // (maska & -maska) * waga for (_a, maska, waga), b in zip(wzor, bajty))


BAZA = _wczytaj()


def komorki(model):
    return _komorki(BAZA[model]["parm"])


def mozna_zerowac(model):
    p = BAZA.get(model, {}).get("parm", {})
    return bool((p.get("write_key") or p.get("jig")) and _komorki(p)) and not p.get("waste_reset_commit_error")


def _norm(s):
    s = re.sub(r"(?i)\b(seiko|epson|series|serie|printer)\b", " ", s or "")
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def _krotko(s):
    """Bez nazw serii: „Stylus Photo R280” to w bazie „R280”."""
    return _norm(re.sub(r"(?i)\b(stylus|photo|color|office|workforce|expression|home|premium|ecotank)\b", " ", s or ""))


_INDEKS, _KROTKIE = {}, {}
for _n in sorted(BAZA):
    _INDEKS.setdefault(_norm(_n), _n)
    _KROTKIE.setdefault(_krotko(_n), []).append(_n)


def _zgodne(nazwy):
    """Jedna nazwa z kilku, ale tylko gdy wszystkie mają te same klucze i komórki."""
    if not nazwy:
        return None
    opis = lambda n: (BAZA[n]["parm"]["read_key"], BAZA[n]["parm"].get("write_key"), _komorki(BAZA[n]["parm"]),
                      BAZA[n]["parm"].get("waste_reset_commit"))
    return nazwy[0] if all(opis(n) == opis(nazwy[0]) for n in nazwy) else None


def _jeden(tekst):
    if _norm(tekst) in _INDEKS:
        return _INDEKS[_norm(tekst)]
    k = _krotko(tekst)
    return _zgodne(_KROTKIE.get(k, [])) if k else None


def rozpoznaj(tekst):
    """Model z nazwy podanej przez drukarkę. Bez zgadywania po podobieństwie."""
    if not _norm(tekst):
        return None
    m = _jeden(tekst)
    if m:
        return m
    # Nazwa zbiorcza, np. „XP-402 403 405 406 Series” albo „XP-212/213”.
    z = re.search(r"(?i)([A-Z]{1,3}-?)(\d{2,5}[A-Z]*)((?:[ /,]+(?:[A-Z]{1,3}-?)?\d{2,5}[A-Z]*)+)", tekst)
    if not z:
        return None
    numery = [z[2]] + re.findall(r"\d{2,5}[A-Z]*", z[3], re.I)
    znane = [_jeden(z[1] + x) for x in numery]
    return _zgodne([x for x in znane if x])


def lista():
    klucz = lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)]
    return [{"n": n, "z": int(mozna_zerowac(n))} for n in sorted(BAZA, key=lambda n: [str(type(x)) + str(x).zfill(6) for x in klucz(n)])]
