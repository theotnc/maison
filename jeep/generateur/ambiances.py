"""Prépare les images de rendu : décor extérieur (HDR Poly Haven « Driving School », CC0) et trames de matière (ambientCG, CC0).
python3 ambiances.py <dossier des sources téléchargées> : écrit ../decor/*. Sources : hdri/driving_school_4k.hdr et tex/<matière>/*_1K-JPG_*.jpg"""
import sys, os, glob, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
ICI = os.path.dirname(os.path.abspath(__file__)); OUT = f'{ICI}/../decor'
def lire_hdr(f):
    b = open(f, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); t = b[i:j].split(); h, w = int(t[1]), int(t[3]); d = np.frombuffer(b, np.uint8, offset=j + 1); o = np.empty((h, w, 4), np.uint8); p = 0
    for y in range(h):
        p += 4
        for c in range(4):
            x = 0
            while x < w:
                n = int(d[p]); p += 1
                if n > 128: n -= 128; o[y, x:x + n, c] = d[p]; p += 1
                else: o[y, x:x + n, c] = d[p:p + n]; p += n
                x += n
    return o[..., :3].astype(np.float32) * np.ldexp(1., o[..., 3].astype(int) - 136)[..., None].astype(np.float32)
def srgb(x): return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)
def decor(src):
    H = lire_hdr(f'{src}/hdri/driving_school_4k.hdr'); lum = H @ np.float32([.2126, .7152, .0722]); h, w = lum.shape; s = gaussian_filter(lum, 3); y, x = np.unravel_index(s.argmax(), s.shape)
    sun = [(x + .5) / w, (y + .5) / h]; ciel = np.median(lum[int(h * .1):int(h * .45)]); k = .42 / float(np.percentile(lum, 55)); print('soleil', sun, 'max', lum.max(), 'médiane ciel', ciel, 'exposition', k)
    L = np.clip(H * k, 0, 1); Image.fromarray(np.uint8(srgb(L) * 255 + .5)).save(f'{OUT}/exterieur.jpg', quality=80, optimize=True, progressive=True)
    lin = np.maximum(L @ np.float32([.2126, .7152, .0722]), 1e-3); f = 8; a = (lum * k).reshape(h // f, f, w // f, f).mean((1, 3)); b = lin.reshape(h // f, f, w // f, f).mean((1, 3)); g = np.log2(np.maximum(a / b, 1)); print('gain max', g.max())
    Image.fromarray(np.uint8(np.clip(g / 12, 0, 1) * 255 + .5)).save(f'{OUT}/exterieur_gain.png', optimize=True); return dict(soleil=[round(v, 5) for v in sun])
N = 512
def relief(h, k):
    """Normale (tangente) d'un champ de hauteur répétable."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k; n = np.dstack([-dx, -dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True)
def bruit(s, g=0): r = np.random.default_rng(g).standard_normal((N, N)); r = gaussian_filter(r, s, mode='wrap'); return r / r.std()
def img(src, m, k): f = glob.glob(f'{src}/tex/{m}/*_{k}.jpg')[0]; return np.asarray(Image.open(f).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
def scan(src, m, var='Roughness', inv=False):
    n = img(src, m, 'NormalGL') * 2 - 1; v = img(src, m, var).mean(2); v = (v - v.mean()) / max(v.std(), 1e-3); return n, -v if inv else v
def trames(src):
    """Chaque trame : normale xy (RG) et variation (B, moyenne .5)."""
    from scipy.spatial import cKDTree
    def cellules(n, g):     # grain cuir / plastique : cellules bombées séparées de fins sillons
        p = np.random.default_rng(g).random((n, 2)) * N; q = np.vstack([p + [a * N, b * N] for a in (-1, 0, 1) for b in (-1, 0, 1)]); y, x = np.mgrid[:N, :N]; d = cKDTree(q).query(np.c_[x.ravel(), y.ravel()], k=2)[0]; e = (d[:, 1] - d[:, 0]).reshape(N, N); return gaussian_filter(np.minimum(e / e.max() * 3.2, 1) ** .6, .8, mode='wrap')
    T = {}
    g = cellules(5200, 1); T['grain'] = (relief(g + .06 * bruit(.8, 5), 2.2), gaussian_filter(g - g.mean(), 1, mode='wrap') * 3)
    c = cellules(1500, 2); T['cuir'] = (relief(c + .03 * bruit(1.2, 6), 2.4), (c - c.mean()) * 3)
    b = bruit(2.2, 3) * .5 + bruit(1, 4) * .35 + bruit(6, 7) * .4; T['fonte'] = (relief(b, .62), bruit(9, 8) * .6 + b * .5)
    T['fin'] = scan(src, 'Rubber004'); T['tissu'] = scan(src, 'Fabric030', 'Color'); T['maille'] = scan(src, 'Fabric061', 'Color')
    f = bruit(.7, 9) + .8 * bruit(1.6, 10) + .5 * bruit(5, 11); T['moquette'] = (relief(f, .8), f * .8)
    r = scan(src, 'Rust009', 'Color'); T['rouille'] = r
    a = gaussian_filter(np.random.default_rng(12).standard_normal((N, N)), (0.6, 26), mode='wrap'); a /= a.std(); T['brosse'] = (relief(a, .16), a * .8)
    T['tache'] = scan(src, 'Metal046B'); o = bruit(5.5, 13) + .3 * bruit(14, 14); T['laque'] = (relief(o, .05), o * .5)
    P = []
    for k, (n, v) in T.items():
        st = np.hypot(n[..., 0].std(), n[..., 1].std()); print(k, 'pente', round(float(st), 3)); P.append(np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(.5 + v * .16, 0, 1)]))
    Image.fromarray(np.uint8(np.clip(np.vstack(P), 0, 1) * 255 + .5)).save(f'{OUT}/trames.webp', quality=88, method=6); return dict(trames=list(T))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); q = sys.argv[2:] or ['decor', 'trames']; f = f'{OUT}/decor.json'; J = json.load(open(f)) if os.path.exists(f) else {}
    for k in q: J.update(globals()[k](sys.argv[1]))
    json.dump(J, open(f, 'w')); os.system(f'ls -la {OUT}')
