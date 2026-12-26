"""Składa źródła wersji Android w android/gen: silnik, biblioteki bez części binarnych, interfejs i ikona."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

A = Path(__file__).resolve().parent
R, G = A.parent, A / "gen"
shutil.rmtree(G, ignore_errors=True)
py = G / "python"
py.mkdir(parents=True)
# Te same wersje co na Windows; okno, pyusb i obrazki są tu niepotrzebne.
wymagane = [w for w in (R / "requirements.txt").read_text().split() if not re.match(r"(?i)pywebview|pyusb|pillow", w)]
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--no-compile", "--target", str(py), *wymagane,
                "pyasn1>=0.6", "hexdump2", "colorama"], check=True)
for f in [*py.rglob("*.so"), *py.rglob("*.pyd")]:
    f.unlink()
shutil.rmtree(py / "bin", ignore_errors=True)
shutil.rmtree(py / "_yaml", ignore_errors=True)
for f in (R / "desktop").glob("*.py"):
    if f.name != "main.py":
        shutil.copy(f, py)
for f in (R / "desktop" / "silnik").glob("*.py"):
    shutil.copy(f, py)
shutil.copytree(A / "python", py, dirs_exist_ok=True)
shutil.copytree(R / "web", G / "assets" / "web")
(G / "assets" / "silnik").mkdir()
for n in ("epson.toml", "canon.json", "liczniki.json"):
    shutil.copy(R / "desktop" / "silnik" / n, G / "assets" / "silnik")
(G / "res" / "drawable-nodpi").mkdir(parents=True)
shutil.copy(R / "web" / "img" / "logo.png", G / "res" / "drawable-nodpi" / "ikona.png")
