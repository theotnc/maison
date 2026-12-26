"""Bras : rotule d'épaule, bras à noyau apparent, coude en chape, avant-bras blindé, poignet tournant, main à cinq doigts articulés."""
from peau import *
from organes_robot import *
import squelette as Q
Pv = lambda o: Q.DOIGTS0.get(o, Q.OS[o][1])
def main_detail(w):
    """Dos de main en trois écailles, tendons visibles, protège-poignet, paume mécanique."""
    K = lambda *p: w + v3(*p); g = {}
    C = A([[K(x * k, y - abs(x) * .10 * k, z) for x in (-104, -60, 0, 56, 100)] for k, y, z in ((.56, 66, -26), (.86, 86, -84), (1.12, 82, -150), (1.18, 66, -206))]); S = Peau(C, 6, w + v3(0, 0, -110)); L, H = S.l, S.h
    blinde(g, S, S.forme([(-.7, 0), (.7, 0), (1, .30), (1, .84), (.72, 1), (.40, .88), (.10, 1), (-.12, 1), (-.42, .88), (-.74, 1), (-1, .84), (-1, .30)]), coupes=[coupe((-L, H * .40), (0, H * .50)), coupe((0, H * .50), (L, H * .40)), coupe((0, H * .50), (0, H * 1.1))], fen=[('ouies', S.forme([(-.60, .58), (-.22, .62), (-.22, .80), (-.60, .78)])), ('ouies', S.forme([(.60, .58), (.22, .62), (.22, .80), (.60, .78)]))], sur=[(S.forme([(-.16, .10), (.16, .10), (.20, .28), (0, .38), (-.20, .28)]), 6, 'bronze')], lisere=('alu_robot', None), ep=8, z=3, rv=4, jour=3.6, graine=60)
    for i, x in enumerate((-105, -36, 34, 100)): ajoute(g, 'chrome', cyl(K(x * .52, 44, -20), K(x, 40, -196), 4.6, seg=14)); ajoute(g, 'laiton', cyl(K(x * .52, 44, -20), K(x * .60, 44, -44), 8, seg=6))
    ajoute(g, 'graphite', *[cv([K(x, -50 - e, z) for x in (a, b) for z in (c, d) for e in (0, 16)], 4) for a, b, c, d in ((-92, -14, -96, -152), (6, 86, -96, -152))]); moteur(g, K(-2, -58, -60), (1, 0, 0), 17, 92); rigides(g, [K(-60, -48, -30), K(-66, -66, -70), K(-66, -72, -160)], 3, 3.2, lat=(1, 0, 0), brides=(.6,)); pignon(g, K(-104, -4, -72), (-1, .1, 0), 32, 12, 22, trous=5); piece('main_carapace', 'main', g, 'd')
    g = {}
    for x in (-1, 1): C = A([[K(x * 74 + q * x * 4, q * 30, z) for q in (-1.7, -.8, .8, 1.7)] for z in (44, 0, -58)]); C[:, 1:3, 0] += x * 20; S = Peau(C, 6, w); L, H = S.l, S.h; blinde(g, S, S.forme([(-.6, 0), (.6, 0), (1, .4), (.5, 1), (-.5, 1), (-1, .4)]), coupes=[coupe((-L, H * .5), (L, H * .5))], ep=8, z=3, rv=4, jour=3.6, graine=61, lisere=('alu_robot', None))
    piece('poignet_garde', 'main', g, 'd')
def construire():
    # ================= épaulière : support de la roue et de l'aile, solidaire de la clavicule
    s = Pv('bras_d'); g = {}
    moyeu(g, s + v3(0, 90, 0), (0, 1, 0), 148, 120, dents=28, faces=(1, 0), n=10)
    ajoute(g, 'acier_robot', cv([s + v3(*p) for p in ((-120, 60, 140), (120, 60, 140), (-90, 60, 178), (90, 60, 178), (-120, 190, 120), (120, 190, 120), (-80, 225, 60), (80, 225, 60), (-90, 220, -40), (90, 220, -40), (-90, 190, -60), (90, 190, -60))], 7))
    greffe(g, s + v3(0, 60, 150), (0, -1, .1), (0, 0, 1), 170, 60, 21, 1.2, 20); piece('epaule', 'epauliere', g, 'd')
    # ================= clavicule : poutre en caisson et vérin de levage
    g = {}; a, b = v3(70, 330, 3850), s; ajoute(g, 'acier_robot', cv([a + v3(x, 0, z) for x in (-120, 120) for z in (-100, 100)] + [b + v3(x, -170, z) for x in (-92, 92) for z in (-84, 84)], 8)); ajoute(g, 'alu_robot', cv([b + v3(x, -186, z) for x in (-128, 128) for z in (-112, 112)] + [b + v3(x, -150, z) for x in (-118, 118) for z in (-104, 104)], 6))
    ajoute(g, 'chrome', sphere(b, 126, 72)); ajoute(g, 'caoutchouc', place(ring([(92, -6), (92, 26), (118, 22), (126, 4), (126, -6)], 3, 64), b - v3(0, 108, 0), (0, 1, 0))); ajoute(g, 'boulon', couronne(b - v3(0, 150, 0), (0, 1, 0), 112, 10, 9)); greffe(g, a * .45 + b * .55 + v3(-112, -90, 0), (-1, .06, 0), (0, 0, 1), 250, 130, 31, 1., 24); greffe(g, a * .45 + b * .55 + v3(0, -90, 94), (0, 0, 1), (1, 0, 0), 150, 250, 32, 1., 22)
    piece('clavicule', 'clav', g, 'd'); verin('leve_epaule', 'torse*', (190, 330, 3560), 'clav', (150, 700, 3770), 30, 'd', ax_a=(1, 0, 0))
    # ================= bras
    o = Pv('bras_d'); e = Q.DESSIN['avbras']; ECH.update(Q.ECHELLE); g = {}; ax = lambda t: o + (e - o) * t
    ajoute(g, 'acier_robot', place(ring([(60, 88), (60, 150), (120, 150), (150, 128), (150, 96), (134, 88)], 4, 64), o, (0, 0, -1))); ajoute(g, 'boulon', couronne(o - v3(0, 0, 150), (0, 0, -1), 104, 12, 8)); ajoute(g, 'graphite', cyl(o - v3(0, 0, 80), o - v3(0, 0, 210), 96, 92, 56))
    ajoute(g, 'acier_robot', membre([(ax(.24), 88, 82), (ax(.34), 108, 98), (ax(.70), 96, 90), (ax(.80), 70, 84)], 7)); 
    for y in (-1, 1): ajoute(g, 'alu_robot', cv([ax(.78) + v3(x, y * k, 0) for x in (-78, 78) for k in (74, 116)] + [e + v3(x, y * k, z) for x, z in ((-92, 40), (92, 40), (-92, -40), (92, -40), (-46, -92), (46, -92)) for k in (80, 116)], 6)); ajoute(g, 'boulon', *[vis(e + v3(x, y * 115, z), (0, y, 0), 8) for x, z in ((-66, 62), (66, 62))])
    # anneau de vrille et nervures
    for t in (.215, .26): ajoute(g, 'alu_robot', place(ring([(70, -9), (70, 9), (116, 9), (120, 5), (120, -5), (116, -9)], 2, 64), ax(t), (0, 0, 1)))
    ajoute(g, 'laiton', *[place(cyl((94, 0, -14), (94, 0, 14), 6.5, seg=12), ax(.238), unit((0, 0, 1))) if k == 0 else rot(place(cyl((94, 0, -14), (94, 0, 14), 6.5, seg=12), ax(.238), (0, 0, 1)), 'z', 30 * k, ax(.238)) for k in range(12)])
    feuillete(g, [(-64, -150), (64, -150), (78, 96), (40, 150), (-40, 150), (-78, 96)], 24, ax(.50) + v3(-112, 0, 0), (-1, 0, .02), b=4, cran=((-50, -40, 50, -40), (-60, 60, 60, 60))); ajoute(g, 'boulon', *[vis(ax(.50) + v3(-137, y, z), (-1, 0, 0), 7, creuse=True) for y in (-44, 44) for z in (-120, 88)])
    feuillete(g, [(-70, -170), (60, -170), (84, 60), (54, 160), (-54, 160), (-84, 60)], 22, ax(.50) + v3(0, 100, 0), (0, 1, .02), b=4, cran=((-60, -70, 56, -70),)); ouies(g, 'alu_robot', ax(.56) + v3(0, 118, 20), (0, 1, 0), (0, 0, 1), 74, 110, 6, 9, cadre=None)
    greffe(g, ax(.52) + v3(100, 0, 0), (1, 0, 0), (0, 0, 1), 130, 240, 41, 1.1, 24); greffe(g, ax(.52) - v3(0, 92, 0), (0, -1, 0), (0, 0, 1), 150, 260, 42, 1., 22); faisceau(g, [ax(.16) + v3(80, -70, 0), ax(.3) + v3(128, -66, 0), ax(.6) + v3(132, -60, 0), ax(.86) + v3(120, -40, 0)], 5, 7, graine=5)
    piece('bras_noyau', 'bras', g, 'd')
    verin('biceps', 'bras', ax(.30) + v3(-104, -52, 0), 'avbras', e + v3(-128, -52, -150), 26, 'd'); verin('triceps', 'bras', ax(.34) + v3(104, 52, 0), 'avbras', e + v3(132, 52, -40), 28, 'd', course=.6)
    # ================= avant-bras
    w = Q.DESSIN['main']; g = {}; ax = lambda t: e + (w - e) * t; moyeu(g, e, (0, 1, 0), 104, 156, dents=24, n=8)
    ajoute(g, 'acier_robot', cv([e + v3(x, y, z) for x, z in ((-84, 30), (84, 30), (-96, -60), (96, -60)) for y in (-60, 60)] + [ax(.2) + v3(x, y, 0) for x in (-112, 112) for y in (-86, 86)], 7), membre([(ax(.2), 116, 92), (ax(.42), 126, 100), (ax(.80), 92, 80), (ax(.88), 78, 74)], 7))
    feuillete(g, [(-88, -250), (64, -250), (104, 120), (80, 226), (-80, 226), (-108, 120)], 26, ax(.52) - v3(0, 100, 0), (0, -1, -.03), b=5, cran=((-90, 40, 90, 40), (-80, -120, 70, -120), (0, 40, 0, 216))); ajoute(g, 'boulon', *[vis(ax(.52) + v3(x, -127, z), (0, -1, 0), 7.5, creuse=True) for x, z in ((-70, 190), (70, 190), (-66, -216), (48, -216), (-80, 80), (78, 80))])
    feuillete(g, [(-60, -230), (60, -230), (84, 60), (60, 200), (-60, 200), (-84, 60)], 26, ax(.50) - v3(126, 0, 0), (-1, 0, -.05), b=5, cran=((-70, -20, 70, -20), (-60, -140, 60, -140))); greffe(g, ax(.32) + v3(120, 0, 0), (1, 0, 0), (0, 0, 1), 150, 190, 51, 1., 30); greffe(g, ax(.68) + v3(104, 0, 0), (1, 0, .08), (0, 0, 1), 130, 200, 52, 1.1, 28); greffe(g, ax(.5) + v3(0, 98, 0), (0, 1, 0), (0, 0, 1), 200, 420, 53, .9, 26)
    for y in (-46, 46): ajoute(g, 'chrome', cyl(ax(.80) + v3(-88, y, 0), ax(.97) + v3(-62, y * .9, 0), 11)); ajoute(g, 'acier_robot', cyl(ax(.70) + v3(-96, y, 0), ax(.87) + v3(-78, y, 0), 18)); ajoute(g, 'alu_robot', cyl(ax(.86) + v3(-79, y, 0), ax(.885) + v3(-76, y, 0), 21))
    # poignet : couronne tournante
    ajoute(g, 'alu_robot', *[place(ring([(40, -10), (40, 10), (r - 4, 10), (r, 6), (r, -6), (r - 4, -10)], 2, 60), ax(t), (0, 0, 1)) for t, r in ((.90, 88), (.945, 80))]); ajoute(g, 'graphite', cyl(ax(.86), ax(1.0), 62, 56, 48)); ajoute(g, 'boulon', couronne(ax(.90) - v3(0, 0, 10), (0, 0, -1), 72, 12, 5.5))
    for q, k in ((-1, 61), (1, 62)): faisceau(g, [ax(.55) + v3(70, q * 88, 0), ax(.75) + v3(104, q * 74, 0), ax(.9) + v3(98, q * 52, 0), ax(1.0) + v3(70, q * 36, 0)], 4, 6, graine=k, colliers=(.35, .8))
    # coiffe de coude
    ajoute(g, 'blindage', cv([e + v3(x, y, z) for x, y, z in ((128, 58, 40), (128, -58, 40), (150, 40, 84), (150, -40, 84), (172, 34, 10), (172, -34, 10), (150, 58, -110), (150, -58, -110), (116, 62, -120), (116, -62, -120), (120, 40, 70), (120, -40, 70))], 5)); ajoute(g, 'acier_robot', cv([e + v3(x, y, z) for x in (92, 124) for y in (-30, 30) for z in (-90, -30)], 4)); piece('avbras_noyau', 'avbras', g, 'd')
    # ================= main : paume
    ECH.clear(); w = Pv('main_d'); g = {}; m = w; K = lambda *p: m + v3(*p)
    ajoute(g, 'acier_robot', cv([K(x, y, z) for x, y, z in ((-60, -46, -6), (60, -46, -6), (-60, 46, -6), (60, 46, -6), (-104, -44, -80), (104, -44, -80), (-104, 44, -80), (104, 44, -80), (-128, -36, -204), (124, -36, -204), (-128, 36, -204), (124, 36, -204))], 6)); ajoute(g, 'alu_robot', cyl(K(0, 0, 26), K(0, 0, -16), 60, 66, 48))
    ajoute(g, 'blindage', cv([K(x, y, z) for x, y, z in ((-62, 44, -36), (58, 44, -36), (-100, 42, -92), (96, 42, -92), (-122, 38, -196), (118, 38, -196), (-50, 70, -52), (46, 70, -52), (-88, 74, -100), (84, 74, -100), (-108, 62, -190), (104, 62, -190))], 5)); ajoute(g, 'boulon', *[vis(K(x, 73, z), (0, 1, -.1), 6, creuse=True) for x, z in ((-34, -66), (30, -66), (-74, -112), (70, -112))])
    greffe(g, K(0, -44, -120), (0, -1, 0), (0, 0, 1), 170, 130, 71, 1.7, 14); ajoute(g, 'caoutchouc', cv([K(x, y, z) for x, y, z in ((-110, -40, -166), (108, -40, -166), (-116, -38, -200), (112, -38, -200), (-104, -56, -172), (102, -56, -172), (-108, -54, -196), (104, -54, -196))], 4))
    for i in range(4):
        q = Pv(f'doigt{i}a_d'); ajoute(g, 'alu_robot', *[cv([q + v3(x + d, y, z) for d in (-4, 4) for y, z in ((-26, 40), (26, 40), (-24, -8), (24, -8), (-12, -24), (12, -24))], 2.5) for x in (-29, 29)]); ajoute(g, 'acier_robot', cyl(q - v3(36, 0, 0), q + v3(36, 0, 0), 14, seg=24)); ajoute(g, 'boulon', *[vis(q + v3(s_ * 35, 0, 0), (s_, 0, 0), 8, creuse=True) for s_ in (-1, 1)]); ajoute(g, 'chrome', cyl(q + v3(0, 40, 52), q + v3(0, 34, 4), 5)); ajoute(g, 'acier_robot', cyl(q + v3(0, 44, 84), q + v3(0, 39, 40), 9))
    q = Pv('pouce_a_d'); ajoute(g, 'acier_robot', cv([K(-70, y, z) for y in (-52, 6) for z in (-40, -112)] + [q + v3(x, y, z) for x in (-20, 24) for y in (-30, 26) for z in (-28, 28)], 5)); piece('paume', 'main', g, 'd')
    # ================= doigts
    def phalange(id, os_, p0, p1, r, bout=False, d_=(0, -1, 0)):
        """Phalange : axe d'articulation, corps en double flasque, carapace dorsale, coussinet, petit vérin."""
        p0, p1 = A(p0, float), A(p1, float); L = np.linalg.norm(p1 - p0); z = (p1 - p0) / L; y = A(d_, float); y = unit(y - z * (y @ z)); x = np.cross(y, z); F = np.c_[x, y, z]; P = lambda ms: (ms[0] @ F.T + p0, ms[1]); g = {}      # local : z le long du doigt, +y côté paume
        ajoute(g, 'alu_robot', P(cyl((-r * .92, 0, 0), (r * .92, 0, 0), r * .62, seg=32)), P(cyl((-r * 1.02, 0, 0), (r * 1.02, 0, 0), r * .30, seg=20))); ajoute(g, 'boulon', *[P(vis((s_ * r * .92, 0, 0), (s_, 0, 0), r * .3, creuse=True)) for s_ in (-1, 1)])
        ajoute(g, 'acier_robot', P(cv([(sx * r * k, sy * r * h, zz) for sx in (-1, 1) for zz, k, h, sy in [(L * .10, .58, .52, -1), (L * .10, .58, .50, 1), (L * .30, .74, .70, -1), (L * .30, .74, .52, 1), (L * (.80 if not bout else .92), .62 if not bout else .42, .60 if not bout else .34, -1), (L * (.80 if not bout else .96), .62 if not bout else .40, .44 if not bout else .30, 1)]], r * .10)))
        if not bout:
            for sx in (-1, 1): ajoute(g, 'acier_robot', P(cv([(sx * r * k, yy, zz) for k in (.66, .90) for yy, zz in ((-r * .5, L * .62), (r * .42, L * .62), (-r * .46, L * 1.0), (r * .46, L * 1.0), (0, L + r * .52), (-r * .4, L + r * .3), (r * .4, L + r * .3))], r * .08)))
        W_ = lambda q: A(q, float) @ F.T + p0
        def ecaille(u0, u1, k0, k1, h, graine, mat='carrosse'):
            Cg = A([[W_((sx * r * k * (k0 + (k1 - k0) * t), -r * hh * (h if hh > .7 else 1.) * (1 - .10 * t), L * (u0 + (u1 - u0) * t))) for sx, k, hh in ((-1, 1.0, .42), (-1, .74, .86), (0, 0, 1.02), (1, .74, .86), (1, 1.0, .42))] for t in (0, .5, 1)]); Sp = Peau(Cg, 3, W_((0, 0, L * .5))); l, h_ = Sp.l, Sp.h
            blinde(g, Sp, Sp.forme([(-.7, 0), (-.2, .10), (.2, .10), (.7, 0), (1, .3), (.9, .78), (.4, 1), (0, .86), (-.4, 1), (-.9, .78), (-1, .3)]), sur=[(Sp.forme([(-.22, .26), (.22, .26), (.16, .66), (0, .74), (-.16, .66)]), 3, 'blindage')], mat=mat, dessous='acier_robot', ep=5, z=1.5, vis_=False, bord=2.5, deb=3., graine=graine)
        ecaille(.14, .64 if not bout else .90, 1., .84 if not bout else .52, 1., 1)
        if not bout: ecaille(.56, .92, .80, .70, .86, 2, 'blindage')
        else: ajoute(g, 'alu_robot', P(cv([(sx * r * k, y_ * r, L * u) for sx in (-1, 1) for k, y_, u in ((.42, -.62, .70), (.42, .30, .72), (.20, -.34, 1.10), (.20, .10, 1.10))], r * .08)))
        for sx in (-1, 1): ajoute(g, 'chrome', P(cyl((sx * r * .80, r * .10, L * .22), (sx * r * .72, r * .10, L * (.74 if not bout else .62)), r * .07, seg=10))); ajoute(g, 'laiton', P(cyl((sx * r * .80, r * .10, L * .20), (sx * r * .79, r * .10, L * .34), r * .12, seg=6)))
        ajoute(g, 'caoutchouc', P(cv([(sx * r * k, r * h, L * u) for sx in (-1, 1) for k, h, u in ((.56, .42, .30), (.44, .68, .36), (.56, .42, .72 if not bout else .90), (.42, .66, .68 if not bout else .82))], r * .09)))
        if not bout: ajoute(g, 'chrome', P(cyl((0, -r * .52, L * .60), (0, -r * .60, L * .98), r * .13, seg=14)))
        piece(id, os_, g, 'd', )
    for i in range(4):
        a_, b_, c_ = (Pv(f'doigt{i}{k}_d') for k in 'abc'); r = 33 * (.94 if i == 3 else 1); phalange(f'ph{i}a', f'doigt{i}a', a_, b_, r); phalange(f'ph{i}b', f'doigt{i}b', b_, c_, r * .92); phalange(f'ph{i}c', f'doigt{i}c', c_, c_ + (c_ - b_) * .92, r * .84, True)
    a_, b_, c_ = (Pv(f'pouce_{k}_d') for k in 'abc'); t = (.55, -.8, 0); phalange('ph_pa', 'pouce_a', a_, b_, 38, d_=t); phalange('ph_pb', 'pouce_b', b_, c_, 34, d_=t); phalange('ph_pc', 'pouce_c', c_, c_ + (c_ - b_) * .95, 31, True, d_=t)
    main_detail(w)
    for i, p in G.items():
        if p['os'].startswith(('main', 'doigt', 'pouce')) and 'verin' not in p: f = A([1., -1, 1]) if p['os'].endswith('_g') else 1.; p['geo'] = {m: ((A(x[0], float) - w * f) * Q.ECH_MAIN + w * f, x[1]) for m, x in p['geo'].items()}
    ECH.update(Q.ECHELLE); souple('cable_coude', 'organes_bras', 'avbras', [Q.DESSIN['avbras'] + v3(120, -30, 230), Q.DESSIN['avbras'] + v3(196, -34, 90), Q.DESSIN['avbras'] + v3(200, -30, -60), Q.DESSIN['avbras'] + v3(110, -30, -200)], 13, cote='d'); souple('cable_coude2', 'organes_bras', 'avbras', [Q.DESSIN['avbras'] + v3(112, 10, 250), Q.DESSIN['avbras'] + v3(214, 8, 100), Q.DESSIN['avbras'] + v3(214, 6, -70), Q.DESSIN['avbras'] + v3(112, 4, -230)], 9, 'tresse', cote='d'); ECH.clear()
