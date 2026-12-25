from surf import *
import shapely, shapely.affinity, shapely.geometry
import surf
from surf import _ub, _us
from reg import *
import toles, formes
from cage import unir
X = lambda *a: np.array(a, float)
# ---------- recalage face arrière / bord de custode ----------
xe = interp([(440, 3300), (1080, 3300), (1120, 3290), (1340, 3200), (1515, 3135), (1545, 3117), (1575, 3098), (1602, 3078)])
def ye(z): return Y(xe(z), z) - 1
def rear(p, off=0):
    y, z = p[:, 0], p[:, 1]; s = np.abs(y) / ye(z); B = gate_c(z) - xe(z) - 2
    g = .26 * np.minimum(s, 1.05) ** 2.4 + .74 * np.clip((s - .84) / .16, 0, 1.2) ** 2.1; return np.c_[gate_c(z) - B * g - off, y, z]
def _bord_ar(n=70):
    """Arête commune du pavillon et du hayon : (y, z, x) du milieu jusqu'au bout de la gouttière."""
    from scipy.ndimage import gaussian_filter1d
    zc = 1546.
    for _ in range(30): zc = .5 * zc + .5 * float(gut_z(xe(zc) + 2))
    yc = float(ye(zc)); Yy = np.linspace(0, yc, n); L = []
    for y in Yy:
        a, b = zc, 1603.
        for _ in range(40):
            z = (a + b) / 2; x = float(rear(np.array([[y, z]]))[0, 0])
            if float(toit_z(x, y)) > z: a = z
            else: b = z
        t = sig((y - 440) / 110); L.append(3112 + (x - 3112) * t * .6)
    xs_ = np.array(L); xs_[-1] = float(xe(zc)) + 2; xs_ = gaussian_filter1d(xs_, 2.2, mode='nearest'); zs_ = np.minimum(toit_z(xs_, Yy), 1602.); return np.c_[Yy, zs_, xs_]
BORD_AR = _bord_ar()
def fgl(p, k=13):
    """Plan des vitres latérales, galbé vers l'intérieur sous la ceinture."""
    z = p[:, 1]; return np.c_[p[:, 0], _ub(p[:, 0]) - _us(p[:, 0]) * (np.maximum(z, 1122) - 1140) - k - .5 * np.maximum(1122 - z, 0), z]
def zv(x, z):  # z -> v pour l'aile
    zs = shld_z(x); return np.where(z < 930, z, 930 + (z - 930) / (zs - 930) * 100)
P = lambda pts: Polygon(np.array(pts))
def s_dl(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def build():
    EXT = 'peinture'
    # ---- capot
    yy = np.linspace(-1, 1, 25)
    fr = [(-620 + 34 * abs(t) ** 2, t * float(seam_y(-600))) for t in yy]; re = [(486 + 52 * t * t, t * float(seam_y(530))) for t in yy[::-1]]
    pg = P(fr + re).buffer(-2.5)
    outer = toles.capot(pg)
    # doublure de capot : caisson nervuré
    inn = pg.buffer(-22)
    wins = union(rect(-520, -560, -210, -60, 40), rect(-520, 60, -210, 560, 40), rect(-120, -600, 160, -60, 40), rect(-120, 60, 160, 600, 40), rect(230, -640, 420, 640, 40))
    def hin(p): q = hood(p); q[:, 2] -= 19; return q
    inner = panel(hin, inn.difference(wins), 40, 4, 8, 1, thick=0)
    part('capot', 'Capot', 'OUV', {EXT: outer, 'peinture_int': flip(inner)}, (-200, 0, 900), fig='SXJ-510', it=1, en='Hood', mv=dict(t='rot', o=[505, 0, 1118], a=[0, 1, 0], d=52, n='Ouvrir le capot'))
    for s, e in ((1, 'd'), (-1, 'g')):
        g = join(extrude(P([(470, 1092), (560, 1096), (590, 1070), (575, 1040), (548, 1040), (540, 1068), (470, 1076)]), 4, .5, 'y', (0, s * 690 - 2, 0)), box(400, s * 690 - 18, 1078, 480, s * 690 + 18, 1082, 1), cyl((556, s * 690 - 14, 1056), (556, s * 690 + 14, 1056), 7))
        part('charniere_capot_' + e, 'Charnière de capot ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'peinture_int': g}, (150, s * 120, 420), fig='SXJ-510', it=3 if s > 0 else 4, en='Hinge, Hood')
        bolts('charniere_capot_' + e, 8, 20, [(415, s * 690, 1078), (460, s * 690, 1078)], (0, 0, -1), t=23, n='Charnière sur capot', key=13)
        bolts('charniere_capot_' + e, 8, 20, [(565, s * 690 + 2 * s, 1080), (560, s * 690 + 2 * s, 1050)], (0, s, 0), t=23, n='Charnière sur auvent', key=13)
    # ---- ailes avant
    d = X(*[(x - 5, float(zv(np.array([x - 5.]), np.array([z]))[0])) for x, z in DOOR_F if z < 1103])  # bord arrière = bord de porte - jeu, jusqu'au pied de montant
    arch = Polygon(np.vstack([FLARE_F[1], [(300, 300), (-300, 300)]])).buffer(14)
    out = [(-554, 640), (-554, 1127.5), (574, 1127.5), (598, 1078)] + [tuple(q) for q in d] + [(599, 432), (300, 432), (300, 640)]
    pf = P(out).difference(arch); pf = max(getattr(pf, 'geoms', [pf]), key=lambda g: g.area).buffer(0)
    fg = toles.aile(pf, fender, zv)
    bv = []   # bride intérieure : descend sous le joint de capot puis repose sur la doublure
    for x in np.linspace(-552, 566, 44): ys, zs, zf = float(seam_y(x)) - 3, float(seam_f(x)) - 2, float(shld_z(x)) - 12.2; bv.append([(x, y, z) for y, z in ((ys + 1, zs), (ys - .4, zs), (ys - 5, zf + 5), (ys - 9, zf + 1.4), (ys - 40, zf + 1.4), (ys - 40, zf), (ys - 8, zf), (ys - 3.8, zf + 4))])
    # la bride, sous le capot, garde la poussière : apprêt noir mat
    pair('aile_av', 'Aile avant {}e'.replace('{}e', '{}'), 'CAR', {EXT: fg, 'peinture_int': outward(loft(bv))}, (-60, 620, 120), fig='SXJ-420', it=1, it2=1, en='Fender, Front', acc=('droite', 'gauche'))
    bolts2('aile_av', 8, 20, [(x, float(seam_y(x)) - 26, float(shld_z(x)) - 10.8) for x in (-500, -260, 10, 280, 500)], (0, 0, 1), t=11, n='Aile sur doublure', key=13)
    bolts2('aile_av', 8, 25, [(566, 815, 960), (578, 805, 520), (520, 800, 440)], (-.2, 1, 0), t=11, n='Aile sur montant / bas de caisse', key=13)
    bolts2('aile_av', 6, 20, [(-548, 800, 900), (-548, 800, 720)], (-1, 0, 0), t=8, n='Aile sur support radiateur', key=10)
    # ---- élargisseurs
    fa, fb = formes.elargisseur(FLARE_F, Y), formes.elargisseur(FLARE_R, Y)
    pair('elargisseur_av', "Élargisseur d'aile avant {}", 'CAR', {'peinture': exterieur_y(fa)}, (0, 860, 60), fig='EXJ-215', it=1, it2=1, en='Flare, Front Wheel Opening')
    pair('elargisseur_ar', "Élargisseur d'aile arrière {}", 'CAR', {'peinture': exterieur_y(fb)}, (0, 860, 60), fig='EXJ-215', it=6, it2=6, en='Flare, Rear Wheel Opening')
    for nm, c in (('av', FLARE_F[1]), ('ar', FLARE_R[1])):
        idx = np.linspace(4, len(c) - 5, 9).astype(int); c = np.array(c, float); ce = c.mean(0) - X(0, 60)
        for i in idx:      # chaque vis vise le centre de la roue, perpendiculairement au rebord
            t = c[i + 2] - c[i - 2]; q = X(-t[1], t[0]) / np.linalg.norm(t); q = q if q @ (ce - c[i]) > 0 else -q; bolts2('elargisseur_' + nm, 5, 16, [(c[i][0], 850, c[i][1])], (q[0], 0, q[1]), kind='tx', t=2, n="Vis d'élargisseur", key='T20')
    # ---- portes
    g1 = gutter(1300, 1626); front = np.vstack([DOOR_F[::-1], X(*GUTTER), g1[1:], B_SEAM[::-1]]); rear_d = np.vstack([B_SEAM, gutter(1632, 2322), C_SEAM[::-1]])
    WF = poly([(768, 1124), (806, 1262), (1000, 1430), (1092, 1489), (1135, 1493), (1566, 1505), (1503, 1123)], [8, 30, 60, 60, 60, 16, 16]); WR = poly([(1648, 1128), (1669, 1514), (2277, 1526), (2305, 1140)], 16)
    RF = poly([(652, 1082), (660, 1110), (770, 1222), (1040, 1466), (1110, 1510), (1588, 1522), (1528, 1088)], [12, 20, 20, 40, 40, 20, 30]); RR = poly([(1626, 1096), (1648, 1530), (2298, 1542), (2332, 1106)], 26)
    def dsurf(R):
        def f(p):
            q = np.c_[p[:, 0], Y(p[:, 0], p[:, 1]), p[:, 1]]; pt = shapely.points(p); ins = shapely.contains(R, pt); dd = shapely.distance(R.exterior, pt); s = np.where(ins, dd, 0); q[:, 1] -= 5 * sig(s / 12); return q
        return f
    for nm, pgd, wn, rc, lab, x0, x1 in (('av', front, WF, RF, 'avant', 560, 1560), ('ar', rear_d, WR, RR, 'arrière', 1570, 2390)):
        sk = toles.porte(nm, pgd, wn, rc, dsurf(rc))
        # caisson intérieur : tôle à 62 mm avec passages
        def fin(p, f=dsurf(rc)): q = f(p); q[:, 1] -= 62 - 28 * s_dl((p[:, 1] - 1078) / 30); return q
        lo = P(pgd).buffer(0).buffer(-16); lo = lo.difference(wn.buffer(-1)); hol = union(rect(x0 + 180, 560, x1 - 260, 700, 40), rect(x0 + 200, 760, x1 - 200, 880, 40), circ(x0 + 330, 1000, 34), rect(x1 - 190, 930, x1 - 90, 1030, 20)) if nm == 'av' else union(rect(x0 + 100, 560, x1 - 420, 720, 40), rect(x0 + 120, 780, x1 - 260, 900, 40), rect(x1 - 180, 960, x1 - 90, 1040, 20))
        inn = panel(fin, lo.difference(hol), 26, 0, 0, 1, [([(x0, z), (x1 + 20, z)], 26) for z in range(1072, 1118, 5)], estep=14)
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
        glow = union(gl, rect(gl.bounds[0] + 30, 1040, gl.bounds[2] - 90, 1160)); gm = formes.vitre_porte(fgl, gl, rect(gl.bounds[0] + 30, 1040, gl.bounds[2] - 90, 1160), 'vitre_porte_' + nm, (800, 1264) if nm == 'av' else None)
        pair('vitre_porte_' + nm, f'Vitre de porte {lab} ' + '{}', 'OUV', {'verre_teinte' if nm == 'ar' else 'verre': gm}, (0, 1180 if nm == 'av' else 1180, 260), fig='DXJ-120' if nm == 'av' else 'DXJ-220', it=1, en='Glass, Door', acc=('droite', 'gauche'), mv=dict(t='tr', v=[-20 if nm == 'av' else 0, 130, -330], n='Baisser la vitre', par='porte_' + nm))
        run = wn.buffer(5).difference(wn.buffer(-9)); rm = formes.cadre(lambda p: fgl(p, 6), wn.buffer(5), wn.buffer(-9), (1, 2, 3, 2, 3) if nm == 'av' else (2, 3), (0, 1), 1.5, 9, -1, coins=[(768, 1124), (806, 1262), (1092, 1489), (1566, 1505), (1503, 1123)] if nm == 'av' else None, nom='coulisse_' + nm); pair('coulisse_' + nm, f'Coulisse de vitre {lab} ' + '{}', 'OUV', {'caoutchouc': rm}, (0, 1330, 180), fig='DXJ-120' if nm == 'av' else 'DXJ-220', it=4, en='Channel, Glass Run', acc=('droite', 'gauche'))
        # poignée extérieure
        hx0, hx1, hz0, hz1 = (1350, 1545, 1034, 1076) if nm == 'av' else (2126, 2320, 1048, 1090); ym = float(Y((hx0 + hx1) / 2, 1050))
        import exterieur; exterieur.poignee(nm, lab, hx0, hx1, hz0, hz1, ym)
    # déflecteur fixe porte AR + montant
    pair('vitre_fixe_ar', 'Vitre fixe de porte arrière {}', 'OUV', {'verre_teinte': formes.pastille(fgl, WR.buffer(5).intersection(rect(2106, 1000, 2400, 1600)), (2, 1), None, .6, 0, -1, 4., nom='vitre_fixe_ar'), 'caoutchouc': toles.tole(toles.Plan().grille(np.stack([np.c_[np.full(8, x), np.r_[1130, 1138, np.linspace(1138, 1512, 5)[1:], 1516, 1520]] for x in (2092, 2100, 2108)])), lambda p: fgl(p, 8), rect(2092, 1130, 2108, 1520, 3), 3, 10, -1, 'joint_fixe_ar')}, (60, 1250, 260), fig='DXJ-220', it=2, en='Glass, Rear Door Fixed', acc=('droite', 'gauche'))
    # barillet
    exterieur.barillet()
    # ---- panneau de custode
    qr = [(float(xe(z)), z) for z in np.linspace(560, BORD_AR[-1, 1] - 3, 40)]; q = np.vstack([C_SEAM + [5, 0], gutter(2330, float(BORD_AR[-1, 2]) - 8) + [0, 5], X(*qr[::-1]), [(3040, 560), (2940, 560), (2940, 500), (2200, 457)]]); arch = Polygon(np.vstack([FLARE_R[1], [(2900, 300), (2200, 300)]])).buffer(14)
    WQ = poly([(2453, 1146), (2362, 1520), (3049, 1520), (3176, 1152)], [18, 14, 14, 22]); RQ = poly([(2440, 1108), (2338, 1540), (3065, 1540), (3214, 1108)], 26)
    pq = P(q).buffer(0).difference(arch).difference(WQ).difference(P([(3288, 400), (3320, 400), (3320, 1052), (3300, 1052), (3288, 1040)])); pq = max(getattr(pq, 'geoms', [pq]), key=lambda g: g.area); T = (2981, 812, 3159, 977)
    sk_d, sk_g = toles.custode(pq, WQ, RQ, dsurf(RQ), xe), toles.custode(pq.difference(rect(*T, 26)), WQ, RQ, dsurf(RQ), xe, T)
    part('custode_d', 'Panneau de custode droit (soudé)', 'STR', {EXT: sk_d}, (120, 640, 0), fig='SXJ-930', it=2, en='Panel, Quarter Outer RH'); part('custode_g', 'Panneau de custode gauche (soudé, trappe à carburant)', 'STR', {EXT: sk_g.miroir()}, (120, -640, 0), fig='SXJ-930', it=2, en='Panel, Quarter Outer LH')
    part('trappe_carburant', 'Trappe à carburant', 'CAR', {EXT: formes.pastille(side(0), rect(2984, 815, 3156, 974, 24), (1, 1), None, 3, 8, -1, nom='trappe').miroir()}, (0, -900, 0), fig='SXJ-920', it=2, en='Door, Fuel Filler', mv=dict(t='rot', o=[2986, -838, 900], a=[0, 0, 1], d=-95, n='Ouvrir la trappe'))
    pair('vitre_custode', 'Vitre de custode {}', 'VIT', {'verre_teinte': formes.pastille(lambda p: fgl(p, 8), WQ.buffer(4), (2, 3), None, .6, 0, -1, 4., nom='vitre_custode'), 'caoutchouc': formes.cadre(lambda p: fgl(p, 5), WQ.buffer(3), WQ.buffer(-11), (2, 3), (0, 1), 1.5, 8, -1, nom='joint_custode')}, (60, 1000, 160), fig='SXJ-720', it=2, en='Glass, Quarter Window')
    # ---- pavillon
    xs = np.linspace(-1, 1, 21); fr = [(988 + 26 * abs(t) ** 2.2, t * 700) for t in xs]; re = [(x - 3.5, float(toit_v(x - 3.5, k * y))) for k, L in ((1, BORD_AR[::-1]), (-1, BORD_AR[1:])) for y, z, x in L]
    ribs = [(-430, 48), (-215, 48), (0, 0), (215, 48), (430, 48)]
    def roofr(p):
        q = roof(p)
        for v0, w in ribs:
            if w: q[:, 2] += 5 * sig((w / 2 - np.abs(p[:, 1] - v0 * 1.05)) / 15 + .5) * sig((p[:, 0] - 1560) / 30) * sig((3060 - p[:, 0]) / 30)
        return q
    part('pavillon', 'Pavillon (soudé)', 'STR', {EXT: toles.pavillon(P(fr + re).buffer(-.5), roofr)}, (0, 0, 620), fig='SXJ-1110', it=1, en='Panel, Roof')
    # gouttières
    x = np.r_[990, 1003, 1020, 1045, 1080, 1130, 1210, np.linspace(1330, 2900, 8), 2990, 3050, float(BORD_AR[-1, 2]) - 20, float(BORD_AR[-1, 2]) - 5]; gp = np.c_[x, gut_y(x) + 5, gut_z(x) + 3]; pair('gouttiere', 'Gouttière de pavillon {}', 'STR', {EXT: formes.balayer(gp, formes.rayon([(-9, -3, 1), (2, -5, 1.6), (4, 4, 1.2), (0, 6, 1), (-2, 0, 1), (-9, 0, 1)][::-1]), 1)}, (0, 300, 540), fig='SXJ-1110', it=4, en='Drip Rail')
    # ---- pare-brise, montants A
    wg = poly([(-753, 1166), (-500, 1172), (0, 1176), (500, 1172), (753, 1166), (620, 1540), (300, 1552), (0, 1555), (-300, 1552), (-620, 1540)], [22, 0, 0, 0, 22, 30, 0, 0, 0, 30])
    part('pare_brise', 'Pare-brise (collé)', 'VIT', {'verre': formes.pastille(lambda p: ws(p, -3), wg, (3, 8), None, .6, 0, 1, 5., nom='pare_brise'), 'caoutchouc': formes.cadre(lambda p: ws(p, -5), shapely.affinity.scale(wg.buffer(14), 1.0105, 1), wg.buffer(-10), (3, 8), (0, .5, 1), 2, 10, 1, nom='joint_pare_brise')}, (-420, 0, 520), fig='SXJ-710', it=1, en='Glass, Windshield')
    # montant : du bord de vitre à la ligne de porte, prolongé sous l'aile et l'auvent
    zz = np.r_[1088, 1094, 1103, 1113, 1123, 1135, 1148, 1157, 1163, 1169, 1178, 1200, 1240, 1290, 1345, 1400, 1450, 1490, 1520, 1538, 1546]; zv_ = np.maximum(zz, 1150); a = ws(np.c_[763 - (np.maximum(zz, 1172) - 1172) * .3626, zv_]) + np.c_[(zz - zv_) * 1.04, 0 * zz, zz - zv_]
    gl = np.vstack([[q for q in DOOR_F[::-1] if 1040 < q[1] < 1112], [(622, 1112)], np.array(GUTTER, float)]); zb = zz - 14; gx = np.interp(zb, gl[:, 1], gl[:, 0]); b = np.c_[gx, Y(gx, zb) + 1 - 8 * sig((1116 - zb) / 18), zb]; dv = b - a; gal = sig((zz - 1090) / 60)
    S = [[a[i] + dv[i] * k + X(-.55, .62, .55) * (h * gal[i] if h > 0 else h) for k, h in ((min(k_, 0) * float(np.clip((zz[i] - 1160) / 8, 0, 1)) + max(k_, 0), h_) for k_, h_ in ((-.16, -13), (-.03, -11), (0, -9), (0, 0), (.12, 7), (.26, 11), (.4, 13), (.55, 12.6), (.7, 11), (.82, 8), (.93, 4), (1, -2), (1, -16)))] for i in range(len(zz))]
    pair('montant_a', 'Montant A extérieur {} (soudé)', 'STR', {EXT: exterieur_y(toles.nappe(np.array(S)))}, (-160, 380, 420), fig='SXJ-820', it=2, en='Panel, Windshield Pillar')
    # auvent (grille de cowl)
    def cowl(p):
        """v = 0 sous l'arête du capot, 100 au bas du pare-brise, au-delà la tôle remonte le long du vitrage dans les coins."""
        y, t = p[:, 0], np.clip(p[:, 1] / 100, -.2, 1); s = np.abs(y) / 760; x0 = 488 + 52 * s ** 2; zr = 1164 - 10 * (s / .99) ** 2; q = np.c_[np.minimum(x0, 540), y]; bo = 9 * sig((245 + (q[:, 0] + 600) * .075 - np.abs(y)) / 26); z0 = hood(q)[:, 2] - bo - 2.5; g = ws(np.c_[y, zr], 4)
        c = np.sin(np.pi * np.clip(t, 0, 1)); o = np.c_[x0 + (g[:, 0] - x0) * t, y, z0 + (g[:, 2] - z0) * (t - .22 * c)]; o[:, 2] -= np.clip(-t, 0, 1) * 60; h = np.maximum(p[:, 1] - 100, 0); o = o + (ws(np.c_[y, zr + h * .7], 4) - g) * (h > 0)[:, None]; b_ = np.maximum(np.abs(y) - 738, 0) * np.clip(h / 8, 0, 1); o[:, 2] -= b_ * .75; o[:, 0] += b_ * .75; return o
    fen = [s * c for s in (1, -1) for c in range(262, 640, 14)]; gr = unary_union([rect(c - 4, 26, c + 4, 74, 3.6) for c in fen]); coin = [P([(s * 640, 99), (s * 690, 104), (s * 718, 118), (s * 732, 142), (s * 738, 182), (s * 758, 182), (s * 764, 140), (s * 766, 99)]) for s in (1, -1)]
    jc = [(float(488 + 52 * (y / 760) ** 2) - 7, float(y), float(hood(np.array([[min(488 + 52 * (y / 760) ** 2, 540), y]]))[0, 2]) - 11.5) for y in np.linspace(-752, 752, 61)]
    part('auvent', "Grille d'auvent", 'CAR', {EXT: formes.auvent(cowl, unary_union([rect(-762, -14, 762, 100), *coin]).buffer(-1).buffer(1).difference(gr), fen, ([(690, 104), (718, 118), (732, 142), (738, 182)], [(762, 100), (764, 140), (758, 182)])), 'caoutchouc': tube(jc, 7, 14, 90)}, (-60, 0, 700), fig='SXJ-610', it=6, en='Panel, Cowl Grille')
    bolts('auvent', 5, 16, [tuple(cowl(np.array([[y, 14.]]))[0]) for y in (-690, -180, 180, 690)], (0, 0, 1), kind='ph', t=2, n="Vis de grille d'auvent", key='PH2')
    # ---- face avant : voir avant.py
    import avant; avant.build(EXT); header = avant.header
    # ---- feux arrière
    import exterieur; exterieur.feux_ar(rear, ye)
    # ---- hayon
    e = [(float(ye(z)), z) for z in np.linspace(1052, BORD_AR[-1, 1] - 4, 26)] + [(y, z - 1.5) for y, z, x in BORD_AR[::-1]]; hg = [(692, 700), (692, 1050)] + e; hg = P(hg + [(-y, z) for y, z in hg[-2::-1]]).buffer(0).buffer(-2)
    wh = poly([(-669, 1150), (669, 1150), (572, 1540), (0, 1552), (-572, 1540)], [26, 26, 30, 0, 30]); lp = rect(-170, 838, 170, 1024, 16)
    def gate(p): 
        q = rear(p); pt = shapely.points(p); ins = shapely.contains(lp, pt); dd = shapely.distance(lp.exterior, pt); q[:, 0] -= 16 * sig(np.where(ins, dd, 0) / 10) + 0; q[:, 0] -= 5 * sig(np.where(shapely.contains(wh.buffer(26), pt), shapely.distance(wh.buffer(26).exterior, pt), 0) / 12); return q
    gin = panel(lambda p: rear(p, 45), hg.buffer(-14).difference(wh.buffer(-2)).difference(union(rect(-560, 760, -260, 930, 30), rect(260, 760, 560, 930, 30), rect(-180, 860, 180, 1000, 30))), 46, 3, 30, -1)
    mvh = dict(t='rot', o=[3110, 0, 1588], a=[0, 1, 0], d=-88, n='Ouvrir le hayon', kids=1)
    part('hayon', 'Hayon', 'OUV', {EXT: toles.hayon(hg.difference(wh), wh, lp, gate, ye), 'peinture_int': gin}, (820, 0, 120), fig='SXJ-1310', it=1, en='Liftgate', mv=mvh)
    def rg(o): return lambda p: rear(p, o)
    part('lunette', 'Lunette arrière (dégivrante)', 'VIT', {'verre_teinte': formes.pastille(rg(8), wh.buffer(4), (3, 8), None, .6, 0, 1, 4., nom='lunette'), 'caoutchouc': formes.cadre(rg(4), wh.buffer(3), wh.buffer(-13), (3, 8), (0, .5, 1), 2, 8, 1, nom='joint_lunette'), 'cuivre': [tube(rear(np.c_[np.linspace(-1, 1, 14) * (640 - (z - 1170) * .25), np.full(14, z)], 9), .9, 4) for z in np.linspace(1190, 1510, 12)]}, (1100, 0, 220), fig='SXJ-710', it=5, en='Glass, Liftgate')
    bar = [rear(np.array([[y, z]]), 0)[0] for y, z in ((-262, 1050), (0, 1050), (262, 1050))]; part('jonc_plaque', "Bandeau d'éclairage de plaque", 'CAR', {EXT: formes.pastille(lambda p: np.c_[np.full(len(p), 3408.), p], rect(-262, 1028, 262, 1066, 12), (1, 5), None, 6, 16, 1, nom='jonc_plaque')}, (1000, 0, 60), fig='SXJ-1310', it=29, en='Housing, License Lamp')
    pq = {'plastique_noir': extrude(rect(-146, 846, 146, 1014, 8), 3, .5, 'x', (3391, 0, 0))}; pp = exterieur.pose(exterieur.plaque([('XJ', 34), ('2000', -36)], 279, 156, 58, 'jaune_plaque'), (3394, 0, 930), (1, 0, 0)); part('plaque_ar', "Plaque arrière et son support (texte fictif)", 'CAR', {'plastique_noir': join(pq['plastique_noir'], pp['plastique_noir']), 'jaune_plaque': pp['jaune_plaque']}, (1060, 0, 0), fig='SXJ-1310', it=29, en='License Plate'); bolts('plaque_ar', 5, 14, [(3396, s * 118, z) for s in (1, -1) for z in (996, 864)], (1, 0, 0), kind='ph', t=2, n='Vis de plaque', key='PH2')
    part('poignee_hayon', 'Poignée de hayon', 'OUV', {'plastique_noir': [formes.pastille(lambda p, x=x: np.c_[np.full(len(p), x), p], g, (1, 1), None, 3, e, 1, nom='poignee_hayon') for x, g, e in ((3411., rect(-62, 772, 62, 818, 10), 5), (3417., rect(-46, 784, 46, 808, 8), 9))]}, (1000, 0, -60), fig='SXJ-1310', it=2, en='Handle, Liftgate')
    for s, e_ in ((1, 'd'), (-1, 'g')):
        p0, p1 = X(3096, s * 640, 1520), X(3285, s * 735, 1130); dd = p1 - p0
        part('verin_hayon_' + e_, 'Vérin de hayon ' + ('droit' if s > 0 else 'gauche'), 'OUV', {'peinture_noire': cyl(p0 + dd * .02, p0 + dd * .58, 9.5), 'chrome': cyl(p0 + dd * .55, p1, 4), 'plastique_noir': [sphere(p0, 9, 12), sphere(p1, 9, 12)]}, (420, s * 160, 260), fig='SXJ-1310', it=11, en='Prop, Liftgate')
        g = join(box(3040, s * 430 - 34, 1570, 3130, s * 430 + 34, 1576, 3), box(3122, s * 430 - 34, 1552, 3128, s * 430 + 34, 1576, 1), cyl((3106, s * 430 - 36, 1578), (3106, s * 430 + 36, 1578), 6)); part('charniere_hayon_' + e_, 'Charnière de hayon ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'peinture_int': g}, (300, s * 60, 420), fig='SXJ-1310', it=7, en='Hinge, Liftgate'); bolts('charniere_hayon_' + e_, 8, 22, [(3060, s * 430 + k, 1576) for k in (-18, 18)], (0, 0, 1), t=26, n='Charnière de hayon', key='T40', kind='tx')
    part('gache_hayon', 'Gâche de hayon', 'OUV', {'acier': [box(3340, -36, 640, 3392, 36, 645, 3), tube([(3350, -16, 645), (3350, -16, 672), (3350, 16, 672), (3350, 16, 645)], 5, 10, 8)]}, (400, 0, 200), fig='SXJ-1310', it=21, en='Striker, Liftgate'); bolts('gache_hayon', 8, 25, [(3372, -22, 645), (3372, 22, 645)], (0, 0, 1), kind='nut', t=54, n='Gâche de hayon', key=13)
    part('serrure_hayon', 'Serrure de hayon', 'OUV', {'acier': [box(3336, -44, 676, 3372, 44, 744, 4), cyl((3354, -20, 744), (3354, -20, 780), 5)]}, (700, 0, 60), fig='SXJ-1310', it=3, en='Latch, Liftgate'); bolts('serrure_hayon', 6, 18, [(3372, -30, 700), (3372, 30, 700), (3372, 0, 730)], (1, 0, 0), kind='tx', t=13, n='Serrure de hayon', key='T30')
    return dict(header=header, rear=rear, hood=hood, WF=WF, WR=WR, RF=RF, RR=RR, WQ=WQ, front=front, rear_d=rear_d, dsurf=dsurf, fgl=fgl, wh=wh)
def exterieur_y(c):
    """Cage ouverte à droite : normales vers +Y en moyenne."""
    return c if c[2][:, 1].sum() > 0 else c.retournee()
def outward2(m):
    """Tôle ouverte à droite : oriente les normales vers +Y en moyenne."""
    p = m[0][m[1]]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0); return m if n[1] > 0 else flip(m)

