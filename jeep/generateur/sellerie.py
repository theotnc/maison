"""Sellerie cousue : assises, dossiers et appuie-tête faits de panneaux assemblés.
Un garnissage est décrit par son contour vu de face, sa hauteur H(a, b) et l'arrondi de ses bords ; chaque panneau
bombe entre ses coutures, y plonge, et reçoit son fil point par point."""
from interieur import *
def bruit(a, b, k, lam, graine=1):
    """Ondulation douce et irrégulière de longueur d'onde lam."""
    g = np.random.default_rng(graine); o = np.zeros(len(a))
    for _ in range(k): t, f, w = g.uniform(0, 6.283), g.uniform(0, 6.283), g.uniform(.6, 1.5) * 6.283 / lam; o += np.sin((a * np.cos(t) + b * np.sin(t)) * w + f)
    return o / np.sqrt(k)
def plis(a, b, L):
    """Plis d'usage : L = [(a0, b0, angle, longueur, largeur, profondeur)]."""
    o = np.zeros(len(a))
    for a0, b0, t, l, w, h in L: c, s = np.cos(np.radians(t)), np.sin(np.radians(t)); u, v = (a - a0) * c + (b - b0) * s, -(a - a0) * s + (b - b0) * c; v = v + 6 * np.sin(u / l * 2.2); o += -h * np.exp(-(v / w) ** 2) * np.exp(-(u / l) ** 4) + h * .45 * np.exp(-((np.abs(v) - 2.1 * w) / (1.3 * w)) ** 2) * np.exp(-(u / l) ** 4)
    return o
class Housse:
    """pg : contour (a, b). H, Hr : hauteurs avant et arrière. r, rr : arrondis. d0, dr : retrait des coutures de bord."""
    def __init__(s, pg, H, r, O_, A_, B_, N_, Hr, rr=24, d0=13, dr=8):
        s.pg = shapely.geometry.polygon.orient(pg); s.H, s.Hr, s.r, s.rr, s.d0, s.dr = H, Hr, r, rr, d0, dr; s.O = X(*O_); s.R = np.stack([X(*A_), X(*B_), X(*N_)], 1); s.haut = s.pg.buffer(-d0); s.bas = s.pg.buffer(-dr)
        s.main = 1 if np.linalg.det(s.R) > 0 else -1; c = resample(s.pg.exterior.coords, 6)[:-1]; e = np.roll(c, -1, 0) - np.roll(c, 1, 0); e /= np.linalg.norm(e, axis=1)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]
        for _ in range(3): n = n * .5 + (np.roll(n, 1, 0) + np.roll(n, -1, 0)) * .25
        n /= np.linalg.norm(n, axis=1)[:, None]; s.C, s.N2 = np.vstack([c, c[:1]]), np.vstack([n, n[:1]]); s.S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.C, axis=0), axis=1))]; s.L = s.S[-1]
    def monde(s, q): return q @ s.R.T + s.O
    def bord(s, p): pt = shapely.points(p[:, :2]); d = shapely.distance(s.pg.exterior, pt); return np.where(shapely.contains(s.pg, pt), d, -d)
    def _face(s, p, H, r): k = np.clip(r - s.bord(p), 0, r * .995); return H(p[:, 0], p[:, 1]) - r + np.sqrt(r * r - k * k)
    def dessus(s, p): return s.monde(np.c_[p[:, 0], p[:, 1], s._face(p, s.H, s.r)])
    def dos(s, p): return s.monde(np.c_[p[:, 0], p[:, 1], -s._face(p, s.Hr, s.rr)])
    def cote(s, p, T=100.):
        """Plate-bande : p = (abscisse le long du contour, 0 à la couture avant, T à la couture arrière)."""
        q = np.mod(p[:, 0], s.L); c = np.c_[np.interp(q, s.S, s.C[:, 0]), np.interp(q, s.S, s.C[:, 1])]; n = np.c_[np.interp(q, s.S, s.N2[:, 0]), np.interp(q, s.S, s.N2[:, 1])]; n /= np.linalg.norm(n, axis=1)[:, None]
        f0, f1 = np.arccos(1 - s.d0 / s.r), np.arccos(1 - s.dr / s.rr); h, hr = s.H(c[:, 0], c[:, 1]), s.Hr(c[:, 0], c[:, 1]); lo = np.maximum(h - s.r + hr - s.rr, 1); l = np.clip(p[:, 1] / T, -.2, 1.2) * (s.r * f0 + lo + s.rr * f1)
        a = l < s.r * f0; b = l > s.r * f0 + lo; g = np.where(a, f0 - l / s.r, np.where(b, (l - s.r * f0 - lo) / s.rr, 0)); g = np.clip(g, 0, 1.55); rac = np.where(a, s.r, s.rr); ret = rac * (1 - np.cos(g)); m = c - n * np.where(a | b, ret, 0)[:, None]
        hm, hrm = s.H(m[:, 0], m[:, 1]), s.Hr(m[:, 0], m[:, 1]); z = np.where(a, hm - s.r + s.r * np.sin(g), np.where(b, -(hrm - s.rr) - s.rr * np.sin(g), h - s.r - (l - s.r * f0))); return s.monde(np.c_[m, z])
    def abscisse(s, p): return s.pg.exterior.line_locate_point(Point(p))
PROF = (.5, 1.4, 2.8, 4.6, 7, 10, 14, 19)
def panneau(f, pg, sgn, creux=4.6, larg=15, bomb=0., piq=(), fr=.32, relief=None, step=12, jup=4, graine=0, pas=5.5):
    """Panneau de garnissage : f(uv) surface de base, pg son contour, piq = lignes piquées internes (uv, profondeur, largeur).
    Rend la maille et la surface finie, pour y poser le fil."""
    ex = pg.exterior; pl = [shapely.linestrings(A(l)) for l, *_ in piq]; tot = ex.length
    def g(p):
        pt = shapely.points(p); d = shapely.distance(ex, pt) * np.where(shapely.contains(pg, pt), 1, -1); u = np.clip(1 - d / larg, 0, 1.15); h = -creux * u ** 2.6 + bomb * (1 - np.exp(-np.maximum(d, 0) / 45))
        s = shapely.line_locate_point(ex, pt); w = np.exp(-(np.maximum(d, 0) / 13) ** 1.5) * s_(d / 3); h += fr * w * np.sin(s / 2.35 + 1.7 * np.sin(s / 31 + graine)) * (.6 + .4 * np.sin(s / 57 + graine))
        for l, (_, pr, la) in zip(pl, piq): e = shapely.distance(l, pt); k = shapely.line_locate_point(l, pt); h += -pr * np.exp(-(e / la) ** 1.25) + fr * .8 * np.exp(-(e / 9) ** 2) * s_(e / 2) * np.sin(k / 2.2 + 1.5 * np.sin(k / 23))
        if relief is not None: h += relief(p[:, 0], p[:, 1]) * s_(np.maximum(d, 0) / 24)
        n = surf_n(f, p) * sgn; return f(p) + n * h[:, None]
    ex_ = anneaux(pg, PROF, pas)
    for l, *_ in piq:
        c = resample(A(l), pas); e = np.gradient(c, axis=0); e /= np.linalg.norm(e, axis=1)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; ex_ += [(c + n * k, pas, 0, True) for k in (-13, -9, -6, -3.8, -2, -.7, .7, 2, 3.8, 6, 9, 13)]
    return panel(g, pg, step, 0, jup, sgn, ex_, estep=pas), g
def fil(g, L, sgn, pas=5.4, l=4.3, r=.52, dec=0.):
    L = resample(A(L), 4); return couture(g(L), surf_n(g, L) * sgn, pas, l, r, dec)
def suivre(pg, e, cond=None):
    """Ligne parallèle au bord de pg, à e mm à l'intérieur ; cond(points) garde les tronçons voulus."""
    c = resample(pg.buffer(-e, join_style=2).exterior.coords, 4)
    if cond is None: return [c]
    k = cond(c[:-1]); c = c[:-1]
    if k.all(): return [np.vstack([c, c[:1]])]
    i = int(np.argmin(k)); c, k = np.roll(c, -i, 0), np.roll(k, -i); q = np.split(np.arange(len(c)), np.where(np.diff(k.astype(int)) != 0)[0] + 1); return [c[x] for x in q if k[x[0]] and len(x) > 4]
def decoupe(dom, *lignes):
    """Découpe un domaine le long de lignes de couture."""
    from shapely.ops import split
    P_ = [dom]
    for l in lignes: P_ = [g for p in P_ for g in split(p, LineString(l)).geoms]
    return P_
def garnir(h, pans, mats, cote_mat, dos_mat=None, T=100., piq={}, reliefs={}, bombs={}, creux=4.6, step=12, voisins=True, cote_step=14, coins=(), larg=15):
    """Assemble une housse : pans = panneaux du dessus, mats leur matière. Double surpiqûre de part et d'autre des coutures."""
    G = {}; dom = h.haut.exterior; add = lambda m, x: G.setdefault(m, []).append(x); sg = h.main
    for i, (pg, m) in enumerate(zip(pans, mats)):
        pg = shapely.geometry.polygon.orient(pg); ms, g = panneau(h.dessus, pg, sg, creux, larg, bombs.get(i, 0), piq.get(i, ()), relief=reliefs.get(i), graine=i + 1, step=step); add(m, ms)
        for q in suivre(pg, 4.2): add('couture', fil(g, q, sg))
        for l, pr, la in piq.get(i, ()): add('couture', fil(g, l, sg, 5.4, 4.2, .5))
    R_ = Polygon([(0, 0), (h.L, 0), (h.L, T), (0, T)]); f = lambda p: h.cote(p, T); s2 = -h.main; ds = lambda p, k: np.c_[p[:, 0], np.full(len(p), k)]
    for u0, u1 in (zip(coins, list(coins[1:]) + [coins[0] + h.L]) if len(coins) else [(0, h.L)]):
        R_ = Polygon([(u0, 0), (u1, 0), (u1, T), (u0, T)]); ms, g = panneau(f, shapely.geometry.polygon.orient(R_), s2, creux, larg, 0, (), step=cote_step, graine=9 + u0); add(cote_mat, ms); L_ = np.arange(u0 + 5, u1 - 4, 4.)
        add('couture', fil(g, np.c_[L_, np.full(len(L_), 4.2)], s2))
        if dos_mat: add('couture', fil(g, np.c_[L_, np.full(len(L_), T - 4.2)], s2))
        if len(coins): V_ = np.arange(6, T - 5, 4.); [add('couture', fil(g, np.c_[np.full(len(V_), x), V_], s2)) for x in (u0 + 4.2, u1 - 4.2)]
    if dos_mat:
        ms, g = panneau(h.dos, shapely.geometry.polygon.orient(h.bas), -sg, 3.4, 12, 0, (), step=20, graine=77); add(dos_mat, ms)
        for q in suivre(h.bas, 4.2): add('couture', fil(g, q, -sg))
    return G
T1, T2 = 'tissu_fonce', 'tissu'
def lisse(P_, ray, n=10): return poly(P_, ray, n)
def assise_av(y0):
    pg = lisse([(1098, y0 - 206), (1086, y0), (1098, y0 + 206), (1190, y0 + 254), (1420, y0 + 256), (1640, y0 + 236), (1640, y0 - 236), (1420, y0 - 256), (1190, y0 - 254)], [80, 400, 80, 120, 300, 44, 44, 300, 120], 12)
    def H(x, y): v = np.abs(y - y0); return 742 + 13 * g_((x - 1190) / 95) - 15 * s_((x - 1300) / 260) + 27 * g_((v - 204) / 44) * s_((x - 1170) / 200) - 6 * g_(v / 120) * s_((x - 1240) / 120)
    h = Housse(pg, H, 46, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), lambda x, y: np.full(np.shape(x), -640.), 22, 15, 10)
    c = lambda s: [(1700, y0 + s * 142), (1500, y0 + s * 148), (1330, y0 + s * 156), (1268, y0 + s * 160)]; tr = [(1236 - 0 * k, y0 + k) for k in (0,)]; tv = [(1252 - 26 * (abs(k) / 300) ** 1.5 + 8 * (1 - (k / 300) ** 2), y0 + k) for k in np.arange(-300, 301, 12.)]
    dom = h.haut; av, ar = sorted(decoupe(dom, tv), key=lambda g: g.centroid.x); cs = [resample(smooth_line(c(s) + [(1262, y0 + s * 160), (1200, y0 + s * 163)]), 8) for s in (1, -1)]; P_ = decoupe(ar, *cs); mid = min(P_, key=lambda g: abs(g.centroid.y - y0)); bol = [g for g in P_ if g is not mid]; pans = [av, mid] + bol
    pi = [([(x, y0 + k) for x in np.arange(1276, 1612, 12.)], 2.6, 7.) for k in (-74, 0, 74)]
    rel = {0: lambda a, b: .55 * bruit(a, b, 7, 90, 3) + plis(a, b, [(1190, y0 + 60, 82, 70, 5, .7), (1165, y0 - 90, 96, 60, 5, .6), (1215, y0 + 140, 60, 45, 4, .6)]), 1: lambda a, b: .5 * bruit(a, b, 7, 70, 5) + plis(a, b, [(1560, y0 + 30, 84, 90, 6, .9), (1500, y0 - 60, 100, 60, 5, .6)]), 2: lambda a, b: .5 * bruit(a, b, 7, 60, 7), 3: lambda a, b: .5 * bruit(a, b, 7, 60, 8)}
    i0 = h.abscisse((1640, y0 + 200)); i1 = h.abscisse((1640, y0 - 200)); return garnir(h, pans, [T1, T2, T1, T1], T1, None, 128, {1: pi}, rel, {0: 3, 1: 5, 2: 2, 3: 2}, coins=sorted((i0, i1)))
def smooth_line(P_): return doux_ligne(P_)
def doux_ligne(P_, pas=6):
    from scipy.interpolate import splprep, splev
    P_ = A(P_); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]; k = min(3, len(P_) - 1); t, _ = splprep(P_.T, u=d, k=k, s=0); return np.array(splev(np.arange(0, d[-1] + .1, pas), t)).T
INC = np.radians(19.8); U_, W_ = X(np.sin(INC), 0, np.cos(INC)), X(-np.cos(INC), 0, np.sin(INC))
def dossier_av(y0, H_=596.):
    O_ = X(1622, 0, 716); dw = lambda u: 236 + 16 * g_((u - 190) / 150) - 84 * s_((u - 300) / 270); us = np.r_[np.linspace(14, H_ - 74, 26)]
    dr = [(u, dw(u)) for u in us] + [(H_ - 34, dw(H_ - 34) - 12), (H_ - 8, dw(H_) - 52), (H_, 60)]; pt = doux_ligne([(-6, 150), (0, 190)] + dr[1:], 9); pt = pt[pt[:, 1] > 0]; pg = Polygon(np.vstack([[(-8, 0)], pt, [(H_ + 1, 0)], (pt * [1, -1])[::-1]])).buffer(-14).buffer(28).buffer(-14)
    pg = shapely.affinity.translate(pg, 0, y0)
    def galbe(u): return 15 * g_((u - 175) / 125) - 24 * s_((u - 330) / 300)
    def H(u, y): v = np.abs(y - y0); hw = dw(np.clip(u, 0, H_)); return 56 + galbe(u) + 30 * g_((v - hw + 48) / 42) * s_((u - 20) / 120) * s_((H_ - 60 - u) / 190) - 7 * g_(v / 105) * s_((u - 60) / 120) * s_((520 - u) / 200)
    Hr = lambda u, y: 50 - galbe(u) + 5 * (1 - ((y - y0) / 260) ** 2).clip(0) + 6 * g_((u - 330) / 260); h = Housse(pg, H, 42, O_, U_, (0, 1, 0), W_, Hr, 24, 14, 12)
    ci = lambda s: doux_ligne([(-60, y0 + s * 150), (60, y0 + s * 149), (240, y0 + s * 146), (400, y0 + s * 128), (470, y0 + s * 118)]); haut = [(452 + 16 * (1 - (k / 200) ** 2), y0 + k) for k in np.arange(-260, 261, 10.)]
    ht, bs = sorted(decoupe(h.haut, haut), key=lambda g: -g.centroid.x)[:2]; P_ = decoupe(bs, *[np.vstack([ci(s), [(480, y0 + s * 117)]]) for s in (1, -1)]); mid = min(P_, key=lambda g: abs(g.centroid.y - y0)); bol = [g for g in P_ if g is not mid]
    pi = [([(u, y0 + k * (1 - .14 * s_((u - 220) / 240))) for u in np.arange(26, 450 + 14 * (1 - (k / 200) ** 2), 11.)], 2.6, 7.) for k in (-72, 0, 72)]
    rel = {0: lambda a, b: .4 * bruit(a, b, 6, 80, 13), 1: lambda a, b: .5 * bruit(a, b, 7, 70, 15) + plis(a, b, [(120, y0 + 20, 88, 110, 6, .8), (90, y0 - 50, 94, 70, 5, .6), (150, y0 + 90, 82, 50, 5, .5)]), 2: lambda a, b: .5 * bruit(a, b, 7, 70, 17) + plis(a, b, [(140, y0 + 195, 90, 40, 5, .7)]), 3: lambda a, b: .5 * bruit(a, b, 7, 70, 18) + plis(a, b, [(170, y0 - 195, 90, 40, 5, .7)])}
    k = [h.abscisse((0, y0 + s * 190)) for s in (1, -1)]; return garnir(h, [ht, mid] + bol, [T1, T2, T1, T1], T1, T1, 118, {1: pi}, rel, {0: 2, 1: 5, 2: 2, 3: 2}, coins=sorted(k)), h
def appuitete(y0, ct, U, W):
    pg = lisse([(-88, y0 - 122), (-88, y0 + 122), (40, y0 + 134), (92, y0 + 100), (96, y0), (92, y0 - 100), (40, y0 - 134)], [40, 40, 60, 60, 300, 60, 60], 14)
    H = lambda u, y: 44 + 5 * s_((u + 20) / 90) - 9 * g_((y - y0) / 80) * g_((u - 5) / 60) - .0004 * (y - y0) ** 2; Hr = lambda u, y: 38 - .0011 * (y - y0) ** 2; h = Housse(pg, H, 34, ct, U, (0, 1, 0), W, Hr, 24, 11, 11)
    k = [h.abscisse((-88, y0 + s * 80)) for s in (1, -1)]; return garnir(h, [h.haut], [T1], T1, T1, 84, {}, {0: lambda a, b: .35 * bruit(a, b, 6, 60, 21)}, {0: 3}, step=11, coins=sorted(k))
def banquette_assise():
    # coins arrière dégagés pour les passages de roue ; le dessous suit la montée du plancher
    pg = lisse([(1934, -590), (1922, 0), (1934, 590), (2128, 597), (2172, 530), (2404, 530), (2404, -530), (2172, -530), (2128, -597)], [60, 900, 60, 34, 34, 34, 34, 34, 34], 14)
    dessous = lambda x, y: -np.maximum(676., np.interp(x, [2180, 2260, 2300, 2340, 2380, 2420], [583, 656, 680, 697, 709, 710]) + 2 + 20 * s_((240 - np.abs(y)) / 90))
    def H(x, y): v = np.abs(np.abs(y) - 300); return 776 + 12 * g_((x - 2010) / 80) - 16 * s_((x - 2080) / 260) - 7 * g_(v / 110) * s_((x - 2010) / 90) + 9 * g_((np.abs(y) - 560) / 60)
    h = Housse(pg, H, 44, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), dessous, 20, 15, 9)
    tv = [(2046 + 10 * np.cos((abs(k) - 300) / 95), k) for k in np.arange(-640, 641, 10.)]; av, ar = sorted(decoupe(h.haut, tv), key=lambda g: g.centroid.x); L_ = [[(2020, y), (2480, y * 1.0 + np.sign(y) * dy)] for y, dy in ((112, -8), (-112, -8), (492, 0), (-492, 0))]; P_ = sorted(decoupe(ar, *L_), key=lambda g: g.centroid.y)
    pi = lambda s: [([(x, y) for y in np.arange(s * 300 - 176, s * 300 + 177, 11.)], 2.4, 7.) for x in (2140, 2222, 2304)]; rel = {i: (lambda a, b, i=i: .5 * bruit(a, b, 7, 80, 30 + i)) for i in range(6)}
    return garnir(h, [av] + P_, [T1, T1, T2, T1, T2, T1], T1, None, 118, {2: pi(-1), 4: pi(1)}, rel, {0: 3, 1: 2, 2: 5, 3: 2, 4: 5, 5: 2}, step=14, cote_step=18, coins=sorted((h.abscisse((2404, 490)), h.abscisse((2404, -490)))))
IB = np.radians(16.7); UB, WB = X(np.sin(IB), 0, np.cos(IB)), X(-np.cos(IB), 0, np.sin(IB)); OB = X(2394, 0, 762)
def banquette_dossier():
    pg = lisse([(-4, -530), (-4, 530), (128, 532), (176, 594), (500, 582), (512, 0), (500, -582), (176, -594), (128, -532)], [36, 36, 34, 34, 74, 2000, 74, 34, 34], 14)
    def H(u, y): v = np.abs(np.abs(y) - 300); return 50 + 11 * g_((u - 160) / 110) - 9 * s_((u - 300) / 260) - 7 * g_(v / 110) * s_((u - 40) / 90) * s_((480 - u) / 120) + 8 * g_((np.abs(y) - 552) / 60)
    Hr = lambda u, y: np.full(np.shape(u), 44.); h = Housse(pg, H, 40, OB, UB, (0, 1, 0), WB, Hr, 20, 14, 10)
    tv = [(414 + 9 * np.cos((abs(k) - 300) / 95), k) for k in np.arange(-640, 641, 10.)]; bs, ht = sorted(decoupe(h.haut, tv), key=lambda g: g.centroid.x); L_ = [[(-60, y), (450, y)] for y in (112, -112, 488, -488)]; P_ = sorted(decoupe(bs, *L_), key=lambda g: g.centroid.y)
    pi = lambda s: [([(u, y) for y in np.arange(s * 300 - 174, s * 300 + 175, 11.)], 2.4, 7.) for u in (108, 188, 268, 346)]; rel = {i: (lambda a, b, i=i: .5 * bruit(a, b, 7, 80, 40 + i)) for i in range(6)}
    return garnir(h, [ht] + P_, [T1, T1, T2, T1, T2, T1], T1, None, 104, {2: pi(-1), 4: pi(1)}, rel, {0: 3, 1: 2, 2: 5, 3: 2, 4: 5, 5: 2}, step=14, cote_step=18, coins=sorted((h.abscisse((0, 490)), h.abscisse((0, -490))))), h
def sieges():
    y0 = YD; q = dict(fig='IXJ-510', acc=('conducteur (droit)', 'passager (gauche)')); mt = dict(t='rot', o=[1600, y0, 700], a=[0, 1, 0], d=26, n='Incliner le dossier', kids=1)
    G = assise_av(y0); G['peinture_noire'] = [box(1130, y0 - 222, 620, 1618, y0 + 222, 634, 5)]; pair('siege_av_assise', 'Assise de siège avant {}', 'HAB', G, (0, 0, 520), it=5, en='Seat Cushion, Front', **q)
    G, h = dossier_av(y0); pair('siege_av_dossier', 'Dossier de siège avant {}', 'HAB', G, (160, 0, 640), it=3, en='Seat Back, Front', mv=mt, **q)
    P3 = lambda u, v, w: tuple(h.monde(np.array([[u, y0 + v, w]]))[0]); ct = X(1622, 0, 716) + U_ * 700 + W_ * -2; G = appuitete(y0, ct, U_, W_); G['chrome'] = [cyl(P3(540, s * 62, -8), P3(640, s * 62, -8), 6, None, 32) for s in (1, -1)]; G['plastique_noir'] = [cyl(P3(588, s * 62, -8), P3(604, s * 62, -8), 13, 11, 40, 2.5) for s in (1, -1)] + [cast(sbx(P3(597, 78, -8), (16, 12, 9), 3), 1., 500)]
    pair('siege_av_appuitete', 'Appuie-tête avant {}', 'HAB', G, (260, 0, 860), it=1, en='Headrest, Front', **q)
    # carter latéral, levier d'inclinaison, commande de glissière
    cpg = poly([(1150, 612), (1150, 664), (1330, 676), (1500, 690), (1560, 772), (1610, 806), (1668, 800), (1684, 700), (1660, 612)], [22, 22, 60, 60, 60, 26, 26, 50, 24], 10); Dc = dedans(cpg); rc = circ(1622, 744, 30, 48)
    fc = lambda p: np.c_[p[:, 0], y0 + 246 + 13 * s_(Dc(p) / 30) - 3.5 * g_((p[:, 1] - 652 - .06 * (p[:, 0] - 1150)) / 5) * s_(Dc(p) / 20) + 4 * s_((32 - np.hypot(p[:, 0] - 1622, p[:, 1] - 744)) / 6), p[:, 1]]
    lv = cast(su(7, scy((1622, y0 + 256, 744), (1622, y0 + 276, 744), 15, 13.5, 3), sbx((1560, y0 + 275, 737), (112, 9, 26), 4, None), sbx((1512, y0 + 278, 734), (34, 13, 30), 5)), 1.5, 6000)
    ba = tube([(1300, y0 - 172, 590), (1140, y0 - 168, 586), (1104, y0 - 150, 596), (1098, y0, 600), (1104, y0 + 150, 596), (1140, y0 + 168, 586), (1300, y0 + 172, 590)], 5.5, 18, 60, 40)
    pair('siege_av_carter', 'Carter latéral de siège avant {}', 'HAB', {'garniture_noire': panel(fc, cpg, 11, 5, 14, 1, [([(1160, 652 + k), (1660, 682 + k)], 11) for k in (-8, -5, -2.5, 0, 2.5, 5, 8)] + anneaux(rc, (-6, -3, 0, 3), 7), thick=2, estep=8), 'bouton': lv}, (0, 180, 420), fig='IXJ-810', it=1, en='Shield, Seat', acc=('conducteur', 'passager'))
    gl = [cast(scut(1.5, sbx((1375, y0 + s * 170, 584), (490, 44, 28), 4), sbx((1375, y0 + s * 170, 592), (520, 30, 26), 3)), 2.2, 6000) for s in (1, -1)] + [box(1160, y0 + s * 170 - 13, 586, 1640, y0 + s * 170 + 13, 618, 4) for s in (1, -1)] + [cast(su(8, sbx((x, y0 + s * 170, z + 4), (44, 46, 9), 3), sbx((x, y0 + s * 170, (z + 574) / 2), (24, 34, 574 - z), 4)), 2., 1600) for s in (1, -1) for x, z in ((1150, 536), (1600, 508))]
    tr = [cyl((1190, y0 - 170, 612), (1190, y0 + 170, 612), 9, None, 32), cyl((1580, y0 - 170, 612), (1580, y0 + 170, 612), 9, None, 32), ba]; pair('siege_av_glissieres', 'Glissières et armature de siège avant {}', 'HAB', {'peinture_noire': gl, 'zinc': tr}, (0, 0, 260), fig='IXJ-810', it=8, en='Adjuster, Seat', acc=('conducteur', 'passager')); bolts2('siege_av_glissieres', 10, 25, [(x, y0 + s * 170, z) for s in (1, -1) for x, z in ((1150, 582), (1604, 600))], (0, 0, 1), kind='hx', t=40, n='Vis de glissière de siège', key=15)
    G = banquette_assise(); G['peinture_noire'] = [box(1960, -560, 660, 2150, 560, 674, 12), box(2140, -500, 660, 2226, 500, 674, 12)]; part('banquette_assise', 'Assise de banquette arrière', 'HAB', G, (0, 0, 520), fig='IXJ-610', it=15, en='Cushion, Rear Seat', mv=dict(t='rot', o=[1960, 0, 680], a=[0, 1, 0], d=-86, n="Basculer l'assise")); bolts('banquette_assise', 10, 30, [(1970, y, 668) for y in (-480, 480)], (0, 0, 1), kind='tx', t=61, n="Charnière d'assise de banquette", key='T50')
    G, h = banquette_dossier(); P3 = lambda u, v, w: tuple(h.monde(np.array([[u, v, w]]))[0]); G['moquette'] = [at(extrude(lisse([(-516, -246), (516, -246), (518, -118), (582, -74), (572, 246), (-572, 246), (-582, -74), (-518, -118)], [16] * 8, 14), 10, 2), P3(250, 0, -40), tuple(-WB), tuple(UB))]; G['plastique_noir'] = [at(cast(scut(1, sbx((0, 0, 4), (92, 40, 10), 4), sbx((0, 4, 10), (66, 20, 14), 5)), 1.4, 1800), P3(512, s * 500, 0), tuple(UB), tuple(WB)) for s in (1, -1)]
    part('banquette_dossier', 'Dossier de banquette arrière (rabattable)', 'HAB', G, (160, 0, 640), fig='IXJ-610', it=1, en='Back, Rear Seat', mv=dict(t='rot', o=[2410, 0, 760], a=[0, 1, 0], d=-74, n='Rabattre le dossier')); bolts('banquette_dossier', 10, 25, [(2400, s * 526, 770) for s in (1, -1)], (0, 1, 0), kind='tx', t=27, n='Pivot de dossier de banquette', key='T45')
def build(): sieges()
