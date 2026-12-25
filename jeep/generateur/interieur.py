"""Habitacle haute définition : planche de bord 97+ à conduite à droite, combiné, volant, console, sièges et contre-portes."""
from organes import *
from reg import *
import reg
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
    """Points de couture couchés le long d'une ligne posée sur une surface ; leurs bouts plongent dans la matière."""
    P, N = np.asarray(P, float), np.asarray(N, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(int(d[-1] / pas), 1); s0 = (np.arange(n) + .5) * d[-1] / n; at_ = lambda T, s: np.stack([np.interp(s, d, T[:, k]) for k in range(3)], 1); u_ = lambda v: v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
    nn = u_(at_(N, s0)); q = [at_(P, np.clip(s0 + e * l / 2, 0, d[-1])) for e in (-1, 0, 1)]; t = u_(q[2] - q[0]); b = np.cross(nn, t); q = [c + b * dec + nn * h for c, h in zip(q, (-r * .9, r * .55, -r * .9))]
    a = np.arange(5) * 2 * np.pi / 5; R = np.cos(a)[None, :, None] * b[:, None] + np.sin(a)[None, :, None] * nn[:, None]; V = np.stack([c[:, None] + r * R for c in q], 1).reshape(-1, 3); Nn = np.stack([R] * 3, 1).reshape(-1, 3)
    k = np.arange(5); k2 = (k + 1) % 5; F = np.vstack([np.vstack([np.c_[m + k, m + k2, m + 5 + k2], np.c_[m + k, m + 5 + k2, m + 5 + k]]) for m in (0, 5)]); return V, (F[None] + (np.arange(n) * 15)[:, None, None]).reshape(-1, 3), Nn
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
def bouton_rot(y, z, x, r=20, h=17, a=0):
    n = 96; q = np.linspace(0, 2 * np.pi, n, endpoint=False); S_ = [[((r - d_) * (1 + (.028 * np.cos(24 * t) if k else 0)) * np.cos(t), (r - d_) * (1 + (.028 * np.cos(24 * t) if k else 0)) * np.sin(t), zz) for t in q] for zz, d_, k in ((0, -1.5, 0), (2, -1.5, 0), (3, 0, 1), (h - 1.6, 1, 1), (h - .4, 1.8, 1), (h, 3.2, 0))]
    g = outward(loft(S_)); idx = box(-1, 3, h - .4, 1, r - 3, h + .5, .3); a = np.radians(a); up = (0, np.sin(a), np.cos(a)); return at(g, (x, y, z), (1, 0, 0), up), at(idx, (x, y, z), (1, 0, 0), up)
def scoop(y0, y1, x0, x1, z0, z1): e = 2.4; return join(box(x0, y0, z0, x1, y1, z0 + e, 1), box(x0, y0, z0, x0 + e, y1, z1, 1), box(x0, y0, z0, x1, y0 + e, z1, 1), box(x0, y1 - e, z0, x1, y1, z1, 1))
def combine():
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
    part('vitre_combine', 'Vitre et masque de combiné', 'ELE', {'verre_combine': panel(lambda p: np.c_[xc + 11.5 + .02 * (p[:, 1] - 1020), p[:, 0], p[:, 1]], rect(187, 965, 559, 1082, 26, 8), 30, 0, 0, 1)}, (500, 0, 200), fig='08A-220', it=2, en='Lens, Cluster')
    part('commande_feux', "Commodo d'éclairage (tirette) et rhéostat", 'ELE', {'plastique_mat': [box(900, 572, 1010, 932, 604, 1050, 3)], 'bouton': [at(turn([(6, 0), (6, 10), (13, 14), (14, 24), (10, 27)], 2, 48), (931, 588, 1030), (1, 0, 0))], 'blanc_cadran': [at(extrude(circ(0, 0, 4, 24).difference(circ(0, 0, 3, 24)), .3, 0), (958, 588, 1030), (1, 0, 0))]}, (380, 60, 120), fig='008-1905', it=30, en='Switch, Headlamp')
def commandes_centrales(xf):
    """Autoradio, chauffage et cendrier, dessinés dans un plan vertical puis couchés sur la façade : x = xf(z)."""
    REG = dict(autoradio=(950., 981, 12), commande_clim=(948., 900, 3), cendrier=(950., 810, -8)); pente = (xf(1000.) - xf(800.)) / 200.
    def dr(id, q): x0, zc, dz = REG[id]; q = np.array(q, float); q[..., 0] += xf(zc) - x0 + pente * (q[..., 2] + dz - zc); q[..., 2] += dz; return q
    def part(id, nom, asm, geo, out, **k): reg.part(id, nom, asm, {m: [(dr(id, g[0]), *g[1:]) for g in (v if isinstance(v, list) else [v])] for m, v in geo.items()}, out, **k)
    def bolts(id, d, l, L, *a, **k): reg.bolts(id, d, l, [tuple(dr(id, q)) for q in L], *a, **k)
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
    # coussin d'airbag : écusson bombé, large en haut, resserré en bas ; branches hautes habillées par les commandes de régulateur
    mo = poly([(-100, 44), (-78, 84), (0, 90), (78, 84), (100, 44), (90, -30), (56, -98), (0, -106), (-56, -98), (-90, -30)], [34, 40, 400, 40, 34, 90, 40, 300, 40, 90], 12); Dm = dedans(mo)
    def zc(p): r2 = (p[:, 0] / 118) ** 2 + ((p[:, 1] + 6) / 128) ** 2; return 25 - 21 * r2
    def coussin(p): d = -Dm(p[:, :2]); z = zc(p) - 2.2 * g_((np.abs(p[:, 0]) - 62 + .10 * (p[:, 1] + 20)) / 3.2) * s_((78 - np.abs(p[:, 1] + 6)) / 20) * 0; e = np.c_[d + 20, p[:, 2] - z + 20]; return np.maximum(np.sqrt((np.maximum(e, 0) ** 2).sum(1)) + np.minimum(e.max(1), 0) - 20, -24 - p[:, 2])
    cs = champ(coussin, (-104, -110, -26), (104, 94, 30)); hz = lambda x, y: float(poser(cs, [[x, y, 60]], (0, 0, -1))[0][0, 2]); log = move(extrude(jeep(22), 1.2, .5), 0, -58, hz(0, -58) - .5); ic = move(extrude(trait('SRS', 7, .8, .16, .2), .7, 0), 0, 58, hz(0, 58) - .3)
    br = []
    for s in (1, -1):
        for k in (-15, -5, 5, 15): br.append(scap((s * 84, 26 + k, -8), (s * 176, 20 + k * 1.05, -2), 10.5, 11))
        br += [scap((s * (34 + 14 * k), -78 + 10 * k, -16), (s * (92 + 12 * k), -158 + 9 * k, -4), 10.5, 9.5) for k in (0, 1)]
    dos = champ(lambda p: np.maximum(-dedans(mo.buffer(1.5))(p[:, :2]), np.maximum(p[:, 2] + 25.5, -48 - p[:, 2])), (-106, -112, -50), (106, 96, -23)); moy = cast(su(14, *br, dos), 2.2, 20000)
    # boîtiers de régulateur, inclinés comme la jante
    def boitier(s): a = np.radians(-s * 12); c, t = X(s * 124, 22, 8), rotm('z', -s * 11); return cast(scut(1.2, sbx(c, (30, 74, 15), 6.5, t), *[sbx(c + X(0, dy, 9.4), (21, 27, 9), 2.4, t) for dy in (16, -16)]), 1.2, 4500), [cast(sbx(c + X(0, dy, 5.4), (19.4, 25.4, 8.2), 2, t), 1.1, 900) for dy in (16, -16)]
    Bo = {s: boitier(s) for s in (1, -1)}; tc = [move(extrude(trait(t, 3.1, .8, .16, .2), .3, 0), s * 124, 22 + dy, 17.3) for s, L in ((-1, (('ON', 21), ('OFF', 11), ('CRUISE', -16))), (1, (('RES', 21), ('ACC', 11), ('SET', -11), ('COAST', -21)))) for t, dy in L]
    part('volant', 'Volant', 'DIR', {'cuir': O(jante), 'couture': O(cou), 'plastique_grain': [O(moy)] + [O(Bo[s][0]) for s in Bo], 'bouton': [O(b) for s in Bo for b in Bo[s][1]], 'blanc_cadran': [O(t) for t in tc], 'zinc': O(ring([(9, -34), (24, -34), (24, -6), (9, -6)], 1, 24))}, (640, 0, 260), fig='019-110', it=1, en='Wheel, Steering', mv=rm); bolt('volant', 14, 12, tuple(CV + UC * 16), tuple(UC), kind='nut', t=54, n='Écrou de volant (extracteur)', key=22)
    part('airbag_conducteur', 'Airbag conducteur et avertisseur', 'DIR', {'planche': [O(cast(cs, 1.8, 26000)), O(log), O(ic)], 'zinc': O(turn([(52, -26), (52, -8)], 2, 36))}, (760, 0, 300), fig='019-110', it=3, en='Air Bag, Driver Side', mv=dict(rm, par='volant')); bolts('airbag_conducteur', 6, 20, [tuple(CV + UC * 16 + X(0, s * 62, 0) + UP * k) for s in (1, -1) for k in (-34, 34)], tuple(-UC), kind='nut', t=10, n="Écrou d'airbag (arrière du volant) : batterie débranchée 2 min", key=10)
def coquilles():
    ext = su(16, scy(cl(LC - 196), cl(LC - 42), 57, 63, 14), sbx(cl(LC - 130, 0, 12), (124, 112, 74), 18, None)); part('coquilles_colonne', 'Coquilles de colonne (haut et bas)', 'HAB', {'plastique_grain': cast(champ(lambda p: np.maximum(ext.f(p) + 2.2 * g_(((p - np.float32(C0)) @ np.float32(UP) + 4) / 2.6), -scy(cl(LC - 230), cl(LC - 20), 47, 51, 6).f(p)), ext.lo, ext.hi), 2.6, 16000)}, (420, 0, 100), fig='019-250', it=7, en='Shroud, Steering Column'); bolts('coquilles_colonne', 5, 40, [cl(LC - 150, k, -58) for k in (-26, 26)], tuple(UP), kind='tx', t=2, n='Vis de coquilles', key='T20')
    def lev(s): return cast(su(7, scap(cl(LC - 92, s * 46, 4), cl(LC - 80, s * 140, 15), 6, 6.5), scap(cl(LC - 80, s * 138, 14), cl(LC - 74, s * 186, 20), 9.5, 10.5)), 1.5, 5000)
    ba = [at(ring([(10.4, -2), (12.2, -2), (12.2, 2), (10.4, 2)], .6, 40), cl(LC - 78.4, s * 158, 16.6), tuple(X(*cl(LC - 74, s * 186, 20)) - X(*cl(LC - 80, s * 138, 14)))) for s in (1, -1)]
    part('commodos', "Commodos : clignotants-phares (gauche) et essuie-vitres (droite)", 'ELE', {'bouton': [lev(1), lev(-1), box(*(np.array(cl(LC - 96)) - 34), *(np.array(cl(LC - 96)) + 34), 6)], 'plastique_grain': ba}, (380, 0, 160), fig='019-250', it=14, en='Switch, Multifunction'); bolts('commodos', 5, 14, [cl(LC - 70, s * 34, 26) for s in (1, -1)], tuple(UC), kind='tx', t=2, n='Vis de commodo (Torx inviolable)', key='T20H')
# ================================================================== console et leviers
def console(zt):
    h = [(948, 676), (1010, 690), (1180, 700), (1290, 706), (1330, 760), (1360, 806), (1700, 812), (1712, 800), (1716, 590)]; pr = sext([(948, 629)] + h[:-1] + [(1716, 533), (1600, 549), (1500, 563), (1400, 577), (1300, 594), (1200, 609), (1100, 618), (1000, 626)], 'y', -100, 100, 20); o = scut(5, pr, sext([(900, 480), (900, 640), (1180, 690), (1300, 700), (1370, 797), (1702, 801), (1705, 480)], 'y', -91, 91, 10)); o = scut(3, o, sb2(1000, -72, 640, 1182, 42, 740, 14), scy((1244, 26, 640), (1244, 26, 760), 39, None, 3), sb2(1192, -80, 660, 1286, -34, 760, 10), sb2(1390, -72, 700, 1690, 72, 860, 14), sb2(1060, 50, 660, 1290, 80, 780, 8))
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
def retro_int():
    c = X(985, 0, 1452); t = np.radians(-14); W = X(np.cos(t), 0, np.sin(t)); U = X(-np.sin(t), 0, np.cos(t))
    def fr(p): d = p - np.float32(c); w, u, v = d @ np.float32(W), d @ np.float32(U), d[:, 1]; hu = 34 - 6 * (v / 128) ** 2; e = np.maximum(np.abs(v) - 104, 0) / 1; q = np.hypot(e / 24 * hu, u) - hu; w2 = np.where(w < 6, (w - 6) / 24, (w - 6) / 6); r = np.sqrt(np.maximum(1 + q / hu, 0) ** 2.6 + np.abs(w2) ** 2.6); return (r - 1) * 20
    Sr = champ(fr, c - [40, 132, 44], c + [40, 132, 44]); gl = LineString([(-103, 0), (103, 0)]).buffer(29, quad_segs=16); gl = gl.intersection(rect(-126, -27, 126, 27, 12, 8)); pied = su(4, scap((905, 0, 1468), (968, 0, 1456), 7, 9), ssph(tuple(c - W * 18), 13)); emb = cast(su(5, sbx((893, 0, 1471), (18, 32, 42), 6), scap((896, 0, 1470), (912, 0, 1467), 10, 8)), 1.6, 2500)
    f_ = lambda p: np.array(c) + np.outer(p[:, 0], X(0, 1, 0)) + np.outer(p[:, 1], U) + W * 12.4
    cad = panel(lambda p: f_(p) - W * .4, gl.buffer(3), 14, 3, 12, 1, estep=6)
    part('retro_interieur', 'Rétroviseur intérieur', 'HAB', {'plastique_grain': [cast(champ(lambda p: np.maximum(Sr.f(p), (p - np.float32(c)) @ np.float32(W) - 8), Sr.lo, Sr.hi), 2.2, 9000), cad], 'plastique_noir': [cast(pied, 1.6, 2600), emb, cast(sbx(tuple(c - U * 33 + W * 2), (10, 26, 9), 3), 1.2, 700)], 'miroir': panel(f_, gl, 14, 1, 1, 1, estep=6)}, (60, 0, -140), fig='SXJ-710', it=6, en='Mirror, Rearview'); bolt('retro_interieur', 4, 8, (893, 0, 1450), (0, 0, -1), kind='tx', t=2, n='Vis de rétroviseur intérieur', key='T20')
