"""Tête : casque à arête de capot, masque à sept fentes (la calandre de la Jeep), yeux à turbine, antennes ; cou articulé."""
from peau import *
from organes_robot import *
O = v3(-40, 0, 4290)
def T(*p): return [O + v3(*q) for q in p]          # coordonnées locales : x vers l'arrière, z vers le haut
def sym(pts): return pts + [(x, -y, z) for x, y, z in pts]
def deux(geo, mat, *ms):
    for m in ms: ajoute(geo, mat, m, mirror(m))
def lame_(g, C, forme, r=5, coeur=(0, 0, 200), **k):
    """Lame posée sur une grille écrite en coordonnées de la tête."""
    S = Peau(A([T(*l) for l in C]), r, T(coeur)[0]); f = lambda q: S.forme(q); L, H = S.l, S.h; o = dict(ep=7., z=2.5, jour=3.2, rv=3.4, bord=3., deb=4., etages=(0, 0, 3)); o.update({x: y for x, y in k.items() if x not in ('coupes', 'fen', 'sur', 'grav')})
    c_ = lambda q: coupe((q[0][0] * L / 2, q[0][1] * H), (q[1][0] * L / 2, q[1][1] * H), *(q[2:] if len(q) > 2 else (0,)))
    blinde(g, S, f(forme), coupes=[c_(q) for q in k.get('coupes', ())], fen=[(t, f(q)) for t, q in k.get('fen', ())], sur=[(f(q), e, m) for q, e, m in k.get('sur', ())], grav=[S.ligne(q) for q in k.get('grav', ())], **o); return S
def construire():
    # ---- crâne : noyau sombre à orbites creusées
    g = {}; N = cv(T(*sym([(-138, 84, 40), (-150, 66, 150), (-140, 92, 262), (-60, 122, 326), (120, 116, 326), (184, 88, 230), (174, 92, 60), (60, 112, 30), (-90, 96, 16)])), 6)
    orb = [cv(T((-240, 26, 196), (-240, 26, 236), (-240, 118, 206), (-240, 122, 250), (-112, 30, 192), (-112, 30, 240), (-112, 112, 206), (-112, 116, 250)), 2)]; N = sous(N, *orb, *[mirror(o) for o in orb]); ajoute(g, 'graphite', N)
    d = {}      # moitié droite de la tête, doublée ensuite
    # casque : coque frontale, coque pariétale, coque occipitale, chacune en plusieurs plaques décalées
    lame_(d, [[(-222, 16, 266), (-206, 62, 266), (-164, 120, 282), (-88, 156, 292)], [(-196, 17, 334), (-180, 64, 332), (-138, 120, 336), (-66, 150, 334)], [(-116, 17, 402), (-106, 60, 398), (-74, 104, 382), (-26, 128, 364)]], [(-1, .04), (.10, 0), (.55, .06), (1, .16), (1, .70), (.62, 1), (-.2, .94), (-1, 1)], coupes=[((-1, .52), (.10, .40)), ((.10, .40), (1, .50)), ((.10, .40), (.22, 1.1), 9, .5)], fen=[('ouies', [(.34, .54), (.74, .58), (.62, .82), (.32, .80)]), ('fente', [(-.72, .60), (-.60, .60), (-.60, .88), (-.72, .88)])], sur=[([(-.90, .12), (-.52, .12), (-.44, .34), (-.90, .40)], 4, 'blindage')], grav=[[(-.1, .06), (-.1, .36)]], lisere=('alu_robot', None), graine=1)
    lame_(d, [[(-62, 17, 418), (-44, 68, 410), (-12, 120, 378), (8, 154, 318), (10, 158, 268)], [(56, 17, 424), (68, 68, 414), (80, 120, 378), (90, 152, 312), (92, 154, 254)], [(168, 17, 372), (176, 62, 358), (182, 106, 326), (180, 134, 276), (172, 134, 226)]], [(-1, 0), (.2, 0), (.7, .10), (1, .06), (1, .72), (.6, .92), (.1, .84), (-.4, 1), (-1, .94)], coupes=[((-1, .46), (.0, .56)), ((.0, .56), (1, .44)), ((-.10, -.1), (.0, .56), 8, .5)], fen=[('ouies', [(.12, .14), (.62, .18), (.62, .42), (.12, .42)]), ('trappe', [(-.76, .62), (-.30, .66), (-.34, .86), (-.76, .84)])], grav=[[(-.55, .06), (-.55, .42)], [(.40, .60), (.56, .80)]], lisere=('alu_robot', None), graine=2)
    # arcade : visière en deux épaisseurs, inclinée vers le nez
    ajoute(d, 'blindage', cv(T((-232, 5, 238), (-238, 5, 262), (-216, 8, 278), (-206, 116, 266), (-186, 140, 290), (-150, 146, 304), (-150, 138, 264), (-206, 110, 254), (-150, 10, 276)), 3)); ajoute(d, 'alu_robot', cv(T((-222, 9, 232), (-226, 9, 240), (-200, 112, 250), (-203, 110, 258), (-160, 10, 232), (-156, 118, 250), (-160, 10, 244), (-156, 122, 260)), 1.6))
    # face : plaque percée de l'œil, paupières, optique en amande
    S = Peau(A([T(*l) for l in ([(-206, 10, 246), (-196, 60, 252), (-178, 108, 258), (-138, 138, 262)], [(-204, 16, 214), (-194, 62, 216), (-176, 110, 220), (-134, 142, 224)], [(-206, 20, 178), (-192, 64, 176), (-172, 108, 178), (-128, 140, 182)])]), 5, T((0, 0, 200))[0]); L, H = S.l, S.h; F = S.forme([(-1, 0), (1, 0), (1, .86), (.4, 1), (-.4, .94), (-1, 1)]); oe = S.forme([(-.72, .62), (-.60, .34), (.10, .20), (.52, .30), (.40, .56), (-.10, .70)])
    for q, z, e, m in ((F.difference(oe.buffer(5, join_style=2)), 0, 7, 'titane'), (oe.buffer(4, join_style=2).difference(oe.buffer(-1.5, join_style=2)), 2, 9, 'alu_robot'), (oe.buffer(1), -14, 5, 'graphite')): [ajoute(d, m, S.solide(k, z, e, 1.2)) for k in getattr(q, 'geoms', [q])]
    ajoute(d, 'oeil', S.solide(oe.buffer(-3, join_style=2), -8, 3, .6)); c = oe.centroid; ajoute(d, 'oeil', S.enroule(ring([(7, -5), (7, 1), (11, 1), (11, -5)], .4, 40, o=(c.x, c.y, 0)))); ajoute(d, 'alu_poli', S.enroule(ring([(12.5, -5), (12.5, 0), (14, 0), (14, -5)], .3, 40, o=(c.x, c.y, 0)))); ajoute(d, 'graphite', *[S.solide(LineString([(c.x + 15 * np.cos(t), c.y + 15 * np.sin(t)), (c.x + 60 * np.cos(t), c.y + 60 * np.sin(t))]).buffer(.8).intersection(oe.buffer(-2)), -5, 2.4, .2) for t in np.arange(12) * np.pi / 6 if LineString([(c.x + 15 * np.cos(t), c.y + 15 * np.sin(t)), (c.x + 60 * np.cos(t), c.y + 60 * np.sin(t))]).buffer(.8).intersection(oe.buffer(-2)).area > 6]); ajoute(d, 'verre_optique', S.solide(oe.buffer(-1, join_style=2), 1, 1.6, .6))
    ajoute(d, 'boulon', *[S.visse(x * L / 2, y * H, 6, 2.6) for x, y in ((.72, .20), (.78, .66), (-.86, .84), (.02, .86))])
    # pommette : trois lamelles qui descendent vers le masque
    for i, (z0, z1, x0, m) in enumerate(((186, 142, 0, 'titane'), (150, 108, 7, 'blindage'), (114, 70, 12, 'titane'))): lame_(d, [[(-212 + x0, 74 - i * 2, z0 - 10), (-190 + x0, 108 - i * 3, z0 - 2), (-140 + x0, 140 - i * 4, z0 + 8), (-96 + x0, 150 - i * 4, z0 + 12)], [(-206 + x0, 70 - i * 4, z1 - 8), (-182 + x0, 102 - i * 6, z1), (-134 + x0, 130 - i * 8, z1 + 8), (-96 + x0, 140 - i * 8, z1 + 12)]], [(-1, .1), (.5, 0), (1, .2), (.9, .9), (.1, 1), (-.8, .86)], mat=m, fen=[('ouies', [(.12, .24), (.66, .26), (.62, .72), (.12, .72)])] if i == 1 else (), sur=[([(-.70, .26), (-.30, .22), (-.34, .66), (-.70, .66)], 3, 'alu_robot')] if i != 1 else (), graine=6 + i, coeur=(0, 0, 130))
    # protège-joue : grande lame extérieure, du disque d'oreille au menton
    lame_(d, [[(80, 164, 226), (-20, 168, 234), (-90, 164, 226), (-128, 152, 208)], [(70, 166, 150), (-30, 170, 146), (-108, 160, 134), (-154, 140, 116)], [(20, 152, 76), (-50, 152, 66), (-124, 136, 48), (-172, 112, 34)]], [(-1, .1), (-.2, 0), (.5, .08), (.8, .30), (1, .72), (.9, 1), (.3, .90), (-.4, .74), (-1, .52)], coupes=[((-1, .36), (.2, .52)), ((.2, .52), (1.1, .52))], fen=[('ouies', [(-.70, .14), (-.24, .10), (-.18, .32), (-.66, .32)]), ('fente', [(.42, .62), (.56, .64), (.62, .86), (.48, .84)])], sur=[([(.10, .16), (.44, .18), (.56, .38), (.14, .40)], 5, 'bronze')], lisere=('alu_robot', None), graine=11, coeur=(0, 0, 150))
    # menton et mâchoire basse articulée, vérin de mâchoire
    lame_(d, [[(-222, 6, 56), (-206, 40, 58), (-170, 80, 62)], [(-226, 6, 26), (-204, 38, 24), (-164, 74, 26)], [(-196, 5, -8), (-180, 28, -8), (-146, 56, -2)]], [(-1, 0), (.4, .06), (1, .1), (.9, .6), (.2, .84), (-1, 1)], coupes=[((-1, .46), (1.1, .50))], sur=[([(-1, .56), (-.4, .60), (-.5, .86), (-1, .92)], 4, 'bronze')], lisere=('alu_robot', None), graine=12, coeur=(-60, 0, 60))
    ajoute(d, 'acier_robot', cv(T((-170, 60, 10), (-170, 82, 40), (-60, 118, 20), (-60, 124, 60), (-60, 96, 0), (20, 122, 60), (20, 122, 100), (20, 100, 60)), 4)); ajoute(d, 'chrome', cyl(T((-116, 116, 40))[0], T((4, 142, 92))[0], 6, seg=20)); ajoute(d, 'acier_robot', cyl(T((-66, 127, 62))[0], T((14, 144, 96))[0], 10, seg=24)); ajoute(d, 'laiton', cyl(T((-116, 104, 40))[0], T((-116, 126, 40))[0], 7, seg=6))
    # tempe, haut de nuque et lèvre haute : comblent les jours entre les coques
    lame_(d, [[(-120, 146, 290), (-60, 158, 286), (10, 158, 270)], [(-126, 146, 250), (-60, 160, 244), (30, 160, 236)], [(-122, 146, 214), (-60, 158, 208), (10, 158, 214)]], [(-1, .1), (.3, 0), (1, .3), (.9, .9), (.1, 1), (-.8, .84)], fen=[('ouies', [(-.56, .26), (.2, .22), (.2, .70), (-.56, .70)])], sur=[([(.40, .24), (.76, .34), (.72, .72), (.40, .74)], 4, 'blindage')], graine=17, coeur=(0, 0, 200))
    lame_(d, [[(186, 10, 340), (190, 58, 330), (172, 104, 306)], [(204, 10, 296), (204, 58, 290), (178, 112, 272)], [(196, 10, 244), (194, 58, 244), (164, 116, 246)]], [(-1, 0), (.5, .04), (1, .3), (.8, .9), (0, .82), (-1, 1)], coupes=[((-1, .44), (1, .54), 10, .5)], fen=[('ouies', [(-.60, .54), (.06, .58), (.06, .78), (-.60, .80)])], sur=[([(-.4, .12), (.3, .14), (.24, .34), (-.4, .32)], 4, 'bronze')], lisere=('alu_robot', None), graine=18, coeur=(0, 0, 260))
    lame_(d, [[(-222, 12, 194), (-212, 40, 196), (-192, 78, 194)], [(-226, 12, 172), (-212, 46, 172), (-184, 82, 172)]], [(-1, 0), (1, .1), (.7, 1), (-.4, .8), (-1, 1)], mat='blindage', graine=19, vis_=False, coeur=(-100, 0, 180))
    # oreille : disque ventilé, écrou, ailette effilée, prise d'air
    e = O + v3(18, 176, 182); disque_ventile(d, e, (0, 1, 0), 58, 14, 200); chapeau(d, e + v3(0, 9, 0), (0, 1, 0), 12); pignon(d, e - v3(0, 17, 0), (0, 1, 0), 50, 10, 24, trous=0); ajoute(d, 'acier_robot', cyl(e - v3(0, 60, 0), e, 34, seg=40))
    lame_(d, [[(-34, 188, 228), (26, 194, 224), (84, 188, 218)], [(26, 190, 304), (74, 196, 298), (122, 188, 288)], [(116, 178, 392), (142, 182, 386), (166, 176, 376)]], [(-.7, .02), (.5, 0), (1, .2), (.8, .8), (.2, 1), (-.5, .72), (-1, .3)], coupes=[((-1, .42), (1, .36), 6, .5)], fen=[('ouies', [(-.40, .12), (.34, .12), (.34, .30), (-.40, .32)])], lisere=('bronze', None), graine=13, coeur=(40, 0, 280))
    # nuque : lames en écaille, câbles, ouïes
    for i, (z0, z1, x) in enumerate(((250, 190, 190), (196, 134, 188), (140, 78, 180))): lame_(d, [[(x - 4, 10, z0), (x + 2, 60, z0 + 2), (x - 34, 112, z0 + 6)], [(x + 14, 10, z1), (x + 18, 58, z1 + 2), (x - 18, 110, z1 + 6)]], [(-1, 0), (.6, .06), (1, .3), (.7, 1), (-.3, .84), (-1, 1)], fen=[('ouies', [(-.5, .22), (.3, .24), (.3, .66), (-.5, .66)])] if i == 1 else (), mat='carrosse' if i != 1 else 'blindage', graine=14 + i, coeur=(0, 0, 160))
    faisceau(d, T((120, 104, 120), (160, 116, 70), (140, 104, 0), (96, 84, -60)), 5, 5, colliers=(.3, .6), graine=4); rigides(d, T((60, 134, 90), (100, 140, 60), (110, 130, 0), (80, 110, -46)), 3, 3.6, lat=(0, 0, 1), brides=(.5,))
    for m, l in d.items(): ajoute(g, m, *l, *[mirror(x) for x in l])
    # nez, arête du casque en trois morceaux, crête
    ajoute(g, 'titane', cv(T(*sym([(-236, 8, 236), (-228, 13, 244), (-232, 14, 180), (-218, 22, 172), (-190, 16, 240), (-190, 22, 176)])), 2.5)); ajoute(g, 'alu_robot', cv(T(*sym([(-240, 4, 228), (-240, 5, 192), (-228, 6, 236), (-226, 8, 184)])), 1.4))
    for q, m in ((((-236, 9, 262), (-244, 5, 286), (-214, 12, 350), (-150, 13, 398), (-150, 13, 372), (-210, 12, 280)), 'acier_robot'), (((-146, 14, 380), (-148, 11, 408), (-60, 14, 444), (40, 14, 446), (40, 14, 414), (-60, 14, 410)), 'acier_robot'), (((46, 14, 414), (46, 11, 444), (150, 13, 408), (208, 9, 330), (190, 13, 320), (140, 14, 372)), 'acier_robot')): ajoute(g, m, cv(T(*sym(list(q))), 3))
    ajoute(g, 'bronze', cv(T(*sym([(-238, 5.5, 290), (-222, 5.5, 330), (-226, 4, 334), (-243, 4, 294)])), 1.4), *[cv(T(*sym([(x, 5, 447), (x + 60, 5, 447), (x + 6, 4, 453), (x + 54, 4, 453)])), 1.2) for x in (-50, 26)][:1]); ajoute(g, 'boulon', *[vis(T((x, 0, z))[0], (-.2, 0, 1), 4.4, creuse=True) for x, z in ((-120, 418), (20, 446), (90, 432))])
    # masque : sept fentes, plaque galbée, lèvre haute, fond sombre
    S = Peau(A([T(*l) for l in ([(-166, 82, 176), (-214, 62, 170), (-232, 0, 178), (-214, -62, 170), (-166, -82, 176)], [(-168, 80, 116), (-218, 60, 114), (-238, 0, 116), (-218, -60, 114), (-168, -80, 116)], [(-162, 70, 58), (-208, 50, 58), (-226, 0, 56), (-208, -50, 58), (-162, -70, 58)])]), 6, T((0, 0, 120))[0]); L, H = S.l, S.h
    F = S.forme([(-1, .1), (-.4, .04), (-.2, .14), (.2, .14), (.4, .04), (1, .1), (.94, .8), (.5, 1), (-.5, 1), (-.94, .8)]); fe = [rect(x - w, H * (.26 + abs(x) * .0006), x + w, H * (.84 - abs(x) * .0010), w * .8) for x, w in ((0, 5.2), (19, 4.8), (-19, 4.8), (37, 4.4), (-37, 4.4), (54, 4), (-54, 4))]; Q_ = F.difference(unary_union(fe)).difference(coupe((-L, H * .60), (-62, H * .56)).buffer(1.6)).difference(coupe((62, H * .56), (L, H * .60)).buffer(1.6))
    for q in getattr(Q_, 'geoms', [Q_]): ajoute(g, 'titane', S.solide(q, 0, 8, 1.6))
    for q in fe: q = q.buffer(2.6, join_style=1).difference(q.buffer(.2)); ajoute(g, 'alu_robot', S.solide(q, 6, 4, .8))
    ajoute(g, 'graphite', S.solide(F.buffer(-3), -9, 6, .8)); ajoute(g, 'boulon', *[S.visse(x, y * H, 7, 3) for x in (-72, 72) for y in (.24, .84)])
    # antenne de tête
    a0 = T((96, 184, 240))[0]; dd = unit((.40, .10, .91)); ajoute(g, 'plastique_noir', cyl(a0, a0 + dd * 40, 9, 7)); ajoute(g, 'acier', cyl(a0 + dd * 38, a0 + dd * 210, 2.8, 1.8, 12), sphere(a0 + dd * 211, 4, 12))
    ajoute(g, 'graphite', cyl(O + v3(20, 0, -46), O + v3(20, 0, 40), 84, 96, 48)); piece('tete', 'tete', g)
    # ---- cou : vertèbres, trois vérins, soufflet
    c = {}; b = v3(-4, 0, 4060)
    for k in range(5): z = 40 * k; r = 96 - 3 * k; ajoute(c, 'alu_robot' if k % 2 == 0 else 'acier_robot', ring([(r * .55, z), (r * .55, z + 26), (r - 6, z + 26), (r, z + 20), (r, z + 6), (r - 6, z)], 2, 56, o=b)); ajoute(c, 'caoutchouc', ring([(r * .5, z + 24), (r * .5, z + 42), (r * .82, z + 42), (r * .82, z + 24)], 2, 40, o=b))
    ajoute(c, 'boulon', *[couronne(b + v3(0, 0, 186), (0, 0, 1), 72, 10, 5)]); ajoute(c, 'acier_robot', membre([(b + v3(16, 0, -70), 150, 176), (b + v3(16, 0, 6), 138, 160)], 6)); ajoute(c, 'boulon', couronne(b + v3(16, 0, 6), (0, 0, 1), 118, 12, 7))
    for s in (1, -1): faisceau(c, [b + v3(110, 90 * s, -10), b + v3(136, 104 * s, 70), b + v3(120, 84 * s, 150), b + v3(96, 62 * s, 190)], 5, 6, colliers=(.45,), graine=s + 9)
    piece('cou', 'cou', c)
    verin('cou_av', 'cou*', (-92, 78, 4050), 'tete*', (-116, 62, 4300), 13, 'd', course=.55, prises=0); verin('cou_lat', 'cou*', (44, 120, 4040), 'tete*', (60, 104, 4320), 14, 'd', course=.55, prises=0)
    # minerve : lames en deux rangs autour du cou, sur l'embase
    g = {}
    for k, (z0, z1, r0, r1) in enumerate(((44, -40, 150, 190), (112, 30, 126, 160))):
        for q in ((-34, 34) if k == 0 else (0,)):
            C = A([[b + v3(10 - r * np.cos(np.radians(q + t)), r * 1.05 * np.sin(np.radians(q + t)), z) for t in (-27, -10, 10, 27)] for z, r in ((z0, r0), ((z0 + z1) / 2, (r0 + r1) / 2 + 6), (z1, r1))]); S = Peau(C, 6, b); L, H = S.l, S.h; blinde(g, S, S.forme([(-.8, 0), (.8, 0), (1, .5), (.5, 1), (0, .86), (-.5, 1), (-1, .5)]), coupes=[coupe((-L, H * .5), (L, H * .5))] if k == 0 else [], fen=[('ouies', S.forme([(-.4, .2), (.4, .2), (.4, .62), (-.4, .62)]))] if k else [], lisere=('alu_robot', None), ep=8, z=3, jour=3.6, rv=4, graine=30 + k)
    piece('minerve', 'cou', g)
    ECH, c0 = 1.25, v3(-30, 0, 4270)
    for i, p in G.items():
        if p['os'] == 'tete' and 'verin' not in p: p['geo'] = {m: ((A(x[0], float) - c0) * ECH + c0 - v3(0, 0, 26), x[1]) for m, x in p['geo'].items()}
