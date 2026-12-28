"""Air et objectif du film : brouillard en nappes, flou des lumières lointaines, gouttes sur la lentille et juste devant.

Tout se pose au tirage, dans l'image linéaire, à partir de la profondeur : rien à recalculer dans Cycles. Réglages par variables d'environnement, 1 = réglage du film, 0 = éteint :
BROUILLARD, BOKEH, GOUTTES, GRAIN. Repère de Blender, en mètres ; tailles à l'écran en fraction de la hauteur calculée."""
import os, cv2, numpy as np
from etalonnage import repere
A = np.asarray; IPS = 24; reglage = lambda n: float(os.environ.get(n, 1))
pente = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def volume(n=128, seed=3):
    """Bruit en trois dimensions qui se répète sans couture (somme de fréquences au hasard), réparti de 0 à 1."""
    g = np.random.default_rng(seed); k = np.fft.fftfreq(n) * n; K = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + (np.fft.rfftfreq(n) * n)[None, None, :] ** 2); a = np.where((K >= 1) & (K <= 22), np.maximum(K, 1) ** -2.35, 0); v = np.fft.irfftn(a * np.exp(2j * np.pi * g.random(K.shape)), s=(n, n, n), axes=(0, 1, 2)); v = (v - v.mean()) / v.std()
    return (1 / (1 + np.exp(-1.7 * v))).astype(np.float32)


class Brouillard:
    """Nappes accrochées à la route et bancs plus hauts, poussés par le vent. Le soleil rasant y entre au-dessus du parapet ; le robot y découpe son ombre."""
    PAS_U, U0, V0, NU, NV = .06, -4.2, -.6, 140, 130      # carte d'ombre, vue depuis le soleil et suivie avec la voiture
    def __init__(s, atmo, npz, niveau, az, haut, couleur, energie, bord=-4.9, n=56):
        s.at, s.N, s.n = atmo, volume(), n; a, e = np.radians(az), np.radians(haut); s.S = A([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)], np.float32); s.U = A([-np.sin(a), np.cos(a), 0], np.float32); s.V = np.cross(s.S, s.U).astype(np.float32); s.E = A(couleur, np.float32) * energie; s.t = np.r_[0., np.geomspace(.5, 85., n)].astype(np.float32); s.monte = np.tan(e) / max(abs(np.sin(a)), .2); s.cote = np.sign(np.sin(a)); s.bord = bord
        s.om = npz['ombre'] if 'ombre' in npz.files else None; s.av = npz['avance']; s.lampes = A([(13 + 32 * i + (0 if c > 0 else 16), y + 2.27 * c, 9.8) for i in range(4) for y, c in ((-5.7, 1), (9.1, -1))], np.float32)
    def soleil(s, p, i):
        """Part du soleil qui arrive en chaque point : arrêtée par le parapet, puis par le robot."""
        l = pente(p[..., 2] - 1.06 + np.maximum(-s.cote * (p[..., 1] - s.bord), 0) * s.monte, -.06, .10)
        if s.om is None: return l
        q = p - A([s.av[i], 0, 0], np.float32); u, v, w = q @ s.U, q @ s.V, q @ s.S; a, b = np.floor((u - s.U0) / s.PAS_U).astype(int), np.floor((v - s.V0) / s.PAS_U).astype(int); ok = (a >= 0) & (a < s.NU) & (b >= 0) & (b < s.NV); m = np.full(u.shape, -1e3, np.float32); m[ok] = s.om[i][a[ok], b[ok]] * .01; return l * (w > m - .12)
    def poser(s, x, z, c, i, force=1., doux=0.):
        """doux : adoucit la carte du brouillard (en pixels) quand la profondeur est bruitée par un flou de mouvement calculé."""
        H, W = z.shape; o, d, r, h, k = repere(c); w, h_ = W // 4, H // 4; X, Y = np.meshgrid((np.arange(w) + .5 - w / 2) / (h_ / 2) * k, (h_ / 2 - np.arange(h_) - .5) / (h_ / 2) * k); D = (d + X[..., None] * r + Y[..., None] * h).astype(np.float32); D /= np.linalg.norm(D, axis=2)[..., None]; al = np.random.default_rng(50 + i).random((h_, w), np.float32); T = np.ones((h_, w), np.float32); L = np.zeros((h_, w, 3), np.float32); cu = [np.dstack([L, T])]; t0 = i / IPS; hg = lambda co, g: (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * co) ** 1.5); co = D @ s.S; ph = (.75 * hg(co, .62) + .25 * hg(co, -.15))[..., None]; amb = s.at.lumiere(D); m = s.N.shape[0]; ds = max(4.8, .66 * float((A([s.av[i] - .6, 0, 1.]) - o) @ d))
        def bruit(p, e, v): q = (((p + A(v, np.float32) * -t0) * (m / e)).astype(np.int32)) % m; return s.N[q[..., 0], q[..., 1], q[..., 2]]
        for j in range(s.n):
            a, b = s.t[j], s.t[j + 1]; t = a + (b - a) * al; p = (A(o, np.float32) + D * t[..., None]); zz = np.maximum(p[..., 2], 0); pr = t ** 4 / (t ** 4 + ds ** 4)      # l'air reste clair devant le sujet : ses noirs restent noirs
            ro = (.21 * np.exp(-zz / .50) * pente(bruit(p * A([1, 1, 2.2], np.float32), 13., (-.35, .55, .02)), .42, .76) + .0105 * np.exp(-zz / 6.5) * pente(bruit(p * A([1, 1, 1.7], np.float32), 46., (-.5, .9, 0.)), .30, .80)) * pr * force * (p[..., 2] > -.05); J = amb + s.E * ph * s.soleil(p, i)[..., None]
            for q in s.lampes:      # cônes de lumière sous les lampadaires
                v = p - q; l2 = (v * v).sum(-1); f = np.clip((-v[..., 2] / np.sqrt(l2 + 1e-3) - .38) / .5, 0, 1); J = J + (1.5 * f / (l2 + .5))[..., None] * A([1., .70, .40], np.float32)
            e = np.exp(-ro * (b - a)); L = L + (T * (1 - e))[..., None] * J; T = T * e; cu.append(np.dstack([L, T]))
        X, Y = np.meshgrid((np.arange(W) + .5 - W / 2) / (H / 2) * k, (H / 2 - np.arange(H) - .5) / (H / 2) * k); di = (np.minimum(z, 5000) * np.sqrt(1 + X * X + Y * Y)).astype(np.float32); j = np.clip(np.searchsorted(s.t, di.ravel()).reshape(H, W) - 1, 0, s.n - 1); f = np.clip((di - s.t[j]) / (s.t[j + 1] - s.t[j]), 0, 1); R = np.zeros((H, W, 4), np.float32); cu = [cv2.GaussianBlur(q, (0, 0), .9) for q in cu]; g = cv2.resize(cu[0], (W, H), interpolation=cv2.INTER_LINEAR)
        for u in range(s.n):      # chaque pixel lit le brouillard accumulé jusqu'à sa propre profondeur : pas de liseré autour du robot
            g2 = cv2.resize(cu[u + 1], (W, H), interpolation=cv2.INTER_LINEAR); M = j == u; R[M] = g[M] * (1 - f[M][:, None]) + g2[M] * f[M][:, None]; g = g2
        if doux: R = cv2.GaussianBlur(R, (0, 0), doux)
        return x * R[..., 3:] + R[..., :3]


def pastille(r, haut=1.32, lisere=.55):
    """Image d'un point flou à travers un objectif anamorphique : ovale, un peu plus claire sur son bord."""
    n = int(np.ceil(r * haut)) + 2; Y, X = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32); q = np.hypot(X, Y / haut) / r; k = np.clip((1 - q) * r + .5, 0, 1) * (1 + lisere * np.exp(-((q - .90) / .085) ** 2)); return k / k.sum()


def derriere(c, av):
    """Profondeur, vue de la caméra, à partir de laquelle on est sûr d'être derrière la voiture ou le robot."""
    o, d = repere(c)[:2]; return max(9., max(float((A([av + x, y, z]) - o) @ d) for x in (-2.5, 5.) for y in (-2., 2.) for z in (0., 6.)) + 2.)


def reflets(x, corps, seuil=3.5, pente_=.38):
    """Éclats sur la carrosserie : comprimés au-dessus du seuil et ramenés vers un blanc à peine chaud : sinon un reflet de vitre change de couleur à chaque image et clignote comme une lampe."""
    brut = x; q = np.clip((x[..., 1] / np.maximum(x[..., 0], 1e-4) - 1.15) / .4, 0, 1) * np.clip((x[..., 1] / np.maximum(x[..., 2], 1e-4) - .70) / .15, 0, 1) * pente(x[..., 1], .10, .35); l = (x @ A([.2126, .7152, .0722], np.float32))[..., None]; x = x * (1 - q[..., None]) + l * A([1.05, 1., .92], np.float32) * (.45 * q)[..., None]      # lueur sarcelle : reflet froid étalé par le débruitage (les yeux, bien plus bleus, n'y passent pas)
    l = (x @ A([.2126, .7152, .0722], np.float32))[..., None]; n = np.where(l > seuil, seuil * (np.maximum(l, 1e-4) / seuil) ** pente_, l); y = x * (n / np.maximum(l, 1e-4)); g = .85 * pente(l, .8, 3.); ly = (y @ A([.2126, .7152, .0722], np.float32))[..., None]; y = y * (1 - g) + ly * A([1.05, 1., .90], np.float32) * g; return np.where(corps[..., None], y, brut)


def bokeh(x, z, force=1., fond_a=11.5, pres=30., loin=160.):
    """Les lampes lointaines deviennent de petits ovales lumineux. Le décor, lui, reste net (à peine adouci au-delà de trente mètres) : un fond flou ferait passer le robot pour une maquette."""
    H, W = z.shape; z = cv2.erode(np.minimum(z, 5000).astype(np.float32), np.ones((3, 3), np.uint8)); w = pente(np.log(z), np.log(pres), np.log(loin)); f = (z > pres * 1.12).astype(np.float32); y = x @ A([.2126, .7152, .0722], np.float32); fond = cv2.morphologyEx(y, cv2.MORPH_OPEN, np.ones((max(3, int(H * .012) | 1),) * 2, np.uint8)); v = np.clip((y - 1.9 * fond - .10) / .25, 0, 1) * (z > fond_a); feux = x * (np.minimum(1, 9. / np.maximum(x.max(2), 1e-3)) * v)[..., None]; feux = feux * (.55 + .45 * A([1.45, .80, .22], np.float32)); reste = x * (1 - v[..., None]) + fond[..., None] * v[..., None]
    k = pastille(max(.6, H * .0011 * force), lisere=0.); n = cv2.filter2D(f, -1, k, borderType=cv2.BORDER_REPLICATE); B = cv2.filter2D(reste * f[..., None], -1, k, borderType=cv2.BORDER_REPLICATE) / np.maximum(n, 1e-3)[..., None]; out = reste * (1 - w[..., None]) + B * w[..., None]
    F = cv2.filter2D(feux, -1, pastille(H * .0072 * force), borderType=cv2.BORDER_CONSTANT); return out + F * 2.2 * (z > fond_a)[..., None]


class Gouttes:
    """L'averse contre la caméra : gouttes posées sur la lentille, qui montrent la scène à l'envers, et gouttes qui passent juste devant, floues et rondes."""
    def __init__(s, coupes=(), seed=17): s.c = [0, *coupes, 10 ** 6]; s.seed = seed
    def poser(s, x, i, soleil, cam, force=1.):
        H, W = x.shape[:2]; o, d, r, h, k = repere(cam); pl = max(j for j, c in enumerate(s.c) if c <= i); t = (i - s.c[pl]) / IPS; g = np.random.default_rng(s.seed + pl); mini = cv2.GaussianBlur(cv2.resize(np.minimum(x, 14.), (96, max(8, 96 * H // W)), interpolation=cv2.INTER_AREA), (0, 0), 4.5)[::-1, ::-1].copy(); hm, wm = mini.shape[:2]; mini = (.2 * mini + .8 * cv2.GaussianBlur(mini, (0, 0), sigmaX=26, sigmaY=2.)).astype(np.float32);      # goutte très proche, donc floue : ciel en bas, horizon doré en haut, aucun détail
        cl = np.percentile(mini.reshape(-1, 3), 97, axis=0).astype(np.float32); so = A([soleil @ r, -(soleil @ h)]); so = so / max(np.linalg.norm(so), 1e-3); x = x.copy()
        for n in range(46):      # ---- sur la lentille
            R = H * (.007 + .050 * g.random() ** 2.6); u, v = g.random(2); ax, nt, de, gl, op, ph = g.uniform(.86, 1.22), g.uniform(-2.5, 1.2), g.random(), g.random(), g.random(), g.random(3) * 6.28; cx, cy = u * W, v * H; c = np.hypot((u - .5) / .20, (v - .52) / .52)
            if t < nt or (c < 1 and R > H * .010) or (c < 1 and de < .6): continue      # le robot reste lisible
            cy += max(0, t - nt) * H * (.03 * gl if R > H * .022 else 0); cx += np.sin(cy / H * 20 + ph[0]) * R * .15; m = int(R * 1.7) + 2; x0, y0 = int(cx) - m, int(cy) - m; a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x0 + 2 * m, W), min(y0 + 2 * m, H)
            if a1 <= a0 or b1 <= b0: continue
            Y, X = np.mgrid[b0:b1, a0:a1].astype(np.float32); X, Y = (X - cx) / R, (Y - cy) / R / ax; an = np.arctan2(Y, X); q = np.hypot(X, Y) / (1 + .035 * np.sin(2 * an + ph[1]) + .025 * np.sin(3 * an + ph[2])); a = pente(q, 1.30, .52); L = cv2.remap(mini, ((X * .46 + .5) * wm).astype(np.float32), ((Y * .46 + .5) * hm).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); li = np.exp(-((q - .74) / .30) ** 2); vs = (X * so[0] + Y * so[1]) / np.maximum(q, .05)
            L = L * (1.20 - .30 * li * np.clip(vs, 0, 1))[..., None] + (li * np.clip(-vs, 0, 1) ** 2)[..., None] * cl * .22; al = (a * (.38 + .26 * op) * force)[..., None]; x[b0:b1, a0:a1] = x[b0:b1, a0:a1] * (1 - np.clip(al, 0, .92)) + L * np.clip(al, 0, .92)
        g = np.random.default_rng(7000 + i + 1000 * (s.seed - 17));      # chaque prise a ses propres gouttes
        C = np.zeros((H, W, 3), np.float32)
        for n in range(g.poisson(34)):      # ---- juste devant l'objectif
            R = H * g.uniform(.006, .019); u, v = g.random(2); u = u ** .8 if soleil @ r > 0 else 1 - u ** .8; l = R * g.choice([0., .8, 2.4], p=[.5, .3, .2]); K = pastille(R, 1.12, .9); K = K / K.max()
            if l > 1: q = np.zeros((K.shape[0] + int(l), K.shape[1]), np.float32); [np.maximum(q[j:j + K.shape[0]], K, out=q[j:j + K.shape[0]]) for j in range(0, int(l) + 1, 2)]; K = q
            hk, wk = K.shape; x0, y0 = int(u * W - wk / 2), int(v * H - hk / 2); a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x0 + wk, W), min(y0 + hk, H)
            if a1 > a0 and b1 > b0: cc = 1. if np.hypot((u - .5) / .17, (v - .5) / .45) > 1 else .30; C[b0:b1, a0:a1] += K[b0 - y0:b1 - y0, a0 - x0:a1 - x0, None] * cl * g.uniform(.05, .26) * cc * (.35 + .9 * u if soleil @ r > 0 else 1.25 - .9 * u)
        return x + C * force
