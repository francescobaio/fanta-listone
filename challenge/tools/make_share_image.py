#!/usr/bin/env python3
"""Draws challenge/public/share.png, the 1200x630 preview WhatsApp and other apps show for the link.

Usage: python challenge/tools/make_share_image.py   (needs Pillow and the macOS Supplemental fonts)
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = Path("/System/Library/Fonts/Supplemental")
W, H, K = 1200, 630, 2                       # K: supersampling
BG, TEXT, MUTED, ORANGE = (244, 246, 250), (26, 35, 64), (107, 117, 145), (217, 119, 87)


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size * K)


def main():
    img = Image.new("RGB", (W * K, H * K), BG)
    draw = ImageDraw.Draw(img)
    icon = Image.open(ROOT / "public" / "icon.png").convert("RGBA").resize((150 * K, 150 * K), Image.LANCZOS)
    img.paste(icon, (90 * K, 110 * K), icon)
    draw.text((90 * K, 300 * K), "Can you beat Claude?", font=font("Arial Bold.ttf", 76), fill=TEXT)
    draw.text((90 * K, 405 * K), "Claude ha già fatto i suoi 3 cambi al fanta.", font=font("Arial.ttf", 38), fill=MUTED)
    draw.text((90 * K, 455 * K), "Fai i tuoi e sfidalo.", font=font("Arial.ttf", 38), fill=MUTED)
    draw.rounded_rectangle((90 * K, 535 * K, 330 * K, 540 * K), radius=3 * K, fill=ORANGE)
    out = ROOT / "public" / "share.png"
    img.resize((W, H), Image.LANCZOS).save(out, optimize=True)
    print(f"Written {out}")


if __name__ == "__main__":
    main()
