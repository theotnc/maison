"""Bras-canon : l'avant-bras droit s'ouvre, la main se replie en arrière sous le capot, un canon à bobines sort sur ses glissières.

Tout est dessiné DÉPLOYÉ, dans un repère propre au canon : origine au poignet, z vers la bouche, y vers l'extérieur du bras, x vers le pouce (le dessus quand il vise).
Millimètres. MONTAGE dit comment chaque pièce est rangée puis sortie ; rien ne vole : tout coulisse ou tourne sur une pièce déjà en place.

    python construire.py travail/voiture.pkl dossier --nu --mods=arme        puis rendu/arme_blender.py la pose sur le robot du film."""
from peau import *
from organes_robot import *
import squelette as Q
W0, E0 = Q.pivot('main_d'), Q.pivot('avbras_d'); _z = unit(W0 - E0); _y = unit(v3(0, 1, 0) - _z * _z[1]); ECH_C = 1.16; BASE = np.c_[np.cross(_y, _z), _y, _z] * ECH_C      # colonnes : x, y, z du canon dans la pose de repos ; dessiné petit puis agrandi d'un bloc
def repos(p): return W0 + A(p, float) @ BASE.T
def pol(r, a, z): a = np.radians(a); return v3(r * np.cos(a), r * np.sin(a), z)      # a = 0 : le dessus ; 90 : l'extérieur
def tour(m, a): return rot(m, 'z', a)
RA, RB = 140., 108.; ZA0, ZA1 = -170., 330.; ZB1 = 690.; BOB = (338., 462., 586.); EB = 46.; ZP, RP_, LP = 764., 146., 172.; NP = 8      # tubes, bobines, pétales
AILES = (60., 180., 300.); PLAQUES = (0., 120., 240.)      # trois glissières entre trois plaques
CHARN = (162., 8.)      # charnière qui porte la main : (y, z)
CAPOT = (250., -820.); OUVRE = 37.      # charnière arrière du capot et son ouverture (degrés)
VE_A, VE_B, VE_X = (142., -300.), (226., -585.), 132.      # vérins du capot : pied sur l'avant-bras, tête sous le capot (y, z), écart (x)
CAP_AV, CAP_Y = 80., 26.      # le capot avance et se décolle avant de tourner


def poser(id, g):
    piece(id, 'avbras_d', {m: [(repos(x[0]), *x[1:2]) for x in (l if isinstance(l, list) else [l])] for m, l in g.items()})


def _annulaire(r0, r1, n, larg, prof):
    """Section d'un tube : couronne à n créneaux extérieurs."""
    s = circ(0, 0, r1, 96); return s.difference(unary_union([shapely.affinity.rotate(rect(r1 - prof, -larg / 2, r1 + 9, larg / 2, 0), 360 * i / n, origin=(0, 0)) for i in range(n)])).difference(circ(0, 0, r0, 72))


def construire():
    import shapely.affinity
    # ================= collier du poignet : il avance, tourne d'un sixième de tour et se verrouille
    g = {}; ajoute(g, 'acier_robot', ring([(147, -46), (147, 12), (176, 12), (190, 2), (190, -30), (182, -46)], 3, 96)); ajoute(g, 'alu_robot', extrude(_annulaire(150, 198, 18, 15, 9), 14, 2.4, o=(0, 0, -28)))
    ajoute(g, 'boulon', couronne((0, 0, 12), (0, 0, 1), 163, 18, 7)); ajoute(g, 'caoutchouc', ring([(141, -20), (141, -8), (149, -8), (149, -20)], 1.5, 96))
    for a in range(0, 360, 60): ajoute(g, 'bronze', tour(cv([(x, y, z) for x, z in ((186, -40), (186, 6), (207, -34), (207, -4)) for y in (-17, 17)], 4), a + 30)); ajoute(g, 'boulon', vis(pol(207, a + 30, -19), pol(1, a + 30, 0), 8, creuse=True))
    poser('arme_collier', g)
    # ================= fût : noyau nervuré, organes, trois plaques noires
    g = {}; ajoute(g, 'acier_robot', extrude(_annulaire(RB + 6, 132, 24, 13, 8), ZA1 - ZA0 - 60, 2.5, o=(0, 0, ZA0 + 30)))
    for z, e, r in ((ZA0, 34, RA), (20, 22, RA - 2), (168, 22, RA - 2), (ZA1 - 34, 34, RA + 6)): ajoute(g, 'alu_robot', ring([(RB + 5, z), (RB + 5, z + e), (r - 6, z + e), (r, z + e - 6), (r, z + 6), (r - 6, z)], 1.8, 96))
    ajoute(g, 'boulon', couronne((0, 0, ZA1), (0, 0, 1), 130, 18, 6.5, a0=10)); ajoute(g, 'laiton', *[tour(cyl((139, 0, z), (147, 0, z), 9, seg=6), 60 * k + 30) for z in (31, 179) for k in range(6)])
    for k, a in enumerate(PLAQUES):      # sous les ouvertures des plaques, la mécanique
        n = pol(1, a, 0); greffe(g, pol(130, a, 96), n, (0, 0, 1), 150, 116, 300 + k, 1.3, 13); greffe(g, pol(130, a, 244), n, (0, 0, 1), 150, 96, 310 + k, 1.3, 13); rigides(g, [pol(140, a + 38, -40), pol(146, a + 38, 60), pol(146, a + 38, 230), pol(140, a + 38, 292)], 3, 4.6, lat=pol(1, a + 128, 0), brides=(.3, .7))
    poser('arme_fut', g)
    for k, a in enumerate(PLAQUES):
        g = {}; an_ = np.linspace(-39, 39, 7); C = A([[pol(rr * (1.045 - .045 * abs(t / 39) ** 2), a + t, z) for t in an_] for rr, z in ((166, -96), (170, 0), (172, 120), (170, 236), (158, 318))]); S = Peau(C, 8, (0, 0, 110)); L, H = S.l, S.h
        blinde(g, S, S.forme([(-.62, 0), (-.30, .05), (.30, .05), (.62, 0), (1, .10), (1, .60), (.84, .74), (.84, .94), (.36, 1), (.16, .92), (-.16, .92), (-.36, 1), (-.84, .94), (-.84, .74), (-1, .60), (-1, .10)]), coupes=[coupe((-L, H * .33), (0, H * .27), 18, .5), coupe((0, H * .27), (L, H * .33)), coupe((-L, H * .70), (L, H * .70), -16, .5)],
               fen=[('ouies', S.forme([(-.66, .38), (-.14, .36), (-.14, .56), (-.66, .58)])), ('meca', S.forme([(.18, .38), (.70, .40), (.70, .60), (.18, .58)])), ('trappe', S.forme([(-.34, .76), (.34, .76), (.30, .87), (-.30, .87)]))], sur=[(S.forme([(-.18, .10), (.18, .10), (.14, .22), (-.14, .22)]), 8, 'bronze')], lisere=('alu_robot', rect(-L, H * .66, L, H * 2)), ep=10, z=4, graine=400 + k)
        poser(f'arme_plaque{k}', g)
    # ================= trois glissières : elles portent le fût, puis mordent dans la deuxième bobine
    PR = [(166, -120), (166, 330), (150, 344), (150, 470), (176, 470), (188, 452), (188, 380), (208, 350), (214, 300), (214, 60), (204, 20), (204, -90), (190, -120)]
    for k, a in enumerate(AILES):
        g = {}; tr = [rect(-6, 90 + 52 * j, 10, 90 + 52 * j + 30, 5) for j in range(4)]; P = poly([(x - 190, z) for x, z in PR], 3); f = lambda m: tour(place(m, (190, 0, 0), (0, 1, 0), (0, 0, 1)), a)
        M_ = lambda m: (lambda v: (np.c_[190 + v[:, 0], v[:, 2], v[:, 1]], m[1][:, ::-1]))(m[0]); f = lambda m: tour(M_(m), a)      # profil (rayon, z) extrudé dans l'épaisseur
        for s in (-1, 1): ajoute(g, 'blindage', f(extrude(P.difference(unary_union(tr)), 13, 2.6, o=(0, 0, 13 if s > 0 else -26))))
        ajoute(g, 'acier_robot', f(extrude(P.buffer(-7, join_style=2), 26, 0, o=(0, 0, -13)))); ajoute(g, 'chrome', tour(cyl((196, 0, -80), (196, 0, 20), 9), a)); ajoute(g, 'alu_robot', tour(cv([(r, y, z) for r, z in ((204, 72), (204, 296), (223, 86), (223, 280)) for y in (-15, 15)], 4), a)); ajoute(g, 'boulon', *[tour(vis((223, 0, z), (1, 0, 0), 6.5, creuse=True), a) for z in (102, 146, 190, 234, 264)], *[tour(vis((x, s * 26, z), (0, s, 0), 7, creuse=True), a) for s in (-1, 1) for x, z in ((192, 60), (200, 320), (168, 452), (190, -70))])
        ajoute(g, 'bronze', *[tour(cv([(r, s * y, z) for r, z in ((172, 398), (172, 440), (184, 404), (184, 434)) for y in (22, 33)], 3), a) for s in (-1, 1)]); poser(f'arme_glissiere{k}', g)
    g = {}      # hausse : le viseur se relève sur la plaque du dessus
    ajoute(g, 'acier_robot', cv([(x, y, z) for x, z in ((184, 60), (184, 200), (206, 74), (206, 186)) for y in (-26, 26)], 5)); ajoute(g, 'carrosse', cv([(x, y, z) for x, z in ((204, 66), (204, 190), (262, 90), (262, 214), (234, 60), (234, 216)) for y in (-30, 30)], 7)); ajoute(g, 'alu_robot', cyl((236, 0, 206), (236, 0, 232), 25, 22, 48), cyl((236, 0, 74), (236, 0, 50), 19, 16, 40)); ajoute(g, 'boulon', *[vis((232, s * 30, z), (0, s, 0), 7, creuse=True) for s in (-1, 1) for z in (104, 176)]); ajoute(g, 'laiton', cyl((258, 0, 130), (274, 0, 133), 11, seg=20)); poser('arme_viseur', g)
    g = {}; ajoute(g, 'plasma', turn([(0, 231), (17, 231), (12, 235.5), (0, 236.5)], .6, 40, o=(236, 0, 0))); poser('arme_oeilleton', g)
    # ================= culasse et tube : un cœur lumineux, un bobinage de cuivre, huit barres
    g = {}; ajoute(g, 'graphite', ring([(60, 150), (60, ZB1), (76, ZB1), (76, 150)], 1, 72)); ajoute(g, 'cuivre', spring((0, 0, 200), (0, 0, ZB1 - 8), 88, 8.2, 19, seg=10, n=40, dead=0)); ajoute(g, 'alu_robot', *[tour(cv([(r, y, z) for r, z in ((92, 160), (92, ZB1), (104, 170), (104, ZB1 - 6)) for y in (-9, 9)], 2.5), 45 * k + 22.5) for k in range(8)])
    for z in (150, 330, 640): ajoute(g, 'acier_robot', ring([(74, z), (74, z + 26), (RB - 3, z + 26), (RB, z + 23), (RB, z + 3), (RB - 3, z)], 1.4, 84))
    poser('arme_tube', g); g = {}
    ajoute(g, 'plasma', ring([(76.5, 205), (76.5, ZB1 - 10), (79, ZB1 - 10), (79, 205)], .3, 72)); poser('arme_coeur', g)
    # ================= trois bobines : carter à six blocs, cuivre, anneau lumineux
    for k, z in enumerate(BOB):
        g = {}; r = 164 - 5 * k; ajoute(g, 'acier_robot', ring([(RB + 3, z), (RB + 3, z + EB), (r - 14, z + EB), (r - 14, z)], 2, 84)); ajoute(g, 'cuivre', *[torus((0, 0, z + 12 + 7.4 * j), r - 13, 3.8, seg=96, s2=10) for j in range(4)])
        for j in range(6): t = 60 * j + 15 * k; ajoute(g, 'carrosse' if j % 2 else 'blindage', tour(cv([pol(rr, da, zz) for rr, da, zz in ((r - 18, -19, z - 3), (r - 18, 19, z - 3), (r - 18, -19, z + EB + 3), (r - 18, 19, z + EB + 3), (r + 2, -17, z + 5), (r + 2, 17, z + 5), (r + 2, -17, z + EB - 5), (r + 2, 17, z + EB - 5), (r + 6, 0, z + 6), (r + 6, 0, z + EB - 6))], 3.5), t)); ajoute(g, 'boulon', tour(vis((r + 4.5, 0, z + EB / 2), (1, 0, 0), 8, creuse=True), t), *[vis(pol(r - 8, t + d, z + EB + 2), (0, 0, 1), 4.6, creuse=True) for d in (-12, 12)])
        poser(f'arme_bobine{k}', g); g = {}; ajoute(g, 'plasma', ring([(RB + 10, z + EB - 1), (RB + 10, z + EB + 1.6), (RB + 17, z + EB + 1.6), (RB + 17, z + EB - 1)], .4, 96)); poser(f'arme_lueur{k}', g)
    # deux tiges chromées tirent les bobines l'une après l'autre
    g = {}
    for a in (30, 150, 270): ajoute(g, 'chrome', cyl(pol(131, a, 60), pol(131, a, 640), 8.5, seg=28)); ajoute(g, 'acier_robot', cyl(pol(131, a, 626), pol(131, a, 648), 13, seg=6))
    poser('arme_tirants', g)
    # ================= bouche : couronne, gorge, électrodes, huit pétales
    g = {}; ajoute(g, 'acier_robot', ring([(66, ZB1 - 4), (66, ZB1 + 30), (92, ZB1 + 66), (136, ZB1 + 66), (150, ZB1 + 54), (150, ZB1 + 18), (138, ZB1 - 4)], 3, 96)); ajoute(g, 'alu_robot', extrude(_annulaire(140, 158, 16, 15, 9), 15, 2.4, o=(0, 0, ZB1 + 20))); ajoute(g, 'boulon', couronne((0, 0, ZB1 + 66), (0, 0, 1), 112, 16, 6.5))
    ajoute(g, 'graphite', ring([(58, 470), (58, ZB1 + 22), (68, ZB1 + 32), (68, 470)], 1, 72)); ajoute(g, 'laiton', *[tour(cv([(r, y, z) for r, z in ((60, ZB1 - 40), (60, ZB1 + 34), (34, ZB1 + 22), (34, ZB1 - 6)) for y in (-5, 5)], 2), 60 * j) for j in range(6)])
    for j in range(NP): t = 360 / NP * j; ajoute(g, 'acier_robot', *[tour(cv([(r, s * y, z) for r, z in ((128, ZB1 + 50), (160, ZB1 + 50), (134, ZP + 12), (156, ZP + 12)) for y in (34, 44)], 2.5), t) for s in (-1, 1)])
    poser('arme_bouche', g); g = {}; ajoute(g, 'plasma', turn([(0, 560), (57, 560), (50, 572), (24, 584), (0, 588)], 1, 64)); ajoute(g, 'plasma', ring([(57.2, ZB1 - 26), (57.2, ZB1 - 20), (58.4, ZB1 - 20), (58.4, ZB1 - 26)], .1, 72)); poser('arme_ame', g)
    for j in range(NP):      # pétale dessiné droit devant sa charnière : l'ouverture est un angle
        g = {}; t = 360 / NP * j; f = lambda m: tour(M_p(m), t)
        def M_p(m): v = m[0]; return (np.c_[RP_ + v[:, 2], v[:, 0], ZP + v[:, 1]], m[1])      # polygone (largeur, longueur), épaisseur vers l'extérieur
        T_ = poly([(-44, 0), (44, 0), (55, 22), (55, 96), (40, 142), (22, LP), (-22, LP), (-40, 142), (-55, 96), (-55, 22)], 3); cr = unary_union([rect(-26 + 3 * i, 52 + 21 * i, 26 - 3 * i, 52 + 21 * i + 8, 3.5) for i in range(4)])
        ajoute(g, 'graphite', f(extrude(T_, 8, 2, o=(0, 0, -5)))); ajoute(g, 'carrosse', f(extrude(T_.buffer(-6, join_style=2).difference(cr), 9, 2.4, o=(0, 0, 2.5)))); ajoute(g, 'bronze', f(extrude(rect(-13, 140, 13, 158, 3), 14, 2, o=(0, 0, 2))))
        ajoute(g, 'alu_robot', *[f(extrude(poly([(s * 41, 24), (s * 49, 34), (s * 49, 94), (s * 35, 138), (s * 28, 138), (s * 41, 90)], 1), 13, 2, o=(0, 0, 1))) for s in (-1, 1)]); ajoute(g, 'graphite', f(extrude(poly([(-9, 30), (9, 30), (6, 150), (-6, 150)], 2), 12, 2.5, o=(0, 0, -15)))); ajoute(g, 'boulon', *[f(vis((s * 22, 34, 11), (0, 0, 1), 5.5, creuse=True)) for s in (-1, 1)])
        ajoute(g, 'chrome', f(cyl((-46, 2, 0), (46, 2, 0), 9.5, seg=28))); poser(f'arme_petale{j}', g)
    # ================= la main : rail sur l'avant-bras, charnière, bras coudé
    yc, zc = CHARN; g = {}; ajoute(g, 'alu_robot', *[cv([(x + dx, y, z) for dx in (-9, 9) for y in (yc - 26, yc - 4) for z in (-430, -10)], 3) for x in (-58, 58)]); ajoute(g, 'boulon', *[vis((x, yc - 4, z), (0, 1, 0), 5, creuse=True) for x in (-58, 58) for z in range(-410, -20, 52)]); poser('arme_rail', g)
    g = {}; ajoute(g, 'acier_robot', cyl((-104, yc, zc), (104, yc, zc), 15, seg=40), *[cv([(x + dx, y, z) for dx in (-11, 11) for y, z in ((yc - 24, zc - 70), (yc - 24, zc + 6), (yc + 14, zc + 14), (yc + 14, zc - 14), (yc - 4, zc - 78))], 4) for x in (-58, 58)]); ajoute(g, 'laiton', *[cyl((s * 100, yc, zc), (s * 112, yc, zc), 20, seg=6) for s in (-1, 1)]); poser('arme_charniere', g)
    g = {}; ajoute(g, 'blindage', *[cv([(s * 88 + dx, y, z) for dx in (-9, 9) for y, z in ((yc - 18, zc - 18), (yc + 18, zc - 14), (yc + 18, zc + 18), (104, 84), (64, 90), (60, 40), (yc - 22, zc + 16))], 4) for s in (-1, 1)]); poser('arme_bras_main', g)
    # ================= capot : ses charnières sur chandelles, ses deux bras, ses deux vérins
    cy_, cz_ = CAPOT; g = {}; ajoute(g, 'acier_robot', cyl((-150, cy_, cz_), (150, cy_, cz_), 17, seg=40)); ajoute(g, 'laiton', *[cyl((s * 146, cy_, cz_), (s * 160, cy_, cz_), 23, seg=6) for s in (-1, 1)])
    for s in (-1, 1): ajoute(g, 'blindage', cv([(s * 104 + dx, y, z) for dx in (-13, 13) for y, z in ((cy_ - 26, cz_ - 22), (cy_ + 24, cz_ - 14), (cy_ + 24, cz_ + 20), (150, cz_ + 250), (118, cz_ + 250), (118, cz_ + 60))], 5)); ajoute(g, 'boulon', *[vis((s * 117, y, z), (s, 0, 0), 9, creuse=True) for y, z in ((cy_ - 40, cz_ + 40), (170, cz_ + 150), (142, cz_ + 215))])
    poser('arme_chandelles', g); g = {}
    for s in (-1, 1): ajoute(g, 'acier_robot', cv([(s * 74 + dx, y, z) for dx in (-14, 14) for y, z in ((cy_ - 24, cz_ - 20), (cy_ + 24, cz_ - 20), (cy_ + 26, cz_ + 60), (cy_ + 22, cz_ + 560), (cy_ - 6, cz_ + 560), (cy_ - 26, cz_ + 60))], 5)); ajoute(g, 'alu_robot', *[cv([(s * 74 + dx, y, z) for dx in (-19, 19) for y in (cy_ - 2, cy_ + 34) for z in (z0, z0 + 44)], 4) for z0 in (cz_ + 200, cz_ + 420)]); ajoute(g, 'boulon', *[vis((s * 93, cy_ + 14, z0 + 22), (s, 0, 0), 9, creuse=True) for z0 in (cz_ + 200, cz_ + 420)])
    ajoute(g, 'bronze', *[cyl((-VE_X - 14, *VE_B), (-54, *VE_B), 12, seg=28), cyl((54, *VE_B), (VE_X + 14, *VE_B), 12, seg=28)]); poser('arme_bras_capot', g)
    for c, s in (('p', 1), ('m', -1)):      # dessinés debout sur leur axe z, à l'origine : la cinématique les couche
        g = {}; ajoute(g, 'graphite', turn([(0, 0), (19, 0), (21, 4), (21, 176), (17, 184), (0, 184)], 2, 40)); ajoute(g, 'alu_robot', *[ring([(18, z), (18, z + 12), (24, z + 12), (24, z)], 1.5, 40) for z in (10, 168)]); ajoute(g, 'laiton', cyl((-26, 0, 0), (26, 0, 0), 11, seg=24)); poser(f'arme_vcorps_{c}', g)
        g = {}; ajoute(g, 'chrome', turn([(0, 0), (9.5, 0), (9.5, 236), (0, 236)], 1, 28)); ajoute(g, 'acier_robot', sphere((0, 0, 0), 15, 24)); poser(f'arme_vtige_{c}', g)


# ================= cinématique : décalages par rapport à la pose déployée
def _u(t, a, b): x = min(max((t - a) / (b - a), 0.), 1.); return x * x * x * (x * (x * 6 - 15) + 10)
def _clac(t, a, b, depasse=.05):
    """Course d'une pièce qu'un moteur lance et qu'une butée arrête : elle dépasse un peu, revient et se verrouille."""
    x = min(max((t - a) / (b - a), 0.), 1.); return x ** 2 * (3 - 2 * x) + depasse * np.sin(np.pi * np.clip((t - b) / (.35 * (b - a) + .06), 0, 1)) * np.exp(-3 * max(0., t - b)) if t > 0 else 0.
def _tr(z, x=0., y=0.): M = np.eye(4); M[:3, 3] = (x, y, z); return M
def _rz(a): M = np.eye(4); M[:3, :3] = Q.rz(a); return M
def _rx(a, c): return Q.autour(Q.rx(a), c)
CAL = dict(poing=(0., .34), capot=(.10, .52), bascule=(.24, .86), recule=(.74, 1.02), ferme=(.98, 1.34), collier=(.70, .96), fut=(.86, 1.30), glissiere=(1.06, 1.50), bobine=(1.24, 1.66), tube=(1.18, 1.68), plaque=(1.40, 1.72), petale=(1.70, 2.06), viseur=(1.82, 2.10), charge=(2.0, 2.7))      # secondes depuis l'ordre
RENTRE = 700.      # course du fût ; derrière lui tout est emboîté
def _vers(a, b):
    """Matrice qui porte l'axe z local de a vers b."""
    z = unit(A(b, float) - A(a, float)); x = unit(np.cross([0., 1., 0.], z)) if abs(z[1]) < .98 else unit(np.cross([0., 0., 1.], z)); M = np.eye(4); M[:3, :3] = np.c_[x, np.cross(z, x), z]; M[:3, 3] = a; return M
def etat(t):
    """Matrices (repère du canon) de chaque pièce à l'instant t du dépliage, et réglages de la main, du capot et de la lumière. t décroissant : il se replie."""
    D = {}; c = lambda n, d=0.: (CAL[n][0] + d, CAL[n][1] + d); k = _clac(t, *c('collier')); D['collier'] = _tr(-90. * (1 - k)) @ _rz(60. * (1 - _u(t, CAL['collier'][1] - .05, CAL['collier'][1] + .22)))
    f = _clac(t, *c('fut'), .035); F = _tr(-RENTRE * (1 - f)); D['fut'] = F; b = _clac(t, *c('tube'), .03); fin = ZB1 - 420.      # tube rentré : la bouche fermée vient contre le fût
    D['tube'] = D['coeur'] = D['bouche'] = D['ame'] = F @ _tr(-(ZB1 - ZA1 - 146.) * (1 - b))
    for j, z in enumerate(BOB): x = _clac(t, *c('bobine', .07 * (2 - j)), .03); D[f'bobine{j}'] = D[f'lueur{j}'] = F @ _tr(-(z - ZA1 - 4. - 47. * j) * (1 - x)) @ _rz((1 - _u(t, CAL['bobine'][1] + .07 * (2 - j) - .10, CAL['bobine'][1] + .07 * (2 - j) + .16)) * (30. if j % 2 else -30.))
    D['tirants'] = F @ _tr(-(BOB[2] - ZA1 - 98.) * (1 - _clac(t, *c('bobine'), .03)))
    for j, a in enumerate(PLAQUES): x = _clac(t, *c('plaque', .08 * j), .12); D[f'plaque{j}'] = F @ _tr(-26. * (1 - x), *(pol(1, a, 0)[:2] * (-14. * (1 - x))))
    for j, a in enumerate(AILES): x = _clac(t, *c('glissiere', .09 * j), .03); y = _clac(t, CAL['glissiere'][1] + .09 * j, CAL['glissiere'][1] + .09 * j + .14, .3); D[f'glissiere{j}'] = _tr(-640. * (1 - x), *(pol(1, a, 0)[:2] * 12. * (1 - y)))
    for j in range(NP):
        a = 360 / NP * j; x = _clac(t, *c('petale', .028 * ((3 * j) % NP)), .10); n = pol(1, a, 0); ang = -31. + 40. * x; T = pol(1, a + 90, 0); K = A([[0, -T[2], T[1]], [T[2], 0, -T[0]], [-T[1], T[0], 0]]); q = np.radians(ang); R = np.eye(3) + np.sin(q) * K + (1 - np.cos(q)) * K @ K; D[f'petale{j}'] = D['bouche'] @ Q.autour(R, pol(RP_, a, ZP))
    v = _clac(t, *c('viseur'), .08); D['viseur'] = D['oeilleton'] = F @ _tr(0, -58. * (1 - v)); D['rail'] = np.eye(4)
    B = 180. * _clac(t, *c('bascule'), .02); r = 215. * _u(t, *c('recule')); e = -18. * _u(t, *c('recule')); D['charniere'] = _tr(-r, 0, e); D['bras_main'] = _tr(-r, 0, e) @ _rx(-B, (0, CHARN[0], CHARN[1]))
    a0 = _u(t, CAL['capot'][0], CAL['capot'][0] + .24); o = _u(t, CAL['capot'][0] + .10, CAL['capot'][1]) - .57 * _clac(t, *c('ferme'), .03) * (t > CAL['ferme'][0]); capot = _tr(CAP_AV * a0, 0, CAP_Y * a0) @ _rx(-OUVRE * o, (0, *CAPOT)); D['chandelles'] = _tr(CAP_AV * a0, 0, CAP_Y * a0); D['bras_capot'] = capot
    for s, n in ((1, 'p'), (-1, 'm')): p = v3(s * VE_X, *VE_A); q = (capot @ np.r_[s * VE_X, VE_B, 1])[:3]; D['vcorps_' + n] = _vers(p, q); D['vtige_' + n] = _vers(q, p)
    return D, dict(poing=_u(t, *c('poing')), main=D['bras_main'], reduit=.45 * _u(t, CAL['bascule'][0] + .22, CAL['recule'][1]) + .55 * _u(t, CAL['ferme'][0] - .06, CAL['ferme'][1] - .08), capot=capot, bascule=B / 180., charge=_u(t, *c('charge')), visible=t > .02)
if __name__ == '__main__': construire(); print(len(G), 'pièces')
