"""Roue 15×7 à cinq branches doubles et pneu 225/75 R15 tout-terrain. Repère local : axe Z = axe de roue vers l'extérieur."""
from kit import *
from kit import S as Champ
X = lambda *a: np.array(a, float)
ANG = np.arange(5) * 72 + 90.
def jante():
    ja = [(172, -92), (182, -94.5), (188, -93), (190.5, -90), (190.5, -84), (187, -72), (182, -60), (177, -46), (171, -30), (170, -8), (170, 34), (175, 50), (185, 64), (190.5, 72), (191, 84), (192.5, 89), (197, 90.5), (203, 90), (207.5, 91.5), (208.5, 94.5), (206, 97), (199, 97.5), (189, 97), (184.5, 95.5), (182.5, 91), (181, 78), (176, 66), (169, 57), (164, 45), (163.5, 30), (163.5, -8), (165, -32), (170, -48), (175, -62), (180, -76), (182, -86), (180, -89.5)]
    jan = outward(rev(fillet(ja, 3, True, 3), 144, closed=True))
    def rayon(a):
        c, s_ = np.cos(a), np.sin(a)
        def f(p):
            s = p[:, 0] * c + p[:, 1] * s_; t = np.abs(-p[:, 0] * s_ + p[:, 1] * c); z = p[:, 2]
            w = np.interp(s, [30, 62, 100, 150, 180], [20, 25.5, 28, 36, 46]); zc = np.interp(s, [30, 80, 140, 180], [36, 41, 49, 52]); g = lambda qx, qz, r: np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
            d = g(t - w + 6, np.abs(z - zc) - 9 + 5, 5); e = np.hypot((t - (w - 8.5)) * .92, (z - zc - 11) * .8) - 8.2; k = 7.; h = np.maximum(k - np.abs(d - e), 0) / k; d = np.minimum(d, e) - h * h * k * .25
            return np.maximum(d, np.maximum(s - 178, 34 - s)).astype(np.float32)
        q = [X(c, s_, 0) * r + X(-s_, c, 0) * t + X(0, 0, z) for r in (34, 180) for t in (-50, 50) for z in (24, 76)]; return Champ(f, np.min(q, 0), np.max(q, 0))
    fut = Champ(lambda p: np.maximum(np.abs(np.hypot(p[:, 0], p[:, 1]) - 171.5) - 5, np.abs(p[:, 2] - 48) - 16).astype(np.float32), (-177, -177, 30), (177, 177, 66))
    A5 = np.radians(ANG); trous = [scy((57.15 * np.cos(a), 57.15 * np.sin(a), 10), (57.15 * np.cos(a), 57.15 * np.sin(a), 90), 7.5, None, 0) for a in A5] + [scy((57.15 * np.cos(a), 57.15 * np.sin(a), 41), (57.15 * np.cos(a), 57.15 * np.sin(a), 90), 15.5, None, 2.5) for a in A5]
    moy = su(8, scy((0, 0, 30), (0, 0, 47), 79, 76, 7), *[rayon(a) for a in A5], fut); moy = scut(3, moy, scy((0, 0, 10), (0, 0, 80), 36.5, None, 0), *trous); moy = cast(moy, 2.1, 34000)
    a = np.radians(54.); o = X(168 * np.cos(a), 168 * np.sin(a), 50); d = X(-.35 * np.cos(a), -.35 * np.sin(a), 1); d /= np.linalg.norm(d)
    valve = [place(turn([(6.5, 0), (6.5, 5), (5, 8), (4.2, 26), (4.2, 30)], 1, 20), o, d)]; bouchon = [place(turn([(4.4, 0), (4.4, 10), (3.4, 12)], .8, 20), o + d * 29, d)]
    b = np.radians(np.linspace(196, 212, 14)); masse = loft([[(r * np.cos(t), r * np.sin(t), z) for r, z in ((184, 90), (190, 96), (190, 99.5), (184, 98.5), (181, 93))] for t in b])
    return {'jante': [jan, moy], 'caoutchouc': valve + bouchon, 'plomb': outward(masse)}
def cache():
    c = su(3, scy((0, 0, 44), (0, 0, 54), 37.5, None, 3), scy((0, 0, 50), (0, 0, 60), 27, 25, 4)); c = scut(3, c, *[ssph((47 * np.cos(a), 47 * np.sin(a), 66), 20) for a in np.radians(ANG)])
    from avant import jeep
    return {'enjoliveur': cast(c, 1.1, 9000), 'logo': [move(extrude(jeep(9.5), .9, .25), 0, 0, 59.7)]}
_V = [0, 40, 78, 90, 98, 105, 112, 120]; _R = [359, 357.6, 353.5, 350.4, 346.2, 340.6, 334.4, 327]; _Z = [0, 40, 77.6, 88.6, 95.2, 99.6, 102.8, 105.4]
def bande(v, off=0):
    """Profil de bande de roulement déroulé : v abscisse, off retrait suivant la normale."""
    a = np.abs(v); f, g = interp(list(zip(_V, _R))), interp(list(zip(_V, _Z))); r, z = f(a), g(a); dr, dz = f(a + .5) - f(np.maximum(a - .5, 0)), g(a + .5) - g(np.maximum(a - .5, 0)); n = np.hypot(dr, dz); return r - off * dz / n, np.sign(v) * (z + off * dr / n)
def flanc(r): return interp([(206, 91), (212, 96.5), (224, 102.5), (244, 108.5), (268, 112), (290, 111.6), (310, 108.8), (327, 104.6)])(r)
def pneu(n=66):
    pas = 2 * np.pi * 359 / n; v = np.linspace(-120, 120, 61); rb, zb = bande(v, 9.4); G = []
    ra = np.r_[np.linspace(207, 222, 7), np.linspace(226, 326, 46)]; rel = sum(1.1 * np.exp(-((ra - c) / 1.3) ** 2) for c in (231, 236.5, 241, 318, 322)) + .8 * sig2((ra - 283) / 3) * sig2((317 - ra) / 3); za = flanc(ra) + rel
    prof = [(196, 84), (206, 90)] + list(zip(ra, za)) + list(zip(rb[::-1], zb[::-1])) + [(a, -b) for a, b in list(zip(ra, za))[::-1]] + [(206, -90), (196, -84), (212, -78), (240, -98), (290, -101), (330, -88), (341, -50), (342, 0), (341, 50), (330, 88), (290, 101), (240, 98), (212, 78)]
    G.append(outward(rev(prof, 150, closed=True)))
    def f(p): r, z = bande(p[:, 1]); t = p[:, 0] / 359; return np.c_[r * np.cos(t), r * np.sin(t), z]
    p_ = pas; fente = lambda x0, y0, x1, y1, w=.55: LineString([(x0, y0), (x1, y1)]).buffer(w, cap_style=2)
    motif = []; centre = Polygon([(1.6, -19), (p_ * .60, -21), (p_ * .80, -9), (p_ * .74, 2), (p_ * .98, 8), (p_ * .92, 20), (p_ * .34, 21), (p_ * .16, 8), (p_ * .24, -3), (1.0, -9)])
    motif.append(centre.difference(union(fente(p_ * .30, -30, p_ * .46, 1), fente(p_ * .50, 2, p_ * .66, 30))))
    for s in (1, -1):
        d = 0 if s > 0 else p_ * .5; inter = Polygon([(2, 27), (p_ * .78, 26), (p_ * .96, 38), (p_ * .90, 55), (p_ * .30, 57), (p_ * .12, 45)]).difference(union(fente(p_ * .36, 20, p_ * .50, 44), fente(p_ * .62, 38, p_ * .70, 62)))
        for k, (l0, l1) in enumerate(((.05, .47), (.55, .95))):
            ep = Polygon([(p_ * l0, 63), (p_ * l1, 61), (p_ * (l1 + .03), 84), (p_ * (l1 + .02), 110 if k else 101), (p_ * (l0 + .06), 111 if k else 102), (p_ * (l0 + .05), 84)]).difference(fente(p_ * (l0 + l1) / 2, 50, p_ * (l0 + l1 + .05) / 2, 80)); motif.append(shapely.affinity.translate(shapely.affinity.scale(ep, 1, s, origin=(0, 0)), d, 0))
        motif.append(shapely.affinity.translate(shapely.affinity.scale(inter, 1, s, origin=(0, 0)), d, 0))
    un = join(*[panel(f, g.buffer(-.5).buffer(.5, quad_segs=2) if g.geom_type == 'Polygon' else g, 18, .9, 9.2, 1, estep=11, arr=(50, 90)) for g in motif]); 
    G += [rot(un, 'z', 360 * i / n) for i in range(n)]
    # inscriptions en relief sur le flanc extérieur
    from avant import trait
    def lettre(p, a0, r0): t = a0 - p[:, 0] / r0; r = r0 + p[:, 1]; return np.c_[r * np.cos(t), r * np.sin(t), flanc(r) + 1.7]
    for txt, a0, h in (('ALL TERRAIN', 90, 17), ('225/75R15', 270, 17), ('M+S', 0, 12), ('TUBELESS', 180, 10)):
        g = trait(txt, h, .95, .2, .3); g = getattr(g, 'geoms', [g]); G += [panel(lambda p, a0=np.radians(a0): lettre(p, a0, 300.), q, 6, .5, 1.6, -1, estep=3, arr=(60, 90)) for q in g]
    return {'pneu': G}
def sig2(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
if __name__ == '__main__':
    import time; t = time.time()
    for f in (jante, cache, pneu):
        g = f(); print(f.__name__, {k: sum(len(m[1]) for m in (v if isinstance(v, list) else [v])) for k, v in g.items()}, round(time.time() - t, 1))
