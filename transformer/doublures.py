"""Envers des tôles : cadres emboutis sous les pétales et le dosseret du capot, passage de roue, flasque et jambes de force des ailes. Repère de la voiture."""
from peau import *
from organes_robot import *
from carapace_bras import vers_repos
def _trou(cx, cy, l, h, r): return sbox(cx - l / 2 + r, cy - h / 2 + r, cx + l / 2 - r, cy + h / 2 - r).buffer(r, 6)
def cadre(g, L, H, o, n, up, cols, rangs, bord=20, ep=3., graine=0):
    """Panneau embouti : bordure pleine, fenêtres arrondies à rebord roulé, croisillons vissés. (0, 0) au centre."""
    rg = np.random.default_rng(graine); P = lambda m: place(m, o, n, up); F = sbox(-L / 2, -H / 2, L / 2, H / 2).buffer(-8).buffer(8, 6); T = []; l, h = (L - bord * (cols + 1)) / cols, (H - bord * (rangs + 1)) / rangs
    for i in range(cols):
        for j in range(rangs): T.append(_trou(-L / 2 + bord + l / 2 + i * (l + bord), -H / 2 + bord + h / 2 + j * (h + bord), l, h, min(l, h) * .24))
    ajoute(g, 'graphite', P(extrude(F.difference(unary_union(T)), ep, .8)), P(extrude(F.difference(F.buffer(-6)), 9, 1., o=(0, 0, 0))))
    for k, t in enumerate(T):
        ajoute(g, 'acier_robot' if k % 3 else 'alu_robot', P(extrude(t.buffer(4).difference(t.buffer(-1.5)), 8, 1.4)))
        q = rg.integers(4); x0, y0, x1, y1 = t.bounds; m = t.buffer(-5)
        if q == 0: ajoute(g, 'acier_robot', P(extrude(unary_union([sbox(x0, y, x1, y + 5) for y in np.arange(y0 + 6, y1, 13)]).intersection(m), 5, .8, o=(0, 0, -2))))
        elif q == 1: ajoute(g, 'alu_robot', P(extrude(unary_union([LineString([(x0, y0), (x1, y1)]).buffer(5), LineString([(x0, y1), (x1, y0)]).buffer(5)]).intersection(t), 6, 1.2)))
        elif q == 2: c = t.centroid; R = min(x1 - x0, y1 - y0) * .34; ajoute(g, 'titane', P(cyl((c.x, c.y, -3), (c.x, c.y, 7), R, seg=40))); ajoute(g, 'boulon', P(couronne((c.x, c.y, 7), (0, 0, 1), R * .72, 6, R * .10)), P(vis((c.x, c.y, 7), (0, 0, 1), R * .24)))
    x = np.linspace(-L / 2 + bord * .5, L / 2 - bord * .5, cols + 1); y = np.linspace(-H / 2 + bord * .5, H / 2 - bord * .5, rangs + 1); ajoute(g, 'boulon', *[P(vis((a, b, ep), (0, 0, 1), 4.6, creuse=(i + j) % 2 == 0)) for i, a in enumerate(x) for j, b in enumerate(y)])
def construire():
    # pétales : la tôle se rabat sur le capot, son envers devient visible
    g = {}; n = unit(v3(.102, 0, -1.)); up = unit(np.cross(n, (0, 1, 0))); o = v3(-75, 131, 1085); o_ = lambda x, y, d=0.: o + unit(v3(1, 0, .102)) * x + v3(0, y, 0) + n * d
    cadre(g, 236, 424, o, n, (1, 0, .102), 2, 4, graine=3); rigides(g, [o_(-190, -84, 14), o_(-60, -84, 16), o_(-20, -30, 16), o_(150, -30, 14), o_(195, 20, 14)], 3, 3.6, lat=(0, 1, 0), brides=(.15, .5, .85)); moteur(g, o_(120, 62, 24), (1, 0, .102), 17, 96); biellette(g, o_(60, 62, 24), o_(-150, 78, 18), 8, axe0=n)
    piece('petale_envers', 'petale', vers_repos('petale_d', g), 'd')
    g = {}; n = unit(v3(.07, 0, -1.))
    for s, k in ((1, 5), (-1, 6)): cadre(g, 236, 310, v3(318, s * 126, 1108), n, (1, 0, .07), 3, 3, graine=k)
    piece('dosseret_envers', 'dosseret', vers_repos('dosseret', g))
    # ailes : passage de roue nervuré, flasque intérieur ajouré, quatre jambes de force jusqu'à la fusée
    g = {}; c = v3(0, 0, 354); R = 446.; an = np.radians(np.linspace(26, 154, 41)); arc = lambda r, a: c + v3(np.cos(a) * r, 0, np.sin(a) * r)
    def bande(r0, r1, y0, y1, a): return join(*[cv([arc(r, q) + v3(0, y, 0) for r in (r0, r1) for y in (y0, y1) for q in (a[i], a[i + 1])], .6) for i in range(len(a) - 1)])
    ajoute(g, 'graphite', bande(R, R + 5, 612, 800, an)); ajoute(g, 'acier_robot', *[bande(R - 5, R + 9, y - 6, y + 6, an) for y in (618, 706, 794)]); ajoute(g, 'boulon', *[vis(arc(R - 1, q) + v3(0, y, 0), -unit(arc(1., q) - c), 6) for q in np.radians(np.arange(32, 152, 12)) for y in (662, 750)])
    ext = [(r[0], r[2]) for r in (arc(R + 4, q) for q in an)]; H = Polygon(ext + [(-392, 930), (-330, 1010), (-150, 1036), (150, 1056), (330, 1062), (384, 1040)][::1]); T = [Polygon([(arc(r, q)[0], arc(r, q)[2]) for r, q in [(R + 34, np.radians(a + d)) for d in (-6.5, -3, 0, 3, 6.5)] + [(R + h, np.radians(a + 5.)), (R + h, np.radians(a - 5.))]]).buffer(-6).buffer(6, 5) for a, h in ((48, 150), (64, 150), (80, 178), (96, 170), (112, 150), (128, 120))]
    F = H.buffer(0); Pq = lambda m: place(m, (0, 668, 0), (0, -1, 0), (0, 0, 1)); ajoute(g, 'graphite', Pq(extrude(F.difference(unary_union(T)), 7, 1.6))); ajoute(g, 'acier_robot', Pq(extrude(F.difference(F.buffer(-13)), 15, 2.5)), *[Pq(extrude(t.buffer(5).difference(t), 12, 1.8)) for t in T]); ajoute(g, 'boulon', *[Pq(vis((q.x, q.y, 14), (0, 0, 1), 7)) for q in (F.buffer(-7).exterior.interpolate(d) for d in np.arange(30, F.buffer(-7).exterior.length, 105))])
    for x in (-1, 1):
        for y, r in ((596, 17), (640, 13)): biellette(g, (x * 62, y, 500), (x * 214, y + 12, 352 + 430 + (6 if y < 600 else 30)), r, axe0=(0, 1, 0))
        ressort(g, (x * 40, 604, 520), (x * 96, 612, 790), 26, n=8)
        rigides(g, [(x * 330, 654, 640), (x * 352, 654, 760), (x * 300, 654, 930), (x * 130, 654, 1000)], 3, 4.2, lat=(0, 0, 1), brides=(.2, .5, .8))
    pignon(g, (0, 652, 930), (0, 1, 0), 52, 14, 26); moteur(g, (0, 632, 930), (0, 1, 0), 26, 60); piece('aile_envers', 'aile', vers_repos('aile_d', g), 'd')
    # pont arrière coupé : bouts de trompettes bridés, joints de cardan, conduites, reniflard ; le couvercle fait face
    g = {}; c = v3(2576, 0, 354)
    for s in (1, -1):
        b = c + v3(0, s * 300, 0); a = v3(0, s, 0); ajoute(g, 'acier_robot', place(ring([(30, -30), (30, 6), (62, 6), (66, 2), (66, -8), (48, -12), (44, -30)], 1.6, 60), b, a)); ajoute(g, 'boulon', couronne(b + a * 6, a, 55, 10, 6.5)); ajoute(g, 'alu_robot', cyl(b + a * 4, b + a * 34, 29, 25, 44)); ajoute(g, 'laiton', place(ring([(20, 0), (20, 9), (27, 9), (27, 0)], 1., 40), b + a * 34, a))
        for k in range(3): ajoute(g, 'graphite', place(ring([(35, -7), (35, 7), (41, 7), (43, 4), (43, -4), (41, -7)], 1.2, 48), c + v3(0, s * (178 + 38 * k), 0), a))
        ajoute(g, 'acier_robot', *[cv([c + v3(x, s * y, z) for x in (-9, 9) for y, z in ((112, 100), (112, 60), (250, 40), (250, 52))], 3)]); rigides(g, [c + v3(-30, s * 40, 118), c + v3(-34, s * 120, 92), c + v3(-34, s * 236, 52), c + v3(-34, s * 286, 52)], 2, 4., lat=(1, 0, 0), brides=(.3, .7)); equerre(g, [(-46, 30), (46, 30), (30, 96), (-30, 96)], 10, c + v3(0, s * 262, 0), (0, 1, 0), (0, 0, 1), axes_=((-18, 80), (18, 80)), bord=11)
    bloc = c + v3(-6, 0, 128); ajoute(g, 'alu_robot', cv([bloc + v3(x, y, z) for x in (-44, 44) for y in (-58, 58) for z in (-12, 22)], 5)); ajoute(g, 'boulon', *[vis(bloc + v3(x, y, 22), (0, 0, 1), 7) for x in (-32, 32) for y in (-46, 46)]); moteur(g, bloc + v3(0, 0, 44), (0, 1, 0), 24, 104)
    piece('differentiel_organes', 'differentiel', vers_repos('differentiel', g))
