from surf import *
import shapely, shapely.affinity, shapely.geometry
import surf
from surf import _ub, _us
from reg import *
X = lambda *a: np.array(a, float)
# ---------- recalage face arrière / bord de custode ----------
xe = interp([(440, 3300), (1080, 3300), (1120, 3290), (1340, 3200), (1515, 3135), (1550, 3104), (1563, 3060)])
def ye(z): return Y(xe(z), z) - 1
def rear(p, off=0):
    y, z = p[:, 0], p[:, 1]; s = np.abs(y) / ye(z); B = gate_c(z) - xe(z) - 5
    g = .26 * np.minimum(s, 1.05) ** 2.4 + .74 * np.clip((s - .84) / .16, 0, 1.2) ** 2.1; return np.c_[gate_c(z) - B * g - off, y, z]
def fgl(p, k=13):
    """Plan des vitres latérales, galbé vers l'intérieur sous la ceinture."""
    z = p[:, 1]; return np.c_[p[:, 0], _ub(p[:, 0]) - _us(p[:, 0]) * np.maximum(z - 1140, 0) - k - .5 * np.maximum(1140 - z, 0), z]
def zv(x, z):  # z -> v pour l'aile
    zs = shld_z(x); return np.where(z < 930, z, 930 + (z - 930) / (zs - 930) * 100)
P = lambda pts: Polygon(np.array(pts))
def build():
    EXT = 'peinture'
    # ---- capot
    yy = np.linspace(-1, 1, 25)
    fr = [(-620 + 34 * abs(t) ** 2, t * float(seam_y(-600))) for t in yy]; re = [(486 + 52 * t * t, t * float(seam_y(530))) for t in yy[::-1]]
    pg = P(fr + re).buffer(-2.5); ex = [([(-600, s * 210), (480, s * 292)], 14) for s in (-1, 1)] + [([(-600, s * 236), (480, s * 318)], 14) for s in (-1, 1)] + [([(-560, s * (float(seam_y(-560)) - d)), (500, s * (float(seam_y(500)) - d))], 22) for s in (-1, 1) for d in (14, 34)]
    outer = panel(hood, pg, 34, 5, 18, 1, ex)
    # doublure de capot : caisson nervuré
    inn = pg.buffer(-22)
    wins = union(rect(-520, -560, -210, -60, 40), rect(-520, 60, -210, 560, 40), rect(-120, -600, 160, -60, 40), rect(-120, 60, 160, 600, 40), rect(230, -640, 420, 640, 40))
    def hin(p): q = hood(p); q[:, 2] -= 24; return q
    inner = panel(hin, inn.difference(wins), 40, 4, 12, 1, thick=0)
    part('capot', 'Capot', 'OUV', {EXT: outer, 'peinture_int': flip(inner)}, (-200, 0, 900), fig='SXJ-510', it=1, en='Hood', mv=dict(t='rot', o=[505, 0, 1118], a=[0, 1, 0], d=-52, n='Ouvrir le capot'))
    for s, e in ((1, 'd'), (-1, 'g')):
        g = join(extrude(P([(470, 1092), (560, 1096), (590, 1070), (575, 1040), (548, 1040), (540, 1068), (470, 1076)]), 4, .5, 'y', (0, s * 690 - 2, 0)), box(400, s * 690 - 18, 1078, 480, s * 690 + 18, 1082, 1), cyl((556, s * 690 - 14, 1056), (556, s * 690 + 14, 1056), 7))
        part('charniere_capot_' + e, 'Charnière de capot ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'peinture_int': g}, (150, s * 120, 420), fig='SXJ-510', it=3 if s > 0 else 4, en='Hinge, Hood')
        bolts('charniere_capot_' + e, 8, 20, [(415, s * 690, 1078), (460, s * 690, 1078)], (0, 0, -1), t=23, n='Charnière sur capot', key=13)
        bolts('charniere_capot_' + e, 8, 20, [(565, s * 690 + 2 * s, 1080), (560, s * 690 + 2 * s, 1050)], (0, s, 0), t=23, n='Charnière sur auvent', key=13)
    # ---- ailes avant
    d = X(*[(x - 5, float(zv(np.array([x]), np.array([z]))[0])) for x, z in DOOR_F if z < 1075])  # bord arrière = bord de porte - jeu
    arch = Polygon(np.vstack([FLARE_F[1], [(300, 300), (-300, 300)]])).buffer(14)
    out = [(-554, 640), (-554, 1127.5), (592, 1127.5), (575, 1040)] + [tuple(q) for q in d[2:]] + [(599, 432), (300, 432), (300, 640)]
    pf = P(out).difference(arch); pf = max(getattr(pf, 'geoms', [pf]), key=lambda g: g.area).buffer(0)
    cr = [([(-550, float(crease(-550)) + q), (560, float(crease(560)) + q)], 16) for q in (0, 6, 13)]
    cr = [([(x, float(zv(np.array([x]), np.array([z]))[0])) for x, z in L], s) for L, s in [(np.linspace(a, b, 8), s) for (a, b), s in cr]]
    def inv(m): return m
    fg = panel(fender, pf, 26, 3.5, 16, -1, cr + [([(-540, v), (560, v)], 24) for v in range(975, 1080, 13)])
    pair('aile_av', 'Aile avant {}e'.replace('{}e', '{}'), 'CAR', {EXT: fg}, (-60, 620, 120), fig='SXJ-420', it=1, it2=1, en='Fender, Front', acc=('droite', 'gauche'))
    bolts2('aile_av', 8, 20, [(x, float(seam_y(x)) - 12, float(seam_z(x)) - 4) for x in (-520, -260, 10, 280, 500)], (0, 0, 1), t=11, n='Aile sur doublure', key=13)
    bolts2('aile_av', 8, 25, [(566, 815, 960), (578, 805, 520), (520, 800, 440)], (-.2, 1, 0), t=11, n='Aile sur montant / bas de caisse', key=13)
    bolts2('aile_av', 6, 20, [(-548, 800, 900), (-548, 800, 720)], (-1, 0, 0), t=8, n='Aile sur support radiateur', key=10)
    # ---- élargisseurs
    def flare(cu, n=70):
        o, i = [fillet(c, 0) for c in cu]; t = np.linspace(0, 1, n)
        def rs(c): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; s /= s[-1]; return np.c_[np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]
        O, I = rs(o), rs(i); S = []
        for a, b in zip(O, I):
            y0 = float(Y(a[0], max(a[1], 440))); pr = [(0, y0 - 1), (0, y0 + 5), (.06, y0 + 9), (.45, 872), (.72, 880), (.9, 881), (.98, 878), (1, 872), (1, 850), (.97, 838)]
            S.append([(a[0] + (b[0] - a[0]) * k, y, a[1] + (b[1] - a[1]) * k) for k, y in pr])
        return loft(S, True, False)
    fa, fb = flare(FLARE_F), flare(FLARE_R)
    pair('elargisseur_av', "Élargisseur d'aile avant {}", 'CAR', {'peinture': outward2(fa)}, (0, 860, 60), fig='EXJ-215', it=1, it2=1, en='Flare, Front Wheel Opening')
    pair('elargisseur_ar', "Élargisseur d'aile arrière {}", 'CAR', {'peinture': outward2(fb)}, (0, 860, 60), fig='EXJ-215', it=6, it2=6, en='Flare, Rear Wheel Opening')
    for nm, c in (('av', FLARE_F[1]), ('ar', FLARE_R[1])):
        idx = np.linspace(4, len(c) - 5, 9).astype(int); bolts2('elargisseur_' + nm, 5, 16, [(c[i][0], 846, c[i][1] + 3) for i in idx], (0, 0, -1), kind='tx', t=2, n="Vis d'élargisseur", key='T20')
    # ---- portes
    g1 = gutter(1300, 1626); front = np.vstack([DOOR_F[::-1], X(*GUTTER), g1[1:], B_SEAM[::-1]]); rear_d = np.vstack([B_SEAM, gutter(1632, 2322), C_SEAM[::-1]])
    WF = poly([(768, 1124), (806, 1262), (1000, 1430), (1092, 1489), (1135, 1493), (1566, 1505), (1503, 1123)], [8, 30, 60, 60, 60, 16, 16]); WR = poly([(1648, 1128), (1669, 1514), (2277, 1526), (2305, 1140)], 16)
    RF = poly([(652, 1082), (660, 1110), (770, 1222), (1040, 1466), (1110, 1510), (1588, 1522), (1528, 1088)], [12, 20, 20, 40, 40, 20, 30]); RR = poly([(1626, 1096), (1648, 1530), (2298, 1542), (2332, 1106)], 26)
    def dsurf(R):
        def f(p):
            q = np.c_[p[:, 0], Y(p[:, 0], p[:, 1]), p[:, 1]]; pt = shapely.points(p); ins = shapely.contains(R, pt); dd = shapely.distance(R.exterior, pt); s = np.where(ins, dd, 0); q[:, 1] -= 5 * sig(s / 7); return q
        return f
    for nm, pgd, wn, rc, lab, x0, x1 in (('av', front, WF, RF, 'avant', 560, 1560), ('ar', rear_d, WR, RR, 'arrière', 1570, 2390)):
        pg = P(pgd).buffer(0).buffer(-2.6).difference(wn); cr = [([(x0, crease(x0) + q), (x1, crease(x1) + q)], 15) for q in (0, 4, 9, 13)] + [([(x0 + 60, z), (x1, z)], 24) for z in range(1090, 1185, 13)] + [(rc.exterior.coords, 14, 1), (rc.buffer(-3.5).exterior.coords, 14, 1), (rc.buffer(-7).exterior.coords, 14, 1)]
        sk = panel(dsurf(rc), pg, 30, 3.5, 20, -1, cr)
        # caisson intérieur : tôle à 62 mm avec passages
        def fin(p, f=dsurf(rc)): q = f(p); q[:, 1] -= np.where(p[:, 1] < 1105, 62, 34); return q
        lo = P(pgd).buffer(0).buffer(-16); lo = lo.difference(wn.buffer(-1)); hol = union(rect(x0 + 180, 560, x1 - 260, 700, 40), rect(x0 + 200, 760, x1 - 200, 880, 40), circ(x0 + 330, 1000, 34), rect(x1 - 190, 930, x1 - 90, 1030, 20)) if nm == 'av' else union(rect(x0 + 100, 560, x1 - 420, 720, 40), rect(x0 + 120, 780, x1 - 260, 900, 40), rect(x1 - 180, 960, x1 - 90, 1040, 20))
        inn = panel(fin, lo.difference(hol), 40, 0, 0, 1)
        # tranche entre peau et caisson
        rg = shapely.geometry.polygon.orient(lo).exterior; c = resample(rg.coords, 30); a, b = dsurf(rc)(c), fin(c); n = len(c); F = []; a[:, 1] -= 3; 
        from kit import _ring_strip
        _ring_strip(n, 0, n, F); edge = (np.vstack([a, b]), np.vstack(F))
        pid = 'porte_' + nm; o = (584 if nm == 'av' else 1590); fg_ = 'DXJ-110' if nm == 'av' else 'DXJ-210'
        pair(pid, 'Porte ' + lab + ' {}', 'OUV', {EXT: sk, 'peinture_int': [inn, edge]}, (0, 900, 0), fig=fg_, it=1, en=f'Door, {"Front" if nm=="av" else "Rear"}, Shell', acc=('droite', 'gauche'), mv=dict(t='rot', o=[o, 812, 700], a=[0, 0, 1], d=62, n='Ouvrir', kids=1))
        # charnières
        for hz, hn in ((980, 'sup.'), (585, 'inf.')):
            hx = o; hi = join(extrude(rect(0, -30, 46, 30, 6), 5, .8, 'y', (hx - 52, 776, hz)), extrude(rect(0, -26, 40, 26, 6), 5, .8, 'y', (hx + 8, 772, hz)), cyl((hx, 786, hz - 34), (hx, 786, hz + 34), 8), box(hx - 10, 774, hz - 24, hx + 12, 790, hz + 24, 3))
            q = 'sup' if hz > 700 else 'inf'; pair(f'charniere_{nm}_{q}', f'Charnière {hn} porte {lab} ' + '{}', 'OUV', {'peinture_int': hi}, (-40, 480, 0), fig=fg_, it=4 if q == 'sup' else 5, en='Hinge, Door', acc=('droite', 'gauche'))
            bolts2(f'charniere_{nm}_{q}', 8, 22, [(hx - 38, 782, hz - 17), (hx - 38, 782, hz + 17)], (0, 1, 0), kind='tx', t=27, n='Charnière sur montant (le manuel imprime 3 N·m, valeur suspecte)', key='T40'); bolts2(f'charniere_{nm}_{q}', 8, 20, [(hx + 28, 777, hz - 14), (hx + 28, 777, hz + 14)], (0, 1, 0), kind='tx', t=27, n='Charnière sur porte', key='T40')
        # joint
        jr = P(pgd).buffer(0).buffer(-26); jc = resample(jr.exterior.coords, 26); jy = fin(jc)[:, 1] - 9; pair(f'joint_porte_{nm}', f'Joint de porte {lab} ' + '{}', 'OUV', {'caoutchouc': tube(np.c_[jc[:, 0], jy, jc[:, 1]][np.r_[0:len(jc), 0]], 8, 8, cap=False)}, (0, 420, 0), fig=fg_, it=8, en='Weatherstrip, Door', acc=('droite', 'gauche'))
        # vitre + coulisse
        gl = wn.buffer(6) if nm == 'av' else wn.buffer(6).intersection(rect(1600, 1000, 2098, 1600))
        glow = union(gl, rect(gl.bounds[0] + 30, 1040, gl.bounds[2] - 90, 1160)); gm = panel(fgl, glow, 60, 0, 0, -1, thick=4)
        pair('vitre_porte_' + nm, f'Vitre de porte {lab} ' + '{}', 'OUV', {'verre_teinte' if nm == 'ar' else 'verre': gm}, (0, 1180 if nm == 'av' else 1180, 260), fig='DXJ-120' if nm == 'av' else 'DXJ-220', it=1, en='Glass, Door', acc=('droite', 'gauche'), mv=dict(t='tr', v=[-20 if nm == 'av' else 0, 130, -330], n='Baisser la vitre', par='porte_' + nm))
        run = wn.buffer(5).difference(wn.buffer(-9)); rm = panel(lambda p: fgl(p, 6), run, 30, 1.5, 9, -1); pair('coulisse_' + nm, f'Coulisse de vitre {lab} ' + '{}', 'OUV', {'caoutchouc': rm}, (0, 1330, 180), fig='DXJ-120' if nm == 'av' else 'DXJ-220', it=4, en='Channel, Glass Run', acc=('droite', 'gauche'))
        # poignée extérieure
        hx0, hx1, hz0, hz1 = (1350, 1545, 1034, 1076) if nm == 'av' else (2126, 2320, 1048, 1090); ym = float(Y((hx0 + hx1) / 2, 1050))
        ho = join(extrude(rect(hx0, hz0, hx1, hz1, 9), 10, 3, 'y', (0, ym - 4, 0)), extrude(rect(hx1 - 62, hz0 + 7, hx1 - 14, hz1 - 7, 6), 16, 4, 'y', (0, ym + 4, 0)), extrude(rect(hx0 + 8, hz1 - 15, hx1 - 70, hz1 - 5, 4), 13, 3, 'y', (0, ym + 4, 0)))
        pair('poignee_ext_' + nm, f'Poignée extérieure {lab} ' + '{}', 'OUV', {'plastique_noir': ho}, (0, 1120, 0), fig='DXJ-130' if nm == 'av' else 'DXJ-230', it=1, en='Handle, Door Exterior', acc=('droite', 'gauche')); bolts2('poignee_ext_' + nm, 6, 18, [(hx0 + 30, ym - 14, 1055), (hx1 - 25, ym - 14, 1055)], (0, -1, 0), kind='nut', t=6, n='Écrou de poignée (accès intérieur)', key=10)
    # déflecteur fixe porte AR + montant
    pair('vitre_fixe_ar', 'Vitre fixe de porte arrière {}', 'OUV', {'verre_teinte': panel(fgl, WR.buffer(5).intersection(rect(2106, 1000, 2400, 1600)), 60, 0, 0, -1, thick=4), 'caoutchouc': extrude(rect(2092, 1130, 2108, 1522, 2), 12, 2, 'y') and panel(lambda p: fgl(p, 8), rect(2092, 1130, 2108, 1520, 3), 16, 3, 10, -1)}, (60, 1250, 260), fig='DXJ-220', it=2, en='Glass, Rear Door Fixed', acc=('droite', 'gauche'))
    # barillet
    pair('barillet_av', 'Barillet de porte avant {}', 'OUV', {'chrome': turn([(16, 0), (16, 5), (11, 8)], .8, 24, 'y', (1517, float(Y(1517, 962)) - 3, 962)), 'acier': cyl((1517, 790, 962), (1517, 846, 962), 11)}, (0, 1180, -60), fig='23D-120', it=3, en='Cylinder, Door Lock')
    # ---- panneau de custode
    qr = [(float(xe(z)), z) for z in np.linspace(560, 1545, 40)]; q = np.vstack([C_SEAM + [5, 0], gutter(2330, 3060), X(*qr[::-1]), [(3040, 560)]]); arch = Polygon(np.vstack([FLARE_R[1], [(2900, 300), (2200, 300)]])).buffer(14)
    WQ = poly([(2453, 1146), (2362, 1520), (3049, 1520), (3176, 1152)], [18, 14, 14, 22]); RQ = poly([(2440, 1108), (2338, 1540), (3064, 1540), (3194, 1118)], 26)
    pq = P(q).buffer(0).difference(arch).difference(WQ).difference(rect(3290, 400, 3320, 1046)); pq = pq.difference(rect(2981, 812, 3159, 977, 26))
    pq = max(getattr(pq, 'geoms', [pq]), key=lambda g: g.area); cr = [([(2410, crease(2410) + k), (3290, crease(3290) + k)], 15) for k in (0, 4, 9, 13)] + [([(2420, z), (3270, z)], 24) for z in range(1090, 1185, 13)] + [(RQ.exterior.coords, 14, 1), (RQ.buffer(-3.5).exterior.coords, 14, 1), (RQ.buffer(-7).exterior.coords, 14, 1)]
    pql = P(q).buffer(0).difference(arch).difference(WQ).difference(rect(3290, 400, 3320, 1046)); sk_g = panel(dsurf(RQ), pq, 30, 3.5, 16, -1, cr); sk_d = panel(dsurf(RQ), max(getattr(pql, 'geoms', [pql]), key=lambda g: g.area), 30, 3.5, 16, -1, cr)
    part('custode_d', 'Panneau de custode droit (soudé)', 'STR', {EXT: sk_d}, (120, 640, 0), fig='SXJ-930', it=2, en='Panel, Quarter Outer RH'); part('custode_g', 'Panneau de custode gauche (soudé, trappe à carburant)', 'STR', {EXT: mirror(sk_g)}, (120, -640, 0), fig='SXJ-930', it=2, en='Panel, Quarter Outer LH')
    part('trappe_carburant', 'Trappe à carburant', 'CAR', {EXT: mirror(panel(side(0), rect(2984, 815, 3156, 974, 24), 30, 3, 8, -1))}, (0, -900, 0), fig='SXJ-920', it=2, en='Door, Fuel Filler', mv=dict(t='rot', o=[2986, -838, 900], a=[0, 0, 1], d=-95, n='Ouvrir la trappe'))
    pair('vitre_custode', 'Vitre de custode {}', 'VIT', {'verre_teinte': panel(lambda p: fgl(p, 8), WQ.buffer(4), 60, 0, 0, -1, thick=4), 'caoutchouc': panel(lambda p: fgl(p, 5), WQ.buffer(3).difference(WQ.buffer(-11)), 30, 1.5, 8, -1)}, (60, 1000, 160), fig='SXJ-720', it=2, en='Glass, Quarter Window')
    # ---- pavillon
    xs = np.linspace(-1, 1, 21); fr = [(988 + 26 * abs(t) ** 2.2, t * 700) for t in xs]; re = [(3112 - 34 * abs(t) ** 3, t * 700) for t in xs[::-1]]
    ribs = [(-430, 48), (-215, 48), (0, 0), (215, 48), (430, 48)]
    def roofr(p):
        q = roof(p)
        for v0, w in ribs:
            if w: q[:, 2] += 5 * sig((w / 2 - np.abs(p[:, 1] - v0 * 1.05)) / 7 + .5) * sig((p[:, 0] - 1560) / 30) * sig((3060 - p[:, 0]) / 30)
        return q
    ex = [([(1540, s * v * 1.05 + k), (3070, s * v * 1.05 + k)], 40) for s in (-1, 1) for v in (215, 430) for k in (-28, -20, 20, 28)] + [([(1020, s * v), (3080, s * v)], 40) for s in (-1, 1) for v in (566, 590, 615, 640, 665, 688)]
    part('pavillon', 'Pavillon (soudé)', 'STR', {EXT: panel(roofr, P(fr + re).buffer(-1), 60, 0, 8, 1, ex, estep=30)}, (0, 0, 620), fig='SXJ-1110', it=1, en='Panel, Roof')
    # gouttières
    x = np.linspace(990, 3085, 60); gp = np.c_[x, gut_y(x) + 5, gut_z(x) + 3]; pair('gouttiere', 'Gouttière de pavillon {}', 'STR', {EXT: sweep(gp, [(-9, -3), (2, -5), (4, 4), (0, 6), (-2, 0), (-9, 0)][::-1])}, (0, 300, 540), fig='SXJ-1110', it=4, en='Drip Rail')
    # ---- pare-brise, montants A
    wg = poly([(-752, 1176), (752, 1176), (620, 1540), (300, 1552), (0, 1555), (-300, 1552), (-620, 1540)], [22, 22, 30, 0, 0, 0, 30])
    part('pare_brise', 'Pare-brise (collé)', 'VIT', {'verre': panel(lambda p: ws(p, -3), wg, 70, 0, 0, 1, thick=5), 'caoutchouc': panel(lambda p: ws(p, -5), wg.buffer(14).difference(wg.buffer(-10)), 36, 2, 10, 1)}, (-420, 0, 520), fig='SXJ-710', it=1, en='Glass, Windshield')
    zz = np.linspace(1112, 1546, 20); ew = X(*[(754 + 18 - (z - 1176) * .3626, z) for z in zz]); a = ws(ew); gl = np.array(GUTTER, float); gx = np.interp(zz - 14, gl[:, 1], gl[:, 0]); b = np.c_[gx, Y(gx, zz - 14) + 1, zz - 14]; dv = b - a
    S = [[a[i] + dv[i] * k + X(-.55, .62, .55) * h for k, h in ((0, -10), (0, 0), (.12, 7), (.4, 13), (.7, 11), (.93, 4), (1, -2), (1, -16))] for i in range(len(zz))]
    pair('montant_a', 'Montant A extérieur {} (soudé)', 'STR', {EXT: outward2(loft(S, False, False))}, (-160, 380, 420), fig='SXJ-820', it=2, en='Panel, Windshield Pillar')
    # auvent (grille de cowl)
    def cowl(p): y, t = p[:, 0], p[:, 1] / 100; s = np.abs(y) / 760; x0 = 492 + 52 * s ** 2; z0 = 1128 - 20 * s ** 2; w = ws(np.c_[y, np.full(len(y), 1158.)], -4); return np.c_[x0 + (w[:, 0] - x0) * t, y, z0 + (w[:, 2] - z0) * t - 3]
    gr = unary_union([rect(s * c - 5 if s > 0 else -c - 5, 22, s * c + 5 if s > 0 else -c + 5, 78, 4) for s in (1, -1) for c in range(260, 640, 17)]); part('auvent', "Grille d'auvent", 'CAR', {EXT: panel(lambda p: cowl(p), rect(-745, 2, 745, 98, 6).difference(gr), 34, 2, 14, 1)}, (-60, 0, 700), fig='SXJ-610', it=6, en='Panel, Cowl Grille')
    bolts('auvent', 5, 16, [(520, y, 1132) for y in (-600, -200, 200, 600)], (0, 0, 1), kind='ph', t=2, n="Vis de grille d'auvent", key='PH2')
    # ---- face avant : porte-calandre
    def xf(z): return -628 - (980 - np.minimum(z, 980)) * .175 + 30 * sig((z - 965) / 40)
    def header(p, off=0):
        u, z = p[:, 0], p[:, 1]; a = np.abs(u); o = np.zeros((len(u), 2)); yc = Y(np.full(len(z), -600.), z) - 3
        for d in np.linspace(-46, 46, 11):
            t = np.abs(a + d * np.clip((1000 - a) / 60, 0, 1)); k = np.clip(t / 800, 0, 1); x = xf(z) + 40 * k ** 2.4; y = yc * k; w = np.clip((t - 800) / 200, 0, 1); x = x + (-558 - x) * w; y = y + (Y(np.full(len(z), -558.), z) - y) * w; o += np.c_[x, y] / 11
        n = o; return np.c_[n[:, 0] + off, np.sign(u) * n[:, 1], z]
    hl = rect(588, 822, 776, 974, 16); tl = rect(566, 748, 776, 806, 12); sm = P([(868, 742), (962, 742), (962, 956), (900, 956)]).buffer(-6).buffer(6); gro = rect(-556, 722, 556, 984, 14)
    L, R = (lambda g: shapely.affinity.scale(g, -1, 1, origin=(0, 0))), None
    hp = rect(-1000, 694, 1000, 996, 3); hz = hp.difference(union(gro, hl, tl, sm, L(hl), L(tl), L(sm))); part('porte_calandre', 'Porte-calandre (face avant)', 'CAR', {EXT: panel(header, hz, 30, 5, 26, -1, [([(u, 700), (u, 990)], 24) for u in (760, 780, 800, 820, 840, 860, -760, -780, -800, -820, -840, -860)])}, (-520, 0, 60), fig='007-710', it=3, en='Panel, Grille Opening (GOP)')
    bolts('porte_calandre', 6, 18, [(-606, y, 988) for y in (-560, -280, 0, 280, 560)], (0, 0, 1), kind='nut', t=4, n='GOP sur traverse supérieure', key=10); bolts('porte_calandre', 6, 18, [(-556, s * 812, z) for s in (1, -1) for z in (740, 930)], (1, 0, 0), kind='nut', t=4, n='GOP sur aile', key=10)
    slots = unary_union([rect(c - 53, 742, c + 53, 966, 14) for c in range(-468, 469, 156)]); gi = rect(-552, 726, 552, 980, 12).difference(slots); part('calandre', 'Calandre (7 fentes)', 'CAR', {EXT: panel(lambda p: header(p, 2), gi, 26, 6, 34, -1), 'plastique_noir': [panel(lambda p: header(p, 42), rect(-550, 730, 550, 976, 6), 40, 0, 0, -1)] + [extrude(P([(xf(742) + 10, 742), (xf(742) + 34, 742), (xf(966) + 34, 966), (xf(966) + 10, 966)]), 3.4, .6, 'y', (40 * (abs(c + k) / Y(-600, 850)) ** 2.4, c + k - 1.7, 0)) for c in range(-468, 469, 156) for k in (-27, 0, 27)]}, (-760, 0, 60), fig='007-710', it=1, en='Grille')
    bolts('calandre', 5, 20, [(-636, y, 973) for y in (-520, -235, 0, 235, 520)] + [(-672, y, 734) for y in (-390, 390)], (-1, 0, 0), kind='ph', t=2, n='Vis de calandre', key='PH2')
    # ---- optiques avant (H4 200 mm rectangulaires, export UK)
    def lens(pg, off, mat, dep, hem=6): return panel(lambda p: header(p, off), pg, 26, hem, dep, -1)
    hl2 = rect(596, 830, 768, 966, 14); def_ = lambda p: header(p, 14)
    refl = panel(lambda p: header(p, 0) + np.c_[62 * (1 - ((p[:, 0] - 682) / 100) ** 2 * .5 - ((p[:, 1] - 898) / 90) ** 2 * .5).clip(0), 0 * p[:, 0], 0 * p[:, 0]] + [16, 0, 0], hl2, 16, 0, 0, -1)
    rb = lambda c: -616 + 0
    pair('phare', 'Optique de phare {} (H4, 200 mm)', 'ECL', {'verre_optique': lens(hl2, 12, 0, 12), 'chrome': refl, 'plastique_noir': [panel(lambda p: header(p, 9), hl.buffer(-1).difference(hl2.buffer(-3)), 20, 2, 26, -1), cyl((-548, 684, 898), (-520, 684, 898), 36, 30)]}, (-560, 70, 0), fig='008-1140', it=1, it2=1, en='Headlamp')
    bolts2('phare', 4, 12, [(-624, 604, 970), (-590, 768, 964), (-630, 604, 828), (-612, 768, 830)], (-1, 0, 0), kind='tx', t=2, n='Vis de cerclage de phare', key='T15')
    pair('clignotant_av', 'Clignotant avant {}', 'ECL', {'ambre': lens(tl.buffer(-3), 3, 0, 14, 5), 'plastique_noir': [flip(panel(lambda p: header(p, 40), tl.buffer(-4), 30, 0, 0, 1))]}, (-520, 80, -40), fig='008-1140', it=10, en='Lamp, Park and Turn Signal'); bolts2('clignotant_av', 5, 20, [(-668, 580, 778), (-625, 762, 776)], (-1, 0, 0), kind='ph', t=2, n='Vis de clignotant', key='PH2')
    pair('repetiteur', 'Feu de position latéral {}', 'ECL', {'ambre': lens(sm.buffer(-2.5), 0, 0, 14, 4)}, (-300, 320, 0), fig='008-1140', it=16, en='Lamp, Side Marker'); bolts2('repetiteur', 5, 16, [(-592, 822, 850)], (0, 1, 0), kind='ph', t=2, n='Vis de feu latéral', key='PH2')
    # ---- feux arrière
    zl0, zl1 = 718, 1050
    def lampz(z0, z1): return P([(700, z0), (float(ye(z0)) + 2, z0), (float(ye(z1)) + 2, z1), (700, z1)])
    red, amb, cl = lampz(882, zl1 - 4), lampz(792, 880), lampz(zl0 + 4, 790); f = lambda p: rear(p, -5)
    ex = [([(y, 730), (y, 1036)], 24) for y in (715, 730, 745, 760, 772, 784, 794, 802, 808)]
    pair('feu_ar', 'Feu arrière {}', 'ECL', {'rouge': panel(f, red.buffer(-1), 24, 4, 14, 1, ex), 'ambre': panel(f, amb.buffer(-1), 24, 2, 14, 1, ex), 'verre_optique': panel(f, cl.buffer(-1), 24, 4, 14, 1, ex), 'chrome': panel(lambda p: rear(p, 14), cl.buffer(-4), 24, 0, 0, 1), 'plastique_noir': [flip(panel(lambda p: rear(p, 34), lampz(724, 1038).buffer(-4), 40, 0, 0, -1))]}, (360, 90, 0), fig='008-1155', it=1, it2=1, en='Lamp, Tail')
    bolts2('feu_ar', 5, 22, [(3370, 712, 1000), (3384, 712, 770), (3292, 806, 1000), (3292, 814, 770)], (1, 0, 0), kind='ph', t=2, n='Vis de feu arrière', key='PH2')
    # ---- hayon
    zz = np.linspace(1052, 1586, 30); e = [(float(ye(min(z, 1562))) - (max(z - 1562, 0)) * 1.3, z) for z in zz]; hg = [(692, 700), (692, 1050)] + e + [(0, 1600)]; hg = P(hg + [(-y, z) for y, z in hg[-2::-1]]).buffer(-3)
    wh = poly([(-669, 1150), (669, 1150), (572, 1540), (0, 1552), (-572, 1540)], [26, 26, 30, 0, 30]); lp = rect(-170, 838, 170, 1024, 16)
    def gate(p): 
        q = rear(p); pt = shapely.points(p); ins = shapely.contains(lp, pt); dd = shapely.distance(lp.exterior, pt); q[:, 0] -= 16 * sig(np.where(ins, dd, 0) / 10) + 0; q[:, 0] -= 5 * sig(np.where(shapely.contains(wh.buffer(26), pt), shapely.distance(wh.buffer(26).exterior, pt), 0) / 8); return q
    ex = [(lp.buffer(-k).exterior.coords, 14, 1) for k in (0, 5, 10)] + [(wh.buffer(k).exterior.coords, 16, 1) for k in (26, 22, 18)] + [([(s * k * y0, z0), (s * k * y1, z1)], 24) for s in (1, -1) for k in (.86, .89, .92, .95, .975) for y0, z0, y1, z1 in [(785, 1060, 640, 1560)]]
    gin = panel(lambda p: rear(p, 45), hg.buffer(-14).difference(wh.buffer(-2)).difference(union(rect(-560, 760, -260, 930, 30), rect(260, 760, 560, 930, 30), rect(-180, 860, 180, 1000, 30))), 46, 3, 30, -1)
    mvh = dict(t='rot', o=[3110, 0, 1588], a=[0, 1, 0], d=-88, n='Ouvrir le hayon', kids=1)
    part('hayon', 'Hayon', 'OUV', {EXT: panel(gate, hg.difference(wh), 34, 4, 22, 1, ex), 'peinture_int': gin}, (820, 0, 120), fig='SXJ-1310', it=1, en='Liftgate', mv=mvh)
    def rg(o): return lambda p: rear(p, o)
    part('lunette', 'Lunette arrière (dégivrante)', 'VIT', {'verre_teinte': panel(rg(8), wh.buffer(4), 70, 0, 0, 1, thick=4), 'caoutchouc': panel(rg(4), wh.buffer(3).difference(wh.buffer(-13)), 34, 2, 8, 1), 'cuivre': [tube(rear(np.c_[np.linspace(-1, 1, 14) * (640 - (z - 1170) * .25), np.full(14, z)], 9), .9, 4) for z in np.linspace(1190, 1510, 12)]}, (1100, 0, 220), fig='SXJ-710', it=5, en='Glass, Liftgate')
    bar = [rear(np.array([[y, z]]), 0)[0] for y, z in ((-262, 1050), (0, 1050), (262, 1050))]; part('jonc_plaque', "Bandeau d'éclairage de plaque", 'CAR', {EXT: extrude(rect(-262, 1028, 262, 1066, 12), 22, 6, 'x', (3386, 0, 0))}, (1000, 0, 60), fig='SXJ-1310', it=29, en='Housing, License Lamp')
    part('plaque_ar', "Support de plaque arrière", 'CAR', {'plastique_noir': extrude(rect(-142, 846, 142, 1016, 8), 3, .5, 'x', (3392, 0, 0))}, (1060, 0, 0), fig='SXJ-1310', it=29, en='License Plate'); bolts('plaque_ar', 5, 14, [(3395, s * 90, z) for s in (1, -1) for z in (1000, 862)], (1, 0, 0), kind='ph', t=2, n='Vis de plaque', key='PH2')
    part('poignee_hayon', 'Poignée de hayon', 'OUV', {'plastique_noir': [extrude(rect(-62, 772, 62, 818, 10), 8, 3, 'x', (3403, 0, 0)), extrude(rect(-46, 784, 46, 808, 8), 12, 3, 'x', (3405, 0, 0))]}, (1000, 0, -60), fig='SXJ-1310', it=2, en='Handle, Liftgate')
    part('feu_stop3', 'Troisième feu stop', 'ECL', {'rouge': extrude(rect(-95, -16, 95, 16, 8), 24, 5, 'x', (0, 0, 0)) and move(rot(extrude(rect(-95, -15, 95, 15, 8), 22, 5, 'x'), 'y', -35), 3152, 0, 1585)}, (900, 0, 330), fig='008-1155', it=12, en='Lamp, High Mounted Stop')
    for s, e_ in ((1, 'd'), (-1, 'g')):
        p0, p1 = X(3096, s * 640, 1520), X(3285, s * 735, 1130); dd = p1 - p0
        part('verin_hayon_' + e_, 'Vérin de hayon ' + ('droit' if s > 0 else 'gauche'), 'OUV', {'peinture_noire': cyl(p0 + dd * .02, p0 + dd * .58, 9.5), 'chrome': cyl(p0 + dd * .55, p1, 4), 'plastique_noir': [sphere(p0, 9, 12), sphere(p1, 9, 12)]}, (420, s * 160, 260), fig='SXJ-1310', it=11, en='Prop, Liftgate')
        g = join(box(3040, s * 430 - 34, 1570, 3130, s * 430 + 34, 1576, 3), box(3122, s * 430 - 34, 1552, 3128, s * 430 + 34, 1576, 1), cyl((3106, s * 430 - 36, 1578), (3106, s * 430 + 36, 1578), 6)); part('charniere_hayon_' + e_, 'Charnière de hayon ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'peinture_int': g}, (300, s * 60, 420), fig='SXJ-1310', it=7, en='Hinge, Liftgate'); bolts('charniere_hayon_' + e_, 8, 22, [(3060, s * 430 + k, 1576) for k in (-18, 18)], (0, 0, 1), t=26, n='Charnière de hayon', key='T40', kind='tx')
    part('gache_hayon', 'Gâche de hayon', 'OUV', {'acier': [box(3340, -36, 640, 3392, 36, 645, 3), tube([(3350, -16, 645), (3350, -16, 672), (3350, 16, 672), (3350, 16, 645)], 5, 10, 8)]}, (400, 0, 200), fig='SXJ-1310', it=21, en='Striker, Liftgate'); bolts('gache_hayon', 8, 25, [(3372, -22, 645), (3372, 22, 645)], (0, 0, 1), kind='nut', t=54, n='Gâche de hayon', key=13)
    part('serrure_hayon', 'Serrure de hayon', 'OUV', {'acier': [box(3336, -44, 676, 3372, 44, 744, 4), cyl((3354, -20, 744), (3354, -20, 780), 5)]}, (700, 0, 60), fig='SXJ-1310', it=3, en='Latch, Liftgate'); bolts('serrure_hayon', 6, 18, [(3372, -30, 700), (3372, 30, 700), (3372, 0, 730)], (1, 0, 0), kind='tx', t=13, n='Serrure de hayon', key='T30')
    return dict(header=header, rear=rear, hood=hood, WF=WF, WR=WR, RF=RF, RR=RR, WQ=WQ, front=front, rear_d=rear_d, dsurf=dsurf, fgl=fgl, wh=wh)
def outward2(m):
    """Tôle ouverte à droite : oriente les normales vers +Y en moyenne."""
    p = m[0][m[1]]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0); return m if n[1] > 0 else flip(m)

