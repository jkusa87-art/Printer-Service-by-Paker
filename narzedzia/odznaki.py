"""Odznaki README (wersja i liczba pobrań) z danych wydań GitHuba. Shields.io nie widzi prywatnego repozytorium.
Użycie: python odznaki.py wydania.json folder"""
import json
import sys
from pathlib import Path


def pobrania(wydania):
    """Pobrania samego programu: sumy kontrolne pobiera też aktualizacja, więc się nie liczą."""
    return sum(a["download_count"] for w in wydania for a in w["assets"] if a["name"].endswith((".exe", ".apk")))


def odznaka(opis, wartosc, kolor):
    a, b = opis.upper(), str(wartosc).upper()
    sz = [round(len(x) * 8.6 + 24) for x in (a, b)]
    w = sum(sz)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="28" role="img" aria-label="{a}: {b}"><title>{a}: {b}</title>'
            f'<path fill="#555" d="M0 0h{sz[0]}v28H0z"/><path fill="{kolor}" d="M{sz[0]} 0h{sz[1]}v28H{sz[0]}z"/>'
            '<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="10">'
            f'<text x="{sz[0] / 2}" y="18" textLength="{sz[0] - 24}">{a}</text>'
            f'<text x="{sz[0] + sz[1] / 2}" y="18" font-weight="bold" textLength="{sz[1] - 24}">{b}</text></g></svg>\n')


if __name__ == "__main__":
    wydania = [w for w in json.loads(Path(sys.argv[1]).read_text("utf-8")) if not w["draft"]]
    cel = Path(sys.argv[2])
    cel.mkdir(parents=True, exist_ok=True)
    wersja, ile = max(wydania, key=lambda w: w["published_at"])["tag_name"], pobrania(wydania)
    for j, (p, l) in {"pl": ("pobierz", "pobrania"), "en": ("download", "downloads")}.items():
        (cel / f"wersja-{j}.svg").write_text(odznaka(p, wersja, "#f08a24"), "utf-8")
        (cel / f"pobrania-{j}.svg").write_text(odznaka(l, ile, "#4c1"), "utf-8")
    print(wersja, ile)
