#!/usr/bin/env python3
"""
Render the Google Play feature graphic (1024x500) from the master logo.

    python3 store-assets/render-feature-graphic.py
    -> store-assets/play-feature-graphic-1024x500.png

On-brand with the new mark: a navy gradient field (the logo's own navy),
the logo presented in a white app-icon tile on the left, and the wordmark +
taglines on the right with a green accent. Requires Pillow.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
LOGO = os.path.join(REPO, "apps", "mobile", "assets", "logo", "kept-logo-3.png")
OUT = os.path.join(HERE, "play-feature-graphic-1024x500.png")

W, H = 1024, 500
NAVY_TOP = (68, 89, 109)      # #44596D
NAVY_BOT = (40, 53, 66)       # #283542
GREEN = (38, 189, 120)        # #26BD78 — the mark's green
WHITE = (255, 255, 255)
FG_TAGLINE = (207, 224, 234)  # soft light
FG_SUB = (147, 169, 184)      # muted

FONT_DIR = "/usr/share/fonts/truetype/noto"
BOLD = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
REG = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")

TITLE = "Kept"
TAGLINE = "A private, local-first expense tracker."
SUBTAG = "Your money, your device — nobody else's."


def vgradient(size, top, bot):
    w, h = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bot)))
    return img


def load_mark():
    img = Image.open(LOGO).convert("RGBA")
    rgb = img.convert("RGB")
    bg = Image.new("RGB", img.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg).convert("L").point(lambda p: 255 if p > 18 else 0)
    return img.crop(diff.getbbox())


def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius, fill=255)
    return m


def icon_tile(mark, side, radius, pad):
    tile = Image.new("RGBA", (side, side), WHITE + (255,))
    box = side - 2 * pad
    w, h = mark.size
    ratio = min(box / w, box / h)
    m = mark.resize((round(w * ratio), round(h * ratio)), Image.LANCZOS)
    tile.paste(m, ((side - m.width) // 2, (side - m.height) // 2), m)
    tile.putalpha(rounded_mask((side, side), radius))
    return tile


def main():
    canvas = vgradient((W, H), NAVY_TOP, NAVY_BOT).convert("RGBA")

    # soft glow behind the tile for depth
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([40, 40, 520, 460], fill=(255, 255, 255, 26))
    canvas = Image.alpha_composite(canvas, glow.filter(ImageFilter.GaussianBlur(70)))

    # icon tile with drop shadow
    side, radius = 284, 62
    tx, ty = 92, (H - side) // 2
    tile = icon_tile(load_mark(), side, radius, pad=32)

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh_mask = rounded_mask((side, side), radius)
    shadow.paste((0, 0, 0, 110), (tx, ty + 16), sh_mask)
    canvas = Image.alpha_composite(canvas, shadow.filter(ImageFilter.GaussianBlur(22)))
    canvas.alpha_composite(tile, (tx, ty))

    d = ImageDraw.Draw(canvas)
    x = 432
    maxw = W - x - 46  # keep text inside the right edge

    def fit(path, text, start):
        s = start
        while s > 10 and d.textlength(text, font=ImageFont.truetype(path, s)) > maxw:
            s -= 1
        return ImageFont.truetype(path, s)

    f_title = fit(BOLD, TITLE, 104)
    f_tag = fit(REG, TAGLINE, 33)
    f_sub = fit(REG, SUBTAG, 27)

    # measure the stack, then centre it vertically against the tile
    GAP_ACCENT, GAP_TAG, GAP_SUB, ACCENT_H = 26, 30, 16, 9
    h_title = f_title.getbbox(TITLE)[3]
    h_tag = f_tag.getbbox(TAGLINE)[3]
    h_sub = f_sub.getbbox(SUBTAG)[3]
    total = h_title + GAP_ACCENT + ACCENT_H + GAP_TAG + h_tag + GAP_SUB + h_sub
    y = (H - total) // 2

    d.text((x, y), TITLE, font=f_title, fill=WHITE)
    y += h_title + GAP_ACCENT
    d.rounded_rectangle([x + 4, y, x + 132, y + ACCENT_H], ACCENT_H // 2, fill=GREEN)
    y += ACCENT_H + GAP_TAG
    d.text((x, y), TAGLINE, font=f_tag, fill=FG_TAGLINE)
    y += h_tag + GAP_SUB
    d.text((x, y), SUBTAG, font=f_sub, fill=FG_SUB)

    canvas.convert("RGB").save(OUT)
    print(f"✓ {os.path.relpath(OUT, REPO)}  ({W}×{H})")


if __name__ == "__main__":
    main()
