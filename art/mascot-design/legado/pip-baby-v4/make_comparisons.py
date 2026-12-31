#!/usr/bin/env python3
"""Monta las láminas comparativas: referencia vs V2 vs V3 vs V4."""

import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RENDERS = os.path.join(HERE, "renders", "v4")
REF = os.path.join(ROOT, "ejemplo.png")
V2 = os.path.join(
    ROOT,
    "art",
    "mascot-design",
    "pip-baby-v2",
    "renders",
    "v2",
    "pip_baby_blockout_front.png",
)
V3 = os.path.join(
    ROOT,
    "art",
    "mascot-design",
    "pip-baby-v3",
    "renders",
    "v3",
    "pip_baby_blockout_front.png",
)
V4 = os.path.join(RENDERS, "pip_v4_front.png")
V4_FACE = os.path.join(RENDERS, "pip_v4_face.png")
V2_FACE = V2
V3_FACE = os.path.join(
    ROOT,
    "art",
    "mascot-design",
    "pip-baby-v3",
    "renders",
    "v3",
    "pip_baby_blockout_three_quarter.png",
)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size, bold=True):
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except Exception:
        return ImageFont.load_default()


def fit(img, w, h):
    img = img.convert("RGB")
    r = min(w / img.width, h / img.height)
    nw, nh = int(img.width * r), int(img.height * r)
    img = img.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), (247, 244, 251))
    canvas.paste(img, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def build_full():
    W, H = 2400, 960
    margin, gap = 36, 24
    pw = (W - 2 * margin - 3 * gap) // 4
    ph = 790
    canvas = Image.new("RGB", (W, H), (247, 244, 251))
    d = ImageDraw.Draw(canvas)
    d.text(
        (margin, 22),
        "Pip — comparación visual: ejemplo.png · V2 · V3 · V4",
        font=font(40),
        fill=(42, 36, 66),
    )
    d.text(
        (margin, 72),
        "Referencia (arriba izq.) frente a las reconstrucciones; V4 es la versión integrada en la web.",
        font=font(22, bold=False),
        fill=(96, 92, 118),
    )
    panels = [
        (
            "REFERENCIA · ejemplo.png",
            "Pip sentada, atardecer / noche",
            Image.open(REF).crop((110, 95, 740, 905)),
        ),
        (
            "V2 · blockout chibi",
            "Cabeza esférica, orejas de perro, colores lavados",
            Image.open(V2),
        ),
        (
            "V3 · reconstrucción métrica",
            "Ratios correctos, pero anatomía/rostro no coinciden",
            Image.open(V3),
        ),
        (
            "V4 · reconstrucción artística",
            "Mofletes, hocico, párpados, orejas cóncavas, orbe y punto",
            Image.open(V4),
        ),
    ]
    y0 = 118
    for i, (title, sub, img) in enumerate(panels):
        x = margin + i * (pw + gap)
        d.text((x, y0), title, font=font(23), fill=(46, 38, 78))
        d.text((x, y0 + 30), sub, font=font(16, bold=False), fill=(105, 100, 125))
        panel = fit(img, pw, ph)
        canvas.paste(panel, (x, y0 + 58))
        d.rectangle(
            [x, y0 + 58, x + pw - 1, y0 + 58 + ph - 1], outline=(224, 218, 236), width=2
        )
    out = os.path.join(RENDERS, "comparison_ref_v2_v3_v4.png")
    canvas.save(out)
    print("saved", out)


def build_faces():
    W, H = 2160, 640
    margin, gap = 32, 20
    pw = (W - 2 * margin - 3 * gap) // 4
    ph = 420
    canvas = Image.new("RGB", (W, H), (247, 244, 251))
    d = ImageDraw.Draw(canvas)
    d.text(
        (margin, 20),
        "Primer plano del rostro: referencia · V2 · V3 · V4",
        font=font(36),
        fill=(42, 36, 66),
    )
    crops = [
        ("REFERENCIA", Image.open(REF).crop((235, 290, 665, 595))),
        ("V2", Image.open(V2_FACE).crop((250, 270, 750, 640))),
        ("V3", Image.open(V3_FACE).crop((180, 210, 780, 620))),
        ("V4", Image.open(V4_FACE).crop((60, 240, 940, 900))),
    ]
    y0 = 82
    for i, (title, img) in enumerate(crops):
        x = margin + i * (pw + gap)
        d.text((x, y0), title, font=font(23), fill=(46, 38, 78))
        panel = fit(img, pw, ph)
        canvas.paste(panel, (x, y0 + 36))
        d.rectangle(
            [x, y0 + 36, x + pw - 1, y0 + 36 + ph - 1], outline=(224, 218, 236), width=2
        )
    out = os.path.join(RENDERS, "comparison_faces_ref_v2_v3_v4.png")
    canvas.save(out)
    print("saved", out)


if __name__ == "__main__":
    build_full()
    build_faces()
