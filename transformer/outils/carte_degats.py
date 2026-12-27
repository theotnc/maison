"""Cartes de dégâts, sans raccord : python carte_degats.py dossier [4096]

degats_relief.png (16 bits) : R rayures, entailles et éclats (0,5 = surface intacte ; pleine échelle = 1,2 mm pour une tuile de 0,9 m) ; V bosses et plis de tôle (0,5 = plat ; pleine échelle = 6 mm) ; B grain d'usinage.
degats_masques.png (8 bits) : R rugosité des rayures ; V métal mis à nu (entailles, éclats) ; B zones frottées, où les rayures se concentrent."""
import cv2, sys, numpy as np
D = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 4096; M = N // 4; k = N / 4096; g = np.random.default_rng(12)


def replier(c):
    """Le bord dessiné hors de la tuile revient de l'autre côté."""
    c = c.copy(); c[M:2 * M] = np.maximum(c[M:2 * M], c[N + M:]); c[N:N + M] = np.maximum(c[N:N + M], c[:M]); c[:, M:2 * M] = np.maximum(c[:, M:2 * M], c[:, N + M:]); c[:, N:N + M] = np.maximum(c[:, N:N + M], c[:, :M]); return c[M:N + M, M:N + M]


def bruit(n, s, graine):
    """Bruit lisse qui se raccorde, entre 0 et 1."""
    r = np.random.default_rng(graine); a = np.zeros((N, N), np.float32)
    for o in range(n): q = r.random((s * 2 ** o,) * 2).astype(np.float32); q = np.pad(q, 2, mode='wrap'); f = N // (s * 2 ** o); b = cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC); a += b[2 * f:2 * f + N, 2 * f:2 * f + N] * .55 ** o
    a -= a.min(); return a / a.max()


zone = np.clip((bruit(4, 4, 5) - .38) / .30, 0, 1); zp = np.pad(zone, M, mode='wrap'); toile = lambda: np.zeros((N + 2 * M,) * 2, np.uint8)


def ligne(x, y, a, l, courbe, n=14): t = np.linspace(0, 1, n); an = a + courbe * (t - .5); dx, dy = np.cumsum(np.cos(an)) * l / n, np.cumsum(np.sin(an)) * l / n; return np.stack([x + dx - dx[-1] / 2, y + dy - dy[-1] / 2], 1)


def tracer(c, P, v, e): cv2.polylines(c, [np.round(P * 16).astype(np.int32)[:, None]], False, int(v), max(1, int(round(e))), cv2.LINE_AA, 4)


def place(dense=.85):
    while True:
        x, y = g.random(2) * N
        if g.random() < (1 - dense) + dense * zone[int(y), int(x)]: return x + M, y + M


fin, moyen, gros, nu = toile(), toile(), toile(), toile()
for _ in range(9000): x, y = place(); tracer(fin, ligne(x, y, g.normal(.5, .8) if g.random() < .6 else g.random() * 6.283, k * g.lognormal(4.7, .7), g.normal(0, .35)), g.integers(50, 190), 1)
for _ in range(210):      # frottement contre un mur : plusieurs rayures parallèles qui commencent et s'arrêtent ensemble
    x, y = place(); a = g.normal(.4, .7); l = k * g.lognormal(5.6, .55); c = g.normal(0, .25); w = k * g.uniform(8, 60)
    for _ in range(g.integers(3, 15)): o, d = g.normal(0, w), g.normal(0, l * .12); tracer(moyen, ligne(x - np.sin(a) * o + np.cos(a) * d, y + np.cos(a) * o + np.sin(a) * d, a + g.normal(0, .02), l * g.uniform(.4, 1.1), c), g.integers(60, 230), k * g.uniform(1, 3.2))
for _ in range(85):      # entailles : larges au milieu, effilées aux bouts, parfois brisées
    x, y = place(.7); P = ligne(x, y, g.normal(.3, .9), k * g.lognormal(5.7, .5), g.normal(0, .5), 40); P += np.cumsum(g.normal(0, .5 * k, P.shape), 0); e = k * g.uniform(3.5, 9.5); v = g.integers(130, 255); t = np.linspace(0, 1, 40); la = np.clip(np.sin(np.pi * t) ** .6 * (1 + g.normal(0, .18, 40)), .12, 1.3)
    for i in range(39):
        if g.random() < .06: continue
        tracer(gros, P[i:i + 2], v * min(1, la[i] + .2), e * la[i])
        if v > 160: tracer(nu, P[i:i + 2], 255, e * la[i] * .9)
for _ in range(1500):      # éclats de gravillon : contour irrégulier, fond plat
    x, y = place(.6); r = k * min(16, g.lognormal(1.35, .55)); an = np.sort(g.random(9)) * 6.283; q = np.stack([x + r * np.cos(an) * g.uniform(.6, 1.25, 9), y + r * np.sin(an) * g.uniform(.6, 1.25, 9)], 1); v = int(g.integers(110, 240)); cv2.fillPoly(gros, [np.round(q * 16).astype(np.int32)[:, None]], v, cv2.LINE_AA, 4)
    if r > 3.4 * k: cv2.fillPoly(nu, [np.round(q * 16).astype(np.int32)[:, None]], 255, cv2.LINE_AA, 4)
f = lambda c: replier(c).astype(np.float32) / 255; b = lambda x, s: cv2.GaussianBlur(np.pad(x, 64, mode='wrap'), (0, 0), s)[64:-64, 64:-64]
F, Mo, G, Nu = f(fin), f(moyen), f(gros), f(nu); creux = .05 * b(F, .6) + .22 * b(Mo, .8) + .62 * b(G, 1.1 * k + .3); bavure = .16 * np.maximum(b(G, 3.4 * k) - b(G, 1.2 * k), 0) + .06 * np.maximum(b(Mo, 2.4 * k) - b(Mo, .8), 0); grain = bruit(5, 64, 9); R = .62 - creux + bavure + .010 * (grain - .5)
bosse = np.zeros((N, N), np.float32); Y, X = np.mgrid[:N, :N].astype(np.float32)
for _ in range(46):
    x, y = g.random(2) * N; s1, s2 = k * g.lognormal(4.5, .5), k * g.lognormal(4.5, .5); a = g.random() * 3.1416; w = int(3.2 * max(s1, s2)); iy, ix = (np.arange(int(y) - w, int(y) + w)) % N, (np.arange(int(x) - w, int(x) + w)) % N; v, u = np.mgrid[-w:w, -w:w].astype(np.float32); p, q = u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a); bosse[np.ix_(iy, ix)] += g.choice([-1, -1, -1, .5]) * g.uniform(.10, .42) * np.exp(-(np.abs(p / s1) ** 1.8 + np.abs(q / s2) ** 1.8))[:len(iy), :len(ix)]
B = np.clip(.62 + bosse + .10 * (bruit(3, 6, 21) - .5), 0, 1); rug = np.clip(.45 * F + .75 * b(Mo, .7) + G + .22 * zone * grain, 0, 1)
cv2.imwrite(D + '/degats_relief.png', (np.clip(np.stack([grain, B, R], 2), 0, 1) * 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 4]); cv2.imwrite(D + '/degats_masques.png', (np.clip(np.stack([zone, Nu, rug], 2), 0, 1) * 255).astype(np.uint8)); print('ok', R.min().round(2), R.max().round(2), B.min().round(2), B.max().round(2), 'à nu', Nu.mean().round(4))
n = np.stack([-(np.roll(R, -1, 1) - np.roll(R, 1, 1)) * 2.7 - (np.roll(B, -1, 1) - np.roll(B, 1, 1)) * 13, (np.roll(R, -1, 0) - np.roll(R, 1, 0)) * 2.7 + (np.roll(B, -1, 0) - np.roll(B, 1, 0)) * 13, np.ones_like(R)], 2); n /= np.linalg.norm(n, axis=2)[..., None]; cv2.imwrite(D + '/controle_normale.jpg', ((n * .5 + .5) * 255).astype(np.uint8)[..., ::-1])
