#!/usr/bin/env python3
"""
Generate the full Kept icon set from the master logo PNG.

The master mark (`kept-logo-3.png`) is a two-tone (green + navy) wallet/"K"
mark on a white field. This script derives every rasterized icon the app,
the promo site, and the Play Store consume — so a logo change is a one-file
swap + one command, not hand-editing a dozen PNGs.

    python3 apps/mobile/assets/logo/render-icons.py

Requires Pillow (already used by the toolchain). No network, no browser.

Outputs (all square unless noted):
  apps/mobile/assets/images/icon.png                 1024  opaque   full mark on white
  apps/mobile/assets/images/favicon.png                48  opaque
  apps/mobile/assets/images/android-icon-background.png 1024 opaque solid white
  apps/mobile/assets/images/android-icon-foreground.png 1024 alpha  mark, safe-zone
  apps/mobile/assets/images/android-icon-monochrome.png 1024 alpha  silhouette (themed)
  apps/mobile/assets/images/splash-icon.png          1024  alpha    mark on transparent
  docs/assets/icon.png                               1024  opaque
  docs/assets/favicon.png                              64  opaque
  store-assets/play-icon-512.png                      512  opaque

The transparent variants key out the logo's white field (outer field AND the
white counters inside the K/G). Every background these sit on is white, so the
keyed mark composites seamlessly while staying crisp on any surface.
"""
import os
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(HERE, "kept-logo-3.png")

IMAGES = os.path.join(REPO, "apps", "mobile", "assets", "images")
DOCS = os.path.join(REPO, "docs", "assets")
STORE = os.path.join(REPO, "store-assets")

WHITE = (255, 255, 255, 255)
# A pixel counts as the logo's white field if every channel is at/above this.
# Anti-aliased edge pixels fall below it and are kept, so no halo forms.
WHITE_CUTOFF = 235


def load_mark():
    """Load the master logo and tight-crop it to the inked content."""
    img = Image.open(SRC).convert("RGBA")
    rgb = img.convert("RGB")
    bg = Image.new("RGB", img.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg).convert("L").point(lambda p: 255 if p > 18 else 0)
    bbox = diff.getbbox()
    return img.crop(bbox)


def ink_alpha(mark):
    """Alpha mask that is opaque on inked pixels and transparent on white."""
    r, g, b = mark.split()[:3]
    thresh = lambda band: band.point(lambda p: 255 if p >= WHITE_CUTOFF else 0)
    white = ImageChops.multiply(ImageChops.multiply(thresh(r), thresh(g)), thresh(b))
    return ImageChops.invert(white)  # opaque where NOT white


def fit(mark, size, scale):
    """Scale the mark to `scale` of `size` (longest side), keeping aspect."""
    box = int(round(size * scale))
    w, h = mark.size
    ratio = min(box / w, box / h)
    return mark.resize((max(1, round(w * ratio)), max(1, round(h * ratio))), Image.LANCZOS)


def opaque(mark, size, scale, out):
    # Flatten to RGB (no alpha) — iOS/App Store reject icons with an alpha channel.
    canvas = Image.new("RGBA", (size, size), WHITE)
    m = fit(mark, size, scale)
    canvas.paste(m, ((size - m.width) // 2, (size - m.height) // 2), m)
    save(canvas.convert("RGB"), out, size)


def transparent(mark, size, scale, out):
    keyed = mark.copy()
    keyed.putalpha(ImageChops.multiply(mark.split()[3], ink_alpha(mark)))
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    m = fit(keyed, size, scale)
    canvas.paste(m, ((size - m.width) // 2, (size - m.height) // 2), m)
    save(canvas, out, size)


def monochrome(mark, size, scale, out):
    alpha = ink_alpha(mark)
    silhouette = Image.merge("RGBA", (Image.new("L", mark.size, 255),) * 3 + (alpha,))
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    m = fit(silhouette, size, scale)
    canvas.paste(m, ((size - m.width) // 2, (size - m.height) // 2), m)
    save(canvas, out, size)


def solid(size, out):
    save(Image.new("RGB", (size, size), WHITE[:3]), out, size)


def save(img, out, size):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out)
    print(f"✓ {os.path.relpath(out, REPO)}  ({size}×{size})")


def main():
    mark = load_mark()
    p = lambda *a: os.path.join(*a)

    opaque(mark, 1024, 0.82, p(IMAGES, "icon.png"))
    opaque(mark, 48, 0.82, p(IMAGES, "favicon.png"))
    solid(1024, p(IMAGES, "android-icon-background.png"))
    transparent(mark, 1024, 0.64, p(IMAGES, "android-icon-foreground.png"))
    monochrome(mark, 1024, 0.64, p(IMAGES, "android-icon-monochrome.png"))
    transparent(mark, 1024, 0.80, p(IMAGES, "splash-icon.png"))

    opaque(mark, 1024, 0.82, p(DOCS, "icon.png"))
    opaque(mark, 64, 0.82, p(DOCS, "favicon.png"))

    opaque(mark, 512, 0.82, p(STORE, "play-icon-512.png"))


if __name__ == "__main__":
    main()
