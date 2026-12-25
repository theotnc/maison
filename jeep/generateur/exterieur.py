"""Accessoires extérieurs haute définition : rétroviseurs, feux arrière, poignées, galerie, plaques, monogrammes, répétiteurs, essuie-glaces."""
from surf import *
from surf import _ub
from reg import *
from kit import S as Champ
from avant import dedans, cousu, contour, grid2, trait, jeep
import shapely.affinity
X = lambda *a: np.array(a, float)
P = lambda pts: Polygon(np.array(pts))
def dalle(f, pg, t, step=9, hem=1.2, estep=4, sgn=1): return panel(f, pg, step, hem, t, sgn, estep=estep, arr=(45, 90))
# ---------- rétroviseurs ----------
def retros():
    c = X(806, 990, 1192); a, b, h = 100., 113., 74.
    def coque(k=1., d=0.):
        def f(p):
            q = (p - (c + X(d, 0, 0))) / (X(a, b, h) * k); yz = np.abs(q[:, 1] + .10 * q[:, 0].clip(-1, 0) * 0) ** 3. + np.abs(q[:, 2]) ** 3.; r = (yz ** (2.25 / 3.) + np.abs(q[:, 0]) ** 2.25) ** (1 / 2.25); return ((r - 1) * h * k * .92).astype(np.float32)
        return Champ(f, c - X(a, b, h) * k, c + X(a, b, h) * k)
    pied = scap((766, 868, 1150), (770, 905, 1166), 24, 30); ext = su(10, coque(), pied, sbx((742, 862, 1146), (74, 30, 60), 13))
    ext = scut(3, ext, sbx((860, 990, 1192), (108, 330, 260), 3), Champ(lambda p: np.maximum(coque(.955, -2).f(p), 786 - p[:, 0]).astype(np.float32), (786, 875, 1115), (870, 1105, 1270)))
    corps = cast(ext, 2.4, 15000)
    pg = rect(990 - 101, 1192 - 63, 990 + 101, 1192 + 63, 30, 8); miroir = panel(lambda p: np.c_[798 - .5 * (((p[:, 0] - 990) / 100) ** 2 + ((p[:, 1] - 1192) / 63) ** 2) * 3, p[:, 0], p[:, 1]], pg, 18, 1.2, 4, 1)
    socle = extrude(P([(672, 1122), (764, 1126), (804, 1266)]).buffer(-8).buffer(8), 9, 3, 'y', (0, float(_ub(740) - .39 * 40) - 6, 0)); socle = rot(socle, 'x', 18, (740, 822, 1180))
    joint = rot(extrude(P([(666, 1118), (768, 1122), (810, 1276)]).buffer(-8).buffer(8), 3, 1, 'y', (0, float(_ub(740) - .39 * 40) - 9, 0)), 'x', 18, (740, 822, 1180))
    pair('retro', 'Rétroviseur extérieur {}', 'CAR', {'plastique_grain': [corps, socle], 'caoutchouc': joint, 'miroir': miroir}, (-120, 1250, 120), fig='DXJ-510', it=1, it2=1, en='Mirror, Outside Rearview'); bolts2('retro', 6, 20, [(700, 800, 1136), (752, 800, 1138), (736, 794, 1172)], (0, -1, 0), kind='nut', t=5, n='Écrou de rétroviseur (sous cache intérieur)', key=10)
# ---------- feux arrière ----------
def feux_ar(rear, ye):
    zl0, zl1 = 718, 1050; lampz = lambda z0, z1: P([(700, z0), (float(ye(z0)) + 2, z0), (float(ye(z1)) + 2, z1), (700, z1)])
    red, cl, amb = lampz(zl0 + 4, 916), lampz(920, 968), lampz(972, zl1 - 4); lig = [([(y, 726), (y, 1042)], 14) for y in (*range(706, 770, 10), *range(772, 820, 6))]; geo = {}
    f = lambda p: rear(p, -6)
    for mat, fond, pg, k in (('rouge', 'fond_rouge', red, 0), ('verre_optique', 'fond_blanc', cl, 1), ('ambre', 'fond_ambre', amb, 0)):
        geo[mat] = panel(f, pg.buffer(-1), 14, 3, 14, 1, lig, estep=7, arr=(30, 60, 90))
        geo[fond] = grid3(lambda p, k=k: rear(p, 7) + np.c_[-(1.7 * np.abs(np.sin(p[:, 0] * np.pi / 7)) + (2.4 if k else 1.4) * np.abs(np.sin(p[:, 1] * np.pi / (8 if k else 14)))), np.zeros((len(p), 2))], pg.buffer(-5), 1.5)
    cad = lampz(zl0, zl1).buffer(.5); c0 = contour(cad, 10); geo['plastique_noir'] = [flip(panel(lambda p: rear(p, 34), cad.buffer(-4), 30, 0, 0, -1)), flip(cousu(rear(c0, 3), rear(c0, 34))), *[panel(lambda p: rear(p, -4), lampz(z, z + 4), 10, .6, 12, 1, estep=6, arr=(90,)) for z in (916, 968)]]
    pair('feu_ar', 'Feu arrière {}', 'ECL', geo, (360, 90, 0), fig='008-1155', it=1, it2=1, en='Lamp, Tail')
    bolts2('feu_ar', 5, 22, [(3370, 712, 1000), (3384, 712, 770), (3292, 806, 1000), (3292, 814, 770)], (1, 0, 0), kind='ph', t=2, n='Vis de feu arrière', key='PH2')
    g = move(rot(extrude(rect(-104, -17, 104, 17, 15, 8), 26, 7, 'x'), 'y', -35), 3150, 0, 1584); s = move(rot(grid(lambda p: np.c_[17 + 1.5 * np.abs(np.sin(p[:, 0] * np.pi / 6)), p[:, 0], p[:, 1]], np.linspace(-98, 98, 160), np.linspace(-12, 12, 9)), 'y', -35), 3150, 0, 1584)
    part('feu_stop3', 'Troisième feu stop', 'ECL', {'rouge': g, 'fond_rouge': s, 'plastique_noir': move(rot(extrude(rect(-109, -21, 109, 21, 18, 8), 8, 2, 'x'), 'y', -35), 3150, 0, 1584)}, (900, 0, 330), fig='008-1155', it=12, en='Lamp, High Mounted Stop')
def grid3(f, pg, pas): m = grid2(f, pg, pas); return outward_x(m)
def outward_x(m):
    p = m[0][m[1]]; return m if np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0)[0] > 0 else flip(m)
# ---------- poignées et barillets ----------
def poignee(nm, lab, hx0, hx1, hz0, hz1, ym):
    zc = (hz0 + hz1) / 2; L = hx1 - hx0; y0 = float(ym)
    pl = sbx(((hx0 + hx1) / 2, y0 + 2, zc), (L, 14, hz1 - hz0), 6); cup = sbx(((hx0 + hx1) / 2 + 12, y0 + 12, zc - 5), (L - 62, 18, hz1 - hz0 - 14), 7); pal = su(4, scap((hx0 + 26, y0 + 13, zc + 8), (hx1 - 46, y0 + 15, zc + 8), 7, 7.5), sbx((hx0 + 22, y0 + 7, zc + 2), (34, 18, 26), 6), sbx((hx1 - 40, y0 + 8, zc + 6), (20, 14, 18), 5)); bt = scy((hx1 - 20, y0 + 6, zc), (hx1 - 20, y0 + 12.5, zc), 9.5, None, 2)
    m = cast(su(1.5, scut(2, pl, cup), pal, bt), 1.7, 9000)
    pair('poignee_ext_' + nm, f'Poignée extérieure {lab} ' + '{}', 'OUV', {'plastique_mat': m, 'caoutchouc': extrude(rect(hx0 - 2, hz0 - 2, hx1 + 2, hz1 + 2, 9), 4, 1, 'y', (0, y0 - 5, 0))}, (0, 1120, 0), fig='DXJ-130' if nm == 'av' else 'DXJ-230', it=1, en='Handle, Door Exterior', acc=('droite', 'gauche')); bolts2('poignee_ext_' + nm, 6, 18, [(hx0 + 30, ym - 14, zc - 5), (hx1 - 25, ym - 14, zc - 5)], (0, -1, 0), kind='nut', t=6, n='Écrou de poignée (accès intérieur)', key=10)
def barillet():
    y = float(Y(1517, 962)); c = X(1517, y, 962); fente = extrude(rect(-5.2, -1.1, 5.2, 1.1, .5).union(rect(-1, -2, 4, .2, .3)), 4, 0)
    pair('barillet_av', 'Barillet de porte avant {}', 'OUV', {'plastique_noir': [move(ring([(9.6, -2), (15.5, -2), (15.5, 2), (12.5, 4), (9.6, 4)], .8, 48, 'y'), *c), place(fente, c + X(0, 1.4, 0), (0, 1, 0))], 'acier': [cyl(c + X(0, -30, 0), c + X(0, 2.6, 0), 9.4, None, 40)]}, (0, 1180, -60), fig='23D-120', it=3, en='Cylinder, Door Lock')
# ---------- galerie ----------
def galerie():
    for s, e in ((1, 'd'), (-1, 'g')):
        n = 90; x = np.linspace(1118, 2990, n); y = s * (566 - 6 * np.linspace(0, 1, n)); z0 = np.array([roof(np.array([[a, abs(b) / (gut_y(np.array([a]))[0] - 92) * .8 * 700]]))[0, 2] for a, b in zip(x, y)]); k = np.clip(np.sqrt(np.clip(np.minimum(x - 1114, 2994 - x) / 90, .02, 1)), .15, 1)
        rail = outward(loft([[(a, b + u, c + v) for u, v in fillet([(-18, -2), (18, -2), (15, 14 * q), (8, 20 * q), (6, 15 * q), (-6, 15 * q), (-8, 20 * q), (-15, 14 * q)], [1, 3, 5 * q, 3 * q, 2 * q, 2 * q, 3 * q, 5 * q], True, 4, 3)] for a, b, c, q in zip(x, y, z0, k)]))
        part('rail_toit_' + e, 'Rail de galerie ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'plastique_mat': rail}, (0, s * 160, 900), fig='SXJ-1610', it=1 if s > 0 else 2, en='Rail, Roof Rack'); bolts('rail_toit_' + e, 6, 25, [(x[i], y[i], z0[i] + 15) for i in (7, 30, 58, 82)], (0, 0, 1), kind='tx', t=6, n='Vis de rail', key='T30')
    for i, xb in enumerate((1605, 2820)):
        zr = float(roof(np.array([[xb, 0.]]))[0, 2]); t = np.linspace(-1, 1, 61); zb = zr + 62 - 30 * np.abs(t) ** 2.2; yb = 548 * t; an = np.linspace(0, 2 * np.pi, 24, endpoint=False); sec = np.c_[19 * np.sign(np.cos(an)) * np.abs(np.cos(an)) ** .8, 7 * np.sin(an)]
        bar = outward(loft([[(xb + u, b, c + v) for u, v in sec] for b, c in zip(yb, zb)])); ft = []
        for s in (1, -1):
            z1 = zb[0]; zt = zr - 4; q = su(9, sbx((xb, s * 560, zt + 6), (128, 34, 20), 7), scap((xb - 44, s * 560, zt + 12), (xb - 12, s * 552, z1), 10, 10), scap((xb + 44, s * 560, zt + 12), (xb + 12, s * 552, z1), 10, 10), scap((xb, s * 556, z1), (xb, s * 520, z1 + 5), 13, 10)); ft.append(cast(q, 2.6, 7000))
        part(f'barre_toit_{i+1}', f'Barre transversale de galerie {"avant" if i == 0 else "arrière"}', 'CAR', {'plastique_mat': [bar] + ft}, (0, 0, 1080), fig='SXJ-1610', it=3 + i, en='Cross Bar, Roof Rack')
# ---------- plaques, monogrammes, répétiteurs ----------
def plaque(L1, w, h, ht, fond):
    """Plaque britannique ; texte fictif."""
    base = extrude(rect(-w / 2, -h / 2, w / 2, h / 2, 11, 8), 1.6, .4); let = []
    for t, y in L1: g = trait(t, ht, .60, .17, .22); let.append(move(extrude(g, .5, 0), 0, y, 1.5))
    bord = move(extrude(rect(-w / 2 + 4, -h / 2 + 4, w / 2 - 4, h / 2 - 4, 8, 8).difference(rect(-w / 2 + 5.6, -h / 2 + 5.6, w / 2 - 5.6, h / 2 - 5.6, 7, 8)), .3, 0), 0, 0, 1.5); return {fond: base, 'plastique_noir': let + [bord]}
def pose(g, o, d): return {k: place(join(*v) if isinstance(v, list) else v, o, d, up=(0, 0, 1)) for k, v in g.items()}
def divers(rear):
    fig = '008-1140'
    g = lambda p, o: side(-o)(np.c_[p[:, 0], p[:, 1]]) if np.isscalar(o) else np.c_[p[:, 0], Y(p[:, 0], p[:, 1]) + o, p[:, 1]]
    pr = rect(30, 914, 84, 938, 8, 6); cab = lambda p: g(p, 5 + 5 * (dedans(pr)(p) / 9).clip(0, 1) ** .6); inn = lambda p: g(p, 3 + 1.5 * np.abs(np.sin(p[:, 0] * np.pi / 6)))
    pair('repetiteur', "Répétiteur d'aile {}", 'ECL', {'ambre': panel(cab, pr, 4, 1, 6, -1, estep=3), 'fond_ambre': outward_y(grid2(inn, pr.buffer(-1.5), 1.2)), 'plastique_noir': panel(lambda p: g(p, 1.5), pr.buffer(2.5), 6, 1, 4, -1, estep=4)}, (0, 900, 60), fig=fig, it=6, en='Lamp, Side Repeater, Europe')
    x4 = trait('4x4', 26, 1.15, .24, .16, 12)
    for s, e in ((1, 'droit'), (-1, 'gauche')): xm = 3130 if s > 0 else 3215; part('monogramme_4x4_' + e, f'Monogramme « 4x4 » {e}', 'CAR', {'logo': place(extrude(x4, 1.5, .4), (xm, s * (float(Y(xm, 1058)) + .2), 1058), (0, s, 0), up=(0, 0, 1))}, (200, s * 1050, 60), fig='EXJ-310', it=3, en='Decal, 4x4')
    o = rear(np.array([[-520., 880.]]), -.4)[0]; n = surf_n(rear, np.array([[-520., 880.]]))[0]; n = n * np.sign(n[0]); part('monogramme_hayon', 'Monogramme « Jeep » de hayon', 'CAR', {'logo': place(extrude(jeep(24), 2, .6), o, n, up=(0, 0, 1))}, (1080, 0, 0), fig='EXJ-110', it=2, en='Nameplate, Jeep')
def outward_y(m):
    p = m[0][m[1]]; return m if np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0)[1] > 0 else flip(m)
def plaque_avant(xb, z=628): part('plaque_av', 'Plaque avant (format britannique, texte fictif)', 'CAR', pose(plaque([('XJ 2000', 0)], 520, 111, 79, 'blanc_plaque'), (xb, 0, z), (-1, 0, 0)), (-1010, 0, -60), fig='013-210', it=22, en='License Plate, Front'); bolts('plaque_av', 5, 14, [(xb - 1.8, y, z) for y in (-226, 226)], (-1, 0, 0), kind='ph', t=2, n='Vis de plaque', key='PH2')
def essuie_glaces():
    for nm, py, ty, L in (('conducteur', 520, -40, 480), ('passager', -60, -590, 480)):
        zt = 1186; p0 = X(530, py, 1138); b0, b1 = [ws(np.array([[v, zt + dz]]), 13)[0] for v, dz in ((py - 40, 8), (py - 40 - L, 20))]; pm = (b0 + b1) / 2; n = X(-.62, 0, .78); u = b1 - b0; at_ = lambda k, h: b0 + u * k + n * h
        bras = [cyl(p0 + X(0, 0, -20), p0 + X(0, 0, 12), 13, None, 32), cast(su(5, scy(p0 + X(0, 0, 0), p0 + X(0, 0, 16), 15, 13, 3), scap(p0 + X(0, 0, 10), p0 + (pm + n * 22 - p0) * .35 + X(0, 0, 4), 11, 8)), 2, 3000), sweep(smooth([p0 + (pm + n * 22 - p0) * k + n * 6 * np.sin(k * np.pi) for k in (.3, .5, .7, .85, .97)], 8), fillet([(-5, -2.5), (5, -2.5), (5, 2.5), (-5, 2.5)], 1.5, True, 2))]
        et = [sweep(smooth([at_(a, 5), at_((a + b) / 2, h), at_(b, 5)], 14), fillet([(-3.2, -2), (3.2, -2), (3.2, 2), (-3.2, 2)], 1, True, 2)) for a, b, h in ((.24, .76, 17), (.05, .33, 10), (.67, .95, 10))] + [cyl(pm + n * 20 - X(0, 7, 0), pm + n * 20 + X(0, 7, 0), 6)] + [box(-6, -3, 2, 6, 3, 9, 1) and move(box(-6, -4, 0, 6, 4, 6, 1.5), *at_(k, 1)) for k in (.05, .24, .33, .67, .76, .95)]
        lam = [sweep([at_(k, 1.5) for k in np.linspace(0, 1, 30)], [(-4, -1), (4, -1), (4, 1.4), (-4, 1.4)]), sweep([at_(k, -2) for k in np.linspace(0, 1, 30)], [(-1, -4.5), (1, -4.5), (2.4, 2.5), (-2.4, 2.5)])]
        part('essuie_' + nm, f'Essuie-glace côté {nm}', 'CAR', {'peinture_noire': bras + et, 'caoutchouc': lam}, (-420, 0, 820), fig='23D-222', it=1 if nm == 'conducteur' else 3, en='Arm and Blade, Wiper'); bolt('essuie_' + nm, 8, 6, p0 + X(0, 0, 16), (0, 0, 1), kind='nut', t=24, n="Écrou de bras d'essuie-glace", key=13)
def antenne():
    a0 = X(430, -742, float(np.interp(742, [float(seam_y(430)) - 0, 830], [float(seam_f(430)), 1070])) + 1); part('antenne', "Antenne", 'CAR', {'chrome': [cyl(a0 + X(0, 0, 24), a0 + X(0, 0, 780), 1.7, 1.1, 12), sphere(a0 + X(0, 0, 782), 3.2, 16)], 'plastique_noir': turn([(19, -1), (19, 3), (15, 8), (9, 13), (6.5, 22), (5, 26)], 2, 40, 'z', a0)}, (0, -160, 760), fig='08A-330', it=1, en='Antenna')
