"""Habitacle haute définition : planche de bord 97+ à conduite à droite, combiné, volant, console, sièges et contre-portes."""
from organes import *
from reg import *
from surf import *
from surf import sig
from kit import S as Champ, _ring_strip
from avant import trait, jeep, dedans
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import shapely, shapely.affinity
YD = 372.
def s_(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def g_(t): return np.exp(-t * t)
def champ(f, lo, hi): return Champ(lambda p: np.asarray(f(p), np.float32), X(*lo), X(*hi))
def arr2(q, r): return np.sqrt((np.maximum(q, 0) ** 2).sum(1)) + np.minimum(q.max(1), 0) - r
def poser(S, P, D, n=60):
    """Amène des points sur la surface du champ S en avançant suivant D."""
    P = np.array(P, float); D = np.broadcast_to(np.array(D, float) / np.linalg.norm(D), P.shape)
    for _ in range(n): P = P + D * (S.f(P.astype(np.float32)) * .7)[:, None]
    e = 1.; N = np.stack([S.f((P + e * np.eye(3)[k]).astype(np.float32)) - S.f((P - e * np.eye(3)[k]).astype(np.float32)) for k in range(3)], 1); return P, N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
def couture(P, N, pas=8., l=5.2, r=.62, dec=0.):
    """Points de couture couchés le long d'une ligne posée sur une surface."""
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(d[-1] / pas); V, F = [], []; a = np.arange(5) * 2 * np.pi / 5
    for i in range(n):
        s0 = (i + .5) * pas; q = [X(*[np.interp(s, d, P[:, k]) for k in range(3)]) for s in (s0 - l / 2, s0, s0 + l / 2)]; nn = X(*[np.interp(s0, d, N[:, k]) for k in range(3)]); nn /= np.linalg.norm(nn); t = q[2] - q[0]; t /= np.linalg.norm(t); b = np.cross(nn, t); q = [q[0] + b * dec - nn * .5, q[1] + b * dec + nn * .35, q[2] + b * dec - nn * .5]; o = len(V)
        for c in q: V += [c + r * (np.cos(k) * b + np.sin(k) * nn) for k in a]
        for m in range(2):
            for k in range(5): k2 = (k + 1) % 5; F += [(o + m * 5 + k, o + m * 5 + k2, o + m * 5 + 5 + k2), (o + m * 5 + k, o + m * 5 + 5 + k2, o + m * 5 + 5 + k)]
    return outward((np.array(V), np.array(F)))
def trier(m, sd):
    """Coupe une maille le long de la ligne sd = 0 ; rend le côté positif puis le négatif."""
    V, F = np.asarray(m[0]), np.asarray(m[1]); d = np.asarray(sd(V), float); d[np.abs(d) < .12] = 0; g = np.sign(d)[F]; neufs, idx, V2 = [], {}, []
    def mil(a, b):
        k = (min(a, b), max(a, b))
        if k not in idx: t = d[a] / (d[a] - d[b]); idx[k] = len(V) + len(V2); V2.append(V[a] + (V[b] - V[a]) * t)
        return idx[k]
    pos, neg = [F[(g >= 0).all(1) & (g > 0).any(1)]], [F[(g <= 0).all(1)]]
    for t in F[(g > 0).any(1) & (g < 0).any(1)]:
        q = []
        for i in range(3):
            a, b = int(t[i]), int(t[(i + 1) % 3]); q.append((a, d[a]))
            if d[a] * d[b] < 0: q.append((mil(a, b), 0.))
        for cote, L in ((1, pos), (-1, neg)):
            h = [i for i, v in q if v * cote >= 0]
            L.append(np.array([(h[0], h[k], h[k + 1]) for k in range(1, len(h) - 1)]).reshape(-1, 3))
    W = np.vstack([V, np.array(V2).reshape(-1, 3)])
    def un(L): f_ = np.vstack(L).astype(int); u, i = np.unique(f_, return_inverse=True); return (W[u], i.reshape(-1, 3))
    return un(pos), un(neg)
def txt(t, h, y, z, x, ep=.15, larg=.62, e=.25, esp=.22, d=(1, 0, 0), up=(0, 0, 1)): return place(extrude(trait(t, h, larg, ep, esp), e, 0), (x, y, z), d, up)
# ================================================================== planche de bord
def bosse(y): return 26 * s_((y - 128) / 62) * s_((628 - y) / 62)
def face(y, z): return 930 + 22 * sig((1000 - z) / 200) - 34 * sig((np.abs(y) - 600) / 110) - 30 * sig((820 - z) / 80)
def f(o=0): return lambda p: np.c_[face(p[:, 0], p[:, 1]) + o, p[:, 0], p[:, 1]]
def xb(y, z): return 948 + 6 * sig((1000 - z) / 250) - 12 * np.clip(np.abs(y) / 126, 0, 1.2) ** 4
def aerateur(y0, y1, z0, z1, x, n=5):
    """Buse orientable : cadre, lames profilées, ailettes verticales et curseur."""
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False); G = [extrude(rect(y0, z0, y1, z1, 5, 6).difference(rect(y0 + 2.6, z0 + 2.6, y1 - 2.6, z1 - 2.6, 3.5, 6)), 30, .8, 'x', (x - 28, 0, 0))]
    for z in np.linspace(z0 + 2.6 + (z1 - z0 - 5) / n / 2, z1 - 2.6 - (z1 - z0 - 5) / n / 2, n):
        t = np.radians(-14); sec = [(8.5 * np.cos(q), 1.25 * np.sin(q)) for q in a]; G.append(outward(loft([[(x - 9 + u * np.cos(t) - v * np.sin(t), y, z + u * np.sin(t) + v * np.cos(t)) for u, v in sec] for y in (y0 + 2, y1 - 2)])))
    for y in np.arange(y0 + 8, y1 - 5, 8.5): G.append(box(x - 27, y, z0 + 2, x - 19, y + 1.4, z1 - 2, .4))
    ym, zm = (y0 + y1) / 2, (z0 + z1) / 2; G.append(cast(sbx((x - 1, ym, zm - 2), (7, 13, 6), 2.4), .8, 500)); return G + [box(x - 32, y0 + 1, z0 + 1, x - 30, y1 - 1, z1 - 1, .5)]
def bouton_rot(y, z, x, r=20, h=17, a=0):
    n = 96; q = np.linspace(0, 2 * np.pi, n, endpoint=False); S_ = [[((r - d_) * (1 + (.028 * np.cos(24 * t) if k else 0)) * np.cos(t), (r - d_) * (1 + (.028 * np.cos(24 * t) if k else 0)) * np.sin(t), zz) for t in q] for zz, d_, k in ((0, -1.5, 0), (2, -1.5, 0), (3, 0, 1), (h - 1.6, 1, 1), (h - .4, 1.8, 1), (h, 3.2, 0))]
    g = outward(loft(S_)); idx = box(-1, 3, h - .4, 1, r - 3, h + .5, .3); a = np.radians(a); up = (0, np.sin(a), np.cos(a)); return at(g, (x, y, z), (1, 0, 0), up), at(idx, (x, y, z), (1, 0, 0), up)
def planche():
    # dessus moussé : profil lissé le long de la largeur
    ys = np.unique(np.r_[np.linspace(-708, 708, 61), np.linspace(128, 190, 12), np.linspace(566, 628, 12)]); S_ = []
    for y in ys:
        b = float(bosse(y)); x0 = float(ws_c(1150)) + 50 * (abs(y) / 760) ** 2.3 + 44; r_ = 8 * (abs(y) / 708) ** 8
        q = [(x0, 1112), (x0 + 60, 1127), (760, 1132 + b * .4), (870, 1130 + b * .9), (938, 1118 + b - r_), (968 + b * .5, 1098 + b - r_), (970 + b * .5, 1080 + b), (955, 1072 + b), (930, 1078 + b), (860, 1104 + b * .7), (760, 1112 + b * .3), (x0 + 60, 1112), (x0 + 4, 1104)]
        S_.append([(x, y, z) for x, z in fillet(q, [4, 30, 60, 60, 34, 16, 9, 8, 20, 40, 40, 20, 3], True, 6, 7)])
    deg = [box(x, -330, 1130.2, x + 3.2, 330, 1134.5, .8) for x in np.arange(664, 722, 7.4)] + [box(660, y, 1130, 724, y + 3, 1134, .8) for y in (-333, -112, 110, 331)]
    part('tdb_dessus', 'Dessus de planche de bord (casquette)', 'HAB', {'planche': outward(loft(S_)), 'plastique_mat': deg + [box(660, -332, 1127, 724, 332, 1130.4, .6)]}, (0, 0, 420), fig='08A-122', it=1, en='Pad, Instrument Panel (RHD)'); bolts('tdb_dessus', 5, 16, [(940, y, 1078 + float(bosse(y))) for y in (-560, -300, -80, 220, 400, 560)], (0, 0, -1), kind='ph', t=2, n='Vis de dessus de planche', key='PH2')
    ext = poly([(-700, 760), (-690, 1088), (690, 1088), (700, 760), (560, 700), (190, 700), (130, 740), (-130, 740), (-190, 700), (-560, 700)], [30, 10, 10, 30, 20, 20, 10, 10, 20, 20]); vol, cen, bg, abp, gen = rect(166, 960, 596, 1086, 16), rect(-105, 772, 105, 1066, 12), rect(-610, 742, -230, 930, 10), rect(-600, 952, -230, 1066, 10), rect(200, 700, 560, 930, 16)
    part('tdb_ossature', 'Ossature de planche de bord', 'HAB', {'planche': panel(f(-14), ext.difference(union(vol, cen, bg, abp, gen)), 26, 6, 60, 1, thick=2.4, estep=12), 'peinture_noire': [cyl((840, -690, 960), (840, 690, 960), 21, None, 32)] + [box(836, y - 16, 800, 844, y + 16, 962, 2) for y in (-660, -180, 180, 660)]}, (160, 0, 60), fig='08A-122', it=2, en='Panel, Instrument (structure, RHD)'); bolts('tdb_ossature', 8, 25, [(850, s * 690, z) for s in (1, -1) for z in (820, 940)], (0, 1, 0), t=12, n='Fixations latérales de planche de bord', key=13)
    combine(); facade()
    # côté passager (gauche)
    bp = rect(-606, 746, -234, 928, 20, 8); pog = rect(-478, 884, -362, 916, 14, 8)
    fg = lambda p: np.c_[face(p[:, 0], p[:, 1]) + 8 + 5 * s_(dedans(bp)(p) / 40) - 17 * sig(dedans(pog)(p) / 9), p[:, 0], p[:, 1]]
    part('boite_gants', 'Boîte à gants (portillon)', 'HAB', {'planche': panel(fg, bp, 16, 7, 16, 1, [(pog.buffer(-k).exterior.coords, 7, 1) for k in (0, 3, 6, 9)], thick=2.4, estep=9), 'plastique_mat': cast(su(3, scap((958, -462, 903), (958, -378, 903), 6), sbx((950, -420, 905), (12, 88, 12), 4)), 1.3, 1800), 'zinc': at(turn([(8, 0), (8, 3), (6.5, 4.5)], .8, 32), (956, -330, 900), (1, 0, 0))}, (420, 0, -60), fig='08A-122', it=19, en='Door, Glove Box (RHD)', mv=dict(t='rot', o=[915, -420, 748], a=[0, 1, 0], d=62, n='Ouvrir la boîte à gants', kids=1)); part('bac_boite_gants', 'Bac de boîte à gants', 'HAB', {'plastique_noir': scoop(-590, -250, 752, 915, 760, 925)}, (300, 0, -60), fig='08A-122', it=19, en='Bin, Glove Box'); bolts('boite_gants', 5, 14, [(925, y, 748) for y in (-560, -420, -280)], (0, 0, -1), kind='tx', t=2, n='Vis de charnière de boîte à gants', key='T20')
    ab = rect(-600, 950, -230, 1070, 16, 8); fa = lambda p: np.c_[face(p[:, 0], p[:, 1]) + 9 + 13 * (1 - ((p[:, 1] - 1015) / 80) ** 2).clip(0), p[:, 0], p[:, 1]]
    part('airbag_passager', 'Airbag passager (module et volet)', 'HAB', {'planche': [panel(fa, ab, 16, 6, 14, 1, thick=2, estep=9), place(extrude(trait('SRS AIRBAG', 7, .9, .15, .26), .5, 0), (float(fa(np.array([[-300., 968.]]))[0, 0]) + .1, -300, 968), (1, 0, .2))], 'zinc': box(780, -560, 966, 926, -270, 1056, 12), 'jaune': box(850, -300, 1000, 880, -264, 1020, 3)}, (430, 0, 90), fig='08A-122', it=9, en='Air Bag, Passenger Side'); bolts('airbag_passager', 6, 20, [(860, y, 966) for y in (-540, -290)] + [(860, y, 1056) for y in (-540, -290)], (0, 0, 1), kind='nut', t=13, n="Écrou d'airbag passager : DÉBRANCHER la batterie et attendre 2 min", key=10)
    gx = rect(196, 696, 564, 936, 22, 8).difference(circ(YD, 950, 88, 60)); fk = lambda p: np.c_[face(p[:, 0], p[:, 1]) + 6 + 8 * s_(dedans(gx)(p) / 45), p[:, 0], p[:, 1]]
    part('genouillere', 'Panneau de genoux conducteur', 'HAB', {'planche': panel(fk, gx, 16, 6, 14, 1, thick=2.4, estep=9), 'zinc': panel(f(-26), gx.buffer(-24), 60, 2, 8, 1, thick=1.6)}, (420, 0, -80), fig='08A-122', it=4, en='Cover, Steering Column Opening (RHD)'); bolts('genouillere', 5, 16, [(float(fk(np.array([[y, z]], float))[0, 0]) - 2, y, z) for y in (220, 540) for z in (716, 916)], (1, 0, 0), kind='ph', t=2, n='Vis de panneau de genoux', key='PH2')
    for s, k in ((1, 'd'), (-1, 'g')): part(f'embout_tdb_{k}', f'Embout latéral de planche de bord {"droit" if s > 0 else "gauche"}', 'HAB', {'planche': embout(s)}, (160, s * 160, 40), fig='08A-122', it=21, en=f'Cover, Instrument Panel End {"RH" if s > 0 else "LH"}')
def embout(s):
    pg = poly([(700, 1096), (900, 1100), (912, 980), (900, 800), (780, 770), (700, 900)], [20, 20, 20, 20, 20, 30]); return panel(lambda p: np.c_[p[:, 0], s * (712 - 6 * sig((p[:, 0] - 860) / 50)), p[:, 1]], pg, 24, 5, 12, s, thick=2)
def scoop(y0, y1, x0, x1, z0, z1): e = 2.4; return join(box(x0, y0, z0, x1, y1, z0 + e, 1), box(x0, y0, z0, x0 + e, y1, z1, 1), box(x0, y0, z0, x1, y0 + e, z1, 1), box(x0, y1 - e, z0, x1, y1, z1, 1))
def combine():
    bz = rect(146, 944, 616, 1092, 26, 8); tr = rect(192, 966, 556, 1078, 26, 8); fd = rect(566, 1016, 600, 1050, 5)
    fz = lambda p: np.c_[face(p[:, 0], p[:, 1]) + 4 + 7 * s_(-dedans(tr)(p) / 14) + 4 * s_(dedans(bz)(p) / 14), p[:, 0], p[:, 1]]
    part('enjoliveur_combine', "Encadrement de combiné d'instruments", 'HAB', {'plastique_mat': panel(fz, bz.difference(union(tr, fd)), 11, 5, 26, 1, [(tr.buffer(k).exterior.coords, 9, 1) for k in (4, 9, 14)], thick=2, estep=8)}, (330, 0, 120), fig='08A-122', it=3, en='Bezel, Instrument Cluster (RHD)'); bolts('enjoliveur_combine', 4, 14, [(948, y, z) for y in (166, 600) for z in (960, 1078)], (1, 0, 0), kind='ph', t=2, n="Vis d'encadrement de combiné", key='PH2')
    xc = 912.; tick, aig, fond, rouge, moy = [], [], [], [], []
    def cadran(y, z, r, n, gros, v, nums, hn, rn, petit=None, unite=None):
        fond.append(at(ring([(r + 1, 0), (r + 2.6, 0), (r + 2.6, 1.6), (r + 1, 1.6)], .5, 96), (xc + 2, y, z), (1, 0, 0)))
        for i in range(n):
            q = np.radians(225 - 270 * i / (n - 1)); g = i % gros == 0; L = r * (.15 if g else .09); c = X(xc + 2, y + (r - 1 - L / 2) * np.cos(q), z + (r - 1 - L / 2) * np.sin(q)); tick.append(at(box(-(.8 if g else .4) * r / 45, -L / 2, 0, (.8 if g else .4) * r / 45, L / 2, .35, .08), tuple(c), (1, 0, 0), (0, np.cos(q), np.sin(q))))
        for i, t in enumerate(nums): q = np.radians(225 - 270 * i / (len(nums) - 1)); tick.append(txt(t, hn, y + rn * np.cos(q), z + rn * np.sin(q), xc + 2, .17))
        for i, t in enumerate(petit or ()): q = np.radians(225 - 270 * i * 20 / 193.1); tick.append(txt(t, 2.8, y + (r * .44) * np.cos(q), z + (r * .44) * np.sin(q), xc + 2, .17))
        for t, h, dz in (unite or ()): tick.append(txt(t, h, y, z + dz, xc + 2, .16))
        q = np.radians(225 - 270 * v); w = 1.5 if r > 30 else .9; d = X(0, np.cos(q), np.sin(q)); aig.append(outward(loft([[tuple(X(xc + e, y, z) + d * l + np.cross(X(1, 0, 0), d) * k) for k, e in ((-a, 5), (a, 5), (a * .6, 6.3), (-a * .6, 6.3))] for l, a in ((-r * .18, w), (r * .4, w), (r * .84, .35))]))); moy.append(at(turn([(.17 * r + 1, 0), (.17 * r + 1, 5), (.12 * r, 7)], 1, 40), (xc + 2, y, z), (1, 0, 0)))
    cadran(302, 1022, 45, 31, 5, 0, [str(i) for i in range(7)], 5.6, 32, unite=(('x1000 RPM', 2.9, -16),))
    cadran(406, 1022, 45, 25, 2, 0, [str(i * 10) for i in range(13)], 4.4, 33, [str(i * 20) for i in range(10)], (('MPH', 3.2, 12), ('km/h', 2.6, -13)))
    for y, z, a, b, c in ((226, 1048, 'E', 'F', 'FUEL'), (226, 994, '8', '18', 'VOLTS'), (486, 1048, 'C', 'H', 'TEMP'), (486, 994, 'L', 'H', 'OIL')): cadran(y, z, 20, 9, 4, 0, [a, b], 3.6, 11.5, unite=((c, 2.4, -14),))
    tick += [txt('000000', 3.6, 406, 990, xc + 2.4, .15), txt('4x4', 3.4, 354, 984, xc + 2, .16), txt('TURBO DIESEL', 2.2, 302, 1002, xc + 2, .16)]; ecr = [box(xc, 388, 985.5, xc + 2.2, 424, 994.5, .4)]
    voy = {'fil_rouge': [(340, 976), (368, 976)], 'jaune': [(354, 1068), (340, 1068)], 'vert': [(262, 976)], 'bleu': [(446, 976)]}; V_ = {k: [box(xc + 2, y - 3.6, z - 2, xc + 2.5, y + 3.6, z + 2, .6) for y, z in v] for k, v in voy.items()}
    part('combine', "Combiné d'instruments (compteur mph-km/h, compte-tours, 4 jauges)", 'ELE', {'plastique_noir': [box(xc - 66, 186, 962, xc, 562, 1080, 5)] + moy, 'cadran': [box(xc, 192, 967, xc + 2, 556, 1077, .6)], 'ecran': ecr, 'blanc_cadran': tick, 'aiguille': aig, 'zinc': fond, **V_}, (420, 0, 200), fig='08A-220', it=1, en='Cluster, Instrument'); bolts('combine', 5, 16, [(916, y, z) for y in (192, 556) for z in (970, 1074)], (1, 0, 0), kind='ph', t=2, n='Vis de combiné', key='PH2')
    part('vitre_combine', 'Vitre et masque de combiné', 'ELE', {'verre_combine': panel(lambda p: np.c_[xc + 24 + .1 * (p[:, 1] - 1020), p[:, 0], p[:, 1]], rect(188, 963, 560, 1081, 24, 8), 30, 0, 0, 1)}, (500, 0, 200), fig='08A-220', it=2, en='Lens, Cluster')
    part('commande_feux', "Commodo d'éclairage (tirette) et rhéostat", 'ELE', {'plastique_mat': [box(930, 566, 1012, 952, 602, 1054, 3)], 'bouton': [at(turn([(6, 0), (6, 10), (13, 14), (14, 24), (10, 27)], 2, 48), (950, 584, 1033), (1, 0, 0))], 'blanc_cadran': [at(extrude(circ(0, 0, 4, 24).difference(circ(0, 0, 3, 24)), .3, 0), (977, 584, 1033), (1, 0, 0))]}, (380, 60, 120), fig='008-1905', it=30, en='Switch, Headlamp')
def facade():
    cb = rect(-126, 748, 126, 1078, 26, 8); tr = [rect(-104, 1012, -3, 1064, 6), rect(3, 1012, 104, 1064, 6), rect(-94, 940, 94, 998, 5), rect(-94, 866, 94, 930, 5), rect(-94, 790, 94, 846, 8)]
    fc = lambda p: np.c_[xb(p[:, 0], p[:, 1]) - 5 * s_(1 - dedans(cb)(p) / 16), p[:, 0], p[:, 1]]
    part('enjoliveur_central', 'Façade centrale', 'HAB', {'plastique_mat': panel(fc, cb.difference(union(*tr)), 13, 6, 26, 1, [(cb.buffer(-k).exterior.coords, 10) for k in (8, 12, 16)], thick=2, estep=8)}, (330, 0, 60), fig='08A-122', it=6, en='Bezel, Center (RHD)'); bolts('enjoliveur_central', 4, 14, [(952, y, z) for y in (-112, 112) for z in (1068, 762)], (1, 0, 0), kind='ph', t=2, n='Vis de façade centrale', key='PH2')
    part('aerateurs', 'Aérateurs centraux et latéraux', 'HAB', {'plastique_mat': aerateur(-103, -4, 1013, 1063, 949) + aerateur(4, 103, 1013, 1063, 949) + aerateur(612, 676, 990, 1062, 916, 7) + aerateur(-676, -612, 990, 1062, 916, 7)}, (400, 0, 90), fig='08A-122', it=7, en='Louver, Air Outlet')
    # autoradio cassette
    xr = 950.; W, B = [], []
    for y, z in ((-78, 982), (-78, 956)): a, b = bouton_rot(y, z, xr, 8.5, 12, 30); B.append(a); W.append(b)
    tou = [(-20 + 19 * i, 947.5, 16.5, 7, str(i + 1)) for i in range(5)] + [(-52, 947.5, 22, 7, 'AM/FM'), (82, 984, 14, 7, 'SEEK'), (82, 973, 14, 7, 'SCAN'), (82, 962, 14, 7, 'EJ'), (82, 950, 14, 7, 'TAPE'), (-52, 984, 22, 7, 'PWR'), (-52, 973, 22, 7, 'SET'), (-52, 962, 22, 7, 'BAL')]
    for y, z, w, h, t in tou: B.append(box(xr - 2, y - w / 2, z - h / 2, xr + 2.4, y + w / 2, z + h / 2, 1.2)); W.append(txt(t, 2.6, y, z, xr + 2.4, .15))
    part('autoradio', 'Autoradio (RAZ : cassette-CD)', 'ELE', {'plastique_noir': [box(790, -92, 942, 944, 92, 996, 2)], 'plastique_mat': [extrude(rect(-93, 941, 93, 997, 4).difference(rect(-36, 955.5, 68, 963.5, 1.5)), 8, 1.2, 'x', (xr - 8, 0, 0)), box(xr - 6, -36, 955, xr - 4.4, 68, 964, .3)], 'bouton': B + [box(xr - 5, -34, 956, xr - 2.5, 66, 959.5, .8)], 'ecran': box(xr - 2, -36, 968, xr + .5, 68, 991, 1.2), 'afficheur': [txt('102.4', 11, 22, 979, xr + .6, .14, .55), txt('FM', 4, -24, 984, xr + .6, .15), txt('ST', 4, -24, 975, xr + .6, .15)], 'blanc_cadran': W}, (430, 0, 40), fig='08A-310', it=1, en='Radio'); bolts('autoradio', 5, 16, [(946, s * 88, 969) for s in (1, -1)], (1, 0, 0), kind='ph', t=2, n="Vis d'autoradio", key='PH2')
    # chauffage : trois boutons rotatifs
    xk = 948.; B, W, Bl, Ro = [], [], [], []
    for i, y in enumerate((-60, 0, 60)):
        a, b = bouton_rot(y, 897, xk, 18, 18, (-60, 0, 80)[i]); B.append(a); W.append(b)
        for k in range(8):
            q = np.radians(225 - 270 * k / 7); c = (y + 26.5 * np.cos(q), 897 + 26.5 * np.sin(q))
            if i == 2: (Bl if k < 4 else Ro).append(at(box(-1.6, -3.2, 0, 1.6, 3.2, .4, .2), (xk, *c), (1, 0, 0), (0, -np.sin(q), np.cos(q))))
            elif i == 1: W.append(at(extrude(circ(0, 0, .8 + .16 * k, 16), .35, 0), (xk, *c), (1, 0, 0)))
            else: W.append(txt(('OFF', '4L', '3', 'A/C', '2', '1', 'MAX', 'DEF')[k], 3, *c, xk, .15))
    W += [txt('OFF', 2.6, -16, 873, xk, .15), txt('HI', 2.6, 17, 873, xk, .15)]
    part('commande_clim', 'Commandes de chauffage et climatisation', 'CLI', {'plastique_mat': [box(880, -92, 868, xk, 92, 928, 3)], 'bouton': B, 'blanc_cadran': W, 'bleu': Bl, 'fil_rouge': Ro}, (430, 0, 0), fig='024-310', it=1, en='Control, A/C and Heater'); bolts('commande_clim', 5, 14, [(946, s * 88, z) for s in (1, -1) for z in (874, 922)], (1, 0, 0), kind='ph', t=2, n='Vis de commande de chauffage', key='PH2')
    cen = cast(su(2, sbx((914, 0, 818), (84, 92, 52), 6), scap((956, -26, 826), (956, 26, 826), 4.5)), 1.6, 3000); rk = [cast(scut(1, sbx((946, y, 818), (18, 26, 46), 3), scy((979, y - 30, 818), (979, y + 30, 818), 26, None, 0)), 1.2, 1200) for y in (66,)]
    al = [at(ring([(10.5, 0), (14.5, 0), (14.5, 5), (10.5, 6)], 1, 48), (950, -72, 818), (1, 0, 0)), at(turn([(9.6, 0), (9.6, 7), (8.6, 8.6), (6, 7.6)], .8, 48), (950, -72, 818), (1, 0, 0))]
    part('cendrier', 'Cendrier et allume-cigare', 'HAB', {'plastique_mat': [cen, box(900, -93, 791, 948, 93, 845, 4)], 'bouton': rk + [al[1]], 'chrome': al[0], 'blanc_cadran': [at(extrude(circ(0, 0, 4.4, 24).difference(circ(0, 0, 3.7, 24)), .3, 0), (958.7, -72, 818), (1, 0, 0))]}, (430, 0, -40), fig='08A-122', it=10, en='Ash Receiver', mv=dict(t='tr', v=[70, 0, -10], n='Ouvrir le cendrier'))
# ================================================================== volant et colonne
C0 = X(520, YD, 806); CV = X(1092, YD, 1040); UC = (CV - C0) / np.linalg.norm(CV - C0); LC = np.linalg.norm(CV - C0); UP = np.cross(UC, X(0, 1, 0))
def O(m): R = np.stack([X(0, 1, 0), UP, UC], 1); return (m[0] @ R.T + CV + UC * 34, m[1], *[n @ R.T for n in m[2:]])
def cl(t, a=0, b=0): return tuple(C0 + UC * t + X(0, 1, 0) * a + UP * b)
def volant():
    rm = dict(t='rot', o=list(CV), a=list(UC), d=-140, n='Tourner le volant'); a = np.linspace(0, 2 * np.pi, 180, endpoint=False); q = np.linspace(0, 2 * np.pi, 28, endpoint=False); R = 187.
    def ray(t): h = np.degrees(np.arctan2(np.sin(t), np.abs(np.cos(t)))); return 1 + .15 * g_((h - 34) / 12) + .06 * g_((h + 8) / 14)
    sec = [[((R + 14 * ray(t) * np.cos(k)) * np.cos(t), (R + 14 * ray(t) * np.cos(k)) * np.sin(t), 16 * ray(t) * np.sin(k)) for k in q] for t in a]; jante = outward(loft(sec + [sec[0]], False))
    ci = [((R - 14.2 * ray(t) * .98) * np.cos(t), (R - 14.2 * ray(t) * .98) * np.sin(t), 0.) for t in np.r_[a, a[:1]]]; N = -np.array(ci) / R; cou = join(couture(ci, N, 7, 6.5, .7, 0))
    mo = poly([(-104, 58), (-88, 78), (88, 78), (104, 58), (98, -40), (66, -100), (-66, -100), (-98, -40)], [30, 30, 30, 30, 60, 40, 40, 60], 8); Dm = dedans(mo)
    def rd(p): r2 = (p[:, 0] ** 2 + p[:, 1] ** 2) / 12000; return r2
    def coussin(p): d = -Dm(p[:, :2]); zt = 14 - 13 * rd(p); e = np.c_[d + 16, p[:, 2] - zt + 16]; return np.maximum(np.sqrt((np.maximum(e, 0) ** 2).sum(1)) + np.minimum(e.max(1), 0) - 16, -22 - p[:, 2])
    cs = champ(coussin, (-106, -102, -24), (106, 80, 20)); log = place(extrude(jeep(24), 1.4, .5), (0, -66, 0), (0, 0, 1), (0, 1, 0)); zl = float(poser(cs, [[0, -66, 60]], (0, 0, -1))[0][0, 2]); log = move(log, 0, 0, zl - .3); ic = move(extrude(trait('SRS', 8, .8, .16, .2), .8, 0), 0, 48, float(poser(cs, [[0, 48, 60]], (0, 0, -1))[0][0, 2]) - .2)
    br = []
    for s in (1, -1):
        for k in (-13, 0, 13): br.append(scap((s * 72, 14 + k, -14), (s * 176, 10 + k * .9, -3), 9.5, 10))
        br += [scap((s * 46, -72, -16), (s * 98, -154, -4), 11, 9.5), scap((s * 58, -66, -16), (s * 108, -147, -4), 11, 9.5)]
    dos = champ(lambda p: np.maximum(-dedans(mo.buffer(1.5))(p[:, :2]), np.maximum(p[:, 2] + 24, -46 - p[:, 2])), (-108, -104, -48), (108, 82, -22)); moy = cast(su(9, *br, dos), 2.4, 14000)
    cruise = [cast(sbx((s * 112, 12, 1), (26, 40, 9), 3.4), 1.1, 1400) for s in (1, -1)]; tc = [move(extrude(trait(t, 3.4, .8, .16, .2), .3, 0), s * 112, 12 + dy, 5.4) for s, L in ((-1, (('ON', 11), ('OFF', -11))), (1, (('SET', 11), ('RES', -11)))) for t, dy in L]
    part('volant', 'Volant', 'DIR', {'cuir': O(jante), 'couture': O(cou), 'bouton': [O(moy)] + [O(c) for c in cruise], 'blanc_cadran': [O(t) for t in tc], 'zinc': O(ring([(9, -34), (24, -34), (24, -6), (9, -6)], 1, 24))}, (640, 0, 260), fig='019-110', it=1, en='Wheel, Steering', mv=rm); bolt('volant', 14, 12, tuple(CV + UC * 16), tuple(UC), kind='nut', t=54, n='Écrou de volant (extracteur)', key=22)
    part('airbag_conducteur', 'Airbag conducteur et avertisseur', 'DIR', {'planche': [O(cast(cs, 2., 16000)), O(log), O(ic)], 'zinc': O(turn([(52, -26), (52, -8)], 2, 36))}, (760, 0, 300), fig='019-110', it=3, en='Air Bag, Driver Side', mv=dict(rm, par='volant')); bolts('airbag_conducteur', 6, 20, [tuple(CV + UC * 16 + X(0, s * 62, 0) + UP * k) for s in (1, -1) for k in (-34, 34)], tuple(-UC), kind='nut', t=10, n="Écrou d'airbag (arrière du volant) : batterie débranchée 2 min", key=10)
def coquilles():
    ext = su(16, scy(cl(LC - 196), cl(LC - 42), 57, 63, 14), sbx(cl(LC - 130, 0, 12), (124, 112, 74), 18, None)); part('coquilles_colonne', 'Coquilles de colonne (haut et bas)', 'HAB', {'plastique_grain': cast(champ(lambda p: np.maximum(ext.f(p) + 2.2 * g_(((p - np.float32(C0)) @ np.float32(UP) + 4) / 2.6), -scy(cl(LC - 230), cl(LC - 20), 47, 51, 6).f(p)), ext.lo, ext.hi), 2.6, 16000)}, (420, 0, 100), fig='019-250', it=7, en='Shroud, Steering Column'); bolts('coquilles_colonne', 5, 40, [cl(LC - 150, k, -58) for k in (-26, 26)], tuple(UP), kind='tx', t=2, n='Vis de coquilles', key='T20')
    def lev(s): return cast(su(7, scap(cl(LC - 92, s * 46, 4), cl(LC - 80, s * 140, 15), 6, 6.5), scap(cl(LC - 80, s * 138, 14), cl(LC - 74, s * 186, 20), 9.5, 10.5)), 1.5, 5000)
    ba = [at(ring([(10.4, -2), (12.2, -2), (12.2, 2), (10.4, 2)], .6, 40), cl(LC - 78.4, s * 158, 16.6), tuple(X(*cl(LC - 74, s * 186, 20)) - X(*cl(LC - 80, s * 138, 14)))) for s in (1, -1)]
    part('commodos', "Commodos : clignotants-phares (gauche) et essuie-vitres (droite)", 'ELE', {'bouton': [lev(1), lev(-1), box(*(np.array(cl(LC - 96)) - 34), *(np.array(cl(LC - 96)) + 34), 6)], 'plastique_grain': ba}, (380, 0, 160), fig='019-250', it=14, en='Switch, Multifunction'); bolts('commodos', 5, 14, [cl(LC - 70, s * 34, 26) for s in (1, -1)], tuple(UC), kind='tx', t=2, n='Vis de commodo (Torx inviolable)', key='T20H')
# ================================================================== console et leviers
def console(zt):
    h = [(948, 676), (1010, 690), (1180, 700), (1290, 706), (1330, 760), (1360, 806), (1700, 812), (1712, 800), (1716, 590)]; pr = sext([(948, 560)] + h + [(948, 540)], 'y', -100, 100, 20); o = scut(5, pr, sext([(900, 480), (900, 640), (1180, 690), (1300, 700), (1370, 797), (1702, 801), (1705, 480)], 'y', -91, 91, 10)); o = scut(3, o, sb2(1000, -72, 640, 1182, 42, 740, 14), scy((1244, 26, 640), (1244, 26, 760), 39, None, 3), sb2(1192, -80, 660, 1286, -34, 760, 10), sb2(1390, -72, 700, 1690, 72, 860, 14), sb2(1060, 50, 660, 1290, 80, 780, 8))
    pot = turn([(38, 0), (38, 3), (36, 3.5), (35, -44), (0, -46)], 1.2, 56, 'z', (1244, 26, 703)); part('console', 'Console centrale', 'HAB', {'garniture_noire': cast(o, 3.2, 30000), 'plastique_mat': [pot, box(1190, -82, 662, 1288, -32, 664, 2)]}, (0, 0, 420), fig='08A-420', it=1, en='Console, Floor'); bolts('console', 6, 20, [(1210, -60, 664), (1270, -50, 664), (1420, 40, 706), (1660, 40, 706)], (0, 0, 1), kind='tx', t=2, n='Vis de console', key='T25'); part('bac_accoudoir', 'Bac de rangement de console', 'HAB', {'plastique_noir': [scoop(-70, 70, 1392, 1688, 706, 806), extrude(rect(1384, -80, 1696, 80, 14).difference(rect(1394, -70, 1686, 70, 10)), 4, 1, 'z', (0, 0, 808))]}, (0, 0, 560), fig='08A-420', it=14, en='Bin, Console')
    ac = champ(lambda p: sbx((1536, 0, 838), (334, 190, 50), 22).f(p) - (4 * (1 - (p[:, 1] / 95) ** 2).clip(0) + 3 * (1 - ((p[:, 0] - 1536) / 170) ** 2).clip(0)) * s_((p[:, 2] - 836) / 20) + 2.4 * g_((p[:, 2] - 828) / 1.8), (1366, -98, 810), (1706, 98, 874)); cn = np.array(rect(1376, -88, 1696, 88, 26, 10).exterior.coords); C, N = poser(ac, np.c_[resample(cn, 6), np.full(len(resample(cn, 6)), 900.)], (0, 0, -1)); part('accoudoir', 'Accoudoir (couvercle de console)', 'HAB', {'cuir': cast(ac, 3., 14000), 'couture': couture(np.vstack([C, C[:1]]), np.vstack([N, N[:1]])), 'plastique_noir': [box(1380, -84, 811, 1696, 84, 818, 4), cast(sbx((1372, 0, 822), (14, 46, 14), 4), 1.6, 700)]}, (0, 0, 700), fig='08A-420', it=9, en='Lid, Console', mv=dict(t='rot', o=[1702, 0, 818], a=[0, 1, 0], d=82, n="Ouvrir l'accoudoir"))
    z0 = 694.; n = 72; aa = np.linspace(0, 2 * np.pi, n, endpoint=False); S_ = []; T = np.linspace(0, 1, 40)
    for t in T:       # soufflet : cadre rectangulaire resserré autour du levier, plis souples
        c = X(1086, -16, z0 + 4) * (1 - t) + X(1078, -14, z0 + 92) * t; pl = 1 + .10 * np.sin(t * np.pi * 7) * (1 - t) ** .3 * s_(t * 6); a, b = (84 * (1 - t) ** 1.6 + 11) * pl, (54 * (1 - t) ** 1.6 + 11) * pl; k = 2 + 5 * (1 - t) ** 3
        S_.append([(c[0] + a * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** (2 / k) * (1 + .02 * np.sin(3 * q + 9 * t)), c[1] + b * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** (2 / k) * (1 + .03 * np.sin(4 * q + 7 * t)), c[2]) for q in aa])
    kp = X(1027, -14, z0 + 212); ax_ = X(-.12, 0, 1); ax_ /= np.linalg.norm(ax_); pom = cast(su(12, ssph(tuple(kp), 24, (1, 1, 1.05)), scap(tuple(kp - ax_ * 32), tuple(kp - ax_ * 20), 11, 15)), 1.8, 6000)
    gri = [LineString([(x, -5.5), (x, 5.5)]).buffer(.45) for x in (-7, 0, 7)] + [LineString([(-7, 0), (12, 0)]).buffer(.45), LineString([(12, 0), (12, -5.5)]).buffer(.45)]; mk = [extrude(unary_union(gri), .3, 0)] + [move(extrude(trait(t, 4, .7, .17, .2), .3, 0), x, y, 0) for t, x, y in (('1', -7, 9), ('3', 0, 9), ('5', 7, 9), ('2', -7, -9), ('4', 0, -9), ('R', 12, -9))]
    part('levier_bvm', 'Levier de vitesses NV3550 et soufflet', 'TRA', {'caoutchouc': outward(loft(S_, False)), 'acier': tube([(1090, -14, 610), (1084, -14, z0 + 40), (1046, -14, z0 + 140), (1030, -14, z0 + 190)], 6.5, 20, 40), 'cuir': pom, 'plastique_mat': [extrude(rect(996, -74, 1182, 44, 14, 8).difference(rect(1008, -64, 1170, 34, 12, 8)), 7, 2, 'z', (0, 0, z0 - 1))], 'blanc_cadran': [place(join(*mk), kp + ax_ * 25.4, ax_, (-1, 0, 0))]}, (0, -40, 700), cfg='ETD', fig='3550-1210', it=4, en='Shifter, Manual', mv=dict(t='rot', o=[1090, 0, 610], a=[0, 1, 0], d=-14, n='Engager la 1re'))
    pb = cast(su(5, scap((1080, -61, z0 + 77), (1012, -63, z0 + 97), 11, 13.5)), 1.6, 3000); part('levier_bt', 'Levier de boîte de transfert (2H-4H-N-4L)', 'TRA', {'peinture_noire': [tube([(1150, -60, 640), (1150, -60, z0 + 20), (1130, -60, z0 + 60), (1040, -62, z0 + 84)], 6.5, 20, 24)], 'cuir': pb, 'plastique_mat': extrude(rect(1096, -76, 1190, -44, 6).difference(rect(1104, -66, 1182, -54, 5)), 4, 1.2, 'z', (0, 0, z0 + 4)), 'blanc_cadran': [move(extrude(shapely.affinity.rotate(trait(t, 4.4, .8, .16, .2), -90, origin=(0, 0)), .3, 0), x, -49, z0 + 8) for t, x in (('2H', 1112), ('4H', 1132), ('N', 1152), ('4L', 1172))], 'zinc': box(1090, -84, 620, 1190, -40, 640, 4)}, (0, -160, 640), fig='231-1220', it=2, en='Lever, Transfer Case Shift', mv=dict(t='rot', o=[1150, -60, 640], a=[0, 1, 0], d=-18, n='Engager 4H')); bolts('levier_bt', 6, 20, [(1100, -78, 640), (1180, -78, 640)], (0, 0, 1), t=11, n='Fixation de commande de transfert', key=10)
    pm = cast(su(6, scap((1192, 63, 712), (1096, 63, 729), 13.5, 12), *[ssph((1106 + 22 * i, 63, 719 - 3.8 * i + 4), 10) for i in range(4)]), 1.7, 5000); part('frein_main', 'Levier de frein à main', 'FRE', {'peinture_noire': [tube([(1300, 63, 650), (1260, 63, 690), (1180, 63, 716), (1130, 63, 724)], 8, 20, 30), box(1240, 50, 600, 1350, 56, 676, 6), box(1240, 70, 600, 1350, 76, 676, 6)], 'cuir': pm, 'chrome': cyl((1088, 63, 730.5), (1077, 63, 732.5), 5.5, None, 32, 1.4)}, (0, 160, 600), fig='005-310', it=8, en='Lever, Parking Brake', mv=dict(t='rot', o=[1310, 63, 650], a=[0, 1, 0], d=26, n='Serrer le frein à main')); bolts('frein_main', 8, 20, [(1250, 63, 606), (1340, 63, 606)], (0, 0, 1), t=12, n='Levier de frein à main', key=13)
# ================================================================== sièges
def assise(xa, xb_, y0, hw, zb, zt, places, hf=34, cr=26, pl=62):
    """Assise galbée. places : (axe, demi-largeur de l'empiècement). Rend champ, condition d'empiècement et lignes de couture."""
    xc, zc = (xa + xb_) / 2, (zb + zt) / 2; D0 = sbx((xc, y0, zc), (xb_ - xa, 2 * hw, zt - zb), cr); xi = xa + 118
    def f_(p):
        x, v, z = p[:, 0], p[:, 1] - y0, p[:, 2]; h = 14 * g_((x - xa - 50) / 60) + 3.; ins = np.zeros(len(p))
        for c, w in places:
            e = np.abs(v - c); inn = (e < w) & (x > xi); h += hf * g_((e - w - 50) / 40) * s_((x - xa - 20) / 90) * (.55 + .45 * s_((x - xc) / 200)) - 9 * g_(e / (w * .9)) * g_((x - xc - 90) / 150)
            h += np.where(inn, 5 * np.sqrt(np.abs(np.sin((x - xi) * np.pi / pl)) + 1e-6), 0) - 5.5 * g_((e - w) / 4.4) * (x > xi - 6) - 5.5 * g_((x - xi) / 4.4) * (e < w + 4)
        return D0.f(p) - h * s_((z - zc) / (zt - zc) * 1.3)
    S = champ(f_, (xa - 6, y0 - hw - 6, zb - 6), (xb_ + 6, y0 + hw + 6, zt + 60)); L = []
    for c, w in places:
        for s in (1, -1): L += [[(x, y0 + c + s * (w + 7), zt + 90) for x in np.arange(xi - 6, xb_ - 26, 6)]]
        L.append([(xi - 7, y0 + v, zt + 90) for v in np.arange(c - w, c + w + 1, 6)])
    cond = lambda q: np.max([np.minimum(np.minimum(w - np.abs(q[:, 1] - y0 - c), q[:, 0] - xi), q[:, 2] - zc) for c, w in places], 0)
    C = [couture(*poser(S, l, (0, 0, -1)), 7.5) for l in L]; return S, cond, C
def dossier(O_, inc, y0, H, hw, places, ep=52, hf=36, hh=None, pl=58, pc=24):
    """Dossier dans son plan (u vers le haut, w vers l'avant), incliné de inc."""
    t = np.radians(inc); U = X(np.sin(t), 0, np.cos(t)); W = X(-np.cos(t), 0, np.sin(t)); O_ = X(*O_); hh = hh or (lambda u: np.full(np.shape(u), float(hw))); r, r3 = 62., 34.
    u1, u0 = H - 118., 70.
    def f_(p):
        q = p - np.float32(O_); u, w, v = q @ np.float32(U), q @ np.float32(W), p[:, 1] - y0; wc = pc * .6 * g_((u - 170) / 120) - pc * s_((u - 330) / 300); w = w - wc; hu = hh(u)
        d2 = arr2(np.c_[np.abs(v) - hu + r, np.abs(u - H / 2) - H / 2 + r], r); h = np.zeros(len(p))
        for c, k in places:
            e = np.abs(v - c); ke = k - (hw - hu); inn = (e < ke) & (u > u0) & (u < u1); h += hf * g_((e - ke - 46) / 36) * s_((u - 10) / 90) * s_((u1 + 40 - u) / 150) - 6 * g_(e / (k * .8)) * g_((u - 300) / 140)
            h += np.where(inn, 5 * np.sqrt(np.abs(np.sin((u - u0) * np.pi / pl)) + 1e-6), 0) - 5.5 * g_((e - ke) / 4.4) * (u > u0 - 4) * (u < u1 + 4) - 5.5 * (g_((u - u0) / 4.4) + g_((u - u1) / 4.4)) * (e < ke + 4)
        e3 = np.c_[d2 + r3, np.abs(w) - ep + r3]; return arr2(e3, r3) - h * s_(w / 26) + 2.6 * g_((w + 22) / 3.6)
    c = [O_ + U * u + W * w for u in (-8, H + 8) for w in (-ep - 34, ep + 60)]; lo, hi = np.min(c, 0), np.max(c, 0); lo[1], hi[1] = y0 - hw - 6, y0 + hw + 6; S = champ(f_, lo, hi); P3 = lambda u, v, w: tuple(O_ + U * u + W * w + X(0, y0 + v, 0) - X(0, O_[1], 0)); L = []
    for c_, k in places:
        for s in (1, -1): L.append([P3(u, c_ + s * (k - (hw - float(hh(np.array([u]))[0])) + 7), 170) for u in np.arange(u0 - 8, u1 + 9, 6)])
        for u, dd in ((u0, -7), (u1, 7)): kk = k - (hw - float(hh(np.array([u]))[0])); L.append([P3(u + dd, c_ + v, 170) for v in np.arange(-kk, kk + 1, 6)])
    def cond(q): d = q - O_; u, w, v = d @ U, d @ W, q[:, 1] - y0; hu = hh(u); return np.max([np.minimum(np.minimum(k - (hw - hu) - np.abs(v - c_), np.minimum(u - u0, u1 - u)), w) for c_, k in places], 0)
    return S, cond, [couture(*poser(S, l, -W), 7.5) for l in L], U, W, P3
T1, T2 = 'tissu_fonce', 'tissu'
def sieges(ceintures):
    y0 = YD; q = dict(fig='IXJ-510', acc=('conducteur (droit)', 'passager (gauche)')); mt = dict(t='rot', o=[1600, y0, 700], a=[0, 1, 0], d=26, n='Incliner le dossier', kids=1)
    S, cd, C = assise(1112, 1640, y0, 250, 640, 742, [(0, 150)]); a, b = trier(cast(S, 3.4, 60000), cd); pair('siege_av_assise', 'Assise de siège avant {}', 'HAB', {T2: a, T1: b, 'couture': C}, (0, 0, 520), it=5, en='Seat Cushion, Front', **q)
    hh = lambda u: 246 - 74 * s_((np.asarray(u, float) - 250) / 330); S, cd, C, U, W, P3 = dossier((1618, 0, 726), 19.8, y0, 580, 246, [(0, 150)], hh=hh); a, b = trier(cast(S, 3.4, 64000), cd); pair('siege_av_dossier', 'Dossier de siège avant {}', 'HAB', {T2: a, T1: b, 'couture': C}, (160, 0, 640), it=3, en='Seat Back, Front', mv=mt, **q)
    ct = X(*P3(690, 0, -6)); 
    def ft(p): d = p - np.float32(ct); u, w, v = d @ np.float32(U), d @ np.float32(W), d[:, 1]; w = w + .0011 * v * v - 5; r = (np.abs(v / 138) ** 3. + np.abs(u / 84) ** 3.) ** (2.3 / 3) + np.abs(w / 52) ** 2.3; return (r ** (1 / 2.3) - 1) * 52 + 2.2 * g_((w + 12) / 3)
    R_ = np.linalg.norm([138, 84, 60]); St = champ(ft, ct - [100, 142, 100], ct + [100, 142, 100]); pair('siege_av_appuitete', 'Appuie-tête avant {}', 'HAB', {T1: cast(St, 3., 12000), 'chrome': [cyl(P3(520, s * 62, -6), P3(640, s * 62, -6), 5.5, None, 28) for s in (1, -1)], 'plastique_noir': [cyl(P3(574, s * 62, -6), P3(590, s * 62, -6), 12, 10, 32, 2) for s in (1, -1)]}, (260, 0, 860), it=1, en='Headrest, Front', **q)
    cpg = poly([(1150, 640), (1150, 690), (1500, 700), (1560, 780), (1660, 780), (1670, 640)], [20, 14, 30, 20, 20, 20]); lv = cast(su(4, scap((1230, y0 + 246, 668), (1330, y0 + 250, 668), 7, 9), scy((1330, y0 + 236, 668), (1330, y0 + 254, 668), 15, None, 3)), 1.8, 3000)
    pair('siege_av_carter', 'Carter latéral de siège avant {}', 'HAB', {'garniture_noire': panel(lambda p: np.c_[p[:, 0], y0 + 236 + 10 * s_(dedans(cpg)(p) / 26), p[:, 1]], cpg, 13, 4, 12, 1, thick=2, estep=9), 'bouton': lv}, (0, 180, 420), fig='IXJ-810', it=1, en='Shield, Seat', acc=('conducteur', 'passager'))
    gl = [box(1130, y0 + s * 170 - 20, 570, 1620, y0 + s * 170 + 20, 598, 5) for s in (1, -1)] + [box(1160, y0 + s * 170 - 14, 598, 1640, y0 + s * 170 + 14, 616, 4) for s in (1, -1)] + [box(x - 14, y0 + s * 170 - 16, z, x + 14, y0 + s * 170 + 16, 574, 3) for s in (1, -1) for x, z in ((1150, 540), (1600, 510))]; tr = [cyl((1190, y0 - 170, 612), (1190, y0 + 170, 612), 9), cyl((1580, y0 - 170, 612), (1580, y0 + 170, 612), 9), tube([(1180, y0 - 170, 600), (1130, y0 - 166, 604), (1126, y0, 606), (1130, y0 + 166, 604), (1180, y0 + 170, 600)], 6, 16, 30)]; pair('siege_av_glissieres', 'Glissières et armature de siège avant {}', 'HAB', {'peinture_noire': gl, 'zinc': tr}, (0, 0, 260), fig='IXJ-810', it=8, en='Adjuster, Seat', acc=('conducteur', 'passager')); bolts2('siege_av_glissieres', 10, 25, [(x, y0 + s * 170, z) for s in (1, -1) for x, z in ((1150, 582), (1604, 600))], (0, 0, 1), kind='hx', t=40, n='Vis de glissière de siège', key=15)
    # banquette arrière
    S, cd, C = assise(1928, 2404, 0, 602, 676, 778, [(-300, 178), (300, 178)], 20); a, b = trier(cast(S, 4.2, 84000), cd); part('banquette_assise', 'Assise de banquette arrière', 'HAB', {T2: a, T1: b, 'couture': C, 'peinture_noire': box(1960, -560, 660, 2390, 560, 676, 12)}, (0, 0, 520), fig='IXJ-610', it=15, en='Cushion, Rear Seat', mv=dict(t='rot', o=[1960, 0, 680], a=[0, 1, 0], d=-86, n="Basculer l'assise")); bolts('banquette_assise', 10, 30, [(1970, y, 668) for y in (-480, 480)], (0, 0, 1), kind='tx', t=61, n="Charnière d'assise de banquette", key='T50')
    S, cd, C, U, W, P3 = dossier((2394, 0, 770), 16.7, 0, 500, 594, [(-300, 178), (300, 178)], 50, 20); a, b = trier(cast(S, 4.2, 84000), cd); part('banquette_dossier', 'Dossier de banquette arrière (rabattable)', 'HAB', {T2: a, T1: b, 'couture': C, 'moquette': at(box(-560, -225, 0, 560, 225, 8, 6), P3(245, 0, -56), tuple(-W), tuple(U))}, (160, 0, 640), fig='IXJ-610', it=1, en='Back, Rear Seat', mv=dict(t='rot', o=[2410, 0, 760], a=[0, 1, 0], d=-74, n='Rabattre le dossier')); bolts('banquette_dossier', 10, 25, [(2400, s * 592, 770) for s in (1, -1)], (0, 1, 0), kind='tx', t=27, n='Pivot de dossier de banquette', key='T45')
    ceintures()
# ================================================================== contre-portes
def contre_porte(nm, lab, gp, fg, arm, hp, x0, x1, hx):
    a0, a1 = arm; pog = rect(hx - 76, 956, hx + 76, 1020, 16, 8); gp = gp.difference(rect(hx - 62, 966, hx + 62, 1010, 10, 8)); br = LineString([(a0 + 40, 872), (a0 - 40, 896), (a0 - 150, 1004)]) if nm == 'av' else LineString([(a0 + 30, 872), (a0 - 20, 884)]); poc = rect(x0 + 230, 548, x1 - 70, 690, 40, 8) if nm == 'av' else rect(x0 + 80, 590, x1 - 330, 700, 34, 8); Dp, Dg = dedans(pog), dedans(poc)
    def gf(p, o=0):
        x, z = p[:, 0], p[:, 1]; b = 46 * s_((x - a0 + 50) / 70) * s_((a1 + 60 - x) / 60) * s_((z - 800) / 66) * s_((908 - z) / 20); bb = 40 * s_((32 - shapely.distance(shapely.points(p), br)) / 20); b = np.maximum(b, bb)
        b += 11 * s_((z - 952) / 14) - 4 * g_((z - 950) / 3.5) - 9 * s_((z - 1068) / 34) - 9 * s_(Dp(p) / 6 + .4) * (z > 940) + 20 * s_(Dg(p) / 18) + 3 * g_((z - 760) / 8) * 0
        if hp: r = np.hypot(x - hp[0], z - hp[1]); b += 9 * s_((r - 60) / 8) * s_((96 - r) / 12)
        return np.c_[x, Y(x, z) - 72 - b - o - 6 * sig((z - 1000) / 80), z]
    lig = [([(a0 - 40, z), (a1 + 50, z)], 14) for z in (806, 822, 840, 858, 872, 886, 890, 895, 900, 904, 909)] + [([(x0 + 20, z), (x1 - 20, z)], 16) for z in (945, 948, 950, 952, 956, 961, 966)] + [(pog.buffer(k).exterior.coords, 9, 1) for k in (0, 3, 6)] + [(poc.buffer(-k).exterior.coords, 12) for k in (0, 6, 12, 18)] + [([(x, hz) for x, hz in np.array(br.buffer(k).exterior.coords)], 10) for k in (12, 20, 28, 33)]
    m = panel(gf, gp, 16, 4, 10, 1, lig, thick=2.2, estep=9); haut, bas = trier(m, lambda c: c[:, 2] - 950); gg = {'planche': haut, 'garniture': bas}
    lg = [(x, 1024 if False else 962.) for x in np.arange(x0 + 40, x1 - 30, 6)]; lg = np.array([q for q in lg if abs(q[0] - hx) > 92 and gp.buffer(-12).contains(Point(q))])
    for seg in np.split(lg, np.where(np.diff(lg[:, 0]) > 20)[0] + 1):
        if len(seg) > 4: gg.setdefault('couture', []).append(couture(gf(seg), surf_n(gf, seg), 8))
    if hp: gg['grille_hp'] = [panel(lambda p: np.c_[p[:, 0], Y(hp[0], p[:, 1]) - 78 - 7 * (1 - (np.hypot(p[:, 0] - hp[0], p[:, 1] - hp[1]) / 74) ** 2).clip(0), p[:, 1]], circ(*hp, 73, 64), 9, 1.5, 6, 1)]
    return gg, gf
def poignee_porte(hx, gf):
    y = float(gf(np.array([[hx, 1026.]]))[0, 1]) + 4; cu = scut(2, sbx((hx, y + 9, 988), (136, 34, 56), 8), sbx((hx, y - 6, 988), (122, 48, 42), 9)); pal = su(3, scap((hx - 46, y + 1, 990), (hx + 40, y + 3, 990), 5.5, 6.5), sbx((hx + 6, y + 3, 990), (86, 7, 20), 3)); ver = cast(sbx((hx + 50, y + 4, 990), (12, 9, 24), 3), 1.2, 700); return {'plastique_mat': cast(cu, 1.8, 9000), 'chrome': cast(pal, 1.2, 4000), 'bouton': ver}
def commandes_vitre(nm, a0, gf):
    n = 4 if nm == 'av' else 1; xa = a0 + 40 if nm == 'av' else a0 + 50; L = 38 * n + 20; g = []; zt_ = 907.; y = float(gf(np.array([[xa + L / 2, 880.]]))[0, 1]) + 24
    pl = cast(sbx((xa + L / 2, y, zt_), (L, 36, 7), 3), 1.4, 1500)
    for i in range(n): c = X(xa + 10 + 38 * i + 19, y, zt_ + 4); g.append(cast(scut(1.2, sbx(c, (28, 22, 11), 3), scy(c + X(0, -20, 27), c + X(0, 20, 27), 23.5, None, 0)), 1., 1600))
    return {'plastique_mat': pl, 'bouton': g, 'blanc_cadran': [place(extrude(rect(-4, -.5, 4, .5), .25, 0), c + X(0, 0, 4.2), (0, 0, 1)) for c in [X(xa + 10 + 38 * i + 19, y, zt_ + 4) for i in range(n)]]}
def retro_int():
    c = X(985, 0, 1452); t = np.radians(-14); W = X(np.cos(t), 0, np.sin(t)); U = X(-np.sin(t), 0, np.cos(t))
    def fr(p): d = p - np.float32(c); w, u, v = d @ np.float32(W), d @ np.float32(U), d[:, 1]; hu = 34 - 6 * (v / 128) ** 2; e = np.maximum(np.abs(v) - 104, 0) / 1; q = np.hypot(e / 24 * hu, u) - hu; w2 = np.where(w < 6, (w - 6) / 24, (w - 6) / 6); r = np.sqrt(np.maximum(1 + q / hu, 0) ** 2.6 + np.abs(w2) ** 2.6); return (r - 1) * 20
    Sr = champ(fr, c - [40, 132, 44], c + [40, 132, 44]); gl = LineString([(-103, 0), (103, 0)]).buffer(29, quad_segs=16); gl = gl.intersection(rect(-126, -27, 126, 27, 12, 8)); pied = su(4, scap((905, 0, 1468), (968, 0, 1456), 7, 9), ssph(tuple(c - W * 18), 13)); emb = cast(su(5, sbx((893, 0, 1471), (18, 32, 42), 6), scap((896, 0, 1470), (912, 0, 1467), 10, 8)), 1.6, 2500)
    f_ = lambda p: np.array(c) + np.outer(p[:, 0], X(0, 1, 0)) + np.outer(p[:, 1], U) + W * 12.4
    cad = panel(lambda p: f_(p) - W * .4, gl.buffer(3), 14, 3, 12, 1, estep=6)
    part('retro_interieur', 'Rétroviseur intérieur', 'HAB', {'plastique_grain': [cast(champ(lambda p: np.maximum(Sr.f(p), (p - np.float32(c)) @ np.float32(W) - 8), Sr.lo, Sr.hi), 2.2, 9000), cad], 'plastique_noir': [cast(pied, 1.6, 2600), emb, cast(sbx(tuple(c - U * 33 + W * 2), (10, 26, 9), 3), 1.2, 700)], 'miroir': panel(f_, gl, 14, 1, 1, 1, estep=6)}, (60, 0, -140), fig='SXJ-710', it=6, en='Mirror, Rearview'); bolt('retro_interieur', 4, 8, (893, 0, 1450), (0, 0, -1), kind='tx', t=2, n='Vis de rétroviseur intérieur', key='T20')
