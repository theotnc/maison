"""Prépare les images de rendu : décors (HDRI Poly Haven, CC0) et trames de matière (ambientCG, CC0).
python3 ambiances.py <dossier des sources téléchargées> [decors] [studio] [trames] : écrit ../decor/*.
Sources : hdri/<nom>.hdr (16K pour les extérieurs, 4K pour le studio) et tex/<matière>/*_1K-JPG_*.jpg. Demande opencv-python-headless pour les HDR."""
import sys, os, glob, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
ICI = os.path.dirname(os.path.abspath(__file__)); OUT = f'{ICI}/../decor'
def lire_hdr(f):
    os.environ.setdefault('OPENCV_IO_MAX_IMAGE_PIXELS', str(2 ** 31)); import cv2; return cv2.imread(f, cv2.IMREAD_UNCHANGED)[..., ::-1]
def srgb(x): return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)
def ecrire(L, f, q=84):
    """Image 8 bits qui garde les hautes lumières : t = L / (1 + L), puis courbe sRVB. La page retrouve L = t / (1 - t)."""
    L = np.maximum(L, 0); f = f'{OUT}/{f}.webp'; Image.fromarray(np.uint8(srgb(L / (1 + L)) * 255 + .5)).save(f, quality=q, method=6); print(os.path.basename(f), L.shape[1], 'x', L.shape[0], round(os.path.getsize(f) / 1e6, 2), 'Mo')
# nom : (fichier, luminance visée au 55e centile, hauteur de prise de vue en m)
EXTERIEURS = {'route': ('rural_asphalt_road', .36, 1.65), 'piste': ('goegap_road', .30, 1.65), 'londres': ('canary_wharf', .34, 1.65)}
BANDE = (-20, 22); SOL = 10.; PLAFOND = 6.   # élévations de la bande d'horizon (degrés) ; côté du carré de sol (m) ; au-delà du plafond, la lumière revient au soleil direct
def decors(src, noms=None):
    """Trois images par lieu : sphère entière en 4K, bande d'horizon en 12K, sol redressé vu de dessus autour de la voiture."""
    import cv2; J = {}
    for nom in noms or EXTERIEURS:
        fic, vise, ht = EXTERIEURS[nom]; H = lire_hdr(f'{src}/hdri/{fic}.hdr'); h, w = H.shape[:2]; p = cv2.resize(H, (2048, 1024), interpolation=cv2.INTER_AREA); lum = p @ np.float32([.2126, .7152, .0722]); y, x = np.unravel_index(gaussian_filter(lum, 2).argmax(), lum.shape); k = np.float32(vise / np.percentile(lum, 55))
        ecrire(cv2.resize(H, (4096, 2048), interpolation=cv2.INTER_AREA) * k, nom); a, b = (int((90 - e) / 180 * h) for e in BANDE[::-1]); hb = round(12288 / w * (b - a)); ecrire(cv2.resize(H[a:b], (12288, hb), interpolation=cv2.INTER_AREA) * k, nom + '_horizon', 86)
        n = 3072; g = (np.arange(n * 2) + .5) / (n * 2) * SOL - SOL / 2; X, Z = np.meshgrid(g.astype(np.float32), g.astype(np.float32)); r = np.hypot(X, Z); u = (np.arctan2(Z, X) / (2 * np.pi) + .5) * w - .5; v = (.5 + np.arctan2(ht, r) / np.pi) * h - .5
        S = cv2.remap(np.concatenate([H[h // 2:], H[h // 2:, :8]], 1), u.astype(np.float32), (v - h // 2).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); ecrire(cv2.resize(S, (n, n), interpolation=cv2.INTER_AREA) * k, nom + '_sol', 86)
        P_ = p * k; dw = (2 * np.pi / 2048) * (np.pi / 1024) * np.sin((np.arange(1024) + .5) / 1024 * np.pi)[:, None]; e_ = np.maximum(P_ - np.minimum(P_, PLAFOND), 0) * dw[..., None]; Is = e_.sum((0, 1)); el = np.pi / 2 - (y + .5) / 1024 * np.pi; Ec = (np.minimum(P_, PLAFOND) @ np.float32([.2126, .7152, .0722]) * dw * np.maximum(np.cos((np.arange(1024) + .5) / 1024 * np.pi), 0)[:, None]).sum(); Il = float(Is @ [.2126, .7152, .0722])
        J[nom] = dict(lumiere=round(Il, 2), couleur=[round(float(c), 3) for c in Is / Is.max()], ombre=round(Il * np.sin(el) / (Il * np.sin(el) + Ec), 3), soleil=[round(float(x + .5) / 2048, 5), round(float(y + .5) / 1024, 5)], bande=[round(.5 + BANDE[0] / 180, 5), round(.5 + BANDE[1] / 180, 5)]); print(nom, J[nom])
    return J
def studio(src):
    import cv2; H = lire_hdr(f'{src}/hdri/studio_small_09.hdr'); lum = H @ np.float32([.2126, .7152, .0722]); ecrire(cv2.resize(H, (2048, 1024), interpolation=cv2.INTER_AREA) * np.float32(.36 / np.percentile(lum, 55)), 'studio', 88); print('studio max', lum.max() * .36 / np.percentile(lum, 55)); return {}
N = 512
def relief(h, k):
    """Normale (tangente) d'un champ de hauteur répétable."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k; n = np.dstack([-dx, -dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True)
def bruit(s, g=0): r = np.random.default_rng(g).standard_normal((N, N)); r = gaussian_filter(r, s, mode='wrap'); return r / r.std()
def img(src, m, k): f = glob.glob(f'{src}/tex/{m}/*_{k}.jpg')[0]; return np.asarray(Image.open(f).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
def scan(src, m, var='Roughness', inv=False):
    n = img(src, m, 'NormalGL') * 2 - 1; v = img(src, m, var).mean(2); v = (v - v.mean()) / max(v.std(), 1e-3); return n, -v if inv else v
def tisse(n, arme, g, teinte=1., fibre=.25):
    """Tissu tissé répétable de n × n fils. arme(i, j) : vrai si le fil de chaîne i passe au-dessus du fil de trame j."""
    r = np.random.default_rng(g); y, x = (np.mgrid[:N, :N] + .5) / N * n; i, j = np.floor(x).astype(int) % n, np.floor(y).astype(int) % n; u, v = x % 1 - .5, y % 1 - .5; I, J = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); U = gaussian_filter(np.kron(arme(I, J).astype(float), np.ones((8, 8))), 2.2, mode='wrap')
    from scipy.ndimage import map_coordinates as mc
    o = mc(U, [(x * 8 - .5).ravel(), (y * 8 - .5).ravel()], order=1, mode='grid-wrap').reshape(N, N); ch, tr = np.sqrt(np.maximum(1 - (u / .56) ** 2, 0)), np.sqrt(np.maximum(1 - (v / .56) ** 2, 0)); hc, ht = ch * .55 + (o - .5) * .9, tr * .55 - (o - .5) * .9; dessus = hc > ht; h = np.maximum(hc, ht)
    f1, f2 = gaussian_filter(r.standard_normal((N, N)), (3, .5), mode='wrap'), gaussian_filter(r.standard_normal((N, N)), (.5, 3), mode='wrap'); f = np.where(dessus, f1 / f1.std(), f2 / f2.std()); h = h + fibre * .12 * f; tc, tt = r.normal(0, 1, n), r.normal(0, 1, n); lc, lt = gaussian_filter(r.standard_normal((n, 24)), (0, 2), mode='wrap'), gaussian_filter(r.standard_normal((n, 24)), (0, 2), mode='wrap')
    c = np.where(dessus, .8 * teinte + .5 * tc[i] + 2.2 * lc[i, (y / n * 24).astype(int) % 24], -.8 * teinte + .5 * tt[j] + 2.2 * lt[j, (x / n * 24).astype(int) % 24]); c = c + (h - h.mean()) * 1.6 + f * .35; return gaussian_filter(h, .7, mode='wrap'), (c - c.mean()) / c.std()
def trames(src):
    """Chaque trame : normale xy (RG) et variation (B, moyenne .5)."""
    from scipy.spatial import cKDTree
    def cellules(n, g):     # grain cuir / plastique : cellules bombées séparées de fins sillons
        p = np.random.default_rng(g).random((n, 2)) * N; q = np.vstack([p + [a * N, b * N] for a in (-1, 0, 1) for b in (-1, 0, 1)]); y, x = np.mgrid[:N, :N]; d = cKDTree(q).query(np.c_[x.ravel(), y.ravel()], k=2)[0]; e = (d[:, 1] - d[:, 0]).reshape(N, N); return gaussian_filter(np.minimum(e / e.max() * 3.2, 1) ** .6, .8, mode='wrap')
    T = {}
    g = cellules(5200, 1); T['grain'] = (relief(g + .06 * bruit(.8, 5), 2.2), gaussian_filter(g - g.mean(), 1, mode='wrap') * 3)
    c = cellules(1500, 2); T['cuir'] = (relief(c + .03 * bruit(1.2, 6), 2.4), (c - c.mean()) * 3)
    b = bruit(2.2, 3) * .5 + bruit(1, 4) * .35 + bruit(6, 7) * .4; T['fonte'] = (relief(b, .62), bruit(9, 8) * .6 + b * .5)
    T['fin'] = scan(src, 'Rubber004'); h, v = tisse(32, lambda i, j: (i + j) % 4 < 2, 21, 1.); T['tissu'] = (relief(h, 1.5), v); h, v = tisse(64, lambda i, j: (i + j) % 2 == 0, 22, .25, .15); T['maille'] = (relief(h, 1.1), v)
    f = bruit(.7, 9) + .8 * bruit(1.6, 10) + .5 * bruit(5, 11); T['moquette'] = (relief(f, .8), f * .8)
    r = scan(src, 'Rust009', 'Color'); T['rouille'] = r
    a = gaussian_filter(np.random.default_rng(12).standard_normal((N, N)), (0.6, 26), mode='wrap'); a /= a.std(); T['brosse'] = (relief(a, .16), a * .8)
    T['tache'] = scan(src, 'Metal046B'); o = bruit(5.5, 13) + .3 * bruit(14, 14); T['laque'] = (relief(o, .05), o * .5)
    # patine de la carrosserie : micro-rayures de lavage (260 mm), voile et ondulation du vernis (1,4 m), salissures (0,7 m)
    from PIL import ImageDraw; r = np.random.default_rng(31); M = 2; im = Image.new('L', (N * M * 3, N * M * 3), 0); d = ImageDraw.Draw(im)
    for _ in range(1500):
        x, y, a, c, l = *(N * M * (1 + r.random(2))), r.random() * 2 * np.pi, r.normal(0, .0016), r.exponential(110) + 25; q = np.linspace(-l, l, 14); t = a + c * q; p = [(float(x + u * np.cos(w)), float(y + u * np.sin(w))) for u, w in zip(q, t)]; g = int(40 + 180 * r.random() ** 2.2)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): d.line([(X_ + i * N * M, Y_ + j * N * M) for X_, Y_ in p], fill=g, width=1 if r.random() < .8 else 2)
    ry = np.asarray(im.crop((N * M, N * M, 2 * N * M, 2 * N * M)).resize((N, N), Image.BOX)).astype(np.float32) / 255; dn = gaussian_filter(ry, 7, mode='wrap'); T['rayure'] = (relief(-ry, 1.6), ry / ry.std() * .9 + (dn - dn.mean()) / dn.std() * .6 - .8)
    im = Image.new('F', (N * 3, N * 3), 0.); W_ = np.zeros((N, N), np.float32)     # passages de chiffon : larges traînées courbes
    for k in range(46):
        im = Image.new('L', (N * 3, N * 3), 0); d = ImageDraw.Draw(im); x, y = N * (1 + r.random(2)); R = r.uniform(70, 260); a0 = r.random() * 360
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): d.arc([x - R + i * N, y - R + j * N, x + R + i * N, y + R + j * N], a0, a0 + r.uniform(40, 120), fill=255, width=int(r.uniform(6, 26)))
        W_ += gaussian_filter(np.asarray(im.crop((N, N, 2 * N, 2 * N))).astype(np.float32) / 255, r.uniform(1.2, 4), mode='wrap') * r.uniform(-.6, 1)
    v = W_ / W_.std() * .55 + bruit(30, 32) * .75 + bruit(9, 33) * .4 + bruit(2.2, 34) * .16; o = bruit(26, 35) + .5 * bruit(13, 36); T['voile'] = (relief(o, 1.1), v / v.std() * .95)
    y, x = np.mgrid[:N, :N]; go, gr = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)     # R gouttes séchées, G projections, B éclats
    def pastilles(cible, n, lo, hi, ex, anneau):
        for _ in range(n):
            cx, cy = r.random(2) * N; R = lo * (hi / lo) ** (r.random() ** ex); b = int(R * 1.6 + 3); ix, iy = np.arange(int(cx) - b, int(cx) + b + 1), np.arange(int(cy) - b, int(cy) + b + 1); X_, Y_ = np.meshgrid(ix - cx, iy - cy); th = np.arctan2(Y_, X_); e = np.hypot(X_, Y_) / R / (1 + .12 * np.sin(2 * th + cx) + .04 * np.sin(3 * th + cy)); z = np.clip((1.12 - e) / .24, 0, 1); z = z * (.22 + .78 * np.exp(-((e - .92) / .16) ** 2)) if anneau else z
            I, J = np.meshgrid(iy % N, ix % N, indexing='ij'); cible[I, J] = np.maximum(cible[I, J], z * r.uniform(.35, 1))
    pastilles(go, 420, 1.6, 9, 1.6, True); pastilles(gr, 2600, .55, 3.4, 3.2, False); ec = np.zeros((N, N), np.float32); pastilles(ec, 170, .6, 2.6, 2.4, False)
    P = []
    for k, (n, v) in T.items():
        st = np.hypot(n[..., 0].std(), n[..., 1].std()); print(k, 'pente', round(float(st), 3)); P.append(np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(.5 + v * .16, 0, 1)]))
    P.append(np.dstack([go, gr, ec])); T['salissure'] = None
    Image.fromarray(np.uint8(np.clip(np.vstack(P), 0, 1) * 255 + .5)).save(f'{OUT}/trames.webp', quality=88, method=6); return dict(trames=list(T))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); q = sys.argv[2:] or ['decors', 'studio', 'trames']; f = f'{OUT}/decor.json'; J = json.load(open(f)) if os.path.exists(f) else {}
    for k in q: J.update(globals()[k](sys.argv[1]))
    json.dump(J, open(f, 'w')); os.system(f'ls -la {OUT}')
