"""Tête : casque à arête de capot, masque à sept fentes (la calandre de la Jeep), yeux à turbine, antennes ; cou articulé."""
from meca import *
O = v3(-40, 0, 4290)
def T(*p): return [O + v3(*q) for q in p]          # coordonnées locales : x vers l'arrière, z vers le haut
def sym(pts): return pts + [(x, -y, z) for x, y, z in pts]
def deux(geo, mat, *ms):
    for m in ms: ajoute(geo, mat, m, mirror(m))
def construire():
    # ---- crâne : noyau sombre, tout le reste est posé dessus
    g = {}; N = cv(T(*sym([(-150, 88, 60), (-168, 70, 150), (-150, 96, 262), (-60, 128, 330), (120, 122, 330), (190, 92, 230), (180, 96, 60), (60, 118, 30), (-90, 100, 16)])), 6)
    orb = [cv(T((-240, 34, 196), (-240, 34, 232), (-240, 116, 214), (-240, 122, 246), (-96, 30, 192), (-96, 30, 236), (-96, 118, 210), (-96, 124, 252)), 2)]; N = sous(N, *orb, *[mirror(o) for o in orb]); ajoute(g, 'graphite', N)
    # casque : trois coques qui se recouvrent, arête centrale reprise du capot
    front = cv(T(*sym([(-196, 0, 262), (-206, 22, 268), (-188, 84, 258), (-150, 132, 276), (-120, 146, 300), (-176, 22, 330), (-120, 60, 372), (-60, 128, 352), (-40, 60, 392), (-60, 20, 398)])), 5)
    front = sous(front, *[cv(T(*[(x, y + s, z) for x, y, z in ((-230, 0, 240), (-40, 0, 420), (-230, 0, 290), (-60, 0, 440)) for s in (-3, 3)]), 0) for _ in (0,)] if 0 else [cv(T((-260, s * 47, 292), (-260, s * 52, 292), (20, s * 74, 420), (20, s * 79, 420), (-260, s * 47, 330), (-260, s * 52, 330), (20, s * 74, 380), (20, s * 79, 380)), 0) for s in (-1, 1)]); ajoute(g, 'blindage', front)
    ajoute(g, 'blindage', cv(T(*sym([(-46, 118, 344), (-40, 58, 390), (-40, 20, 398), (90, 118, 348), (100, 56, 384), (100, 20, 392), (-46, 136, 280), (90, 134, 280)])), 5), cv(T(*sym([(104, 114, 344), (110, 54, 380), (110, 20, 386), (190, 86, 300), (212, 40, 300), (104, 128, 270), (200, 90, 230), (214, 40, 230)])), 5))
    crete = cv(T(*sym([(-214, 9, 258), (-218, 5, 276), (-190, 13, 340), (-90, 17, 410), (60, 17, 424), (190, 13, 380), (222, 9, 312), (190, 13, 300), (-60, 17, 380), (-190, 13, 280)])), 4); ajoute(g, 'acier_robot', crete)
    for x, z in ((-130, 392), (-70, 416), (-10, 422), (50, 425)): ajoute(g, 'boulon', vis(T((x, 0, z))[0] - v3(0, 0, 6), (-.25, 0, 1), 5, creuse=True))
    # visière et arcades : un V marqué au-dessus des yeux
    deux(g, 'blindage', cv(T((-222, 6, 236), (-226, 6, 258), (-206, 8, 270), (-196, 118, 254), (-176, 138, 278), (-150, 140, 290), (-150, 134, 252), (-196, 112, 246), (-150, 10, 270)), 3.5))
    deux(g, 'alu_robot', cv(T((-206, 10, 226), (-210, 10, 236), (-186, 118, 246), (-190, 116, 254), (-150, 10, 226), (-150, 120, 246), (-150, 10, 240), (-150, 124, 256)), 2))
    deux(g, 'oeil', cv(T((-199, 30, 229), (-199, 30, 234), (-181, 112, 239), (-181, 112, 245), (-186, 30, 229), (-186, 30, 234), (-170, 112, 239), (-170, 112, 245)), .8))     # liseré lumineux sous l'arcade
    # yeux : boîtier, bague à lamelles, lentille
    for s in (1, -1):
        c = T((-150, 76 * s, 216))[0]; d = unit((-1, s * .16, -.02)); ajoute(g, 'acier_robot', place(ring([(20, -14), (20, 6), (27, 12), (32, 6), (32, -14)], 1.5, 48), c, d)); ajoute(g, 'graphite', place(turn([(0, -26), (24, -26), (24, -10), (0, -10)], 1, 32), c, d))
        lam = [rot(cv([(9, -2, -7), (19.5, -4.5, -9), (19.5, 3.4, -9), (9, 1.2, -7), (9, -2, -5), (19.5, -4.5, -3.5), (19.5, 3.4, -5.5), (9, 1.2, -6)], .4), 'z', 360 * k / 18) for k in range(18)]; ajoute(g, 'alu_poli', place(join(*lam), c, d)); ajoute(g, 'oeil', place(turn([(0, -9), (10.4, -9), (10.4, -4), (8, -1.0), (0, 0)], 1, 32), c, d), place(ring([(12.5, -12), (12.5, -10.2), (19.8, -10.2), (19.8, -12)], .3, 48), c, d)); ajoute(g, 'verre_optique', place(rev([(0, 4.5), (9, 3.6), (16, 1.0), (19.8, -3)], 40), c, d))
        ajoute(g, 'boulon', couronne(c + d * 9, d, 29.3, 8, 2.0))
    # pommettes et joues : deux plaques superposées par côté, prises de charge
    deux(g, 'blindage', cv(T((-196, 40, 178), (-190, 36, 192), (-172, 118, 188), (-160, 124, 200), (-120, 140, 206), (-90, 146, 190), (-96, 142, 120), (-140, 122, 84), (-176, 74, 116), (-150, 60, 150)), 3.5))
    deux(g, 'alu_robot', cv(T((-152, 96, 82), (-156, 88, 104), (-108, 136, 116), (-60, 142, 110), (-64, 134, 40), (-104, 112, 14), (-140, 84, 30)), 3))
    deux(g, 'blindage', cv(T((-86, 140, 222), (-86, 146, 128), (-58, 146, 96), (60, 148, 120), (84, 142, 200), (60, 146, 262), (-50, 146, 268), (-50, 126, 240), (50, 126, 230), (40, 126, 130), (-50, 126, 120)), 4))
    # masque : sept fentes verticales, comme la calandre
    M = cv(T(*sym([(-226, 12, 60), (-232, 12, 168), (-222, 18, 196), (-200, 66, 176), (-196, 70, 74), (-206, 50, 40), (-150, 62, 180), (-150, 66, 50)])), 4)
    F_ = [cv(T((-262, y - w, z0), (-262, y + w, z0), (-262, y - w, z1), (-262, y + w, z1), (-196, y - w, z0), (-196, y + w, z0), (-196, y - w, z1), (-196, y + w, z1)), 1.6) for y, w, z0, z1 in ((0, 5, 70, 166), (17, 4.6, 72, 164), (-17, 4.6, 72, 164), (33, 4.4, 76, 160), (-33, 4.4, 76, 160), (48, 4, 82, 154), (-48, 4, 82, 154))]
    ajoute(g, 'titane', sous(M, *F_)); ajoute(g, 'graphite', cv(T(*sym([(-196, 58, 66), (-196, 58, 170), (-150, 58, 66), (-150, 58, 170)])), 2))
    menton = cv(T(*sym([(-228, 16, 20), (-226, 20, 52), (-198, 58, 32), (-190, 62, 48), (-150, 74, 40), (-140, 70, 4), (-206, 22, -2), (-120, 40, -8)])), 4); ajoute(g, 'blindage', menton); ajoute(g, 'boulon', *[vis(T((-214, 34 * s, 42))[0], (-1, s * .7, .5), 4, creuse=True) for s in (1, -1)])
    # oreilles : disques usinés, antenne de la voiture côté droit, court repère côté gauche
    e = {}; moyeu(e, O + v3(10, 158, 186), (0, 1, 0), 58, 66, dents=20, faces=(1, 0), n=6); 
    for m, l in e.items(): ajoute(g, m, *l, *[mirror(x) for x in l])
    deux(g, 'blindage', cv(T((-30, 166, 226), (70, 166, 226), (-22, 166, 246), (150, 160, 300), (168, 160, 330), (120, 166, 262), (-30, 186, 228), (66, 188, 228), (-20, 184, 244), (146, 176, 302), (166, 172, 328), (112, 186, 260)), 3))
    a0 = T((66, 186, 236))[0]; d = unit((.34, .10, .93)); ajoute(g, 'plastique_noir', cyl(a0, a0 + d * 46, 11, 8)); ajoute(g, 'acier', cyl(a0 + d * 44, a0 + d * 330, 3.2, 1.9, 12), sphere(a0 + d * 331, 4.4, 12)); b0 = a0 * [1, -1, 1]; ajoute(g, 'acier_robot', cyl(b0, b0 + d * [1, -1, 1] * 92, 11, 7)); ajoute(g, 'laiton', cyl(b0 + d * [1, -1, 1] * 90, b0 + d * [1, -1, 1] * 104, 6, 4))
    # arrière du crâne : ouïes, câbles, vérins de mâchoire
    ouies(g, 'alu_robot', O + v3(208, 0, 266), (1, 0, 0), (0, 0, 1), 66, 60, 5, 9); greffe(g, O + v3(184, 0, 140), unit((1, 0, -.05)), (0, 0, 1), 150, 130, 5, 1.6, 22)
    for s in (1, -1): faisceau(g, T((150, 96 * s, 60), (170, 110 * s, 20), (140, 96 * s, -30), (90, 70 * s, -80)), 4, 5, colliers=(.3,), graine=s + 3); ajoute(g, 'chrome', cyl(T((-100, 118 * s, 60))[0], T((40, 128 * s, 78))[0], 6)); ajoute(g, 'acier_robot', cyl(T((-40, 122 * s, 68))[0], T((50, 129 * s, 79))[0], 10), sphere(T((-104, 118 * s, 60))[0], 10, 16), sphere(T((54, 129 * s, 80))[0], 11, 16))
    ajoute(g, 'graphite', cyl(O + v3(20, 0, -46), O + v3(20, 0, 40), 84, 96, 48)); piece('tete', 'tete', g)
    # ---- cou : vertèbres, trois vérins, soufflet
    c = {}; b = v3(-4, 0, 4060)
    for k in range(5): z = 40 * k; r = 96 - 3 * k; ajoute(c, 'alu_robot' if k % 2 == 0 else 'acier_robot', ring([(r * .55, z), (r * .55, z + 26), (r - 6, z + 26), (r, z + 20), (r, z + 6), (r - 6, z)], 2, 56, o=b)); ajoute(c, 'caoutchouc', ring([(r * .5, z + 24), (r * .5, z + 42), (r * .82, z + 42), (r * .82, z + 24)], 2, 40, o=b))
    ajoute(c, 'boulon', *[couronne(b + v3(0, 0, 186), (0, 0, 1), 72, 10, 5)]); ajoute(c, 'acier_robot', membre([(b + v3(16, 0, -70), 150, 176), (b + v3(16, 0, 6), 138, 160)], 6)); ajoute(c, 'boulon', couronne(b + v3(16, 0, 6), (0, 0, 1), 118, 12, 7))
    for s in (1, -1): faisceau(c, [b + v3(110, 90 * s, -10), b + v3(136, 104 * s, 70), b + v3(120, 84 * s, 150), b + v3(96, 62 * s, 190)], 5, 6, colliers=(.45,), graine=s + 9)
    piece('cou', 'cou', c)
    verin('cou_av', 'cou*', (-92, 78, 4050), 'tete*', (-116, 62, 4300), 13, 'd', course=.55, prises=0); verin('cou_lat', 'cou*', (44, 120, 4040), 'tete*', (60, 104, 4320), 14, 'd', course=.55, prises=0)
    ECH, c0 = 1.13, v3(-30, 0, 4270)
    for i, p in G.items():
        if p['os'] == 'tete' and 'verin' not in p: p['geo'] = {m: ((A(x[0], float) - c0) * ECH + c0 - v3(0, 0, 26), x[1]) for m, x in p['geo'].items()}
