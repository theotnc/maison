"""Atmosphère et tirage de cinéma des images de Cycles : brume selon la profondeur, voile de lumière, courbe AgX, grain.

La brume diffuse la vraie lumière du ciel : pour chaque direction de regard, l'HDRI est pondéré par une fonction de phase (Henyey-Greenstein), donc dorée vers le soleil et
froide à l'opposé. Elle s'épaissit au ras du sol et fond le bord du décor en 3D dans l'horizon photographié."""
import cv2, os, numpy as np
from PIL import Image
PORTEE_M = 900.; A = np.asarray; b3 = lambda v: A([v[0], -v[2], v[1]], float)      # three.js -> Blender


def repere(c):
    """Caméra d'une image du film : œil, axe, droite, haut, et demi-hauteur du champ (tangente)."""
    o, v = b3(c['p']), b3(c['c']); d = (v - o) / np.linalg.norm(v - o); x = np.cross(d, [0, 0, 1.]); x /= np.linalg.norm(x); y = np.cross(x, d); a = np.radians(c.get('r', 0)); return o, d, x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a), np.tan(np.radians(c['f']) / 2)


class Atmosphere:
    def __init__(s, ciel, u0, portee=260., H=16., albedo=.92, face=1., niveau=1., clair=0.):
        """ciel : HDRI réduit (.npy, 2048 x 1024) ; u0 : colonne vue dans l'axe +X ; portee : libre parcours au sol (m) ; H : épaisseur de la couche (m) ; niveau : lumière du ciel par rapport à la photo ; clair : distance (m) en deçà de laquelle l'air ne voile rien."""
        s.b, s.H, s.clair = 1 / portee, H, clair; L = cv2.resize(np.load(ciel), (128, 64), interpolation=cv2.INTER_AREA); L[32:] = L[31:32].mean((0, 1)) * .16      # sol sombre et mouillé
        th = (np.arange(64) + .5) / 64 * np.pi; ph = 2 * np.pi * (u0 - (np.arange(128) + .5) / 128); T, P = np.meshgrid(th, ph, indexing='ij'); D = np.stack([np.sin(T) * np.cos(P), np.sin(T) * np.sin(P), np.cos(T)], -1).reshape(-1, 3); w = (np.sin(T) * (np.pi / 64) ** 2).ravel(); Li = L.reshape(-1, 3) * w[:, None]; hg = lambda c, g: (1 - g * g) / (4 * np.pi * np.maximum(1 + g * g - 2 * g * c, 1e-4) ** 1.5); C = D @ D.T
        s.G = ((.72 * hg(C, .80) + .28 * hg(C, .10)) @ Li * albedo * niveau).reshape(64, 128, 3).astype(np.float32); s.u0 = u0
    def lumiere(s, d):
        u = (s.u0 - np.arctan2(d[..., 1], d[..., 0]) / (2 * np.pi)) % 1; v = np.arccos(np.clip(d[..., 2], -1, 1)) / np.pi; G = np.concatenate([s.G[:, -2:], s.G, s.G[:, :2]], 1); return cv2.remap(G, (u * 128 + 1.5).astype(np.float32), np.clip(v * 64 - .5, 0, 63).astype(np.float32), cv2.INTER_LINEAR)
    def poser(s, x, z, c, force=1., m=None):
        """x : image linéaire ; z : profondeur le long de l'axe ; c : caméra ; m : passe de brume de Cycles (linéaire sur PORTEE_M), lissée elle, qui donne la part d'arrière-plan des contours."""
        if m is not None:      # deux couches : ce qui est devant, ce qui est derrière, et la proportion de chacune dans le pixel
            k = np.ones((5, 5), np.uint8); z = np.minimum(z, PORTEE_M).astype(np.float32); n = np.linalg.norm(np.stack(np.meshgrid((np.arange(z.shape[1]) + .5 - z.shape[1] / 2) / (z.shape[0] / 2), (np.arange(z.shape[0]) + .5 - z.shape[0] / 2) / (z.shape[0] / 2)), -1) * np.tan(np.radians(c['f']) / 2), axis=2); n = np.sqrt(1 + n * n); a, b = cv2.erode(z, k), cv2.dilate(z, k); p = np.clip((m * PORTEE_M / n - a) / np.maximum(b - a, 1e-3), 0, 1)[..., None]; u = b > a * 1.03 + .05
            p = np.where((m > .995)[..., None], 1., p); y1, t1 = s.poser(np.zeros_like(x), np.where(a >= PORTEE_M * .98, 1e5, a), c, force); y2, t2 = s.poser(np.zeros_like(x), np.where(b >= PORTEE_M * .98, 1e5, b), c, force); y0, t0 = s.poser(np.zeros_like(x), np.where(z >= PORTEE_M * .98, 1e5, z), c, force); u = cv2.GaussianBlur(u.astype(np.float32), (0, 0), .8)[..., None]; T = (1 - u) * t0[..., None] + u * ((1 - p) * t1[..., None] + p * t2[..., None]); return x * T + (1 - u) * y0 + u * ((1 - p) * y1 + p * y2), T[..., 0]
        H, W = z.shape; o, d, r, h, k = repere(c); X, Y = np.meshgrid((np.arange(W) + .5 - W / 2) / (H / 2) * k, (H / 2 - np.arange(H) - .5) / (H / 2) * k); D = d + X[..., None] * r + Y[..., None] * h; n = np.linalg.norm(D, axis=2); D = D / n[..., None]; t = np.minimum(z, 5000.) * n; sz = D[..., 2]; h0 = max(o[2], 0) / s.H
        q = sz * t / s.H; ep = s.b * force * np.exp(-h0) * t * np.where(np.abs(q) < 1e-3, 1 - q / 2, (1 - np.exp(-np.clip(q, -20, 60))) / np.where(np.abs(q) < 1e-3, 1, q)); ep = ep * t * t / (t * t + s.clair ** 2 + 1e-9); ep = np.where((z > PORTEE_M) & (s.clair > 0), np.minimum(ep, float(os.environ.get("FOND", .10))), ep); T = np.exp(-ep).astype(np.float32)[..., None]; return x * T + s.lumiere(D) * (1 - T), T[..., 0]


def rayons(x, z, c, S, force=.5, portee=600.):
    """Rayons autour d'une silhouette à contre-jour : la lumière du ciel visible près du soleil S est étirée depuis lui ; tout ce qui passe devant y découpe une ombre."""
    H, W = z.shape; o, d, r, h, k = repere(c); f = H / 2 / k; q = float(S @ d)
    if q < .15: return x
    sx, sy = W / 2 + f * float(S @ r) / q, H / 2 - f * float(S @ h) / q; e = 4; w, h_ = W // e, H // e; X, Y = np.meshgrid(np.arange(w) + .5, np.arange(h_) + .5); D = np.hypot(X * e - sx, Y * e - sy) / f; m = (np.minimum(z, 5000.) > portee).astype(np.float32); s = cv2.resize(np.minimum(x, 14.) * m[..., None], (w, h_), interpolation=cv2.INTER_AREA) * np.exp(-(D / .42) ** 2)[..., None].astype(np.float32); s = np.maximum(s - .05, 0)
    t = np.zeros_like(s); n = 56; u = (np.arange(n) + .37) / n; p = np.exp(-u * 1.6); p /= p.sum()
    for a, b in zip(u * .92, p): t += b * cv2.remap(s, (X + (sx / e - X) * a - .5).astype(np.float32), (Y + (sy / e - Y) * a - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return x + force * cv2.resize(t, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)


def eblouir(x, z, c, S, force=1., portee=600.):
    """Éblouissement du soleil dans l'objectif : un halo chaud dont la force suit la part du soleil qui n'est pas cachée. C'est lui qui noie les contours à contre-jour."""
    H, W = z.shape; o, d, r, h, k = repere(c); f = H / 2 / k; q = float(S @ d)
    if q < .3: return x
    sx, sy = W / 2 + f * float(S @ r) / q, H / 2 - f * float(S @ h) / q; e = 8; X, Y = np.meshgrid((np.arange(W // e) + .5) * e, (np.arange(H // e) + .5) * e); D = np.hypot(X - sx, Y - sy) / H; m = (np.minimum(z, 5000.) > portee).astype(np.float32); p = cv2.resize(np.minimum(x, 20.) * m[..., None], (W // e, H // e), interpolation=cv2.INTER_AREA); g = np.exp(-(D / .05) ** 2)
    if g.max() < .02: return x
    E = (p * g[..., None]).sum((0, 1)) / max(g.sum(), np.pi * (.05 * H / e) ** 2 * .5); E = np.minimum(E, 9.) * np.float32([1.10, .94, .86]); b = .035 * np.exp(-D / .05) + .024 * np.exp(-D / .15) + .011 * np.exp(-D / .42); return x + force * cv2.resize((b[..., None] * E).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)


def phares_face(x, z, c, F, force):
    """Phares dans l'objectif : chacun étale un voile quand il regarde la caméra, d'autant plus fort qu'il est proche. F : (2, 6) places et axes."""
    H, W = z.shape; o, d, r, h, k = repere(c); f = H / 2 / k; e = 4; X, Y = np.meshgrid((np.arange(W // e) + .5) * e, (np.arange(H // e) + .5) * e); T = np.zeros((H // e, W // e, 3), np.float32)
    for p, a in ((v[:3], v[3:]) for v in F):
        w = p - o; q = float(w @ d); R = float(np.linalg.norm(w)); co = float(-(w / R) @ a)
        if q < .4 or co < .05: continue
        px, py = W / 2 + f * float(w @ r) / q, H / 2 - f * float(w @ h) / q; n = max(2, int(f * .07 / q)); x0, y0 = int(px), int(py); b = z[max(y0 - n, 0):y0 + n + 1, max(x0 - n, 0):x0 + n + 1]
        vu = float((b > q - .35).mean()) if b.size else .25 * float(-W * .1 < px < W * 1.1)
        E = 16. * force * vu * (.09 * co ** 2 + np.exp(-(1 - co) / .06)) * 40. / (R * R + 40.); D = np.hypot(X - px, Y - py) / H; T += (E * (.60 * np.exp(-D / .020) + .16 * np.exp(-D / .07) + .040 * np.exp(-D / .26) + .10 * np.exp(-np.abs(Y - py) / H / .006) * np.exp(-np.abs(X - px) / H / .42)))[..., None].astype(np.float32) * A([1., .96, .90], np.float32)
    return x + cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR)


def pinceaux(x, z, c, F, force, densite=.020, n=26, L=24.):
    """Faisceaux des phares dans l'air chargé d'eau : diffusion simple le long du regard, arrêtée par la profondeur. F : (2, 6) places et axes."""
    if force < .05: return x
    H, W = z.shape; o, d, r, h, k = repere(c); e = 2; w, h_ = W // e, H // e; X, Y = np.meshgrid((np.arange(w) + .5 - w / 2) / (h_ / 2) * k, (h_ / 2 - np.arange(h_) - .5) / (h_ / 2) * k); D = (d + X[..., None] * r + Y[..., None] * h).astype(np.float32); D /= np.linalg.norm(D, axis=2)[..., None]; q = D @ d; zz = cv2.resize(np.minimum(z, 5000.).astype(np.float32), (w, h_), interpolation=cv2.INTER_NEAREST) / q; t = np.zeros((h_, w), np.float32)
    for p, a in ((v[:3], v[3:]) for v in F):      # pas serrés autour du point le plus proche du phare
        v = A(p - o, np.float32); m = D @ v; dm = np.sqrt(np.maximum(v @ v - m * m, 1e-4)); t0, t1 = np.arctan2(np.maximum(-m, -L), dm), np.arctan2(L, dm); u = (np.arange(n) + .5) / n
        for j in u: g = t0 + (t1 - t0) * j; l = m + dm * np.tan(g); P = l[..., None] * D - v; R = np.sqrt(np.maximum(l * l - 2 * l * m + v @ v, 1e-4)); co = (P @ A(a, np.float32)) / np.maximum(R, .02); ec = np.exp(-(1 - co) / .045) * (co > 0) / (R * R + .06); t += (ec * (l < zz) * (l > .05) * (t1 - t0) / n * dm / np.cos(g) ** 2).astype(np.float32)
    return x + (densite * force) * cv2.resize(cv2.GaussianBlur(t, (0, 0), 1.), (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * A([1., .90, .74], np.float32)


def voile(x, cote=1., k_=1.):
    """Diffusion dans l'objectif : un peu de toute la lumière s'étale (pas de seuil), avec une traînée horizontale discrète sur les sources vives."""
    H, W = x.shape[:2]; k = 4; p = cv2.resize(x, (W // k, H // k), interpolation=cv2.INTER_AREA); p = np.minimum(p, 60.); e = np.zeros_like(p)
    for f, s in ((.050, .004), (.030, .015), (.020, .05), (.012, .16)): e += k_ * f * cv2.GaussianBlur(p, (0, 0), max(H / k * s, .6), borderType=cv2.BORDER_REPLICATE)
    v = np.maximum(p - 6., 0); v = v.mean(2, keepdims=True) * np.ones(3, np.float32); tr = cv2.GaussianBlur(v, (0, 0), sigmaX=W / k * .055, sigmaY=max(H / k * .0022, .5)) * A([.62, .78, 1.], np.float32) * .10 * cote; return x * (1 - .112 * k_) + cv2.resize(e + tr, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)


def optique(x, force=1., surcadre=1., k1=.30, k2=.16, irise=.013, mou=.0024):
    """Objectif grand-angle ancien : courbure en barillet, couleurs qui se décalent vers les bords, coins mous. x : image linéaire calculée plus large que le résultat (surcadre) ; rend l'image à sa taille finale.

    Les longueurs d'onde sont échantillonnées une par une : la frange est un dégradé de prisme, pas trois calques décalés. Le centre garde son échelle, tout se joue vers les bords."""
    H, W = x.shape[:2]; h, w = int(round(H / surcadre / 2)) * 2, int(round(W / surcadre / 2)) * 2; Y, X = np.mgrid[:h, :w].astype(np.float32); X, Y = X + .5 - w / 2, Y + .5 - h / 2; R = np.hypot(w, h) / 2; q = (X * X + .72 * Y * Y) / R ** 2; g = 1 + force * (k1 * q + k2 * q * q)      # un peu moins fort en hauteur : optique anamorphique
    g = np.minimum(g, (W / 2 - 1) / np.maximum(np.abs(X), 1)); g = np.minimum(g, (H / 2 - 1) / np.maximum(np.abs(Y), 1)); N = 9; S = np.linspace(-1, 1, N); P = np.stack([np.clip(1 - np.abs(S - c) / .75, 0, None) for c in (.62, 0., -.62)], 1); P /= P.sum(0); out = np.zeros((h, w, 3), np.float32)
    x = (x / (1 + x)).astype(np.float32); F = [x] + [cv2.GaussianBlur(x, (0, 0), H * mou * force * s, borderType=cv2.BORDER_REPLICATE) for s in (.18, .45, 1.)]; e = np.clip((q - .16) / .84, 0, 1) ** 1.25 * 3      # netteté : pleine au centre, perdue dans les coins
    for s, p in zip(S, P):
        d = g * (1 + s * irise * force * q); mx, my = (X * d + W / 2 - .5).astype(np.float32), (Y * d + H / 2 - .5).astype(np.float32)
        for j, f in enumerate(F): out += cv2.remap(f, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0) * (np.clip(1 - np.abs(e - j), 0, 1)[..., None] * p.astype(np.float32))
    out = np.clip(out, 0, .9996); return out / (1 - out)      # calculé en valeurs comprimées : un reflet très vif ne creuse pas de trou noir autour de lui


M1 = A([[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]]); M2 = A([[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]])


def agx(x, puissance=1.18, sat=1.12, teinte=(1., 1., 1.)):
    """Courbe AgX (approximation polynomiale) : les couleurs vives vont vers le blanc au lieu de virer, comme sur de la pellicule."""
    x = np.maximum(x, 0) @ M1.T; x = np.clip((np.log2(np.maximum(x, 1e-10)) + 12.47393) / 16.5, 0, 1); y = x * x; q = y * y; x = 15.5 * q * y - 40.14 * q * x + 31.96 * q - 6.868 * y * x + .4298 * y + .1191 * x - .00232; x = np.maximum(x @ M2.T, 0); l = (x @ A([.2126, .7152, .0722]))[..., None]; x = np.maximum(l + (x - l) * sat, 0) ** puissance * A(teinte); return np.clip(x, 0, 1)


def virage(x, ombres, lumieres):
    """Étalonnage en deux tons : les ombres tirent vers une couleur, les lumières vers une autre, sans toucher à la luminance."""
    x = x.copy(); m = .5 * (x[..., 0] + x[..., 2]); x[..., 1] -= .85 * np.clip(1.25 - 2.5 * m, 0, 1) * np.maximum(x[..., 1] - m * 1.01, 0)      # pas de vert dans les ombres, là où le voile doré du soleil couvre un métal bleuté
    l = (x @ A([.2126, .7152, .0722]))[..., None]; t = np.clip(l / .62, 0, 1); t = t * t * (3 - 2 * t); y = x * (A(ombres) * (1 - t) + A(lumieres) * t); return np.clip(y * l / np.maximum((y @ A([.2126, .7152, .0722]))[..., None], 1e-5), 0, 1)


def tirer(x, sortie, ex=1., g=1, puissance=1.18, sat=1.12, teinte=(1., 1., 1.), vign=.32, q=95, deux=None, objectif=1., trainee=1., grain=1., look=None):
    H, W = x.shape[:2]; x = voile(x, trainee, objectif); Y, X = np.mgrid[:H, :W]; d = np.hypot((X / W - .5), (Y / H - .5) * .8); x = agx(x * (1 - vign * np.clip((d - .22) / .45, 0, 1) ** 2)[..., None] * ex, puissance, sat, teinte)
    if deux: x = virage(x, *deux)
    if look and os.environ.get('AVANT_LOOK'): np.savez(sortie[:-4] + '.npz', x=x.astype(np.float16), sujet=look['sujet'])
    if look: from look import etalonner; x = etalonner(x, **look)
    r = np.random.default_rng(g); n = cv2.GaussianBlur(r.normal(0, 1, (H, W, 3)).astype(np.float32), (0, 0), (.62 if grain <= 1 else .80) * H / 800); n /= n.std(); n = .72 * n[..., :1] + .28 * n; l = (x @ A([.3, .6, .1]))[..., None]; x = x + n * .011 * grain * (4 * l * (1 - l)) ** .5 * (1 - .4 * l)      # grain plus présent dans les demi-teintes
    Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(sortie + '.tmp', 'JPEG', quality=q, subsampling=0); os.rename(sortie + '.tmp', sortie)
