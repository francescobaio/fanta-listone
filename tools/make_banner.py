"""Draws docs/banner.png: a landscape pitch in league blue, the icon, the name and three chips.

Usage: python tools/make_banner.py docs/banner.png   (needs Pillow and the macOS Arial fonts)
"""
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_icon

K = 2                                   # supersampling
W, H = 1280, 400
LEFT, RIGHT = (18, 72, 214), (0, 178, 255)
LINE = (255, 255, 255, 60)              # faint pitch lines
WHITE = (255, 255, 255, 255)
NAVY = (10, 28, 82, 255)
ORANGE = (217, 119, 87, 255)
FONTS = Path("/System/Library/Fonts/Supplemental")


def s(v):
    return int(v * K)


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), s(size))


def background():
    small = Image.new("RGB", (256, 80))
    px = small.load()
    for y in range(80):
        for x in range(256):
            t = x / 255 * 0.85 + y / 79 * 0.15
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(LEFT, RIGHT))
    return small.resize((s(W), s(H)), Image.BICUBIC).convert("RGBA")


def pitch(img):
    """A full landscape pitch, drawn faintly so the text stays readable."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w = s(4)
    x0, y0, x1, y1 = s(40), s(36), s(W - 40), s(H - 36)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.rectangle([x0, y0, x1, y1], outline=LINE, width=w)
    d.line([(cx, y0), (cx, y1)], fill=LINE, width=w)
    r = s(70)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=LINE, width=w)
    for x, sign in ((x0, 1), (x1, -1)):
        box = [x, cy - s(120), x + sign * s(150), cy + s(120)]
        d.rectangle([min(box[0], box[2]), box[1], max(box[0], box[2]), box[3]], outline=LINE, width=w)
        box = [x, cy - s(55), x + sign * s(55), cy + s(55)]
        d.rectangle([min(box[0], box[2]), box[1], max(box[0], box[2]), box[3]], outline=LINE, width=w)
    return Image.alpha_composite(img, layer)


def chip(d, x, y, text, fill, ink):
    f = font("Arial Bold.ttf", 22)
    tw = d.textlength(text, font=f)
    pad, h = s(18), s(44)
    d.rounded_rectangle([x, y, x + tw + 2 * pad, y + h], radius=h // 2, fill=fill)
    d.text((x + pad, y + h / 2), text, font=f, fill=ink, anchor="lm")
    return x + tw + 2 * pad + s(12)


def main(path):
    img = pitch(background())
    with tempfile.TemporaryDirectory() as tmp:
        icon_path = Path(tmp) / "icon.png"
        make_icon.main(str(icon_path))
        icon = Image.open(icon_path).convert("RGBA").resize((s(250), s(250)), Image.LANCZOS)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([s(116), s(88), s(366), s(338)], radius=s(54), fill=(5, 20, 70, 150))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(s(14))))
    img.alpha_composite(icon, (s(110), s(75)))

    d = ImageDraw.Draw(img)
    tx = s(410)
    d.text((tx, s(150)), "fanta-listone", font=font("Arial Black.ttf", 78), fill=WHITE, anchor="ls")
    d.text((tx, s(205)), "Your fantacalcio assistant coach, powered by Claude.",
           font=font("Arial Bold.ttf", 30), fill=WHITE, anchor="ls")
    d.text((tx, s(245)), "Fresh news. Checked numbers. No player it has not verified.",
           font=font("Arial.ttf", 24), fill=(235, 243, 255, 255), anchor="ls")
    x = tx
    for text, fill, ink in (("TRANSFERS", WHITE, NAVY), ("LINEUP", WHITE, NAVY), ("CAPTAIN", ORANGE, WHITE)):
        x = chip(d, x, s(278), text, fill, ink)

    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1], radius=s(28), fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    out.resize((W, H), Image.LANCZOS).save(path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/banner.png")
