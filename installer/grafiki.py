"""Robi .ico, klatki instalatora i logo okna z art/ikona.png i art/ikona-anim.webp. Podmień te dwa pliki i uruchom ponownie."""
from pathlib import Path
from PIL import Image, ImageSequence
R = Path(__file__).resolve().parent.parent
ikona = Image.open(R / "art/ikona.png").convert("RGBA")
ikona.resize((256, 256), Image.LANCZOS).save(R / "installer/program.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
ikona.resize((192, 192), Image.LANCZOS).save(R / "web/img/logo.png")
(R / "web/img/anim.webp").write_bytes((R / "art/ikona-anim.webp").read_bytes())
klatki = [k.convert("RGBA") for k in ImageSequence.Iterator(Image.open(R / "art/ikona-anim.webp"))]
def tlo(w, h):
    t = Image.new("RGB", (1, h))
    for y in range(h):
        t.putpixel((0, y), tuple(round(a + (b - a) * y / h) for a, b in zip((250, 251, 253), (214, 224, 240))))
    return t.resize((w, h))
def ekran(k):
    t = tlo(328, 628); k = k.resize((264, 264), Image.LANCZOS); t.paste(k, (32, 170), k); return t
ekran(ikona).save(R / "installer/welcome.bmp")
for i in range(4):
    ekran(klatki[round(i * (len(klatki) - 1) / 3)]).save(R / f"installer/welcome-{i + 1}.bmp")
n = Image.new("RGB", (300, 114), "white"); m = ikona.resize((100, 100), Image.LANCZOS); n.paste(m, (193, 7), m); n.save(R / "installer/header.bmp")
