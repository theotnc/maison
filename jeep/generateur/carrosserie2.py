from surf import *
from surf import _ub, _us
from reg import *
import shapely, shapely.affinity, exterieur
from carrosserie import rear, ye, P, X, outward2
def build():
    # ================= pare-chocs avant : barre métal + embouts plastique (97+)
    cx = lambda y: -754 + 66 * (np.abs(y) / 800) ** 2.3            # face avant en plan
    prof = fillet([(22, 534), (0, 604), (-6, 622), (-5, 676), (8, 692), (82, 695), (82, 690), (14, 685), (2, 672), (2, 624), (8, 606), (30, 538), (30, 528), (24, 526)], [5, 10, 8, 9, 14, 1, 1, 9, 6, 6, 6, 5, 2, 2], True, 5, 5)
    rx = lambda y: 3478 - 6 * (np.abs(y) / 560) ** 2
    yy = np.linspace(-585, 585, 81); bar = loft([[(cx(y) + a, y, z) for a, z in prof] for y in yy])
    repere(np.eye(3), (8, 0, 0))   # longueur hors tout 4 255 mm
    part('pare_chocs_av', 'Pare-chocs avant (barre acier)', 'CAR', {'peinture': outward(bar)}, (-820, 0, -60), fig='013-210', it=2, en='Bar, Front Bumper')
    def cap(front=True):
        # section balayée depuis le butoir vertical (|y|=420) jusqu'au passage de roue ; a>0 = vers l'intérieur
        if front: pl = np.vstack([[(cx(v) - 9, v) for v in (418, 426, 440, 458, 476, 492, 506, 520, 570, 620, 670)], smooth([(-705, 720), (-684, 775), (-652, 822), (-600, 850), (-540, 862), (-436, 868)], 5)])
        else: pl = np.vstack([[(rx(v) + 14, v) for v in (448, 456, 470, 488, 506, 522, 536, 550, 600, 660)], smooth([(3481, 715), (3466, 780), (3434, 828), (3385, 853), (3300, 866), (3120, 872), (2984, 872)], 5)])
        pl = smooth(pl, 4); n = len(pl); S = []; t = np.gradient(pl, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.c_[-t[:, 1], t[:, 0]] if front else np.c_[t[:, 1], -t[:, 0]]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))]; s /= s[-1]; y0 = pl[0, 1]
        for i in range(n):
            w = pl[i, 1] - y0; bump = 15 * sig(w / 16) * sig((92 - w) / 20) if w < 92 else 0
            zb = np.interp(s[i], [0, .12, .2, .4, .8, 1], [548, 540, 520, 505, 478, 452] if front else [540, 530, 518, 508, 504, 498]); zt = np.interp(s[i], [0, .1, .16, 1], [696, 698, 694, 694]) if front else np.interp(s[i], [0, .1, .3, .5, 1], [688, 694, 690, 712, 716])
            dep = np.interp(s[i], [0, .3, .5, .7, 1], [70, 74, 80, 60, 24])
            zc = zt - 76; pr = fillet([(dep, zt - 4), (dep, zt), (14, zt), (-bump, zt - 14), (-bump - 2, zc + 5), (-bump + 1, zc + 1), (-bump + 1, zc - 3), (-bump - 1, zc - 7), (-bump * .5 + 6, zb + 46), (22, zb + 8), (38, zb), (dep, zb), (dep, zb + 4)], [0, 2, 14, 14, 1.5, 1.5, 1.5, 3, 24, 16, 6, 2, 0], False, 5, 5)
            S.append([(pl[i, 0] - nn[i, 0] * a, pl[i, 1] - nn[i, 1] * a, z) for a, z in pr])
        return outward(loft(S, True, True))
    ca = cap(True)
    pair('embout_pc_av', 'Embout de pare-chocs avant {}', 'CAR', {'plastique_grain': ca}, (-560, 330, -80), fig='013-210', it=1, it2=1, en='End Cap, Front Bumper')
    bolts2('embout_pc_av', 6, 20, [(-744, 566, 700), (-744, 566, 535), (-700, 566, 700)], (0, 0, 1), t=9, n='Embout sur barre', key=10); bolts2('embout_pc_av', 6, 20, [(-470, 850, 690)], (0, 0, 1), kind='nut', t=9, n='Embout sur aile', key=10)
    # jupe avant
    def val(p): y, t = p[:, 0], p[:, 1]; return np.c_[cx(y) + 34 + (520 - t) * .28, y, t]
    vp = P(fillet([(-706, 526), (-668, 440), (-560, 424), (560, 424), (668, 440), (706, 526)], [0, 30, 60, 60, 30, 0], True, 8)); pk = [rect(s * 500 - 62, 456, s * 500 + 62, 492, 8) for s in (1, -1)]
    from avant import dedans
    def val2(p): q = val(p); q[:, 0] += sum(9 * sig(dedans(g)(p) / 5) for g in pk) + 6 * sig((444 - p[:, 1]) / 14); return q
    part('jupe_av', 'Déflecteur (jupe) avant', 'CAR', {'plastique_grain': panel(val2, vp, 20, 6, 18, -1, [(g.buffer(-k).exterior.coords, 10, 1) for g in pk for k in (0, 2.5, 5)] + [([(-600, z), (600, z)], 20) for z in (432, 438, 444)], estep=9)}, (-560, 0, -260), fig='013-210', it=20, en='Deflector, Air'); bolts('jupe_av', 6, 16, [(-690, y, 522) for y in (-480, 0, 480)], (0, 0, -1), kind='ph', t=2, n='Vis de jupe', key='PH2')
    repere()
    for s, e in ((1, 'd'), (-1, 'g')):
        g = [box(-718, s * 420 - 40, 612, -713, s * 420 + 40, 672, 2), box(-718, s * 420 + s * 36 - 3, 600, -655, s * 420 + s * 36 + 3, 668, 2), box(-662, s * 400 - 50, 545, -656, s * 400 + 50, 665, 2)]
        part('support_pc_av_' + e, 'Support de pare-chocs avant ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'peinture_noire': g}, (-560, s * 60, -40), fig='013-210', it=6, en='Bracket, Front Bumper')
        bolts('support_pc_av_' + e, 10, 25, [(-713, s * 420 + k, z) for k in (-22, 22) for z in (628, 658)], (1, 0, 0), kind='nut', t=55, n='Pare-chocs sur support', key=15); bolts('support_pc_av_' + e, 10, 30, [(-662, s * 400 + k, z) for k in (-32, 32) for z in (565, 645)], (-1, 0, 0), t=55, n='Support sur longeron', key=15)
        part('crochet_av_' + e, 'Crochet de remorquage avant ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'peinture_noire': [extrude(slot(-690, s * 385, -600, s * 385, 26).difference(circ(-690, s * 385, 13)), 10, 1.5, 'z', (0, 0, 520)), tube([(-690 + 30 * np.cos(a), s * 385 + 0 * a, 545 + 24 * np.sin(a)) for a in np.linspace(-1.6, 2.2, 12)], 8, 10)]}, (-600, s * 60, -220), fig='013-210', it=17, en='Hook, Tow'); bolts('crochet_av_' + e, 12, 88, [(-640, s * 385, 520), (-608, s * 385, 520)], (0, 0, -1), t=100, n='Crochet de remorquage', key=18)
    # ================= pare-chocs arrière
    pr = fillet([(-20, 520), (6, 592), (12, 610), (11, 664), (0, 684), (-86, 690), (-86, 684), (-6, 677), (4, 660), (4, 612), (-2, 594), (-28, 524), (-28, 514), (-22, 512)], [5, 10, 8, 9, 14, 1, 1, 9, 6, 6, 6, 5, 2, 2], True, 5, 5)
    repere(np.eye(3), (-9, 0, 0))
    part('pare_chocs_ar', 'Pare-chocs arrière (barre acier)', 'CAR', {'peinture': outward(loft([[(rx(y) + a, y, z) for a, z in pr] for y in np.linspace(-585, 585, 61)]))}, (980, 0, -100), fig='013-310', it=2, en='Bar, Rear Bumper')
    pair('embout_pc_ar', 'Embout de pare-chocs arrière {}', 'CAR', {'plastique_grain': cap(False)}, (760, 300, -100), fig='013-310', it=1, it2=1, en='End Cap, Rear Bumper'); bolts2('embout_pc_ar', 6, 20, [(3460, 566, 694), (3460, 566, 525), (3040, 852, 716)], (0, 0, 1), t=9, n='Embout de pare-chocs', key=10)
    repere()
    for s, e in ((1, 'd'), (-1, 'g')):
        part('support_pc_ar_' + e, 'Support de pare-chocs arrière ' + ('droit' if s > 0 else 'gauche'), 'CAR', {'peinture_noire': [box(3392, s * 440 - 45, 560, 3455, s * 440 - 39, 650, 3), box(3392, s * 440 + 39, 560, 3455, s * 440 + 45, 650, 3), box(3449, s * 440 - 45, 560, 3455, s * 440 + 45, 650, 2), box(3390, s * 440 - 60, 550, 3396, s * 440 + 60, 660, 2)]}, (620, s * 60, -60), fig='013-310', it=5, en='Bracket, Rear Bumper')
        bolts('support_pc_ar_' + e, 10, 25, [(3455, s * 440 + k, z) for k in (-24, 24) for z in (585, 630)], (1, 0, 0), kind='nut', t=55, n='Pare-chocs sur support', key=15); bolts('support_pc_ar_' + e, 10, 30, [(3396, s * 440 + k, z) for k in (-52, 52) for z in (570, 640)], (1, 0, 0), t=55, n='Support sur panneau arrière', key=15)
    # ================= baguettes latérales
    def molding(x0, x1, sl0, sl1):
        def f(p): z = p[:, 1]; d = np.minimum(z - 620, 688 - z); dx = np.minimum(p[:, 0] - x0 - sl0 * (688 - z) / 68, x1 + sl1 * (688 - z) / 68 - p[:, 0]); return np.c_[p[:, 0], Y(p[:, 0], z) + 3 + 13 * sig(np.minimum(d, dx) / 16) + 4 * sig(np.minimum(d - 14, dx - 10) / 8), z]
        q = P([(x0 + sl0, 620), (x1 + sl1, 620), (x1, 688), (x0, 688)]); ex = [([(x0 + 16, z), (x1 - 16, z)], 24) for z in np.arange(623.5, 686, 3.2)]
        import kit; r, kit.REFLET[0] = kit.REFLET[0], 0.; m = panel(f, q.buffer(-1), 34, 1.5, 8, -1, ex, estep=8); kit.REFLET[0] = r; return m
    for nm, a in (('aile', (398, 542, 26, 9)), ('porte_av', (559, 1551, 9, 3)), ('porte_ar', (1563, 2084, 3, -28))):
        l = dict(aile="d'aile avant", porte_av='de porte avant', porte_ar='de porte arrière')[nm]; pair('baguette_' + nm, f'Baguette {l} ' + '{}', 'CAR', {'plastique_grain': molding(*a)}, (0, 1080 if nm != 'aile' else 900, -60), fig='EXJ-215', it={'aile': 2, 'porte_av': 3, 'porte_ar': 4}[nm], en='Molding, Body Side', acc=('droite', 'gauche'))
    exterieur.retros(); exterieur.galerie(); exterieur.essuie_glaces()
    zr = 1180; w0 = rear(np.array([[40., 1100.]]), -14)[0]; b0, b1 = rear(np.array([[-20., zr]]), -4)[0], rear(np.array([[-400., zr + 24]]), -4)[0]
    part('essuie_ar', 'Essuie-glace arrière', 'CAR', {'peinture_noire': [cyl(w0 - X(20, 0, 0), w0 + X(8, 0, 0), 14, None, 32), tube([w0, w0 + X(6, -60, 40), (b0 + b1) / 2 + X(12, 0, 2)], 5.5, 16, bend=40), tube([b0 + X(5, 0, 0), (b0 + b1) / 2 + X(10, 0, 0), b1 + X(5, 0, 0)], 4, 12, bend=60)], 'caoutchouc': tube([b0, b1], 3, 10)}, (1160, 0, 140), fig='23D-320', it=1, en='Arm and Blade, Rear Wiper'); bolt('essuie_ar', 8, 6, w0 + X(8, 0, 0), (1, 0, 0), kind='nut', t=18, n='Écrou essuie-glace AR', key=13)
    exterieur.antenne(); exterieur.divers(rear); exterieur.plaque_avant(float(cx(0.)) - 8.2)
    # ================= pare-boue / logos
    for nm, x0, zc in (('av', 455, 470), ('ar', 3010, 480)): pass
    import avant; zj = 1018.; xj = float(np.interp(zj, [float(hood_c(v)) for v in range(-632, -540)], range(-632, -540))); part('logo_capot', 'Monogramme « Jeep »', 'CAR', {'logo': place(extrude(avant.jeep(27), 2.6, .7), (xj - 1.2, 0, zj + 1.2), (-.72, 0, .69), up=(0, 0, 1))}, (-300, 0, 1050), fig='EXJ-110', it=1, en='Nameplate, Jeep')
    t2 = avant.trait('CHEROKEE', 19, 1.5, .17, .30)
    for s, e in ((1, 'droit'), (-1, 'gauche')): part('monogramme_' + e, f'Monogramme « Cherokee » {e}', 'CAR', {'logo': place(extrude(t2, 1.3, .35), (850, s * (float(Y(850, 726)) + .2), 726), (0, s, 0), up=(0, 0, 1))}, (0, s * 1050, 40), fig='EXJ-110', it=3, en='Nameplate, Cherokee')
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
