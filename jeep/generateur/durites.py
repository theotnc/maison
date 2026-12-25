"""Durites, colliers, gaines et tresses : trajets souples, bouts emmanchés, serrages et marquages."""
from kit import *
from shapely import affinity as sa
def X(*v): return np.array(v, float)
def chemin(pts, pas=9., droit=0):
    """Courbe souple (Catmull-Rom centripète) passant par les points, échantillonnée régulièrement ; droit : longueur rectiligne gardée aux deux bouts."""
    P = _pts(pts)
    if droit: u = P[1] - P[0]; w = P[-2] - P[-1]; P = np.vstack([P[0], P[0] + u / np.linalg.norm(u) * droit, P[1:-1], P[-1] + w / np.linalg.norm(w) * droit, P[-1]]) if len(P) > 2 else P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]; t0 = 0.; t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** .5; t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** .5; t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** .5
        t = np.linspace(t1, t2, 24, endpoint=False)[:, None]; a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3; o.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return regulier(np.vstack(o + [P[-1:]]), pas)
def _pts(p): return np.array([np.array(q, float) for q in p])
def regulier(P, pas):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(int(round(s[-1] / pas)), 3); t = np.linspace(0, s[-1], n + 1); return np.c_[tuple(np.interp(t, s, P[:, k]) for k in range(3))]
def lisser(P, n=3):
    P = P.copy()
    for _ in range(n): P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
    return P
def reperes(P):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.cross(T[0], [0, 0, 1.]); n = n if np.linalg.norm(n) > .05 else np.cross(T[0], [0, 1., 0]); n /= np.linalg.norm(n); N = [n]
    for i in range(1, len(P)): v = N[-1] - T[i] * (N[-1] @ T[i]); N.append(v / np.linalg.norm(v))
    N = np.array(N); return T, N, np.cross(T, N)
def bruit(n, ech, g):
    """Ondulation douce de moyenne nulle, n valeurs, corrélée sur ech échantillons."""
    k = max(int(n / ech) + 3, 4); return np.interp(np.linspace(0, k - 1.001, n), np.arange(k), g.uniform(-1, 1, k))
def boyau(P, R, seg=22, oval=None, dep=None, creux=0, bouts=(1, 1)):
    """Peau d'un tuyau : rayon R[i] par anneau ; oval : aplatissement dans les coudes ; creux : épaisseur montrée aux bouts ouverts."""
    T, N, B = reperes(P); n = len(P); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); D = np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]; r = np.repeat(np.asarray(R, float)[:, None], seg, 1)
    if oval is not None:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; K = np.gradient(T, s, axis=0); c = np.linalg.norm(K, axis=1); k = K / np.maximum(c, 1e-9)[:, None]; e = np.minimum(c * r[:, 0] * oval, .13)[:, None]; q = np.einsum('ijk,ik->ij', D, k); r = r * (1 + e * (1 - 2 * q * q))
    if dep is not None: r = r + dep
    V = P[:, None] + D * r[:, :, None]; ms = []
    def nappe(L): m = seg; v = np.vstack(L); i, j = np.meshgrid(np.arange(len(L) - 1), np.arange(m), indexing='ij'); j2 = (j + 1) % m; i, j, j2 = i.ravel(), j.ravel(), j2.ravel(); return v, np.vstack([np.c_[i * m + j, i * m + j2, (i + 1) * m + j2], np.c_[i * m + j, (i + 1) * m + j2, (i + 1) * m + j]])
    if creux:
        ins = lambda i, rr, d: P[i] + T[i] * d + D[i] * rr[:, None]
        ch = lambda i, d: [ins(i, r[i] - creux, d * 14), ins(i, r[i] - creux, d * .8), ins(i, r[i] - creux + .8, 0), ins(i, r[i] - .9, 0)]; L = ch(0, 1) + list(V) + ch(n - 1, -1)[::-1]; L[4] = P[0] + T[0] * .9 + D[0] * r[0][:, None]; L[-5] = P[-1] - T[-1] * .9 + D[-1] * r[-1][:, None]
    else: L = [np.repeat(P[:1], seg, 0), P[0] + D[0] * (r[0] - .8)[:, None]] + [P[0] + T[0] * .8 + D[0] * r[0][:, None]] + list(V[1:-1]) + [P[-1] - T[-1] * .8 + D[-1] * r[-1][:, None], P[-1] + D[-1] * (r[-1] - .8)[:, None], np.repeat(P[-1:], seg, 0)]
    v, f = nappe(L); q = v[f]; ok = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) > 1e-6; return outward((v, f[ok]))
def durite(pts, r, ep=4., bouts=(26, 26), serre=(13, 13), jeu=.045, graine=1, pas=None, seg=None, souple=True, droit=None, mou=.012, oval=.55):
    """Durite moulée. Rend (maillage, prises, chemin) ; prises : [(point, axe sortant, rayon)] au droit des colliers.
    bouts : longueur de manchon évasé ; serre : distance du collier au bord ; 0 pour un bout sans collier."""
    g = np.random.default_rng(graine); pas = pas or max(3.2, min(7., r * .30)); P = chemin(pts, pas, droit if droit is not None else max(bouts) * .8) if souple else regulier(np.array(fillet(_pts(pts), max(r * 1.6, 24), False, 9)), pas)
    P = lisser(P, 2); n = len(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; R = r * (1 + mou * bruit(n, 14, g)); pr = []
    for d, b, c, i, sg in ((s, bouts[0], serre[0], 0, -1), (L - s, bouts[1], serre[1], -1, 1)):
        if b: R = R + r * .055 * (1 - np.clip((d - b * .75) / (b * .5), 0, 1) ** 2 * (3 - 2 * np.clip((d - b * .75) / (b * .5), 0, 1)))
        if c: R = R - r * jeu * np.exp(-((d - c) / 6.5) ** 2) + r * jeu * .6 * (np.exp(-((d - c - 12) / 4.5) ** 2) + np.exp(-((d - c + 11) / 3.5) ** 2)); k = int(np.argmin(abs(d - c))); T = np.gradient(P, axis=0); pr.append((P[k], sg * T[k] / np.linalg.norm(T[k]), float(R[k])))
    seg = seg or int(np.clip(r * .7 + 9, 12, 30)); a = np.arange(seg); dep = np.stack([bruit(n, 9, g) for _ in range(4)], 1) @ np.stack([np.cos(2 * np.pi * a / seg), np.sin(2 * np.pi * a / seg), np.cos(4 * np.pi * a / seg), np.sin(4 * np.pi * a / seg)]) * r * mou * .5
    return boyau(P, R, seg, oval, dep, ep), pr, P
def soufflet(pts, r, am=3.2, pas=9., seg=30, bout=(16, 16)):
    """Manchon à soufflets : anneaux arrondis serrés, extrémités lisses."""
    P = lisser(chemin(pts, 1.6 if pas < 10 else 2.0), 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; k = np.clip((s - bout[0]) / 5, 0, 1) * np.clip((L - s - bout[1]) / 5, 0, 1); n = max(round((L - sum(bout)) / pas), 1); R = r + am * k * np.sign(np.sin(q := 2 * np.pi * n * (s - bout[0]) / (L - sum(bout)))) * np.abs(np.sin(q)) ** .6
    return boyau(P, R, seg, .3)
def gaine(pts, r, pas=5.4, am=.85, seg=12, graine=1, mou=2.):
    """Gaine fendue annelée, légèrement affaissée entre ses attaches."""
    P = lisser(chemin(pts, 4.), 3); g = np.random.default_rng(graine); n = len(P); env = np.minimum(np.arange(n), n - 1 - np.arange(n)) / 12.; env = np.clip(env, 0, 1)[:, None]; P = P + env * mou * np.stack([bruit(n, 34, g) for _ in range(3)], 1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = max(int(s[-1] / pas), 2); t = (np.arange(m)[:, None] + np.array([.04, .16, .54, .66])).ravel() * s[-1] / m; t = np.r_[0, t, s[-1]]; Q = np.c_[tuple(np.interp(t, s, P[:, k]) for k in range(3))]; R = np.r_[r - am, np.tile([r - am, r + am, r + am, r - am], m), r - am]; return boyau(Q, R, seg), P
def fil(pts, r, graine=1, mou=1.2, seg=8, pas=8.):
    P = lisser(chemin(pts, pas), 2); g = np.random.default_rng(graine); n = len(P); env = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / 5., 0, 1)[:, None]; P = P + env * mou * np.stack([bruit(n, 9, g) for _ in range(3)], 1); return boyau(P, np.full(n, float(r)), seg)
def ruban(P, a, b, r, graine=1, seg=14, pas=9.):
    """Ruban adhésif enroulé entre les abscisses a et b (mm) d'un chemin : spires décalées et bord froissé."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; b = min(b, s[-1]); t = np.arange(a, b, 1.6); Q = np.c_[tuple(np.interp(t, s, P[:, k]) for k in range(3))]; g = np.random.default_rng(graine); n = len(Q); an = np.arange(seg) / seg; ph = (t[:, None] / pas + an[None]) % 1.; dep = .55 * (1 - ph) + .25 * bruit(n, 4, g)[:, None] * np.cos(2 * np.pi * an * 2 + g.uniform(0, 6)); return boyau(Q, np.full(n, r + .3), seg, None, dep)
def collier_vis(o, d, r, w=12.5, ang=0, graine=0):
    """Collier à vis sans fin : bande perforée à bords roulés, queue libre, cage et vis hexagonale."""
    o, d = X(*o), X(*d) / np.linalg.norm(d); R = frame(d); g = np.random.default_rng(int(abs(o).sum()) + graine); a = np.radians(ang + g.uniform(-9, 9)); u = R[:, 0] * np.cos(a) + R[:, 1] * np.sin(a); v = np.cross(d, u); W = w / 2
    q = np.radians(np.linspace(14, 372, 60)); rr = lambda t: r + .35 + 1.0 * np.clip((np.degrees(t) - 340) / 26, 0, 1); S_ = [[(rr(t) * np.cos(t), rr(t) * np.sin(t), -W), ((rr(t) + 1.1) * np.cos(t), (rr(t) + 1.1) * np.sin(t), -W - .2), ((rr(t) + .75) * np.cos(t), (rr(t) + .75) * np.sin(t), -W + 1.5), ((rr(t) + .75) * np.cos(t), (rr(t) + .75) * np.sin(t), W - 1.5), ((rr(t) + 1.1) * np.cos(t), (rr(t) + 1.1) * np.sin(t), W + .2), (rr(t) * np.cos(t), rr(t) * np.sin(t), W)] for t in q]
    m = [outward(loft(S_))]; f = r + 1.2
    cage = extrude(P2([(-7.5, 0), (7.5, 0), (7, 5.5), (4.2, 8.6), (-4.2, 8.6), (-7, 5.5)]), w - 2.2, .9, 'z', (0, 0, -W + 1.1))   # x : tangentiel, y : radial
    m.append((np.c_[f + cage[0][:, 1], cage[0][:, 0], cage[0][:, 2]], cage[1][:, ::-1]))
    M = np.stack([u, v, d], 1); mm = [m[0], m[1]]; mm.append(cyl((f + 4.8, -9.5, 0), (f + 4.8, 12, 0), 3.1, None, 12)); mm.append(cyl((f + 4.8, 11.5, 0), (f + 4.8, 13, 0), 5.2, None, 16, .4)); hexa = extrude(P2([(4.1 * np.cos(t), 4.1 * np.sin(t)) for t in np.radians(range(0, 360, 60))]), 4.6, .6); mm.append(place(hexa, X(f + 4.8, 13, 0), X(0, 1, 0)))
    return join(*[(x[0] @ M.T + o, x[1]) for x in mm])
P2 = Polygon
def collier_ressort(o, d, r, w=9, ang=0):
    """Collier ressort à pincer : lame et deux oreilles relevées."""
    o, d = X(*o), X(*d) / np.linalg.norm(d); R = frame(d); a = np.radians(ang); u = R[:, 0] * np.cos(a) + R[:, 1] * np.sin(a); M = np.stack([u, np.cross(d, u), d], 1); q = np.radians(np.linspace(18, 372, 48)); S_ = [[((r + .2) * np.cos(t), (r + .2) * np.sin(t), -w / 2), ((r + 1.5) * np.cos(t), (r + 1.5) * np.sin(t), -w / 2), ((r + 1.5) * np.cos(t), (r + 1.5) * np.sin(t), w / 2), ((r + .2) * np.cos(t), (r + .2) * np.sin(t), w / 2)] for t in q]
    e = [box(r - .2, -.7, -w * k0, r + 10, .7, w * k1, .4) for k0, k1 in ((.5, .1), (-.0, .5))]; e = [rot(e[0], 'z', 24), rot(e[1], 'z', 6)] + [rot(box(r + 9, -5 if k < 0 else -.7, -w * .5 if k < 0 else 0, r + 10.4, .7 if k < 0 else 5, w * .1 if k < 0 else w * .5, .4), 'z', 24 if k < 0 else 6) for k in (-1, 1)]; return join(*[(x[0] @ M.T + o, x[1]) for x in [outward(loft(S_))] + e])
def serti(o, d, r, L=24):
    """Embout serti de flexible : jupe à gorges et talon."""
    pr = [(r * .6, 0), (r + 1.2, 0), (r + 1.8, 1.2)]
    for k in range(3): z = 4 + k * (L - 8) / 3; pr += [(r + 1.8, z), (r + .5, z + 1), (r + .5, z + (L - 8) / 3 - 2.4), (r + 1.8, z + (L - 8) / 3 - 1.2)]
    return place(rev(pr + [(r + 1.8, L - 2), (r + .6, L), (r * .6, L)], 24), X(*o), X(*d))
def marque(P, r, texte, s0, h=4.4, ang=90, ep=.18, larg=.62, sens=1):
    """Marquage peint le long d'une durite (chemin P, rayon r) à partir de l'abscisse s0."""
    from avant import trait
    t = trait(texte, h, larg, .13, .30); m = extrude(t, ep, 0); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T, N, B = reperes(P); V = m[0]; b = t.bounds; u = s0 + (V[:, 0] - b[0]) * sens; a = np.radians(ang) + (V[:, 1] - (b[1] + b[3]) / 2) / r * sens; f = lambda A_: np.c_[tuple(np.interp(u, s, A_[:, k]) for k in range(3))]; c, n, bb = f(P), f(N), f(B); return outward((c + (n * np.cos(a)[:, None] + bb * np.sin(a)[:, None]) * (r + .15 + V[:, 2])[:, None], m[1]))
