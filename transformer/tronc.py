"""Tronc : bassin autour du pont arrière, abdomen à plaques et vérins, colonne vertébrale, cage thoracique, collerette."""
from meca import *
import squelette as Q
Pv = Q.pivot
def construire():
    # ================= bassin
    g = {}; z0 = 2400
    ajoute(g, 'acier_robot', cv([(x, y, z) for y in (-210, 210) for x, z in ((-130, 2500), (190, 2500), (-150, 2590), (210, 2590), (-110, 2650), (170, 2650))], 10), cv([(x, y, z) for y in (-120, 120) for x, z in ((60, 2290), (200, 2320), (60, 2500), (210, 2500))], 9))
    for s in (1, -1):
        ajoute(g, 'acier_robot', cv([(x, s * y, z) for x, y, z in ((-120, 190, 2620), (180, 190, 2620), (-140, 190, 2470), (200, 190, 2470), (-110, 330, 2590), (170, 330, 2590), (-120, 340, 2520), (180, 340, 2520))], 9)); ajoute(g, 'alu_robot', place(ring([(100, 60), (100, 128), (136, 128), (160, 104), (160, 60)], 4, 72), (10, s * 400, 2400), (0, 0, 1)), cv([(x, s * y, z) for x in (-90, 110) for y, z in ((250, 2500), (250, 2570), (460, 2500), (430, 2560))], 8)); ajoute(g, 'boulon', couronne((10, s * 400, 2528), (0, 0, 1), 118, 12, 9))
        # tassettes : trois lames en écaille devant la hanche
        for i, (y, z, w, hh, x) in enumerate(((228, 2430, 104, 150, -224), (322, 2462, 92, 128, -206), (404, 2500, 76, 104, -184))): feuillete(g, [(-w * .72, -hh), (w * .5, -hh * .86), (w, hh * .3), (w * .8, hh), (-w * .86, hh), (-w, hh * .1)], 24, (x, s * y, z), unit((-1, s * (.12 + .16 * i), -.10)), b=5, cran=((-w * .8, hh * .42, w * .8, hh * .42),)); ajoute(g, 'boulon', *[vis(v3(x - 25, s * y, z) + v3(s * 0, q, hh * .7), unit((-1, s * (.12 + .16 * i), -.10)), 7.5, creuse=True) for q in (-w * .4, w * .4)]); ajoute(g, 'acier_robot', cv([(x + 20 + dx, s * (y - 14) + dy, z + dz) for dx in (0, 60) for dy in (-26, 26) for dz in (hh * .2, hh * .8)], 5))
        feuillete(g, [(-90, -120), (70, -120), (110, 20), (80, 120), (-100, 120), (-120, 0)], 24, (246, s * 250, 2440), (1, s * .2, .05), b=5, cran=((-90, 30, 80, 30),))
        faisceau(g, [(150, s * 150, 2600), (250, s * 190, 2620), (280, s * 260, 2540), (200, s * 330, 2470), (120, s * 380, 2380)], 6, 8, graine=11 + s, colliers=(.35, .7))
    # boucle : couvercle du différentiel tenu par une fourche, pointe basse
    ajoute(g, 'alu_robot', cv([(x, y, z) for x, y, z in ((-210, 60, 2560), (-210, -60, 2560), (-196, 128, 2530), (-196, -128, 2530), (-150, 130, 2580), (-150, -130, 2580), (-170, 60, 2610), (-170, -60, 2610), (-160, 110, 2512), (-160, -110, 2512))], 6)); ajoute(g, 'boulon', *[vis((-212, y, 2560 - abs(y) * .1), (-1, 0, .1), 8) for y in (-44, 0, 44)])
    ajoute(g, 'blindage', cv([(x, y, z) for x, y, z in ((-190, 66, 2262), (-190, -66, 2262), (-150, 96, 2280), (-150, -96, 2280), (-150, 40, 2150), (-150, -40, 2150), (40, 60, 2130), (40, -60, 2130), (90, 104, 2290), (90, -104, 2290), (-60, 110, 2300), (-60, -110, 2300))], 8)); greffe(g, (212, 0, 2560), (1, 0, 0), (0, 0, 1), 300, 130, 111, 1., 30); piece('bassin', 'bassin', g)
    # ================= abdomen : trois étages de plaques sur la boîte de vitesses
    def etage(id, os_, z, w, hh, x, gr):
        g = {}
        for s in (1, -1):
            feuillete(g, [(-w * .5, -hh), (w * .42, -hh * .8), (w * .5, hh * .5), (w * .36, hh), (-w * .5, hh)] if s > 0 else [(w * .5, -hh), (-w * .42, -hh * .8), (-w * .5, hh * .5), (-w * .36, hh), (w * .5, hh)], 26, (x, s * (w * .5 + 9), z), unit((-1, s * .20, 0)), b=6, cran=(((-w * .3) * s, -hh * .5, (w * .3) * s, -hh * .5),))
            ajoute(g, 'boulon', *[vis((x - 27 + abs(q) * .20, s * (9 + q), z + hh * .55), unit((-1, s * .2, 0)), 7, creuse=True) for q in (w * .25, w * .72)]); ajoute(g, 'acier_robot', cv([(x + d, s * y, z + e) for d in (26, 70) for y in (30, w * .8) for e in (-hh * .5, hh * .5)], 6), cv([(xx, s * y, z + e) for xx, y in ((x + 60, w * .6), (x + 60, w * .9), (230, 200), (230, 240)) for e in (-26, 26)], 6)); ajoute(g, 'chrome', cyl((x + 50, s * w * .55, z - hh), (x + 50, s * w * .55, z - hh - 90), 14)); ajoute(g, 'acier_robot', cyl((x + 50, s * w * .55, z), (x + 50, s * w * .55, z - hh - 12), 22))
        ajoute(g, 'acier_robot', cv([(xx, y, z + e) for y in (-110, 110) for xx, e in ((250, -56), (250, 56), (330, -40), (330, 40))], 8)); ajoute(g, 'alu_robot', cv([(xx, y, z + e) for y in (-34, 34) for xx, e in ((320, -60), (320, 40), (392, -86), (400, -40), (370, 20))], 7)); ajoute(g, 'caoutchouc', cyl((286, 0, z - 56), (286, 0, z - 104), 78, 78, 48)); ajoute(g, 'boulon', *[vis((331, y, z), (1, 0, 0), 10) for y in (-78, 78)]); piece(id, os_, g)
    etage('abdo_bas', 'lombaire', 2790, 196, 74, -150, 1); etage('abdo_mil', 'dorsale', 2975, 214, 80, -186, 2); etage('abdo_haut', 'torse', 3170, 232, 86, -224, 3)
    verin('oblique', 'bassin*', (-60, 250, 2610), 'torse*', (-90, 330, 3330), 38, 'd', course=.56); verin('lombaire', 'bassin*', (230, 190, 2620), 'torse*', (300, 260, 3300), 40, 'd', course=.56)
    for i, (y, x) in enumerate(((120, 90), (170, 150), (150, 230))): souple(f'intestin{i}', 'bassin*', 'torse*', [(x, y, 2600), (x + 14, y + 40, 2780), (x + 30, y + 58, 3000), (x + 30, y + 20, 3240), (x + 40, y, 3380)], (17, 12, 14)[i], ('durite', 'tresse', 'durite')[i], cote='d')
    # ================= cage thoracique et dos
    g = {}
    for s in (1, -1):
        ajoute(g, 'acier_robot', cv([(x, s * y, z) for x, y, z in ((-560, 250, 3360), (-560, 330, 3380), (260, 250, 3300), (260, 340, 3310), (-540, 250, 3410), (-540, 330, 3430), (260, 250, 3370), (260, 340, 3390))], 9), cv([(x, s * y, z) for x, y, z in ((240, 230, 3300), (420, 230, 3330), (240, 350, 3310), (420, 340, 3340), (300, 260, 4040), (470, 250, 4030), (300, 360, 4020), (470, 350, 4010))], 10))
        ajoute(g, 'alu_robot', cv([(x, s * y, z) for x in (-40, 180) for y, z in ((300, 3700), (300, 3960), (420, 3740), (420, 3940))], 9)); greffe(g, (478, s * 300, 3690), (1, 0, 0), (0, 0, 1), 96, 560, 120 + s, 1.1, 34); ajoute(g, 'boulon', *[vis((-100 - 120 * i, s * 336, 3374 + 4 * i), unit((0, s, .1)), 9) for i in range(4)])
        for i in range(3): z = 3420 + 120 * i; ajoute(g, 'acier_robot', cv([(x, s * y, z + e) for x, y in ((270, 340), (270, 380), (60, 520), (90, 560), (-120, 560), (-120, 600)) for e in (-22, 22)], 6))
        faisceau(g, [(360, s * 200, 3400), (420, s * 170, 3560), (430, s * 190, 3800), (300, s * 240, 4010), (160, s * 330, 4040)], 6, 9, graine=20 + s); faisceau(g, [(-300, s * 200, 3400), (-420, s * 300, 3380), (-200, s * 420, 3420), (40, s * 460, 3560)], 5, 8, graine=30 + s)
        # évents latéraux du dos, entre le hayon et la clavicule
        feuillete(g, [(-150, -170), (130, -200), (170, 40), (120, 190), (-120, 190), (-170, 40)], 28, (560, s * 610, 3860), unit((1, s * .5, .15)), b=6, cran=((-130, -60, 140, -60),)); ouies(g, 'alu_robot', v3(560, s * 610, 3890) + unit((1, s * .5, .15)) * 28, unit((1, s * .5, .15)), (0, 0, 1), 170, 150, 7, 14, cadre='graphite')
    ajoute(g, 'acier_robot', cv([(x, y, z) for y in (-260, 260) for x, z in ((250, 3300), (420, 3330), (250, 3420), (430, 3440))], 9), cv([(x, y, z) for y in (-280, 280) for x, z in ((300, 3930), (470, 3930), (300, 4050), (460, 4040))], 9))
    # collerette : col incliné autour du cou
    ajoute(g, 'graphite', *[cv([(-4 + R * np.cos(t), R * 1.12 * np.sin(t), z) for t in (np.radians(q - 17), np.radians(q + 17)) for R, z in ((196, 3990), (222, 3990), (214, 4086), (232, 4080))], 4) for q in range(-160, 200, 40)]); ajoute(g, 'boulon', *[vis((-4 + 226 * np.cos(np.radians(q)), 226 * 1.12 * np.sin(np.radians(q)), 4040), (np.cos(np.radians(q)), np.sin(np.radians(q)), .1), 7) for q in range(-160, 200, 40)])
    piece('cage', 'torse', g)
    # ================= trapèzes et vérins de hayon
    g = {}
    for q, (x, y, z, w, hh) in enumerate(((-40, 205, 4070, 120, 74), (150, 230, 4060, 110, 80))): feuillete(g, [(-w, -hh), (w, -hh), (w * .82, hh), (-w * .7, hh)], 22, (x, y, z), unit((0, .62, .78)), b=5, cran=((-w * .8, -hh * .2, w * .8, -hh * .2),)); ajoute(g, 'boulon', *[vis(v3(x + e, y, z) + unit((0, .62, .78)) * 23 + v3(0, .3, -.24) * 60, unit((0, .62, .78)), 7, creuse=True) for e in (-w * .6, w * .6)]); ajoute(g, 'acier_robot', cv([(x + dx, y - 20 + dy, z - 26 + dz) for dx in (-50, 50) for dy in (-60, 0) for dz in (-60, 0)], 6))
    ajoute(g, 'chrome', cyl((60, 150, 4000), (60, 190, 4090), 13)); piece('trapeze', 'torse*', g, 'd')
    g = {}
    for z in (3330, 3560): ajoute(g, 'acier_robot', cv([(x, 230 + dy, z + dz) for x, dz in ((440, 40), (440, 110), (668, -20), (668, 30)) for dy in (-26, 26)], 6)); ajoute(g, 'chrome', cyl((470, 290, z + 60), (670, 290, z - 10), 11)); ajoute(g, 'acier_robot', cyl((440, 290, z + 70), (570, 290, z + 25), 19))
    piece('bras_hayon', 'torse*', g, 'd')
