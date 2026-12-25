"""Structure monocoque : cotes du plan de châssis usine (manuel 2000, p. 13-8), échelle 2,95 mm/px recalée sur 1250/1280/1000 mm."""
from surf import *
from surf import _ub, _us
from reg import *
from kit import _ring_strip
import shapely, shapely.affinity
from carrosserie import rear, ye, xe, P, X, outward2, BORD_AR
Q = 'peinture_int'
# ---- longerons : axe, demi-largeur, dessus, dessous
R_Y = interp([(-592, 385), (-300, 384), (-100, 376), (40, 368), (150, 376), (260, 398), (400, 425), (600, 440), (900, 444), (1900, 444), (2150, 450), (2400, 458), (2700, 464), (3340, 464)])
R_B = interp([(-592, 572), (-300, 590), (-100, 602), (60, 606), (200, 594), (300, 564), (400, 518), (520, 456), (640, 410), (740, 396), (1900, 396), (2030, 400), (2140, 422), (2280, 490), (2390, 548), (2460, 572), (3340, 574)])
R_T = interp([(-592, 752), (-300, 768), (220, 772), (330, 730), (430, 640), (540, 552), (660, 500), (760, 488), (1950, 490), (2060, 510), (2180, 572), (2300, 636), (2400, 678), (2470, 692), (3340, 694)])
W2 = interp([(-592, 34), (60, 36), (400, 42), (900, 46), (2300, 46), (2600, 44), (3340, 42)])
def zfloor(x, y):
    """Plancher : tunnel, pied-milieu, montée arrière."""
    x, y0 = np.asarray(x, float), np.asarray(y, float); y = np.abs(y0); z = 494 + 0 * x + 62 * sig((x - 930) / 70) * sig((1170 - x) / 70) * sig((-y0 - 90) / 60) * sig((262 + y0) / 44)     # bosse gauche : sortie avant de la boîte de transfert
    z = z + 205 * (1 - sig((x - 520) / 170)) * 1.0                      # tablier incliné (pédalier)
    hw = np.interp(x, [500, 900, 1400, 2000], [215, 175, 140, 110]); hh = np.interp(x, [500, 800, 1200, 1700, 2050], [150, 150, 128, 70, 20])
    t = hh * (1 - sig((y - hw * .55) / (hw * .62))); z = z + t * (1 - .4 * (1 - sig((x - 520) / 170)))
    up = 206 * sig((x - 2010) / 380); z = z + up; z = z + 6 * sig(np.sin(x / 34) * 1.4) * sig((x - 700) / 60) * sig((1900 - x) / 60) * sig((y - 270) / 30) * sig((700 - y) / 30)
    z = z + 5 * sig(np.sin(y / 26) * 1.4) * sig((x - 2480) / 40) * sig((3300 - x) / 40) * sig((520 - y) / 30); return z
def floor(p): return np.c_[p[:, 0], p[:, 1], zfloor(p[:, 0], p[:, 1])]
XF = interp([(480, 640), (560, 604), (660, 556), (760, 520), (900, 500), (1100, 492)])   # tablier : x(z)
def fire(p):
    y, z = p[:, 0], p[:, 1]; b = 26 * sig((260 - np.abs(y)) / 40) * sig((960 - z) / 60); return np.c_[XF(z) + b, y, z]
def build():
    xs = np.unique(np.r_[np.linspace(-592, 3338, 66), 60, 200, 300, 400, 520, 640, 2030, 2140, 2280, 2390])
    S = []
    for x in xs:
        y, b, t, w = R_Y(x), R_B(x), R_T(x), W2(x); fl = 20 if x > 700 else 6
        S.append([(x, y + u, z) for u, z in fillet([(-w, b), (w, b), (w, t - 2), (w + fl, t - 2), (w + fl, t), (-w - fl, t), (-w - fl, t - 2), (-w, t - 2)], [9, 9, 2, 0, 0, 0, 0, 2], True, 3, 3)])
    ln = outward(loft(S)); pl = box(-597, 385 - 62, 552, -592, 385 + 62, 672, 4)
    pair('longeron', 'Longeron {} (soudé)', 'STR', {Q: [ln, pl]}, (0, 130, -260), fig='SXJ-210', it=1, en='Rail, Unibody', acc=('droit', 'gauche'), ang=30)
    # ---- planchers
    ex = [([(x, s * k * w) for x, w in zip((700, 1200, 1900), (195, 155, 115))], 40) for s in (1, -1) for k in (.55, .75, .95, 1.15)] + [([(x, -720), (x, 720)], 50) for x in (520, 560, 600, 650, 700)]
    pa = rect(520, -742, 2000, 742, 6).difference(union(rect(960, -60, 1090, 60, 20), circ(1500, 520, 22), circ(1500, -520, 22)))
    part('plancher_av', 'Plancher avant et tunnel (soudé)', 'STR', {Q: panel(floor, pa, 40, 0, 0, 1, ex, thick=1.6)}, (0, 0, -140), fig='SXJ-310', it=1, en='Pan, Front Floor')
    wh = union(*[rect(2190, s * 545 - (0 if s > 0 else 260), 2962, s * 545 + (260 if s > 0 else 0)) for s in (1, -1)])
    part('plancher_ar', 'Plancher arrière et de coffre (soudé)', 'STR', {Q: panel(floor, rect(2002, -742, 3382, 742, 6).difference(wh), 40, 0, 0, 1, [([(x, -540), (x, 540)], 40) for x in (2050, 2120, 2200, 2280, 2360)], thick=1.6)}, (160, 0, -140), fig='SXJ-310', it=2, en='Pan, Rear Floor')
    # ---- tablier RHD
    fw = P([(-742, 482), (742, 482), (742, 1092), (-742, 1092)]).difference(union(circ(372, 800, 44), rect(300, 905, 420, 1010, 24), P([(-215, 470), (-205, 600), (-165, 690), (-110, 733), (110, 733), (165, 690), (205, 600), (215, 470)]).buffer(-12).buffer(12), circ(-250, 930, 34), circ(-160, 930, 24), circ(-420, 880, 30), circ(170, 760, 22), circ(560, 960, 32)))
    part('tablier', 'Tablier (cloison moteur, version RHD)', 'STR', {Q: panel(fire, fw, 44, 0, 0, -1, [([(s * v, 500), (s * v, 1080)], 50) for s in (1, -1) for v in (220, 235, 250, 262)], thick=1.6), 'mousse': panel(lambda p: fire(p) + [14, 0, 0], fw.buffer(-40), 60, 0, 0, 1)}, (-120, 0, 40), fig='SXJ-620', it=1, en='Panel, Dash (RHD)')
    # caisson d'auvent
    cw = [(484, 1092), (500, 1040), (640, 1040), (650, 1098), (642, 1098), (634, 1050), (508, 1050), (492, 1094)]
    part('caisson_auvent', "Caisson d'auvent (prise d'air habitacle)", 'STR', {Q: extrude(P(cw), 1484, 0, 'y', (0, -742, 0))}, (-80, 0, 300), fig='SXJ-620', it=4, en='Plenum, Cowl')
    # ---- doublures d'aile avant : tôle verticale + passage de roue + tour d'amortisseur
    def apr(p):      # la joue recule au-dessus du passage de roue : place de la batterie et du boîtier d'air devant la tour, du vase d'expansion derrière
        x, z = p[:, 0], p[:, 1]; av, re = sig((-95 - x) / 42), sig((x - 155) / 36); k = np.maximum(av, re); y = 560 + (215 - 157 * k) * sig((z - 880) / 125) + 157 * k * sig((z - 880 + 137 * av + 50 * re) / (125 - 80 * k)); return np.c_[x, y, z]
    aw = P([(-556, 700), (-556, 1000), (-300, 1034), (100, 1066), (480, 1080), (508, 1070), (508, 560), (380, 640), (300, 700), (-300, 700)])
    a = np.radians(np.linspace(12, 170, 28)); ar = np.c_[-np.cos(a) * 402, 500 + np.sin(a) * 372]
    ai = apr(ar)[:, 1]; arch = loft([[(x, y0 + (815 - y0) * t, z) for (x, z), y0 in zip(ar, ai)] for t in (0, .16, .35, .55, .78, 1)], False, False)
    top = loft([[(x, y, float(shld_z(x)) - 14 - d) for y, d in ((float(seam_y(x)) - 50, 20), (float(seam_y(x)) - 50, 2), (float(seam_y(x)) - 45, 0), (float(seam_y(x)) - 8, 0), (float(seam_y(x)) - 2, 2), (float(seam_y(x)) - 2, 26))] for x in np.linspace(-556, 560, 24)], False, False)
    # tour d'amortisseur : profil en U ouvert vers la roue
    tw = []
    for z, r, k in ((604, 88, 0), (700, 88, 0), (790, 84, 6), (860, 74, 12), (888, 62, 16), (900, 48, 20)):
        t = np.radians(np.linspace(-90, 90, 15)); tw.append([(30 + (r + 34) * np.sin(b) + k, 560 - (r + 92) * np.cos(b) ** .6 + k if np.cos(b) > 1e-6 else 560, z) for b in t])
    tower = loft(tw, False, False); cap = extrude(P([(q[0], q[1]) for q in tw[-1]]).buffer(2), 3, 0, 'z', (0, 0, 898))
    pair('doublure_aile', "Doublure d'aile et tour d'amortisseur {}e (soudée)".replace('{}e', '{}'), 'STR', {Q: [panel(apr, aw, 40, 0, 0, -1, [([(x, 720), (x, 1030)], 26) for x in (-137, -123, -109, -95, 155, 167, 179, 191)] + [([(-556, z), (-140, z)], 30) for z in (743, 755, 766, 777, 788)] + [([(192, z), (508, z)], 30) for z in (830, 842, 853, 864, 875)], thick=1.5), arch, top, tower, cap]}, (-40, 330, 140), fig='SXJ-410', it=1, en='Panel, Fender Inner', acc=('droite', 'gauche'))
    # ---- face avant
    part('traverse_inf', 'Traverse inférieure de radiateur (soudée)', 'STR', {Q: outward(loft([[(x, y, z) for x, z in fillet([(-590, 545), (-520, 545), (-520, 590), (-590, 590)], 6, True, 3)] for y in np.linspace(-352, 352, 9)]))}, (-160, 0, -260), fig='SXJ-210', it=6, en='Crossmember, Front Lower')
    hf = P([(420, 700), (738, 700), (738, 980), (420, 980)]).difference(rect(592, 822, 772, 974, 20)).difference(rect(580, 716, 740, 800, 14)); pair('support_optique', 'Support de radiateur et de phare {} (soudé)', 'STR', {Q: panel(lambda p: np.c_[-552 + 0 * p[:, 0], p[:, 0], p[:, 1]], hf, 60, 2, 18, -1, thick=1.5)}, (-200, 160, 40), fig='SXJ-410', it=9, en='Panel, Radiator Support', acc=('droit', 'gauche'))
    # ---- bas de caisse
    S = [[(x, y, z) for y, z in fillet([(742, 470), (742, 424), (752, 414), (790, 424), (802, 448), (796, 500), (768, 508), (764, 496), (742, 496)], [2, 6, 6, 12, 16, 6, 6, 2, 2], True, 3, 3)] for x in np.linspace(600, 2090, 26)]
    pair('bas_caisse', 'Bas de caisse {} (soudé)', 'STR', {'peinture': outward(loft(S))}, (0, 330, -120), fig='SXJ-920', it=5, en='Panel, Body Side Sill', acc=('droit', 'gauche'))
    # ---- encadrement de portes : montants A, B, C, brancard de pavillon
    g1 = gutter(1300, 1626); d1 = P(np.vstack([DOOR_F[::-1], X(*GUTTER), g1[1:], B_SEAM[::-1]])).buffer(0); d2 = P(np.vstack([B_SEAM, gutter(1632, 2322), C_SEAM[::-1]])).buffer(0)
    def ss(k): return lambda p: np.c_[p[:, 0], Y(p[:, 0], np.minimum(p[:, 1], 1600)) - k, p[:, 1]]
    ring = union(d1, d2).buffer(6).difference(union(d1.buffer(-46), d2.buffer(-46)))
    ring = ring.difference(rect(300, 300, 2600, 470)); inner = ring.buffer(-1)
    pair('cote_caisse', 'Encadrement de portes et montants {} (soudé)', 'STR', {Q: [panel(ss(46), ring, 30, 2, 0, -1, estep=22), panel(ss(92), union(d1, d2).buffer(2).difference(union(d1.buffer(-58), d2.buffer(-58))).difference(rect(300, 300, 2600, 470)), 40, 2, 0, 1, estep=26)]}, (0, 470, 0), fig='SXJ-810', it=1, en='Panel, Body Side Aperture', acc=('droit', 'gauche'))
    # montant B : caisson
    bs = [(np.interp(z, B_SEAM[:, 1], B_SEAM[:, 0]), z) for z in np.linspace(470, 1540, 24)]
    mb = loft([[(x + u, float(Y(x, z)) - v, z) for u, v in fillet([(-44, 46), (44, 46), (38, 92), (-38, 92)], 6, True, 2, 2)] for x, z in bs]); pair('montant_b', 'Montant B {} (soudé)', 'STR', {Q: outward(mb)}, (0, 420, 60), fig='SXJ-810', it=5, en='Pillar, Center Body', acc=('droit', 'gauche'))
    pair('gache_porte_av', 'Gâche de porte avant {}', 'OUV', {'acier': [box(1580, 772, 936, 1586, 800, 1004, 3), tube([(1580, 786, 952), (1558, 786, 952), (1558, 786, 988), (1580, 786, 988)], 5, 10, 8)]}, (60, 560, 0), fig='DXJ-130', it=12, en='Striker, Door', acc=('droite', 'gauche')); bolts2('gache_porte_av', 8, 25, [(1580, 780, 944), (1580, 780, 996)], (-1, 0, 0), kind='tx', t=28, n='Gâche de porte', key='T40')
    pair('gache_porte_ar', 'Gâche de porte arrière {}', 'OUV', {'acier': [box(2400, 772, 950, 2406, 800, 1018, 3), tube([(2400, 786, 966), (2378, 786, 966), (2378, 786, 1002), (2400, 786, 1002)], 5, 10, 8)]}, (60, 560, 0), fig='DXJ-230', it=12, en='Striker, Door', acc=('droite', 'gauche')); bolts2('gache_porte_ar', 8, 25, [(2400, 780, 958), (2400, 780, 1010)], (-1, 0, 0), kind='tx', t=28, n='Gâche de porte', key='T40')
    # ---- custode intérieure + passages de roue AR
    a = np.radians(np.linspace(4, 176, 30)); ar = np.c_[2576 - np.cos(a) * 384, 500 + np.sin(a) * 376]; w1 = loft([[(x, y, z) for x, z in ar] for y in (545, 552, 600, 660, 730, 812)], False, False)
    disc = panel(lambda p: np.c_[p[:, 0], 546 + 0 * p[:, 0], p[:, 1]], P(np.vstack([ar, [(2960, 500), (2190, 500)]])).buffer(0).difference(rect(2100, 380, 3100, 560)), 60, 0, 0, 1)
    pair('passage_roue_ar', 'Passage de roue arrière {} (soudé)', 'STR', {Q: [w1, disc]}, (60, 260, 60), fig='SXJ-910', it=1, en='Panel, Rear Wheelhouse', acc=('droit', 'gauche'))
    qi = P([(2420, 900), (2440, 1100), (2336, 1548), (3064, 1545), (3205, 1140), (3260, 1080), (3300, 1040), (3300, 700), (2980, 700), (2900, 850)]).difference(poly([(2456, 1146), (2372, 1510), (3040, 1510), (3166, 1152)], 24)); pair('custode_int', 'Doublure de custode {} (soudée)', 'STR', {Q: panel(ss(60), qi, 46, 3, 0, 1)}, (60, 420, 40), fig='SXJ-910', it=4, en='Panel, Quarter Inner', acc=('droite', 'gauche'))
    # ---- arrière : jupe et encadrement de hayon
    part('jupe_ar', 'Panneau arrière inférieur (soudé)', 'STR', {Q: [panel(lambda p: np.c_[3392 - 30 * (np.abs(p[:, 0]) / 780) ** 2.4, p[:, 0], p[:, 1]], rect(-770, 566, 770, 712, 8), 44, 5, 12, 1), box(3336, -742, 690, 3392, 742, 702, 3)]}, (260, 0, -60), fig='SXJ-1210', it=1, en='Panel, Tailgate Opening Lower')
    e = [(float(ye(z)) - 22, z) for z in np.linspace(700, BORD_AR[-1, 1] - 40, 34)] + [(y - 22 * y / BORD_AR[-1, 0], z - 26) for y, z, x in BORD_AR[::-1]]; o = P(e + [(-y, z) for y, z in e[-2::-1]]).buffer(0); hn = P([(-672, 694), (672, 694), (672, 1040), (742, 1066), (596, 1540), (0, 1556), (-596, 1540), (-742, 1066), (-672, 1040)]); hr = o.difference(hn)
    part('encadrement_hayon', 'Encadrement de hayon et montants D (soudé)', 'STR', {Q: panel(lambda p: rear(p, 58), hr, 30, 3, 26, -1, estep=22)}, (200, 0, 60), fig='SXJ-1210', it=3, en='Frame, Liftgate Opening')
    jt = resample(hn.buffer(6).exterior.coords, 30); jt = rear(jt, 50); part('joint_hayon', 'Joint de hayon', 'OUV', {'caoutchouc': tube(np.vstack([jt, jt[:1]]), 9, 8, cap=False)}, (420, 0, 100), fig='SXJ-1310', it=20, en='Weatherstrip, Liftgate')
    # logement de feu AR
    zz = lambda z: float(ye(z)); pair('caisson_feu', 'Caisson de feu arrière {} (soudé)', 'STR', {Q: panel(lambda p: rear(p, 40), P([(690, 706), (zz(706) + 1, 706), (zz(1056) + 1, 1056), (690, 1056)]), 40, 0, 0, 1, thick=1.5)}, (220, 80, 0), fig='SXJ-1210', it=5, en='Panel, Tail Lamp Mounting', acc=('droit', 'gauche'))
    # ---- pavillon : arceaux
    for i, (x, w) in enumerate(((1040, 60), (1610, 44), (2150, 44), (2640, 44), (3070, 56))):
        v = np.linspace(-690, 690, 31) * (.925 if 0 < i < 4 else 1); xa = np.full(31, float(x)); xb = xa + w
        if i == 4: vb = toit_v(BORD_AR[:, 2], BORD_AR[:, 0]); xb = np.interp(np.abs(v), vb, BORD_AR[:, 2]) - 12; xa = xb - w
        up = roof(np.c_[xa, v]); lo = roof(np.c_[xb, v]); d = 14 if 0 < i < 4 else 22
        part(f'arceau_{i+1}', ['Traverse de baie de pare-brise', 'Arceau de pavillon n° 1', 'Arceau de pavillon n° 2', 'Arceau de pavillon n° 3', 'Traverse arrière de pavillon'][i], 'STR', {Q: loft([[u + X(0, 0, -5), l + X(0, 0, -5), l + X(-4, 0, -5 - d), u + X(4, 0, -5 - d)] for u, l in zip(up, lo)])}, (0, 0, 380), fig='SXJ-1110', it=[2, 6, 7, 8, 9][i], en='Bow, Roof')
    # traverses de siège, renfort
    for i, x in enumerate((1010, 1390)):
        for s, e_ in ((1, 'droite'), (-1, 'gauche')): part(f'traverse_siege_{i+1}_{e_[0]}', f'Traverse de siège {"avant" if i==0 else "arrière"} {e_} (soudée)', 'STR', {Q: outward(loft([[(x - 38, y, 494), (x - 26, y, 494 + h), (x + 26, y, 494 + h), (x + 38, y, 494)] for y, h in ((s * 235, 20), (s * 250, 66 if i == 0 else 52), (s * 636, 66 if i == 0 else 52), (s * 650, 10))]))}, (0, s * 40, 60), fig='SXJ-310', it=8, en='Crossmember, Seat')
