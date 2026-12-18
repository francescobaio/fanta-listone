"""Draws docs/tutorial.gif: the five steps from download to answer, as short animated cards.

Usage: python tools/make_tutorial.py docs/tutorial.gif [--lang it]   (needs Pillow and the macOS Arial fonts)

The cards are our own drawings, not screenshots of Claude: they show where to click in words, so they
stay right when the app's look changes. The answer on the last card is the README's fictional example.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 960, 540
BG, CARD, TEXT, MUTED, LINE = (244, 246, 250), (255, 255, 255), (26, 35, 64), (107, 117, 145), (230, 234, 242)
BLUE, ORANGE, GREEN = (31, 95, 224), (217, 119, 87), (26, 143, 85)
FONTS = Path("/System/Library/Fonts/Supplemental")
ROOT = Path(__file__).resolve().parents[1]

TEXTS = {
    "en": {
        "title": "fanta-listone in five steps",
        "steps": [
            ("Download the skill", ["Latest release on GitHub:", "fanta-listone.zip", "Don't unzip it."]),
            ("Turn on code execution", ["Settings", "Capabilities", "Code execution and file creation"]),
            ("Upload the skill", ["Customize", "Skills", "+", "Create skill", "Upload a skill"]),
            ("Send your squad", ["A screenshot of your market page, then:", "Mercato aperto, ho 3 cambi: cosa faccio?"]),
            ("Get a checked answer", []),
        ],
        "done": "Done. Ask again close to the deadline: lineups change until the last hours.",
        "example": "Example answer, fictional players",
    },
    "it": {
        "title": "fanta-listone in cinque passi",
        "steps": [
            ("Scarica la skill", ["Ultima release su GitHub:", "fanta-listone.zip", "Non decomprimerlo."]),
            ("Attiva l'esecuzione del codice", ["Impostazioni", "Funzionalità", "Esecuzione codice e creazione file"]),
            ("Carica la skill", ["Personalizza", "Skill", "+", "Crea skill", "Carica una skill"]),
            ("Manda la tua rosa", ["Uno screenshot della pagina mercato, poi:", "Mercato aperto, ho 3 cambi: cosa faccio?"]),
            ("Ricevi una risposta verificata", []),
        ],
        "done": "Fatto. Richiedi la formazione vicino alla scadenza: le probabili cambiano fino all'ultimo.",
        "example": "Risposta di esempio, giocatori inventati",
    },
}

ANSWER = [
    ("MATCHDAY 17 · market closes Fri 18:15", TEXT),
    ("PLAN A (recommended) - credits: 7 -> 3", TEXT),
    ("1. Out Fwd Victor (FAR, 8) -> In Fwd Zulu (BOR, 12)  [-4]", TEXT),
    ("   Verified: available, sure starter, 2 sources (18/12, 17/12)", GREEN),
    ("   Why: takes the penalties, fantamedia 7.9 vs 6.1", MUTED),
    ("Checked: squad 3-8-8-6, final credits 3", GREEN),
    ("LINEUP 3-4-3 · Captain Mid Lima · Vice Fwd Tango", TEXT),
    ("Not verified: Mid Oscar's fitness (last update Wednesday)", ORANGE),
]


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def base(texts, step):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    icon = Image.open(ROOT / "docs" / "icon.png").convert("RGBA").resize((40, 40), Image.LANCZOS)
    img.paste(icon, (40, 30), icon)
    d.text((92, 38), texts["title"], font=font("Arial Bold.ttf", 24), fill=TEXT)
    for i in range(5):                                   # progress dots
        x = W - 40 - (4 - i) * 26
        d.ellipse((x - 7, 45, x + 7, 59), fill=ORANGE if i <= step else LINE)
    d.rounded_rectangle((40, 100, W - 40, H - 40), radius=22, fill=CARD)
    title = texts["steps"][step][0]
    d.ellipse((76, 132, 124, 180), fill=BLUE)
    d.text((100, 156), str(step + 1), font=font("Arial Bold.ttf", 26), fill="white", anchor="mm")
    d.text((144, 140), title, font=font("Arial Bold.ttf", 32), fill=TEXT)
    return img, d


def chips(d, labels, shown, y=250):
    """A click path: chips joined by arrows, the first `shown` of them visible, the last one in orange."""
    x = 80
    f = font("Arial.ttf", 22)
    for i, label in enumerate(labels[:shown]):
        w = d.textlength(label, font=f) + 36
        if x + w > W - 80:
            x, y = 80, y + 70
        last = i == len(labels) - 1
        d.rounded_rectangle((x, y, x + w, y + 48), radius=24, fill=ORANGE if last else BG,
                            outline=None if last else LINE, width=2)
        d.text((x + w / 2, y + 24), label, font=f, fill="white" if last else TEXT, anchor="mm")
        x += w
        if i < shown - 1 and i < len(labels) - 1:
            d.text((x + 16, y + 24), "›", font=font("Arial Bold.ttf", 28), fill=MUTED, anchor="mm")
            x += 32


def frames(lang):
    t = TEXTS[lang]
    out = []                                             # (image, milliseconds)

    lines = t["steps"][0][1]
    for show_zip in (False, True):
        img, d = base(t, 0)
        d.text((80, 230), lines[0], font=font("Arial.ttf", 24), fill=MUTED)
        if show_zip:
            d.rounded_rectangle((80, 280, 420, 350), radius=14, fill=BG, outline=LINE, width=2)
            d.rectangle((100, 296, 136, 334), fill=BLUE)
            d.text((118, 315), "ZIP", font=font("Arial Bold.ttf", 12), fill="white", anchor="mm")
            d.text((156, 302), lines[1], font=font("Arial Bold.ttf", 24), fill=TEXT)
            d.text((80, 380), lines[2], font=font("Arial.ttf", 22), fill=ORANGE)
        out.append((img, 900 if not show_zip else 2200))

    path = t["steps"][1][1]
    for shown in range(1, len(path) + 1):
        img, d = base(t, 1)
        chips(d, path, shown)
        out.append((img, 700))
    for on in (False, True):
        img, d = base(t, 1)
        chips(d, path, len(path))
        x, y = 80, 360
        d.rounded_rectangle((x, y, x + 84, y + 44), radius=22, fill=GREEN if on else LINE)
        knob = x + 62 if on else x + 22
        d.ellipse((knob - 18, y + 4, knob + 18, y + 40), fill="white")
        d.text((x + 104, y + 22), "ON" if on else "OFF", font=font("Arial Bold.ttf", 22),
               fill=GREEN if on else MUTED, anchor="lm")
        out.append((img, 700 if not on else 1800))

    path = t["steps"][2][1]
    for shown in range(1, len(path) + 1):
        img, d = base(t, 2)
        chips(d, path, shown)
        out.append((img, 650 if shown < len(path) else 2000))

    intro, message = t["steps"][3][1]
    for stage in range(3):
        img, d = base(t, 3)
        d.text((80, 220), intro, font=font("Arial.ttf", 22), fill=MUTED)
        if stage >= 1:                                   # a squad screenshot, drawn as rows
            d.rounded_rectangle((80, 270, 300, 470), radius=12, fill=BG, outline=LINE, width=2)
            for i, color in enumerate([(233, 162, 59), (47, 158, 100), (47, 158, 100), (58, 123, 213),
                                       (58, 123, 213), (217, 83, 79), (217, 83, 79)]):
                yy = 288 + i * 25
                d.ellipse((96, yy, 112, yy + 16), fill=color)
                d.rounded_rectangle((122, yy + 4, 240 - (i % 3) * 20, yy + 12), radius=4, fill=LINE)
                d.rounded_rectangle((258, yy + 4, 284, yy + 12), radius=4, fill=LINE)
        if stage >= 2:                                   # the message bubble
            f = font("Arial.ttf", 22)
            w = d.textlength(message, font=f) + 40
            x0 = min(W - 80 - w, 330)
            d.rounded_rectangle((x0, 300, x0 + w, 356), radius=24, fill=BLUE)
            d.text((x0 + 20, 328), message, font=f, fill="white", anchor="lm")
        out.append((img, [900, 900, 2400][stage]))

    for shown in range(1, len(ANSWER) + 1):
        img, d = base(t, 4)
        d.rounded_rectangle((80, 200, W - 80, 462), radius=14, fill=BG)
        d.text((W - 80, 474), t["example"], font=font("Arial.ttf", 15), fill=MUTED, anchor="ra")
        for i, (line, color) in enumerate(ANSWER[:shown]):
            d.text((100, 216 + i * 30), line, font=font("Courier New.ttf", 19), fill=color)
        out.append((img, 450 if shown < len(ANSWER) else 2600))

    img, d = base(t, 4)
    d.ellipse((W / 2 - 50, 250, W / 2 + 50, 350), fill=GREEN)
    d.line([(W / 2 - 24, 302), (W / 2 - 6, 320), (W / 2 + 26, 284)], fill="white", width=12, joint="curve")
    d.text((W / 2, 400), t["done"], font=font("Arial.ttf", 21), fill=TEXT, anchor="mm")
    out.append((img, 3000))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--lang", choices=sorted(TEXTS), default="en")
    args = ap.parse_args()
    shots = frames(args.lang)
    images = [img.convert("P", palette=Image.ADAPTIVE, colors=64) for img, _ in shots]
    images[0].save(args.out, save_all=True, append_images=images[1:], duration=[ms for _, ms in shots],
                   loop=0, optimize=True, disposal=2)
    print(f"Written {args.out}: {len(images)} frames, {sum(ms for _, ms in shots) / 1000:.0f} s")


if __name__ == "__main__":
    main()
