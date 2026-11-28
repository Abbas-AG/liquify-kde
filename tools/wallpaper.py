#!/usr/bin/env python3
"""The Liquify wallpaper: soft light pooling in deep navy, the kind of
backdrop Liquify's glass is drawn over. Dithered so it never bands.

    python3 tools/wallpaper.py [out.jpg] [WxH]
"""
import os, sys
import numpy as np
from PIL import Image

BASE = np.array([14, 15, 26], float)
BLOBS = [
    # x, y (0..1), radius (fraction of the diagonal), colour, strength
    (0.18, 0.30, 0.42, (110, 92, 255), 0.95),    # violet
    (0.78, 0.22, 0.36, (139, 156, 255), 0.80),   # Liquify periwinkle
    (0.62, 0.86, 0.40, (255, 96, 170), 0.62),    # rose
    (0.05, 0.95, 0.30, (40, 190, 200), 0.45),    # teal
    (0.95, 0.70, 0.26, (90, 60, 200), 0.55),
]


def render(w, h, seed=7):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    diag = (w * w + h * h) ** 0.5
    img = np.zeros((h, w, 3), np.float32) + BASE
    for bx, by, br, col, k in BLOBS:
        d2 = ((xx - bx * w) ** 2 + (yy - by * h) ** 2) / (br * diag) ** 2
        a = np.exp(-d2 * 2.2) * k
        img = img * (1 - a[..., None] * 0.55) + np.array(col, np.float32) * (a[..., None] * 0.55)
    # gentle vignette keeps the panel and corners calm
    v = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) ** 0.5
    img *= (1 - 0.35 * np.clip(v - 0.25, 0, 1))[..., None]
    rng = np.random.default_rng(seed)
    img += rng.uniform(-1.2, 1.2, img.shape)          # dither
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "wallpaper.jpg"
    w, h = (int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else "3840x2160").split("x"))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im = render(w, h)
    if out.endswith(".png"):
        im.save(out, optimize=True)
    else:
        im.save(out, quality=93, subsampling=0, optimize=True)
    print("wrote", out, im.size)
