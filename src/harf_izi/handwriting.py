"""Sentetik "defter fotoğrafı" üretimi: metni el yazısına benzeyen bir fontla çizgili kâğıda basar.

Gerçek çocuk fotoğrafı olmadan okuma modülünü sınamak için kullanılır. Doğru metin bilindiği
için okuma hatası (CER) ve modelin çocuk hatalarını düzeltip düzeltmediği ölçülebilir.
Fontlar sistemden okunur, repoya eklenmez.
"""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

WINDOWS_FONTS = Path("C:/Windows/Fonts")
HANDWRITING_FONTS = ("Inkfree.ttf", "segoepr.ttf", "comic.ttf")


def available_fonts() -> list[Path]:
    return [WINDOWS_FONTS / f for f in HANDWRITING_FONTS if (WINDOWS_FONTS / f).exists()]


def _wrap(text: str, font: ImageFont.FreeTypeFont, width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    lines, cur = [], ""
    for word in text.split(" "):
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def render_notebook(text: str, font_path: Path, rng: random.Random, width: int = 1400) -> Image.Image:
    font = ImageFont.truetype(str(font_path), size=rng.randint(40, 48))
    line_h = 80
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    lines = _wrap(text, font, width - 160, probe)
    height = 120 + line_h * len(lines) + 60

    img = Image.new("RGB", (width, height), (250, 248, 240))
    draw = ImageDraw.Draw(img)
    for k in range(len(lines) + 2):  # defter çizgileri
        y = 120 + k * line_h
        draw.line([(40, y), (width - 40, y)], fill=(170, 195, 225), width=2)
    draw.line([(110, 0), (110, height)], fill=(230, 150, 150), width=2)  # kenar çizgisi

    ink = (rng.randint(20, 50), rng.randint(20, 50), rng.randint(60, 110))
    for k, line in enumerate(lines):
        x = 130 + rng.randint(-6, 6)
        y = 120 + k * line_h - font.size - rng.randint(4, 10)
        draw.text((x, y), line, font=font, fill=ink)

    img = img.rotate(rng.uniform(-2.0, 2.0), expand=True, fillcolor=(235, 233, 225))
    return img.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 0.9)))
