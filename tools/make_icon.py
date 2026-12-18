"""Draws docs/icon.png: a white pitch on a fantasy-league blue, with a Claude-orange spark on the centre spot.

Usage: python tools/make_icon.py docs/icon.png   (needs Pillow)
"""
import math
import sys

from PIL import Image, ImageDraw

K = 4                                   # supersampling for smooth edges
SIZE = 1024
N = SIZE * K
TOP_LEFT, BOTTOM_RIGHT = (18, 72, 214), (0, 178, 255)   # league blue gradient
WHITE = (255, 255, 255, 255)
ORANGE = (217, 119, 87, 255)            # Claude orange
NAVY = (10, 28, 82, 255)


def s(v):
    return int(v * K)


def gradient():
    """Diagonal blue gradient inside a rounded square."""
    small = Image.new("RGB", (256, 256))
    px = small.load()
    for y in range(256):
        for x in range(256):
            t = (x + y) / 510
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(TOP_LEFT, BOTTOM_RIGHT))
    bg = small.resize((N, N), Image.BICUBIC).convert("RGBA")
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, N - 1, N - 1], radius=s(220), fill=255)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    return out


def spark(draw, cx, cy, rays=11, long=122, short=96, width=40):
    """A Claude-like burst: thick rays with round ends, slightly uneven in length and angle."""
    jitter = [0.0, 0.06, -0.04, 0.05, -0.06, 0.03, -0.02, 0.06, -0.05, 0.02, -0.03]
    for i in range(rays):
        a = 2 * math.pi * i / rays - math.pi / 2 + jitter[i % len(jitter)]
        length = long if i % 2 == 0 else short
        tip = (cx + math.cos(a) * s(length), cy + math.sin(a) * s(length))
        draw.line([(cx, cy), tip], fill=ORANGE, width=s(width))
        r = s(width) / 2
        draw.ellipse([tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r], fill=ORANGE)
    r = s(width) * 1.1
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ORANGE)


def main(path):
    img = gradient()
    d = ImageDraw.Draw(img)
    w = s(34)
    # Pitch: outline, halfway line, penalty and goal areas
    d.rectangle([s(262), s(130), s(762), s(894)], outline=WHITE, width=w)
    d.rectangle([s(262), s(495), s(762), s(529)], fill=WHITE)
    d.rectangle([s(387), s(130), s(637), s(262)], outline=WHITE, width=w)
    d.rectangle([s(387), s(762), s(637), s(894)], outline=WHITE, width=w)
    # Centre circle with a dark field, so the spark reads at small sizes
    r = s(196)
    c = s(512)
    d.ellipse([c - r, c - r, c + r, c + r], fill=NAVY, outline=WHITE, width=w)
    spark(d, c, c)
    img.resize((SIZE, SIZE), Image.LANCZOS).save(path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/icon.png")
