"""Jambes : hanche à rotule, cuisse à double longeron, genou, mollet à vérins d'Achille, cheville, pied articulé à trois orteils."""
from peau import *
from organes_robot import *
import squelette as Q, mecanisme as M
Pv = Q.pivot
def construire():
    ECH.update(Q.ECHELLE); h, k, a, t = (Q.DESSIN[x] for x in ('cuisse', 'tibia', 'pied', 'orteil'))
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
    g = {}; b = {}; ax = lambda u: k + (a - k) * u; moyeu(g, k, (0, 1, 0), 128, 206, dents=30, n=10)      # g : fourreau haut ; b : fût bas, qui rentre dans le haut quand la voiture est fermée
    ajoute(g, 'acier_robot', cv([k + v3(x, y, z) for x, z in ((-104, 40), (104, 40), (-120, -80), (120, -80)) for y in (-84, 84)] + [ax(.13) + v3(x, y, 0) for x in (-142, 142) for y in (-112, 112)], 9), membre([(ax(.13), 146, 120), (ax(.28), 160, 134), (ax(.44), 138, 122), (ax(.52), 116, 110)], 9))
    ajoute(b, 'acier_robot', membre([(ax(.50), 96, 90), (ax(.60), 96, 92), (ax(.70), 104, 108)], 8)); ajoute(b, 'chrome', cyl(ax(.40), ax(.52), 70, seg=48)); ajoute(b, 'alu_robot', *[place(ring([(78, -10), (78, 10), (112, 10), (118, 5), (118, -5), (112, -10)], 2.4, 72), ax(u), (0, 0, 1)) for u in (.53, .565)])
    # fourche de cheville : couronne au-dessus du pneu, deux bras jusqu'à l'axe de roue ; G : mm réels depuis la cheville
    G_ = lambda x, y, z: a + v3(x, y, z) / Q.JAMBE; ajoute(b, 'acier_robot', cv([G_(x, y, z) for x, z in ((-150, 384), (150, 384), (-176, 420), (176, 420), (-150, 480), (150, 480)) for y in (-168, 168)], 8)); ajoute(b, 'alu_robot', cv([G_(x, y, z) for x, z in ((-120, 470), (120, 470), (-100, 520), (100, 520)) for y in (-138, 138)], 7)); ajoute(b, 'boulon', *[vis(G_(x, y, 480), (0, 0, 1), 9) for x in (-128, 128) for y in (-140, 140)])
    f_ = {}
    for s, g_ in ((-1, b), (1, f_)):
        BRAS = [(-120, 470), (120, 470), (112, 330), (70, 150), (62, 0), (34, -56), (-34, -56), (-62, 0), (-74, 150), (-124, 330)]; o = G_(0, s * 142, 0); equerre(g_, [(x / Q.JAMBE, z / Q.JAMBE) for x, z in BRAS], 26, o, (0, -1, 0), (0, 0, 1), mat='acier_robot', bord=17, axes_=((0, 0), (0, 300 / Q.JAMBE)), rb=26); ajoute(g_, 'alu_robot', cyl(G_(0, s * 126, 0), G_(0, s * 176, 0), 50, seg=56)); ressort(g_, G_(-92, s * 150, 420), G_(-46, s * 150, 60), 17, n=13); rigides(g_, [G_(96, s * 166, 440), G_(92, s * 172, 300), G_(52, s * 172, 130), G_(48, s * 168, 20)], 3, 4.4, lat=(1, 0, 0), brides=(.3, .7))
        ajoute(g_, 'acier_robot', cyl(G_(-110, s * 160, 452), G_(110, s * 160, 452), 15, seg=30)); ajoute(g_, 'boulon', *[vis(G_(q * 110, s * 160, 452), (q, 0, 0), 8) for q in (-1, 1)])
    piece('bras_fourche_e', 'fourche_e', f_, 'd')
    # rotule : berceau de la coiffe de genou
    ajoute(g, 'acier_robot', cv([k + v3(x, y, z) for x, y, z in ((-120, 70, -20), (-120, -70, -20), (-220, 90, 60), (-220, -90, 60), (-220, 90, -90), (-220, -90, -90), (-130, 80, -130), (-130, -80, -130))], 7)); ajoute(g, 'boulon', *[vis(k + v3(-219, y, z), (-1, 0, 0), 10) for y in (-64, 64) for z in (-64, 36)])
    greffe(g, ax(.31) - v3(146, 0, 0), (-1, 0, .02), (0, 0, 1), 210, 400, 91, .9, 32); greffe(g, ax(.31) - v3(0, 128, 0), (0, -1, 0), (0, 0, 1), 250, 440, 92, .85, 30); greffe(g, ax(.31) + v3(0, 128, 0), (0, 1, 0), (0, 0, 1), 250, 440, 93, .85, 30)
    greffe(b, ax(.61) - v3(92, 0, 0), (-1, 0, .02), (0, 0, 1), 120, 170, 191, .9, 22); greffe(b, ax(.61) + v3(92, 0, 0), (1, 0, .02), (0, 0, 1), 120, 170, 192, .9, 20)
    feuillete(g, [(-100, -260), (100, -260), (140, 60), (110, 240), (-110, 240), (-140, 60)], 28, ax(.31) - v3(0, 148, 0), (0, -1, 0), b=6, cran=((-120, 0, 120, 0), (-104, -140, 104, -140), (0, 10, 0, 230))); ajoute(g, 'boulon', *[vis(ax(.31) + v3(x, -177, z), (0, -1, 0), 9, creuse=True) for x in (-84, 84) for z in (-226, 200)])
    ajoute(g, 'acier_robot', cv([ax(.14) + v3(x, y, z) for x, y, z in ((120, 90, 60), (120, -90, 60), (214, 78, 30), (214, -78, 30), (240, 74, -140), (240, -74, -140), (190, 66, -340), (190, -66, -340), (110, 84, -380), (110, -84, -380))], 9)); ouies(g, 'alu_robot', ax(.22) + v3(238, 0, 0), unit((1, 0, .05)), (0, 0, 1), 104, 130, 6, 12, cadre='graphite')
    for q, gr in ((-1, 94), (1, 95)): faisceau(g, [k + v3(130, q * 60, -60), ax(.12) + v3(206, q * 92, 0), ax(.34) + v3(178, q * 100, 0), ax(.50) + v3(130, q * 88, 0)], 5, 8, graine=gr); faisceau(b, [ax(.50) + v3(100, q * 62, 0), ax(.58) + v3(122, q * 70, 0), ax(.66) + v3(128, q * 90, 0), ax(.71) + v3(110, q * 100, 0)], 4, 7, graine=gr + 100)
    piece('tibia_bas', 'guetre', b, 'd')
    piece('tibia_noyau', 'tibia', g, 'd')
    for y, n in ((-1, 'achille_i'), (1, 'achille_e')): verin(n, 'guetre', G_(150, y * 150, 452), 'pied', a + v3(214, y * 152, -72), 27, 'd', course=.56)
    for y, n in ((-1, 'jambier_i'), (1, 'jambier_e')): verin(n, 'guetre', G_(-160, y * 128, 452), 'pied', a + v3(-318, y * 122, 26), 19, 'd', course=.56, prises=0)
    souple('cable_genou', 'cuisse', 'tibia', [k + v3(130, -96, 260), k + v3(232, -100, 110), k + v3(240, -98, -60), k + v3(150, -92, -230)], 15, cote='d'); souple('cable_genou2', 'cuisse', 'tibia', [k + v3(130, 96, 250), k + v3(236, 100, 120), k + v3(244, 98, -40), k + v3(150, 92, -240)], 12, 'tresse', cote='d'); souple('cable_cheville', 'guetre', 'pied', [G_(120, -170, 440), G_(230, -210, 330), G_(260, -220, 160), a + v3(176, -160, 30)], 11, cote='d')
    ECH.clear()
