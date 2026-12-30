"""L'autoradio abandonné sur la route : l'appareil cassette de la Jeep (178 × 56 × 186 mm), arraché de sa façade, faisceau pendant.

Repère propre, en millimètres : façade vers -X, posé sur z = 0, centré en y. rendu/arme_blender.py le pose sur la route et allume son écran."""
import os, sys
from meca import *
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'jeep', 'generateur'))
B_, H_, P_ = 89., 56., 186.      # demi-largeur, hauteur, profondeur


def construire():
    from avant import trait
    from shapely.geometry import LineString
    f = lambda pg, h, x, b=0.: place(extrude(pg, h, b), (x, 0, 0), (-1, 0, 0), (0, 0, 1))      # polygone (-y, z) -> façade ; x : cote du dessous
    R = lambda y0, z0, y1, z1, r=0.: rect(-y1, z0, -y0, z1, r)
    ecrit = lambda t, h, y, z, x, larg=.62, ep=.16: place(extrude(trait(t, h, larg, ep, .24), .3, 0), (x, y, z), (-1, 0, 0), (0, 0, 1))
    g = {}
    # ---- boîtier de tôle zinguée : ouïes, bourrelets, vis, étiquette
    o = [R(y, 14 + 8 * k, y + 26, 17.4 + 8 * k, 1.6) for y in (-70, -36, -2) for k in range(3)]; ajoute(g, 'alu_robot', cv([(x, y, z) for x in (2, P_) for y in (-B_, B_) for z in (1.5, H_ - 1.5)], 2.6))
    ajoute(g, 'acier_robot', *[cv([(x, y, z) for x in (x0, x0 + 5) for y in (-B_ - .8, B_ + .8) for z in (.6, H_ - .6)], 1.) for x0 in (8, P_ - 12)], *[box(30 + 13 * k, -64, H_ - 1.8, 36 + 13 * k, 20, H_ - .2, .6) for k in range(10)])
    ajoute(g, 'graphite', *[box(31.4 + 13 * k, -61, H_ - .4, 34.6 + 13 * k, 17, H_ + .05, .2) for k in range(10)], *[box(26 + 12 * k, s * B_ - .9, 14, 30 + 12 * k, s * B_ + .9, 42, .6) for k in range(11) for s in (-1, 1)])
    ajoute(g, 'blanc_plaque', box(60, 34, H_ - 1.6, 140, 76, H_ - 1.1, .2)); ajoute(g, 'graphite', *[box(66 + 9 * k, 38, H_ - 1.2, 69 + 9 * k, 38 + w, H_ - .95, .1) for k, w in enumerate((32, 20, 34, 26, 12, 30, 22, 34))]); ajoute(g, 'boulon', *[vis((x, y, H_ - 1.4), (0, 0, 1), 3.4, creuse=True) for x in (14, 172) for y in (-78, 78)], *[vis((x, s * B_, 28), (0, s, 0), 3.4, creuse=True) for x in (20, 166) for s in (-1, 1)])
    # radiateur, prises et faisceau arraché
    ajoute(g, 'graphite', box(P_ - 1, -84, 6, P_ + 16, -26, 50, 1.2), *[box(P_ + 14, -83 + 7.4 * k, 6, P_ + 27, -79.6 + 7.4 * k, 50, .7) for k in range(8)]); ajoute(g, 'plastique_noir', box(P_ - 1, -8, 14, P_ + 13, 34, 44, 1.4), box(P_ + 12, -5, 17, P_ + 30, 31, 41, 2.)); ajoute(g, 'chrome', cyl((P_ - 1, 62, 30), (P_ + 16, 62, 30), 6.2, seg=28)); ajoute(g, 'laiton', cyl((P_ + 15, 62, 30), (P_ + 18, 62, 30), 2.4, seg=16))
    r = np.random.default_rng(12)
    for k in range(11):
        y, z = -1 + 5.2 * (k % 6), 24 + 9 * (k // 6); a = r.normal(0, 1, 6); L = 70 + 90 * r.random(); p = [(P_ + 28, y, z), (P_ + 44, y + 2 * a[0], z + 3 + 3 * abs(a[1])), (P_ + 66, y + 12 * a[2] + 8, 9 + 4 * abs(a[3])), (P_ + 66 + L * .5, y + 30 * a[4] + 14, 2.4), (P_ + 60 + L, y + 46 * a[5] + 20, 2.2)]; q = 1.5 + .5 * (k % 3 == 0); ajoute(g, ('rouge', 'durite', 'laiton', 'gaine', 'durite', 'cuivre')[k % 6], tube(p, q, 10, smo=8)); e = A(p[-1]) - A(p[-2]); e /= np.linalg.norm(e); ajoute(g, 'cuivre', *[tube([A(p[-1]), A(p[-1]) + e * 5 + r.normal(0, 1, 3), A(p[-1]) + e * 9 + r.normal(0, 2.4, 3) + [0, 0, 1.5]], .42, 6) for _ in range(5)])
    ajoute(g, 'durite', tube([(P_ + 18, 62, 30), (P_ + 40, 64, 27), (P_ + 70, 78, 8), (P_ + 120, 66, 3), (P_ + 170, 92, 3)], 2.6, 12, smo=10))
    # ---- façade
    fa = R(-91, -.5, 91, H_ + .5, 5); fe = R(-34, 14.5, 70, 23.5, 2); ec = R(-34, 27.5, 70, 50, 2)
    ajoute(g, 'plastique_noir', f(fa.difference(unary_union([fe, ec])), 11, 3, 1.8)); ajoute(g, 'graphite', f(fe.buffer(1), 2, 2)); ajoute(g, 'plastique_mat', f(R(-32, 15.5, 68, 18.2, .8), 5.5, 2, .6))
    ajoute(g, 'ecran', f(ec.buffer(.6), 3, 1.)); X0 = -8.
    x = -2.3; ajoute(g, 'afficheur', ecrit('102.4', 13.5, 24, 38.6, x, .58, .15), ecrit('FM', 5, -21, 44, x), ecrit('ST', 5, -21, 35, x), *[box(x - .3, 58 + 0 * k, 31 + 2.6 * k, x, 58 + 2.2 + 1.1 * k, 32.7 + 2.6 * k, .1) for k in range(6)]); xb = -8.
    for y, z, w, h, t in [(-24 + 19 * i, 7., 16, 6.6, str(i + 1)) for i in range(5)] + [(-52, 7., 20, 6.6, 'AM/FM'), (81, 45, 13, 7, 'SEEK'), (81, 34, 13, 7, 'SCAN'), (81, 23, 13, 7, 'EJ'), (81, 9, 13, 7, 'TAPE'), (-52, 45, 20, 7, 'PWR'), (-52, 34, 20, 7, 'SET'), (-52, 23, 20, 7, 'BAL')]:
        ajoute(g, 'plastique_gris', box(xb - 3, y - w / 2, z - h / 2, xb + 2, y + w / 2, z + h / 2, 1.1)); ajoute(g, 'blanc', ecrit(t, 2.5, y, z, xb - 3))
    n = 72; q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for z in (42, 16): m = extrude(Polygon(np.c_[(8.6 + .30 * np.cos(18 * q)) * np.cos(q), (8.6 + .30 * np.cos(18 * q)) * np.sin(q)]), 13, 1.4); ajoute(g, 'plastique_noir', place(m, (xb, -78, z), (-1, 0, 0), (0, 0, 1))); ajoute(g, 'chrome', place(ring([(9.2, 0), (9.2, 2), (11, 2), (11, 0)], .4, 60), (xb, -78, z), (-1, 0, 0), (0, 0, 1))); ajoute(g, 'blanc', box(xb - 13.4, -78.7, z + 2, xb - 12.9, -77.3, z + 7.4, .2))
    # une cassette à demi éjectée
    ajoute(g, 'plastique_translucide', box(-26, -30, 15.8, 40, 64, 22.6, 1.6)); ajoute(g, 'blanc_plaque', box(-23, -22, 22.3, 0, 56, 22.9, .2)); ajoute(g, 'rouge', box(-18, -16, 22.8, -14, 50, 23.1, .1)); ajoute(g, 'graphite', box(-26.4, -8, 17, -25.8, 42, 21.5, .2))
    # pattes de fixation, une tordue
    for s in (-1, 1): ajoute(g, 'acier_robot', cv([(x, s * (B_ + d), z) for x in (10, 44) for d in (0, 1.6) for z in (20, 38)], .6), tube([(12, s * (B_ + 1), 29), (2, s * (B_ + 4), 29), (-6, s * (B_ + (16 if s > 0 else 9)), 32 if s > 0 else 26)], 1.6, 8, smo=4))
    piece('autoradio', 'bassin', g)
