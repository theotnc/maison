"""EXR à passes de Cycles -> image finie : débruitage (Intel Open Image Denoise), éclat autour des lumières, tirage photo.

    python debruite.py entree.exr sortie.jpg [exposition]        (demande OpenEXR, pyoidn, Pillow, numpy)"""
import sys, numpy as np, OpenEXR
from PIL import Image
from pyoidn import denoise
C = {k: v.pixels.astype(np.float32) for p in OpenEXR.File(sys.argv[1]).parts for k, v in p.channels.items()}; ex = float(sys.argv[3]) if len(sys.argv) > 3 else 1.
def passe(nom):
    """Une passe RVB ou XYZ, rangée en (h, l, 3)."""
    for k, v in C.items():
        if k.split('.')[1] == nom and v.ndim == 3: return np.ascontiguousarray(v[:, :, :3])
    return np.ascontiguousarray(np.stack([next(v for k, v in C.items() if k.split('.')[1:] == [nom, a]) for a in 'XYZ'], 2))
coul, teinte, nor = passe('Combined'), passe('Denoising Albedo'), passe('Denoising Normal')
x = np.asarray(denoise(np.nan_to_num(coul), albedo=np.nan_to_num(teinte), normal=np.nan_to_num(nor), hdr=True)) if '--brut' not in sys.argv else coul
def flou(a, s):
    r = max(1, int(3 * s)); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)).astype(np.float32); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), ax, a)
    return a
H = x.shape[0]; vif = np.minimum(np.maximum(x - 1.1, 0), 9); x = x + sum(p * flou(vif, H * s) for p, s in ((.07, .003), (.04, .012), (.02, .04)))      # éclat : seules les lumières débordent
Y, X = np.mgrid[:H, :x.shape[1]]; d = np.hypot((X / x.shape[1] - .5), (Y / H - .5)); x = x * (1 - .30 * np.clip((d - .30) / .45, 0, 1) ** 2)[:, :, None] * ex
I = np.array([[.59719, .35458, .04823], [.076, .90834, .01566], [.0284, .13383, .83777]], np.float32); O = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]], np.float32)
x = np.maximum(x, 0) @ I.T; x = (x * (x + .0245786) - .000090537) / (x * (.983729 * x + .432951) + .238081); x = np.clip(x @ O.T, 0, 1)
x = x * (1 - .16) + .16 * x * x * (3 - 2 * x); x = np.maximum(x - .004, 0) / .996      # contraste de tirage
x = np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055); x = x + np.random.default_rng(1).normal(0, .006, x.shape[:2])[:, :, None]
Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[2], quality=95, subsampling=0)
