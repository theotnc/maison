"""Jambes : hanche à rotule, cuisse à double longeron, genou, mollet à vérins d'Achille, cheville, pied articulé à trois orteils."""
from peau import *
from organes_robot import *
import squelette as Q
Pv = Q.pivot
def construire():
    h, k, a, t = (Pv(x + '_d') for x in ('cuisse', 'tibia', 'pied', 'orteil'))
    # ================= cuisse
    g = {}; ax = lambda u: h + (k - h) * u
    ajoute(g, 'chrome', sphere(h, 118, 72)); ajoute(g, 'acier_robot', place(ring([(58, 84), (58, 170), (150, 170), (168, 150), (160, 104), (118, 78)], 5, 64), h, (0, 0, -1))); ajoute(g, 'boulon', couronne(h - v3(0, 0, 170), (0, 0, -1), 128, 14, 9))
    ajoute(g, 'acier_robot', membre([(ax(.15), 132, 124), (ax(.27), 158, 138), (ax(.60), 136, 124), (ax(.76), 104, 118), (ax(.83), 92, 118)], 9))
    for y in (-1, 1): ajoute(g, 'alu_robot', cv([ax(.80) + v3(x, y * q, 0) for x in (-104, 104) for q in (104, 152)] + [k + v3(x, y * q, z) for x, z in ((-126, 50), (126, 50), (-126, -46), (126, -46), (-64, -118), (64, -118)) for q in (108, 152)], 8)); ajoute(g, 'boulon', *[vis(k + v3(x, y * 151, z), (0, y, 0), 10) for x, z in ((-92, 84), (92, 84), (0, 104))])
    for u in (.185, .235): ajoute(g, 'alu_robot', place(ring([(100, -11), (100, 11), (168, 11), (174, 5), (174, -5), (168, -11)], 2.4, 72), ax(u), (0, 0, 1)))
    # quadriceps : deux lames et leur logement mécanique
    feuillete(g, [(-104, -260), (104, -260), (128, 60), (88, 250), (-88, 250), (-128, 60)], 30, ax(.47) + v3(-158, 0, 0), (-1, 0, 0), b=6, cran=((-110, -60, 110, -60), (-112, 60, 112, 60), (0, 70, 0, 240))); ajoute(g, 'boulon', *[vis(ax(.47) + v3(-189, y, z), (-1, 0, 0), 9, creuse=True) for y in (-78, 78) for z in (-226, 206)])
    greffe(g, ax(.45) + v3(148, 0, 0), (1, 0, 0), (0, 0, 1), 200, 420, 81, .9, 32); greffe(g, ax(.45) - v3(0, 132, 0), (0, -1, 0), (0, 0, 1), 230, 470, 82, .85, 28); greffe(g, ax(.45) + v3(0, 132, 0), (0, 1, 0), (0, 0, 1), 230, 470, 83, .85, 28)
    feuillete(g, [(-96, -200), (96, -200), (118, 80), (80, 200), (-80, 200), (-118, 80)], 26, ax(.44) - v3(0, 150, 0), (0, -1, 0), b=6, cran=((-100, -20, 100, -20),)); ouies(g, 'alu_robot', ax(.53) - v3(0, 172, 0), (0, -1, 0), (0, 0, 1), 110, 100, 5, 10)
    for q, gr in ((-1, 84), (1, 85)): faisceau(g, [ax(.08) + v3(96, q * 96, 0), ax(.24) + v3(188, q * 104, 0), ax(.55) + v3(186, q * 98, 0), ax(.80) + v3(150, q * 80, 0), ax(.90) + v3(120, q * 70, 0)], 6, 8, graine=gr, colliers=(.3, .6, .85))
    piece('cuisse_noyau', 'cuisse', g, 'd'); verin('fessier', 'bassin*', (210, 330, 2520), 'cuisse', ax(.40) + v3(190, -20, 0), 40, 'd'); verin('flechisseur', 'bassin*', (-190, 300, 2560), 'cuisse', ax(.24) + v3(-176, -40, 0), 28, 'd', course=.56)
    for y, n in ((-58, 'ischio_i'), (58, 'ischio_e')): verin(n, 'cuisse', ax(.44) + v3(176, y, 0), 'tibia', k + v3(168, y, -190), 36, 'd', course=.55)
    # ================= tibia
    g = {}; ax = lambda u: k + (a - k) * u; moyeu(g, k, (0, 1, 0), 128, 206, dents=30, n=10)
    ajoute(g, 'acier_robot', cv([k + v3(x, y, z) for x, z in ((-104, 40), (104, 40), (-120, -80), (120, -80)) for y in (-84, 84)] + [ax(.16) + v3(x, y, 0) for x in (-142, 142) for y in (-112, 112)], 9), membre([(ax(.16), 146, 120), (ax(.36), 158, 132), (ax(.66), 116, 108), (ax(.86), 82, 92)], 9))
    # rotule : berceau de la coiffe de genou
    ajoute(g, 'acier_robot', cv([k + v3(x, y, z) for x, y, z in ((-120, 70, -20), (-120, -70, -20), (-220, 90, 60), (-220, -90, 60), (-220, 90, -90), (-220, -90, -90), (-130, 80, -130), (-130, -80, -130))], 7)); ajoute(g, 'boulon', *[vis(k + v3(-219, y, z), (-1, 0, 0), 10) for y in (-64, 64) for z in (-64, 36)])
    # tibia avant : arête en deux lames, sous la lame du pavillon
    greffe(g, ax(.42) - v3(146, 0, 0), (-1, 0, .02), (0, 0, 1), 210, 420, 91, .9, 34); greffe(g, ax(.42) - v3(0, 124, 0), (0, -1, 0), (0, 0, 1), 250, 460, 92, .85, 30); greffe(g, ax(.40) + v3(0, 124, 0), (0, 1, 0), (0, 0, 1), 250, 460, 93, .85, 30)
    feuillete(g, [(-100, -260), (100, -260), (140, 60), (110, 240), (-110, 240), (-140, 60)], 28, ax(.42) - v3(0, 146, 0), (0, -1, 0), b=6, cran=((-120, 0, 120, 0), (-104, -140, 104, -140), (0, 10, 0, 230))); ajoute(g, 'boulon', *[vis(ax(.42) + v3(x, -175, z), (0, -1, 0), 9, creuse=True) for x in (-84, 84) for z in (-226, 200)])
    ajoute(g, 'acier_robot', cv([ax(.18) + v3(x, y, z) for x, y, z in ((120, 90, 60), (120, -90, 60), (214, 78, 30), (214, -78, 30), (240, 74, -120), (240, -74, -120), (190, 66, -300), (190, -66, -300), (110, 84, -330), (110, -84, -330))], 9)); ouies(g, 'alu_robot', ax(.27) + v3(238, 0, 0), unit((1, 0, .05)), (0, 0, 1), 104, 130, 6, 12, cadre='graphite')
    # support de roue
    c = v3(406, 612, 776); ajoute(g, 'alu_robot', cv([ax(.55) + v3(x, y, z) for x in (60, 120) for y in (60, 110) for z in (-90, 90)] + [c + v3(x, y, z) for x in (-46, 46) for y in (-70, -20) for z in (-46, 46)], 7), cyl(c - v3(0, 80, 0), c + v3(0, 30, 0), 70, seg=48)); ajoute(g, 'boulon', couronne(c - v3(0, 78, 0), (0, -1, 0), 52, 6, 9))
    for q, gr in ((-1, 94), (1, 95)): faisceau(g, [k + v3(130, q * 60, -60), ax(.16) + v3(206, q * 92, 0), ax(.5) + v3(176, q * 100, 0), ax(.8) + v3(130, q * 84, 0), ax(.95) + v3(110, q * 70, 0)], 5, 8, graine=gr)
    piece('tibia_noyau', 'tibia', g, 'd')
    for y, n in ((-54, 'achille_i'), (54, 'achille_e')): verin(n, 'tibia', ax(.46) + v3(150, y, 0), 'pied', a + v3(216, y, -96), 30, 'd', course=.56)
    verin('jambier', 'tibia', ax(.40) + v3(-136, 0, 0), 'pied', a + v3(-190, 0, -86), 24, 'd', course=.56)
    # ================= pied
    g = {}; K = lambda x, y, z: v3(a[0] + x, a[1] + y, z); moyeu(g, a, (0, 1, 0), 92, 190, dents=22, n=8)
    for y in (-1, 1): ajoute(g, 'acier_robot', cv([K(x, y * q, z) for x, z in ((-84, 380), (84, 380), (-120, 300), (120, 300), (-150, 150), (170, 150)) for q in (102, 150)], 8)); ajoute(g, 'boulon', *[vis(K(x, y * 149, z), (0, y, 0), 9) for x, z in ((-84, 226), (96, 226))])
    ajoute(g, 'acier_robot', cv([K(x, y, z) for x, y, z in ((-330, 150, 60), (-330, -150, 60), (-330, 140, 120), (-330, -140, 120), (-150, 168, 200), (-150, -168, 200), (200, 150, 190), (200, -150, 190), (286, 120, 120), (286, -120, 120), (286, 130, 50), (286, -130, 50), (-150, 176, 50), (-150, -176, 50), (180, 170, 50), (180, -170, 50))], 10))
    ajoute(g, 'blindage', cv([K(x, y, z) for x, y, z in ((-340, 116, 126), (-340, -116, 126), (-150, 122, 214), (-150, -122, 214), (-126, 88, 268), (-126, -88, 268), (-300, 96, 178), (-300, -96, 178), (-346, 110, 100), (-346, -110, 100))], 7))
    for y in (-1, 1):
        ajoute(g, 'blindage', cv([K(x, y * q, z) for x, q, z in ((-290, 160, 70), (-290, 156, 116), (-150, 178, 196), (150, 170, 196), (230, 146, 150), (230, 150, 66), (-150, 200, 64), (150, 194, 64), (-130, 198, 150), (130, 190, 150))], 7)); ajoute(g, 'boulon', *[vis(K(x, y * 197, 104), (0, y, .1), 9, creuse=True) for x in (-110, 110)]); ajoute(g, 'acier_robot', cyl(K(0, y * 196, 106), K(0, y * 206, 106), 34, seg=40)); ajoute(g, 'laiton', cyl(K(0, y * 204, 106), K(0, y * 214, 106), 15, seg=6))
    # talon à deux griffes, semelle crantée
    for y in (-70, 70): ajoute(g, 'acier_robot', cv([K(x, y + q, z) for q in (-44, 44) for x, z in ((250, 160), (300, 130), (352, 30), (340, 6), (236, 6), (230, 110))], 7))
    greffe(g, K(290, 0, 104), unit((1, 0, .2)), (0, 0, 1), 60, 110, 101, 1.4, 22)
    for i in range(9): x = -300 + i * 62; ajoute(g, 'caoutchouc', cv([K(x + d, y, z) for d, y, z in ((0, 150, 0), (40, 150, 0), (0, -150, 0), (40, -150, 0), (-5, 158, 54), (45, 158, 54), (-5, -158, 54), (45, -158, 54))], 4))
    piece('pied_noyau', 'pied', g, 'd')
    # ================= orteils
    g = {}; o = t; ajoute(g, 'acier_robot', cyl(v3(o[0], o[1] - 170, o[2]), v3(o[0], o[1] + 170, o[2]), 40, seg=48)); ajoute(g, 'boulon', *[vis(v3(o[0], o[1] + s * 169, o[2]), (0, s, 0), 15) for s in (-1, 1)])
    for i, (y, L, w) in enumerate(((-114, 250, 50), (0, 300, 54), (114, 262, 50))):
        J = lambda x, q, z: v3(o[0] - x, o[1] + y + q, z)
        ajoute(g, 'acier_robot', cv([J(x, s * q, z) for s in (-1, 1) for x, q, z in ((-20, w, 60), (-20, w, 150), (L * .55, w, 40), (L * .55, w, 118), (L, w * .7, 28), (L * .96, w * .7, 70))], 7))
        ajoute(g, 'blindage', cv([J(x, s * q, z) for s in (-1, 1) for x, q, z in ((10, w * .94, 146), (16, w * .6, 172), (L * .55, w * .96, 114), (L * .52, w * .62, 142), (L * 1.0, w * .66, 58), (L * .94, w * .46, 92))], 6)); ajoute(g, 'boulon', *[vis(J(L * .3, s * w * .34, 158 - L * .055), (-.12, 0, 1), 7, creuse=True) for s in (-1, 1)])
        ajoute(g, 'alu_robot', cv([J(x, s * w * .8, z) for s in (-1, 1) for x, z in ((L * .92, 66), (L * 1.10, 10), (L * 1.06, 2), (L * .84, 2), (L * .84, 40))], 4))
        for j in range(4): x = 4 + j * L * .20; ajoute(g, 'caoutchouc', cv([J(x + d, s * w * .86, z) for s in (-1, 1) for d, z in ((0, 0), (L * .13, 0), (-4, 50), (L * .15, 50))], 3.5))
    piece('orteils', 'orteil', g, 'd')
    for y, n in ((-60, 'orteil_i'), (60, 'orteil_e')): verin(n, 'pied', a + v3(-150, y, -96), 'orteil', t + v3(-30, y, 62), 17, 'd', course=.55, prises=0)
    souple('cable_genou', 'cuisse', 'tibia', [k + v3(130, -96, 260), k + v3(232, -100, 110), k + v3(240, -98, -60), k + v3(150, -92, -230)], 15, cote='d'); souple('cable_genou2', 'cuisse', 'tibia', [k + v3(130, 96, 250), k + v3(236, 100, 120), k + v3(244, 98, -40), k + v3(150, 92, -240)], 12, 'tresse', cote='d'); souple('cable_cheville', 'tibia', 'pied', [a + v3(96, -84, 230), a + v3(196, -90, 110), a + v3(206, -88, -20), a + v3(150, -80, -120)], 11, cote='d')
