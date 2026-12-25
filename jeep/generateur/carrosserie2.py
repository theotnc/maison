from surf import *
from surf import _ub, _us
from reg import *
import shapely, shapely.affinity
from carrosserie import rear, ye, P, X, outward2
def build():
    # ================= pare-chocs avant : barre métal + embouts plastique (97+)
    cx = lambda y: -752 + 66 * (np.abs(y) / 800) ** 2.3            # face avant en plan
    prof = fillet([(0, 540), (-6, 556), (-6, 672), (4, 690), (78, 694), (78, 682), (16, 678), (12, 560), (30, 536), (30, 528), (6, 528)], [6, 10, 12, 10, 2, 2, 8, 8, 2, 2, 6], True, 3)
    rx = lambda y: 3478 - 6 * (np.abs(y) / 560) ** 2
    yy = np.linspace(-585, 585, 41); bar = loft([[(cx(y) + a, y, z) for a, z in prof] for y in yy])
    repere(np.eye(3), (8, 0, 0))   # longueur hors tout 4 255 mm
    part('pare_chocs_av', 'Pare-chocs avant (barre acier)', 'CAR', {'peinture': outward(bar)}, (-820, 0, -60), fig='013-210', it=2, en='Bar, Front Bumper')
    def cap(front=True):
        # section balayée depuis le butoir vertical (|y|=420) jusqu'au passage de roue ; a>0 = vers l'intérieur
        if front: pl = np.vstack([[(cx(v) - 9, v) for v in (418, 426, 440, 458, 476, 492, 506, 520, 570, 620, 670)], smooth([(-705, 720), (-684, 775), (-652, 822), (-600, 850), (-540, 862), (-436, 868)], 5)])
        else: pl = np.vstack([[(rx(v) + 14, v) for v in (448, 456, 470, 488, 506, 522, 536, 550, 600, 660)], smooth([(3481, 715), (3466, 780), (3434, 828), (3385, 853), (3300, 866), (3120, 872), (2984, 872)], 5)])
        n = len(pl); S = []; t = np.gradient(pl, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.c_[-t[:, 1], t[:, 0]] if front else np.c_[t[:, 1], -t[:, 0]]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))]; s /= s[-1]; y0 = pl[0, 1]
        for i in range(n):
            w = pl[i, 1] - y0; bump = 15 * sig(w / 16) * sig((92 - w) / 20) if w < 92 else 0
            zb = np.interp(s[i], [0, .12, .2, .4, .8, 1], [548, 540, 520, 505, 478, 452] if front else [540, 530, 518, 508, 504, 498]); zt = np.interp(s[i], [0, .1, .16, 1], [696, 698, 694, 694]) if front else np.interp(s[i], [0, .1, .3, .5, 1], [688, 694, 690, 712, 716])
            dep = np.interp(s[i], [0, .3, .5, .7, 1], [70, 74, 80, 60, 24])
            pr = fillet([(dep, zt - 4), (dep, zt), (10, zt), (-bump, zt - 12), (-bump, zt - 58), (-bump - 5, zt - 63), (-bump - 5, zt - 84), (-bump, zt - 89), (-bump * .8, zb + 46), (16, zb + 6), (30, zb), (dep, zb), (dep, zb + 4)], [0, 2, 10, 12, 2, 2, 2, 2, 22, 12, 5, 2, 0], False, 3, 3)
            S.append([(pl[i, 0] - nn[i, 0] * a, pl[i, 1] - nn[i, 1] * a, z) for a, z in pr])
        return outward(loft(S, True, True))
    ca = cap(True)
    pair('embout_pc_av', 'Embout de pare-chocs avant {}', 'CAR', {'plastique_noir': ca}, (-560, 330, -80), fig='013-210', it=1, it2=1, en='End Cap, Front Bumper')
    bolts2('embout_pc_av', 6, 20, [(-744, 566, 700), (-744, 566, 535), (-700, 566, 700)], (0, 0, 1), t=9, n='Embout sur barre', key=10); bolts2('embout_pc_av', 6, 20, [(-470, 850, 690)], (0, 0, 1), kind='nut', t=9, n='Embout sur aile', key=10)
    # jupe avant
    def val(p): y, t = p[:, 0], p[:, 1]; return np.c_[cx(y) + 34 + (520 - t) * .28, y, t]
    vp = P([(-700, 526), (-660, 430), (-560, 418), (560, 418), (660, 430), (700, 526)]).difference(union(*[rect(s * 330 - 120, 458, s * 330 + 120, 496, 10) for s in (1, -1)]))
    part('jupe_av', 'Déflecteur (jupe) avant', 'CAR', {'plastique_noir': panel(val, vp, 34, 4, 14, -1)}, (-560, 0, -260), fig='013-210', it=20, en='Deflector, Air'); bolts('jupe_av', 6, 16, [(-690, y, 522) for y in (-480, 0, 480)], (0, 0, -1), kind='ph', t=2, n='Vis de jupe', key='PH2')
    repere()
    for s, e in ((1, 'd'), (-1, 'g')):
        g = [box(-726, s * 420 - 40, 560, -721, s * 420 + 40, 660, 2), box(-726, s * 420 + s * 36 - 3, 565, -655, s * 420 + s * 36 + 3, 655, 2), box(-662, s * 400 - 50, 545, -656, s * 400 + 50, 665, 2)]
        part('support_pc_av_' + e, 'Support de pare-chocs avant ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'peinture_noire': g}, (-560, s * 60, -40), fig='013-210', it=6, en='Bracket, Front Bumper')
        bolts('support_pc_av_' + e, 10, 25, [(-726, s * 420 + k, z) for k in (-22, 22) for z in (580, 640)], (-1, 0, 0), t=55, n='Pare-chocs sur support', key=15); bolts('support_pc_av_' + e, 10, 30, [(-662, s * 400 + k, z) for k in (-32, 32) for z in (565, 645)], (-1, 0, 0), t=55, n='Support sur longeron', key=15)
        part('crochet_av_' + e, 'Crochet de remorquage avant ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'peinture_noire': [extrude(slot(-690, s * 385, -600, s * 385, 26).difference(circ(-690, s * 385, 13)), 10, 1.5, 'z', (0, 0, 520)), tube([(-690 + 30 * np.cos(a), s * 385 + 0 * a, 545 + 24 * np.sin(a)) for a in np.linspace(-1.6, 2.2, 12)], 8, 10)]}, (-600, s * 60, -220), fig='013-210', it=17, en='Hook, Tow'); bolts('crochet_av_' + e, 12, 88, [(-640, s * 385, 520), (-608, s * 385, 520)], (0, 0, -1), t=100, n='Crochet de remorquage', key=18)
    # ================= pare-chocs arrière
    pr = fillet([(0, 520), (12, 545), (12, 655), (2, 682), (-84, 688), (-86, 674), (-14, 668), (-8, 560), (-30, 528), (-30, 518)], [8, 12, 12, 10, 3, 3, 10, 10, 3, 3], True, 3)
    repere(np.eye(3), (-9, 0, 0))
    part('pare_chocs_ar', 'Pare-chocs arrière (barre acier)', 'CAR', {'peinture': outward(loft([[(rx(y) + a, y, z) for a, z in pr] for y in np.linspace(-585, 585, 31)]))}, (980, 0, -100), fig='013-310', it=2, en='Bar, Rear Bumper')
    pair('embout_pc_ar', 'Embout de pare-chocs arrière {}', 'CAR', {'plastique_noir': cap(False)}, (760, 300, -100), fig='013-310', it=1, it2=1, en='End Cap, Rear Bumper'); bolts2('embout_pc_ar', 6, 20, [(3460, 566, 694), (3460, 566, 525), (3040, 852, 716)], (0, 0, 1), t=9, n='Embout de pare-chocs', key=10)
    repere()
    for s, e in ((1, 'd'), (-1, 'g')):
        part('support_pc_ar_' + e, 'Support de pare-chocs arrière ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'peinture_noire': [box(3392, s * 440 - 45, 560, 3455, s * 440 - 39, 650, 3), box(3392, s * 440 + 39, 560, 3455, s * 440 + 45, 650, 3), box(3449, s * 440 - 45, 560, 3455, s * 440 + 45, 650, 2), box(3390, s * 440 - 60, 550, 3396, s * 440 + 60, 660, 2)]}, (620, s * 60, -60), fig='013-310', it=5, en='Bracket, Rear Bumper')
        bolts('support_pc_ar_' + e, 10, 25, [(3455, s * 440 + k, z) for k in (-24, 24) for z in (585, 630)], (1, 0, 0), kind='nut', t=55, n='Pare-chocs sur support', key=15); bolts('support_pc_ar_' + e, 10, 30, [(3396, s * 440 + k, z) for k in (-52, 52) for z in (570, 640)], (1, 0, 0), t=55, n='Support sur panneau arrière', key=15)
    # ================= baguettes latérales
    def molding(x0, x1, sl0, sl1):
        def f(p): z = p[:, 1]; d = np.minimum(z - 620, 688 - z); dx = np.minimum(p[:, 0] - x0 - sl0 * (688 - z) / 68, x1 + sl1 * (688 - z) / 68 - p[:, 0]); return np.c_[p[:, 0], Y(p[:, 0], z) + 3 + 13 * sig(np.minimum(d, dx) / 16) + 4 * sig(np.minimum(d - 14, dx - 10) / 8), z]
        q = P([(x0 + sl0, 620), (x1 + sl1, 620), (x1, 688), (x0, 688)]); ex = [([(x0 + 30, z), (x1 - 30, z)], 40) for z in (624, 630, 636, 640, 644, 664, 668, 672, 678, 684)]; return panel(f, q.buffer(-1), 34, 1.5, 8, -1, ex)
    for nm, a in (('aile', (398, 542, 26, 9)), ('porte_av', (559, 1551, 9, 3)), ('porte_ar', (1563, 2084, 3, -28))):
        l = dict(aile="d'aile avant", porte_av='de porte avant', porte_ar='de porte arrière')[nm]; pair('baguette_' + nm, f'Baguette {l} ' + '{}', 'CAR', {'plastique_noir': molding(*a)}, (0, 1080 if nm != 'aile' else 900, -60), fig='EXJ-215', it={'aile': 2, 'porte_av': 3, 'porte_ar': 4}[nm], en='Molding, Body Side', acc=('droite', 'gauche'))
    # ================= rétroviseurs (coque 97+)
    h = su(18, sbx((762, 990, 1192), (92, 214, 138), 40), sbx((735, 985, 1190), (60, 150, 90), 28))
    h = scut(6, h, sbx((835, 990, 1192), (70, 190, 114), 14)); arm = su(14, sbx((748, 876, 1146), (66, 60, 56), 16), scap((750, 895, 1150), (752, 925, 1160), 28))
    foot = extrude(P([(672, 1122), (764, 1126), (802, 1262)]).buffer(-6).buffer(6), 8, 2, 'y', (0, float(_ub(740) - .39 * 40) - 6, 0)); foot = rot(foot, 'x', 18, (740, 822, 1180))
    shell = cast(su(0, h, arm), 4, 5200)
    pair('retro', 'Rétroviseur extérieur {}', 'CAR', {'plastique_noir': [shell, foot], 'chrome': extrude(rect(898, 1138, 1082, 1246, 18), 3, .5, 'x', (796, 0, 0))}, (-120, 1250, 120), fig='DXJ-510', it=1, it2=1, en='Mirror, Outside Rearview'); bolts2('retro', 6, 20, [(700, 800, 1136), (752, 800, 1138), (782, 780, 1215)], (0, -1, 0), kind='nut', t=5, n='Écrou de rétroviseur (sous cache intérieur)', key=10)
    # ================= galerie
    for s, e in ((1, 'd'), (-1, 'g')):
        x = np.linspace(1118, 2990, 40); y = s * (566 - 6 * np.linspace(0, 1, 40)); z0 = np.array([roof(np.array([[a, abs(b) / (gut_y(np.array([a]))[0] - 92) * .8 * 700]]))[0, 2] for a, b in zip(x, y)])
        rail = loft([[(a, b + u, c + v) for u, v in fillet([(-17, 0), (17, 0), (13, 24 * k), (-13, 24 * k)], [1, 1, 7 * k, 7 * k], True, 2)] for a, b, c, k in zip(x, y, z0, np.clip(np.minimum(x - 1108, 3000 - x) / 60, .12, 1))])
        rail = outward(rail); part('rail_toit_' + e, 'Rail de galerie ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'plastique_noir': rail}, (0, s * 160, 900), fig='SXJ-1610', it=1 if s > 0 else 2, en='Rail, Roof Rack'); bolts('rail_toit_' + e, 6, 25, [(x[i], y[i], z0[i] + 24) for i in (3, 13, 26, 36)], (0, 0, 1), kind='tx', t=6, n='Vis de rail', key='T30')
    for i, xb in enumerate((1605, 2820)):
        yb = np.linspace(-540, 540, 31); zb = roof(np.array([[xb, 0.]]))[0, 2] + 46 - 22 * (yb / 540) ** 2 + 6; sec = [(12 * np.cos(a) * 1.5, 7 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
        bar = loft([[(xb + u, b, c + v) for u, v in sec] for b, c in zip(yb, zb)]); ft = [cast(su(10, sbx((xb, s * 562, zb[0] - 14), (84, 46, 30), 8), scap((xb, s * 556, zb[0] - 6), (xb, s * 520, zb[0] + 6), 13)), 4, 900) for s in (1, -1)]
        part(f'barre_toit_{i+1}', f'Barre transversale de galerie {"avant" if i == 0 else "arrière"}', 'CAR', {'plastique_noir': [outward(bar)] + ft}, (0, 0, 1080), fig='SXJ-1610', it=3 + i, en='Cross Bar, Roof Rack')
    # ================= essuie-glaces (RHD : pivots décalés, balai conducteur à droite)
    for nm, py, ty, L in (('conducteur', 520, -40, 480), ('passager', -60, -590, 480)):
        zt = 1192; p0 = X(530, py, 1138); pt = ws(np.array([[(py + ty) / 2 - 20, zt + 14.]]), 26)[0]; b0, b1 = [ws(np.array([[v, zt + dz]]), 13)[0] for v, dz in ((py - 40, 8), (py - 40 - L, 20))]; pm = (b0 + b1) / 2
        n = X(-.62, 0, .78); g = [cyl(p0 + X(0, 0, -20), p0 + X(0, 0, 14), 15), tube([p0 + X(0, 0, 6), p0 + X(6, -70, 22), pm + n * 16], 5.5, 8, bend=40), tube([b0 + (b1 - b0) * .12 + n * 4, pm + n * 14, b1 + (b0 - b1) * .12 + n * 4], 4, 8, bend=30), tube([b0 + n * 1.5, b1 + n * 1.5], 3, 6)]
        part('essuie_' + nm, f'Essuie-glace côté {nm}', 'CAR', {'peinture_noire': g, 'caoutchouc': tube([b0 - n * 5, b1 - n * 5], 3, 6)}, (-420, 0, 820), fig='23D-222', it=1 if nm == 'conducteur' else 3, en='Arm and Blade, Wiper'); bolt('essuie_' + nm, 8, 6, p0 + X(0, 0, 14), (0, 0, 1), kind='nut', t=24, n="Écrou de bras d'essuie-glace", key=13)
    zr = 1180; w0 = rear(np.array([[40., 1100.]]), -14)[0]; b0, b1 = rear(np.array([[-20., zr]]), -4)[0], rear(np.array([[-400., zr + 24]]), -4)[0]
    part('essuie_ar', 'Essuie-glace arrière', 'CAR', {'peinture_noire': [cyl(w0 - X(20, 0, 0), w0 + X(8, 0, 0), 14), tube([w0, w0 + X(6, -60, 40), (b0 + b1) / 2 + X(12, 0, 2)], 5, 8, bend=30), tube([b0 + X(5, 0, 0), (b0 + b1) / 2 + X(10, 0, 0), b1 + X(5, 0, 0)], 4, 8)], 'caoutchouc': tube([b0, b1], 3, 6)}, (1160, 0, 140), fig='23D-320', it=1, en='Arm and Blade, Rear Wiper'); bolt('essuie_ar', 8, 6, w0 + X(8, 0, 0), (1, 0, 0), kind='nut', t=18, n='Écrou essuie-glace AR', key=13)
    # ================= antenne (aile droite sur RHD : opposée au conducteur = gauche, comme au catalogue)
    a0 = X(430, -742, 1096); part('antenne', "Antenne", 'CAR', {'chrome': [cyl(a0 + X(0, 0, 14), a0 + X(0, 0, 780), 1.6, 1.1, 8), sphere(a0 + X(0, 0, 782), 3.5, 8)], 'plastique_noir': turn([(17, 0), (15, 8), (6, 16)], 2, 20, 'z', a0)}, (0, -160, 760), fig='08A-330', it=1, en='Antenna')
    # ================= pare-boue / logos
    for nm, x0, zc in (('av', 455, 470), ('ar', 3010, 480)): pass
    txt = lettres('Jeep', 46); xx = -604; part('logo_capot', 'Monogramme « Jeep »', 'CAR', {'chrome': place(txt, (xx, 0, float(hood_c(xx)) + 8.5), (-.62, 0, .78), up=(0, 0, 1))}, (-300, 0, 1050), fig='EXJ-110', it=1, en='Nameplate, Jeep')
    t2 = lettres('CHEROKEE', 30); 
    for s, e in ((1, 'droit'), (-1, 'gauche')): m = place(t2, (870, s * (float(Y(870, 745)) + .4), 745), (0, s, 0), up=(0, 0, 1)); part('monogramme_' + e, f'Monogramme « Cherokee » {e}', 'CAR', {'chrome': m}, (0, s * 1050, 40), fig='EXJ-110', it=3, en='Nameplate, Cherokee')
def lettres(t, h):
    """Texte en relief 1 mm, centré, à partir d'une police."""
    from PIL import ImageFont, Image, ImageDraw
    from skimage.measure import find_contours, approximate_polygon
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 120); w = int(F.getlength(t)) + 20; im = Image.new('L', (w, 170), 0); ImageDraw.Draw(im).text((10, 10), t, fill=255, font=F); a = np.asarray(im) / 255.; k = h / 88.
    pg = None
    for c in find_contours(a, .5):
        c = approximate_polygon(c, .7)
        if len(c) < 4: continue
        q = Polygon(np.c_[(c[:, 1] - w / 2) * k, (75 - c[:, 0]) * k]).buffer(0); pg = q if pg is None else pg.symmetric_difference(q)
    return extrude(pg, 1.4, 0)
