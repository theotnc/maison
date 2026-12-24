"""Fond ardoise, halo du faisceau et recadrage : composer_banniere.py rendu.png sortie.png [voile]"""
import sys
import numpy as np
from PIL import Image, ImageFilter
r = Image.open(sys.argv[1]).convert("RGBA"); W, H = r.size
y, x = np.mgrid[0:H, 0:W].astype(np.float32); y /= H; x /= W
haut, bas = np.array([30, 52, 61.]), np.array([13, 23, 28.])
f = haut + (bas - haut) * np.clip(y * 1.25, 0, 1)[..., None]
f += np.exp(-(((x - .56) / .34) ** 2 + ((y - .42) / .40) ** 2))[..., None] * np.array([34, 40, 36.])     # lueur derrière la maison
a = np.asarray(r).astype(np.float32); al = a[..., 3:] / 255
im = f * (1 - al) + a[..., :3] * al
# Halo du faisceau, rendu à part.
h = Image.open(sys.argv[1].replace(".png", "-halo.png")).convert("RGBA").resize((W, H), Image.LANCZOS); h = np.asarray(h).astype(np.float32)
m = Image.fromarray((h[..., 0] * h[..., 3] / 255).clip(0, 255).astype(np.uint8))
for s, k in ((W / 700, .55), (W / 160, .55), (W / 45, .75)):
    im += np.asarray(m.filter(ImageFilter.GaussianBlur(s))).astype(np.float32)[..., None] / 255 * k * np.array([255, 205, 130.])
im += (np.random.default_rng(1).random((H, W, 1)) - .5) * 2.2                                             # évite les bandes du dégradé
Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(sys.argv[2], optimize=True)
