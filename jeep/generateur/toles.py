"""Tôles extérieures en cage : pour chaque panneau, des blocs de quadrilatères dont les lignes suivent les plis, le contour des vitres et les passages de roue."""
from surf import *
from cage import *
from cage import _anneau
X = lambda *a: np.array(a, float)
lin = lambda a, b, n: np.linspace(X(*a), X(*b), n + 1)
RANGS = (-14, 0, 6.5, 13, 27)      # rangées du pli de ceinture, en mm au-dessus de crease(x)
def bornes(c, z):
    """Abscisse d'une ligne montante c (u, v) à la hauteur z."""
    c = A(c, float); c = c if c[0, 1] < c[-1, 1] else c[::-1]; return float(np.interp(z, np.maximum.accumulate(c[:, 1]), c[:, 0]))
def rang(zf, g, d, pas):
    """Rangée horizontale z = zf(x) entre deux bords montants g et d, échantillonnée par pas."""
    xg, xd = 0., 0.; zg = zd = 0.
    for _ in range(12): xg = bornes(g, zf(xg)); xd = bornes(d, zf(xd))
    x = xg + pas(xd - xg); return np.c_[x, [zf(t) for t in x]]
def empiler(plan, L):
    """Bande de quadrilatères entre des rangées successives."""
    plan.grille(np.stack(L, 1)); return plan
def decale(c, d, a=None, b=None):
    """Ligne parallèle à c, à d mm sur sa gauche ; a et b fixent ses extrémités."""
    c = A(c, float); t = unit(np.diff(c, axis=0)); n = np.c_[-t[:, 1], t[:, 0]]; m = np.vstack([n[:1], (n[1:] + n[:-1]) / np.maximum(1 + (n[1:] * n[:-1]).sum(1), .35)[:, None], n[-1:]]); o = c + m * d
    if a is not None: o[0] = a
    if b is not None: o[-1] = b
    return o
# ---------- capot ----------
def capot(pg):
    b = lambda x: 245 + (x + 600) * .075; e = lambda x: float(seam_y(x)) - 2.5; av = lambda t: -620 + 34 * t * t + 2.5; ar = lambda t: 486 + 52 * t * t - 2.5
    def lignes(x): B, E = b(x), e(x); m = np.linspace(B + 12, E - 112, 4); return np.r_[0, B * .3, B * .6, B - 38, B - 26, B - 13, B, m, E - 66, E - 32, E - 11, E]
    ps = Pas((11, 24, 42, 66, 95, 130, 180, 250), 6, (70, 30, 11)); G = []
    for r in range(ps.nb()):
        y = lignes(0.)
        for _ in range(8):
            t = y / np.array([e(v) for v in np.linspace(-600, 500, 1)])[0]; t = np.clip(t, 0, 1); xa, xr = av(t), ar(t); x = np.array([a + ps(z - a)[r] for a, z in zip(xa, xr)]); y = np.array([lignes(v)[k] for k, v in enumerate(x)])
        G.append(np.c_[x, y])
    G = np.stack(G, 1); G = np.concatenate([G[:0:-1] * [1, -1], G]); return tole(Plan().grille(G), hood, pg, 5, 14, 1, 'capot')
# ---------- aile avant ----------
def aile(pf, f, zv):
    arche = lambda a, b, r=0, via=None: arc(Polygon(np.vstack([FLARE_F[1], [(300, 300), (-300, 300)]])).buffer(14 + r), a, b, via); c = _anneau(pf); mx = lambda v: float(np.asarray(zv(np.array([v[0]]), np.array([v[1]]))).ravel()[0])
    U = lambda k: (lambda x: mx((x, float(crease(x)) + k))); R = 75; z0, z3 = 640., 432.; ou = lambda r: shapely.LineString(_anneau(Polygon(np.vstack([FLARE_F[1], [(300, 300), (-300, 300)]])).buffer(14 + r)))
    pt = lambda r, z, s: max((q for q in shapely.get_coordinates(ou(r).intersection(shapely.LineString([(-900, z), (900, z)]))).tolist()), key=lambda q: s * q[0]); p = Plan()
    g = lin((-554, z0), (-554, 1127.5), 1); d = arc(c, (599, 432), (574, 1127.5), (560, 700)); B1, B2 = (-343, 858), (303, 850); A1, A2 = (-293, 802), (250, 796)
    ray = (0, 11, 40, R); na, nt, nr = Pas((11, 34), 3), Pas((), 10), Pas((11, 34), 5); L = []
    for r in ray:      # rangs concentriques autour de la roue
        k = r / R; m1, m2 = X(*A1) + (X(*B1) - A1) * k, X(*A2) + (X(*B2) - A2) * k; a, z = pt(r, z0, -1), pt(r, z3, 1); L.append(np.vstack([sur(arche(a, m1, r), na)[:-1], sur(arche(m1, m2, r), nt)[:-1], sur(arche(z, m2, r), nr)[::-1]]))
    p.anneau(*L, ferme=False); E = L[-1]; ia, ir = na.nb() - 1, na.nb() - 1 + nt.nb() - 1; B1, B2 = E[ia], E[ir]
    pf_, pr_ = Pas((11,), 2), Pas((), 3, (45, 11)); F1, D1 = X(-554, 866), X(bornes(d, 862), 862)
    p.bloc(sur(lin((-554, z0), E[0], 1), pf_), sur(lin(F1, B1, 1), pf_), sur(lin((-554, z0), F1, 1), na), E[:ia + 1])
    p.bloc(sur(lin(E[-1], (d[0][0], z3), 1), pr_), sur(lin(B2, D1, 1), pr_), E[ir:][::-1], sur(arc(c, d[0], D1), nr))
    bas = np.vstack([sur(lin(F1, B1, 1), pf_)[:-1], E[ia:ir + 1], sur(lin(B2, D1, 1), pr_)[1:]]); fr = bas[:, 0] - bas[0, 0]
    col = lambda L: np.r_[0, 11, fr[2:-2], L - 11, L]      # colonnes verticales, sauf les deux dernières qui suivent la porte
    H = [rang(U(k), g, d, col) for k in RANGS[:4]]; gg, dd = X([-554, F1[1]], [-554, H[0][0, 1]]), arc(c, D1, H[0][-1]); G = coons(bas, H[0], sur(gg, 2), sur(dd, 2)); p.grille(G)
    v13 = lambda x: U(13)(x); H += [rang(lambda x, q=q: v13(x) + (1000 - v13(x)) * q if v13(x) < 990 else v13(x) + 10 * q + 5 * q, g, d, col) for q in (.5, 1.)] + [rang(lambda x, v=v: v, g, d, col) for v in (1015, 1030, 1045, 1062, 1088, 1116.5, 1127.5)]
    empiler(p, H); return tole(p, f, pf, 3.5, 16, -1, 'aile')
# ---------- portes ----------
def ceinture(p, g, d, haut, pas, bas=None, rangs=RANGS, fg=(.5,)):
    """Rangées horizontales du pli de caisse jusqu'à la ligne haut (déjà échantillonnée) ; rend la rangée la plus basse."""
    H = [rang(lambda x, k=k: float(crease(x)) + k, g, d, pas) for k in rangs]; H += [H[-1] + (haut - H[-1]) * q for q in fg] + [haut]; empiler(p, H); return H[0]
def renfoncement(w, o, R, ks=(11, 5.5), lim=(.42, .8)):
    """Anneaux intermédiaires entre le bord de vitre w et le contour o : le bord R du renfoncement et les rangées de sa marche,
    pris sur les rayons w -> o (à défaut de place, une fraction du rayon)."""
    seg = shapely.linestrings(np.stack([w, o], 1)); l = np.linalg.norm(o - w, axis=1)
    def t(k):
        i = shapely.intersection(seg, R.buffer(-k).exterior); return np.array([0 if g.is_empty else np.linalg.norm(shapely.get_coordinates(g) - p, axis=1).max() for g, p in zip(i, w)]) / l
    r = np.clip(t(0), *lim); T = [t(k) for k in ks] + [r]; ok = np.all([T[0] > .08] + [y - x > .02 for x, y in zip(T, T[1:])], axis=0); T = [np.where(ok, x, r * (.55 + .45 * n / len(ks))) for n, x in enumerate(T)]
    return [w] + [w + (o - w) * x[:, None] for x in T]
def porte(nm, contour, WF, RF, f):
    av = nm == 'av'; pg = Polygon(contour).buffer(0).buffer(-2.6); c = _anneau(pg); p = Plan(); zb = (1066., 1072.) if av else (1078., 1086.)
    if av:      # repères face à face : bord de vitre, renfoncement, contour
        BF, BR, TR = (604, 457), (1570, 457), (1628, 1544); w = [(768, 1124), (806, 1262), (1092, 1484), (1566, 1505), (1503, 1123)]; o = [(797, 1268), (1068, 1503), TR]
        ps = [Pas((22, 52), 2, (18,)), Pas((18,), 3, (60, 26)), Pas((26, 62), 5, (40, 14)), Pas((14, 40), 4, (64, 38, 16)), Pas((14, 46), 7, (46, 14))]; g = arc(c, BF, (640, 1119), (556, 900)); d = arc(c, BR, TR, (1570, 1000)); via = [(640, 1120), None, None, None]
    else:
        BF, BR, TR = (1570, 457), (2015, 457), (2324, 1557); w = [(1648, 1128), (1669, 1514), (2277, 1526), (2305, 1140)]; o = [(1634, 1550), TR]
        ps = [Pas((16, 38, 64), 4, (40, 14)), Pas((14, 40), 6, (40, 14)), Pas((14, 40), 4, (64, 38, 16)), Pas((14, 46), 7, (46, 14))]; g = arc(c, BF, (1634, 1550), (1570, 1000)); d = arc(c, BR, TR, (2400, 1000)); via = [None] * 3
    dh = d if av else d[d[:, 1] > 960]; o = [X(bornes(g, zb[0]), zb[0]), *o, X(bornes(dh, zb[1]), zb[1])]; m = len(ps)
    O = np.vstack([sur(arc(c, o[i], o[i + 1], via[i]), Courbe((), 5) if av and not i else ps[i])[:-1] for i in range(m - 1)] + [sur(lin(o[-1], o[0], 1), ps[-1])[:-1]]); p.anneau(*renfoncement(tour(WF, w, ps)[0], O, RF), O)
    i = sum(q.nb() - 1 for q in ps[:-1]); haut = np.vstack([O[i:], O[:1]])[::-1]; q = ps[-1]; pc = Pas(q.f[::-1], q.n, q.d[::-1]); h0 = ceinture(p, g, dh, haut, pc)
    if av: p.bloc(sur(arc(c, BF, BR), pc), h0, sur(arc(c, BF, h0[0]), Pas((11, 34), 6)), sur(arc(c, BR, h0[-1]), Pas((11, 34), 6)))
    else:      # cinq coins : un pôle à cinq branches, et deux rangées parallèles au passage de roue
        K = (2389, 913); ch = arc(c, BR, K); S = sur(ch, [285])[0]; b = np.vstack([sur(arc(ch, BR, S), Pas((11, 34), 2))[:-1], sur(arc(ch, S, K), Courbe((), 4, (34, 11)))]); bs, dd, gg = arc(c, BR, BF), arc(c, K, h0[-1]), arc(c, BF, h0[0])
        r1, r2 = (decale(b, k, sur(bs, [k])[0], sur(dd, [k * .9])[0]) for k in (12, 40)); empiler(p, [b, r1, r2]); P, E = r2[4], X(bornes(gg, r2[4][1] - 8), r2[4][1] - 8); m = sur(lin(E, P, 1), Pas((11, 34), 3)); v = lin(P, h0[5], 2)
        p.bloc(sur(arc(c, BF, r2[0]), Pas((11, 34), 3)), m, sur(arc(c, BF, E), Pas((11, 34), 2)), r2[:5]); p.bloc(m, h0[:6], sur(arc(c, E, h0[0]), 2), v); p.bloc(r2[4:], h0[5:], v, sur(arc(c, r2[-1], h0[-1]), 2))
    return tole(p, f, pg.difference(WF), 3.5, 20, -1, 'porte_' + nm)
# ---------- custode ----------
def custode(contour, WQ, RQ, f, xe, trappe=None):
    """Panneau de custode : anneau autour de la vitre, pli de ceinture, arc concentrique au passage de roue et bloc de la trappe à carburant."""
    pg = contour; c = _anneau(pg); p = Plan(); T = trappe or (2981, 812, 3159, 977); xd = 3288.
    top = max(c[c[:, 0] > 2900].tolist(), key=lambda q: q[1] + .4 * q[0]); tl = min(c[c[:, 1] > 1500].tolist(), key=lambda q: q[0] - .3 * q[1]); g = arc(c, (2023, 457), tl, (2400, 1000)); gh = g[g[:, 1] > 940]; d = arc(c, (xd, 560), top, (3300, 900)); d = np.maximum.accumulate(d, 0) * [0, 1] + d * [1, 0]
    # colonnes : absolues à droite (trappe), régulières à gauche
    zb = lambda x: 1086 - 14 * (x - 2400) / 900.; col = lambda a, b: np.r_[a, a + 14, a + 46, np.linspace(a + 46, 2900, 7)[1:], T[0], np.linspace(T[0], T[2], 5)[1:], 3232, b - 13, b]
    def ligne(zf): a, b = 0., 0.; a = b = 1000.; L = rang(zf, gh, d, lambda l: np.array([0, l])); return np.c_[col(L[0, 0], L[1, 0]), [zf(t) for t in col(L[0, 0], L[1, 0])]]
    bas = ligne(zb); O = [bas[0], X(*tl), X(*top), bas[-1]]; ps = [Pas((14, 38, 60), 4, (40, 14)), Pas((14, 42), 7, (42, 14)), Pas((14, 40), 4, (60, 36, 14))]; w = [(2453, 1146), (2362, 1520), (3049, 1520), (3176, 1152)]
    W, ic = tour(WQ, w, ps + [2]); W = W[:ic[3]]; bw = sur(arc(WQ, w[3], w[0], (2800, 1149)), 200); fr = (bas[-1, 0] - bas[::-1, 0]) / (bas[-1, 0] - bas[0, 0]); bw = sur(arc(WQ, w[3], w[0], (2800, 1149)), fr * longueur(arc(WQ, w[3], w[0], (2800, 1149)))[-1])
    o = np.vstack([sur(arc(c, O[i], O[i + 1], v), ps[i])[:-1] for i, v in ((0, (2370, 1300)), (1, (2700, 1569)), (2, (3200, 1340)))] + [bas[::-1][:-1]]); w_ = np.vstack([W, bw[:-1]]); p.anneau(*renfoncement(w_, o, RQ), o)
    H = [ligne(lambda x, k=k: float(crease(x)) + k) for k in RANGS]; empiler(p, H + [(H[-1] + bas) / 2, bas]); h0 = H[0]
    # passage de roue
    ar = Polygon(np.vstack([FLARE_R[1], [(2900, 300), (2200, 300)]])).buffer(14); aa = arc(ar.boundary, (2097, 457), (2968, 560), (2576, 842)); aa = aa[(aa[:, 1] > 457) | (aa[:, 0] > 2500)]; aa = np.vstack([[np.interp(457, *zip(*sorted((q[1], q[0]) for q in aa if q[0] < 2200))), 457], aa[(aa[:, 1] > 460) & ((aa[:, 1] > 563) | (aa[:, 0] < 2700))], [np.interp(560, *zip(*sorted((q[1], q[0]) for q in aa if q[0] > 2900))), 560]])
    ir = 9; K, B2 = X(2396, 915), X(2900, 795); K = X(*shapely.line_interpolate_point(shapely.LineString(c), shapely.line_locate_point(shapely.LineString(c), shapely.Point(*K))).coords[0])
    AK, AB = X(2372, 836), X(2838, 778); r1, r3 = Courbe((11, 34), 7), Pas((), 3, (34, 11)); xs = h0[:ir, 0]; aut = arc(aa, AK, AB); hb = arc(ar.buffer(60).boundary, (2440, 902), B2, (2600, 902)); hb = np.vstack([K, [(2425, 909)], hb[1:-1], B2]); t2 = np.r_[0, 14, 46]; L2 = longueur(hb)[-1]; t2 = np.r_[t2, np.linspace(46, L2, 7)[1:]]; ob = sur(hb, t2)
    L2a = longueur(aut)[-1]; ia = sur(aut, Courbe((14, 44), 6)); fd = X(aa[-1, 0] + 58, 560)
    inn = np.vstack([sur(arc(aa, aa[0], AK), r1)[:-1], ia[:-1], sur(arc(aa, AB, aa[-1]), r3)]); od = shapely.LineString(_anneau(ar.buffer(60))); ext3 = sur(np.vstack([B2, *[q for q in arc(ar.buffer(60).boundary, B2, (fd[0], 560), (2960, 700))[5:-5:4]], fd]), r3)
    out = np.vstack([sur(arc(g, g[0] if g[0, 1] < 500 else g[-1], K), r1)[:-1], ob[:-1], ext3]); n1 = r1.nb() - 1; lw = np.linalg.norm(out - inn, axis=1); k = np.clip((np.arange(len(inn)) - n1) / 3, 0, 1)
    R = [inn, *[inn + (out - inn) * ((1 - k) * a / lw + k * b)[:, None] for a, b in ((11 + 0 * lw, 11 / 60.), (.48 * lw, .45), (lw - 12, .72))], out]; p.anneau(*R, ferme=False)
    # au-dessus, à droite, et sous la trappe
    it = 8; zr = np.r_[795, T[1], np.linspace(T[1], T[3], 4)[1:], 0]; m = len(zr); T2 = h0[it]; cg = lin(B2, T2, 1); zr = np.r_[zr[:-1], T2[1]]; mid = np.stack([np.interp(zr, [795, T2[1]], [B2[0], T2[0]]), zr], 1)
    p.bloc(ob, h0[:it + 1], sur(arc(c, K, h0[0]), m - 1), mid);
    cx = h0[it:, 0]; G = np.stack([np.c_[np.full(m, x), np.r_[zr[:-1], z]] for x, z in zip(cx, h0[it:, 1])]); G[0] = mid; G[-1, :, 0] = [bornes(d, z) for z in G[-1, :, 1]]; p.grille(G, [(1, 5, 1, 4)] if trappe else ())
    bv = np.c_[np.r_[np.linspace(fd[0], xd - 13, len(cx) - 1), xd], np.full(len(cx), 560.)]
    p.bloc(bv, G[:, 0], ext3[::-1], np.c_[[bornes(d, z) for z in sur(lin((0, 560), (0, 795), 1), Pas((11, 34), 3))[:, 1]], sur(lin((0, 560), (0, 795), 1), Pas((11, 34), 3))[:, 1]])
    return tole(p, f, pg, 3.5, 16, -1, 'custode' + ('_g' if trappe else '_d'))
# ---------- pavillon ----------
def pavillon(pg, f):
    c = _anneau(pg); av, ar = c[c[:, 0] < 1500], c[c[:, 0] > 2900]; av, ar = av[np.argsort(av[:, 1])], ar[np.argsort(ar[:, 1])]; m = c[:, 1].max(); v = [0]
    for r in (215 * 1.05, 430 * 1.05): v += [r - 34, r - 24, r - 14, r + 14, r + 24, r + 34, *([338] if r < 300 else [])]
    v += [535, 560, 588, 616, 644, 670, m - 11, m]; v = np.r_[-np.array(v[:0:-1]), v]; G = []
    for y in v: a, b = np.interp(y, av[:, 1], av[:, 0]), np.interp(y, ar[:, 1], ar[:, 0]); G.append(np.c_[np.r_[a, a + 11, a + 34, a + 80, a + 150, 1240, 1400, 1545, 1560, 1575, 1590, 1606, *np.linspace(1606, 3012, 9)[1:], 3030, 3045, 3060, b - 28, b - 11, b], np.full(26, y)])
    return tole(Plan().grille(np.stack(G)), f, pg, 2, 12, 1, 'pavillon')
# ---------- hayon ----------
def hayon(pg, wh, lp, f, ye):
    c = _anneau(pg); p = Plan(); zb = 1096.; pts = shapely.LineString(np.vstack([c, c[:1]])); hy = lambda z: max(q[0] for q in shapely.get_coordinates(pts.intersection(shapely.LineString([(0, z), (900, z)]))))
    from formes import arrondi
    yb = hy(1000.); zs = c[(np.abs(c[:, 0]) > yb + 20) & (c[:, 1] < 1090)][:, 1].min(); col = X(0, 65, 130, 195, 290, 390, 490, 590); sym = lambda q: np.vstack([q[:0:-1] * X(-1, 1), q])
    dem = lambda z: np.c_[np.r_[col, yb - 34, yb - 11, yb, yb + 14, yb + 14 + (hy(z) - yb - 14) * .5, hy(z) - 12, hy(z)], np.full(15, z)]
    # moitié droite, du milieu bas au milieu haut : anneaux de la marche de lunette, puis montant, dessus et coins en blocs séparés
    def demi(k):
        a = _anneau(wh.buffer(k) if k else wh); (q1, h1), (q2, h2) = arrondi(a, (669, 1150), 60), arrondi(a, (572, 1540), 60); z0, z1 = a[:, 1].min(), a[:, 1].max(); cote = sur(arc(a, q1, q2, (620, 1340)), Pas((h1, h1 + 32), 3, (h2 + 32, h2))); return np.vstack([np.c_[col, np.full(8, z0)], sur(arc(a, q1, (0, z0), (300, z0)), [h1]), cote, sur(arc(a, q2, (0, z1), (300, z1)), Pas((h2, h2 + 32), 4))[1:]]) * X(1, 1)
    L = [demi(k) for k in (0, 15, 20.5, 26)]; R = L[-1]; ic, it = 9, 16; bas = dem(zb); e = unit(np.roll(c, -1, 0) - c); an = np.abs(cr2(np.roll(e, 1, 0), e)) * ((c[:, 0] > 500) & (c[:, 1] > 1500)); co = c[an.argmax()]; ligne = lambda u, v, t: u + (v - u) * A(t, float)[:, None]
    cote = arc(c, bas[-1], co, (760, 1300)); dessus = arc(c, co, (0, c[:, 1].max()), (300, 1590)); lc = longueur(cote)[-1]; PA, PB, PT = (sur(q, [d])[0] for q, d in ((cote, 46.), (cote, lc - 34), (dessus, 58.))); t = (bas[9:, 0] - bas[9, 0]) / (bas[-1, 0] - bas[9, 0]); lA, lB = ligne(R[ic], PA, t), ligne(R[it], PB, [0, .2, .4, .6, .82, 1]); mi = [0, .5, 1]
    for s in (1, -1):
        M = X(s, 1); p.anneau(*[q * M for q in L], ferme=False); p.grille(regle(bas[:10], R[:10], mi) * M); p.bloc(bas[9:] * M, lA * M, ligne(bas[9], R[ic], mi) * M, sur(cote, [0, 23, 46]) * M)
        p.bloc(lA * M, lB * M, R[ic:it + 1] * M, sur(arc(cote, PA, PB), Pas((38,), 5, (34,))) * M); p.bloc(lB * M, sur(dessus, [58, 46, 34, 22, 10, 0]) * M, ligne(R[it], PT, mi) * M, sur(cote, [lc - 34, lc - 13, lc]) * M); h = longueur(dessus)[-1]; n = len(R) - it - 1; p.grille(regle(R[it:], sur(dessus, np.r_[58, np.linspace(94, h, n)]), mi) * M)
    s1, s0, bas = sym(dem(zs + 11)), sym(dem(zs)), sym(bas); empiler(p, [s0, s1, (s1 + bas) / 2, bas]); lb = s0[4:-4]
    # sous la marche des feux : grille, et anneaux autour du logement de plaque
    zz = [702., 713, 740, 772, 806, 868.5, 931, 993.5, zs - 14, zs]; zz[0] = float(c[:, 1].min()); G = np.stack([np.c_[np.full(10, y), zz] for y in lb[:, 0]]); G[:, :, 0] *= 1; p.grille(G, [(7, 13, 4, 8)]); b = lp.bounds
    ext = np.vstack([np.c_[G[7:13, 4]], G[13, 4:8], G[13:7:-1, 8], G[7, 8:4:-1]]); u = lambda k: np.vstack([np.c_[np.r_[b[0] + k, np.linspace(-1, 1, 7)[1:-1] * (b[2] - 40), b[2] - k], np.full(7, b[1] + k)][:-1], np.c_[np.full(5, b[2] - k), np.r_[b[1] + k, np.linspace(b[1] + 40, b[3] - 40, 3), b[3] - k]][:-1], np.c_[np.r_[b[2] - k, np.linspace(1, -1, 7)[1:-1] * (b[2] - 40), b[0] + k], np.full(7, b[3] - k)][:-1], np.c_[np.full(5, b[0] + k), np.r_[b[3] - k, np.linspace(b[3] - 40, b[1] + 40, 3), b[1] + k]][:-1]])
    L = [ext, u(-9), u(0), u(5), u(10), u(22)]; p.anneau(*L); q = L[-1]; gx, gz = q[:7, 0], q[6:11, 1]; p.grille(np.stack([np.c_[np.full(5, x), gz] for x in gx])); return tole(p, f, pg, 4, 22, 1, 'hayon')
