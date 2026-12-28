# SPDX-License-Identifier: AGPL-3.0-or-later
"""Buduje desktop/silnik/liczniki.json z database.json projektu Epson-Waste-Reset (Apache-2.0).
Użycie: python narzedzia/liczniki.py ścieżka/database.json

Bierzemy wzory liczników z limitami, adresy dziennika błędów, statystyk i identyfikatora głowicy oraz poziomy czyszczenia."""
import json
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
CEL = R / "desktop" / "silnik" / "liczniki.json"
STATY = ("total_print_page_counter", "total_print_page_counter_blank", "total_print_page_counter_duplex", "total_print_pass_counter",
         "total_scan_counter", "total_scan_counter_adf", "manual_cleaning_counter", "timer_cleaning_counter",
         "power_cleaning_counter", "maintenance_box_replacement_counter", "abnormal_power_off_counter")


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"(?i)^epson\s+|\bseries\b|stylus|expression|workforce", "", s).upper())


def bajty(lista):
    out = []
    for b in lista:
        if isinstance(b, int):
            out.append([b, 255, 1 << 8 * sum(isinstance(x, int) for x in lista[:len(out)])])
        else:
            out.append([b["addr"], b.get("mask", 255), b.get("weight", 1)])
    return out


def poziomy(c):
    """Bajt polecenia dla poziomu. Sprawdzone są tylko jednobajtowe, a 0xFF znaczy „nie wiadomo, co zrobi”."""
    out = {b: c["clean"][a] for a, b in (("gentle", "delikatne"), ("medium", "srednie"), ("strong", "silne")) if a in c.get("clean", {})}
    if "normal" in c.get("charge", {}):
        out["ladowanie"] = c["charge"]["normal"]
    return {k: v[0] for k, v in out.items() if len(v) == 1 and v[0] != 255}


def main(plik):
    if CEL.exists():
        CEL.unlink()
    sys.path.insert(0, str(R / "desktop"))
    import modele
    d = json.loads(Path(plik).read_text("utf-8"))
    nasze, grupy, nr, m = {}, [], {}, {}
    for n in modele.BAZA:
        nasze.setdefault(norm(n), []).append(n)
    for n, v in d["models"].items():
        s = {**d["specs"].get(v.get("spec"), {}), **v}
        for u in nasze.get(norm(n), []):
            p = modele.BAZA[u]["parm"]
            if not p["read_key"] or s["rkey"] != p["read_key"][0] | p["read_key"][1] << 8:
                continue
            opisy = [x for g in s.get("pad_groups", []) for x in g.get("counters", []) if x.get("max")]
            licz = sorted((x.get("slot", i), bajty(x["bytes"]), x["max"]) for i, x in enumerate(opisy))
            komorki = set(modele.komorki(u))
            if any(b[0] not in komorki for _s, x, _m in licz for b in x):
                licz = []
            # Gdy dokładna baza ma dla tych samych bajtów inny limit, wierzymy jej.
            for s_, x, mx in licz:
                for k in modele.LICZNIKI:
                    if k in p and p[k]["oids"][:2] == [b[0] for b in x][:2] and abs(p[k]["divider"] * 100 / mx - 1) > .03:
                        licz = []
            g = {"l": [[s_, x, mx] for s_, x, mx in licz],
                 "f": [[f["kind"], f["slot"], f["addresses"]] for f in s.get("fatal", [])],
                 "s": {x["key"]: x["addresses"] for x in s.get("report", []) if x["key"] in STATY},
                 "c": poziomy(s.get("cleaning") or {}), "h": (s.get("identity") or {}).get("head_id", [])}
            g = {k: w for k, w in g.items() if w}
            if g:
                t = json.dumps(g, sort_keys=True)
                if t not in nr:
                    nr[t] = len(grupy)
                    grupy.append(g)
                m[u] = nr[t]
    # Bliźniaki, których tamta baza nie wymienia: te same klucze, komórki i limity co u modeli ze wzorem.
    opis = lambda u: json.dumps([modele.BAZA[u]["parm"]["read_key"], [modele.BAZA[u]["parm"].get(k) for k in modele.LICZNIKI]])
    wzory = {}
    for u, i in m.items():
        if set(grupy[i]) - {"c", "h"}:
            wzory.setdefault(opis(u), set()).add(json.dumps(grupy[i].get("l")))
    for u, w in modele.BAZA.items():
        jeden = wzory.get(opis(u), set())
        if u not in m and "main_waste" in w["parm"] and len(jeden) == 1 and jeden != {"null"}:
            t = json.dumps({"l": json.loads(next(iter(jeden)))}, sort_keys=True)
            if t not in nr:
                nr[t] = len(grupy)
                grupy.append(json.loads(t))
            m[u] = nr[t]
    CEL.write_text(json.dumps({"grupy": grupy, "modele": dict(sorted(m.items()))}, separators=(",", ":"), ensure_ascii=False), "utf-8")
    print(len(m), "modeli,", len(grupy), "grup,", CEL.stat().st_size, "B")


if __name__ == "__main__":
    main(sys.argv[1])
