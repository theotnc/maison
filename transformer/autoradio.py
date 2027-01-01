"""L'autoradio abandonné sur la route : l'appareil cassette de la Jeep (178 × 56 × 186 mm), arraché de sa façade, faisceau pendant. En fait, un tout petit robot (33 cm) qui se cache.

Repère propre, en millimètres : façade vers -X, posé sur z = 0, centré en y ; droite du robot vers +Y. rendu/arme_blender.py le pose sur la route et allume son écran.
Tout est dessiné FERMÉ. L'appareil est découpé selon ses joints : chaque pièce du robot est un morceau de l'autoradio, l'intérieur est creusé puis rempli de mécanique.
    façade et avant du boîtier -> torse          flancs -> bras          arrière -> jambes et pieds          trappe du dessus -> col ; la tête dort dessous
etat(t) donne la place de chaque pièce : t = 0, il avale sa cassette ; tout coulisse ou tourne sur une pièce voisine.

    python construire.py travail/voiture.pkl dossier --nu --mods=arme,autoradio"""
import os, sys
from meca import *
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'jeep', 'generateur'))
B_, H_, P_ = 89., 56., 186.      # demi-largeur, hauteur, profondeur
# ================= découpe : boîtes (x0, x1, y0, y1[, z0, z1]) gardées, puis boîtes retirées
TRAPPE = {c: (12.6, 49.4, *y, 51., 90.) for c, y in (('d', (.3, 31.8)), ('g', (-31.8, -.3)))}; JUPE = (53.2, 88.8, -50., 50., 50.9, 90.)
def _cote(c, *B): return [b if c == 'd' else (b[0], b[1], -b[3], -b[2], *b[4:]) for b in B]
MORCEAUX = {'thorax': ([(-40, 2.5, -65.8, 71.8), (2.5, 52.6, -63.2, 63.2)], list(TRAPPE.values())), 'aile_d': ([(-40, 2.5, 72.2, 120)], []), 'aile_g': ([(-40, 2.5, -120, -66.2)], []), 'bassin': ([JUPE], []), 'volet_d': ([TRAPPE['d']], []), 'volet_g': ([TRAPPE['g']], [])}
for _c in 'dg': MORCEAUX |= {f'bras_{_c}': (_cote(_c, (2.7, 49.7, 63.8, 120)), []), f'avbras_{_c}': (_cote(_c, (50.1, 190, 63.8, 120)), [('biais', _c, 1)]), f'tibia_{_c}': (_cote(_c, (53.2, 260, .3, 63.2), (100, 260, 63.2, 120)), [JUPE, ('biais', _c, -1)])}
def _biais(c, k):
    """Joint en biais, vu de dessus : l'avant-bras finit en pointe vers l'extérieur, le haut du pied est en pente. k = 1 : côté pied ; -1 : côté avant-bras (au-delà du flanc de la jambe)."""
    f = lambda y, d: (118. + .95 * (y - 63.) + d, y); p = [f(63.25, .25), f(130, .25), (330, 130), (330, 63.25)] if k > 0 else [f(63.25, -.25), f(130, -.25), (30, 130), (30, 63.25)]; return cv([(x, y if c == 'd' else -y, z) for x, y in p for z in (-30., 120.)], 0)
def _creux():
    """Ce que l'on retire de la tôle pour loger la mécanique."""
    b = [(12.2, -32.6, 5.5, 48.9, 32.6, 51.2), (3, -41.5, -5, 11.7, 41.5, 48), (6, -56, -5, 49, 56, 5), (49.4, -57, 6, 60, 57, 50)]      # tête, plaque du ventre, dessous, dos
    for s in (1, -1):
        b += [[(x, s * y, z) for x in (50, 200) for y, z in ((52, 1), (70, 1), (70, 13.5), (63.4, 13.5), (52, 1.4))], [(x, s * y, z) for x in (50, 200) for y, z in ((-2, 1), (9, 1), (-2, 11))], [(x, s * y, z) for x in (100, 200) for y, z in ((70, -3), (95, -3), (95, 24))], [(x, s * y, z) for x in (48, 130) for y, z in ((72, -3), (95, -3), (95, 15))]]
        for x0, y0, z0, x1, y1, z1 in ((2, 63, -5, 50, 85.6, 46), (50, 63, -5, 71, 85.6, 42), (72, 66.5, -5, 128, 85.2, 9), (94, 66.5, 12, 140, 85.2, 44), (52, 14.5, 12.5, 184.4, 47.5, 50.9), (52, -1, 1e-3 - 5, 114, 14.5, 50.9), (64, 10, -5, 124, 55, 8.5), (53, 16, -5, 64.2, 46, 8), (126, 3, -5, 190, 87.4, 15), (118, -1, 12, 178, 3, 46), (68, 60.2, 11, 116, 70, 46), (184, 15.5, 7, 200, 46.5, 49)): b.append((x0, min(s * y0, s * y1), z0, x1, max(s * y0, s * y1), z1))
    return b


def partager(g):
    """Range chaque maillage de l'appareil fermé dans la pièce à laquelle il appartient ; ceux qui passent sur un joint sont coupés."""
    R = {k: {} for k in MORCEAUX}; B = lambda b: _biais(*b[1:]) if b[0] == 'biais' else cv([(x, y, z) for x in b[:2] for y in b[2:4] for z in (b[4:] or (-30., 120.))], 0); U = {}
    for k, (gardes, otes) in MORCEAUX.items():
        m = B(gardes[0])
        for b in gardes[1:]: m = boolean(m, B(b), '+')
        for b in otes: m = boolean(m, B(b), '-')
        U[k] = m
    for mat, L in g.items():
        for m in L:
            a, b = m[0].min(0), m[0].max(0); dedans = lambda q: all(q[2 * i] <= a[i] and b[i] <= q[2 * i + 1] for i in range(len(q) // 2)); hors = lambda q: (b[0] < 100 or a[0] > 190 or (b[1] < 63 and a[1] > -63)) if q[0] == 'biais' else any(b[i] <= q[2 * i] or a[i] >= q[2 * i + 1] for i in range(len(q) // 2))
            for k, (gardes, otes) in MORCEAUX.items():
                if all(hors(q) for q in gardes): continue
                if any(dedans(q) for q in gardes) and all(hors(q) for q in otes): ajoute(R[k], mat, m); break
                try: x = boolean(m, U[k], '&')
                except Exception: ajoute(R['bras_d' if a[1] > 0 else 'bras_g'], mat, m); break      # patte tordue : elle reste vissée à son flanc
                if len(x[1]): ajoute(R[k], mat, x)
    return R


K_ = 6.
def petit(g, f, o, n, up):
    """Dessine avec les briques du grand robot, six fois trop grand, puis réduit et pose."""
    h = {}; f(h)
    for m, L in h.items(): ajoute(g, m, *[place((x[0] / K_, x[1]), o, n, up) for x in L])
def meca_(g, o, n, up, w, h, graine, dens=1., ep=3.5): petit(g, lambda q: greffe(q, (0, 0, 0), (0, 0, 1), (0, 1, 0), w * K_, h * K_, graine, dens, ep * K_), o, n, up)
def tambour(g, c, r, L, clair='alu_robot', sombre='acier_robot', axe=(0, 1, 0)):
    """Petite articulation : tambour strié, joues, écrou de laiton."""
    P = lambda m: place(m, c, axe); h = L / 2; ajoute(g, sombre, P(turn([(0, -h + 1.5), (r * .92, -h + 1.5), (r, -h + 3), (r, h - 3), (r * .92, h - 1.5), (0, h - 1.5)], .5, 40)))
    ajoute(g, clair, *[P(ring([(r * .40, s * (h - 2)), (r * .40, s * h), (r * .80, s * h), (r * .80, s * (h - 2))][::s], .4, 40)) for s in (1, -1)], *[P(rot(cv([(x, y, z) for x in (r * .9, r * 1.04) for y in (-.7, .7) for z in (-h + 4, h - 4)], .2), 'z', 30 * k)) for k in range(12)]); ajoute(g, 'laiton', *[P(cyl((0, 0, s * (h - 3)), (0, 0, s * (h + .6)), r * .30, seg=6)) for s in (1, -1)])
def bloc(x0, x1, y0, y1, z0, z1, b=1.2): return cv([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], b)


# ================= articulations, appareil fermé (x, y, z) ; y pour le côté droit
EPAULE, COUDE = A([34., 76., 20.]), A([58., 76., 26.]); HANCHE, GENOU, ORTEIL = A([104., 31., 28.]), A([68., 31., 28.]), A([180., 31., 6.]); PIVOT = A([52., 0., 6.]); COURSE = 104.; CUISSE = 68.; VOLET = (32.3, 56.2)
AX = (1, 0, 0)


def membres(g):
    """Mécanique intérieure du côté droit ; la gauche est son image."""
    d = {}
    # ---- bras : tambour d'épaule, âme, vérin ; la tôle fait l'épaulière
    h = d.setdefault('bras', {}); tambour(h, EPAULE, 12.5, 20); ajoute(h, 'acier_robot', cv([(x, y, z) for x, z in ((30, 12), (30, 28), (58, 18), (58, 34)) for y in (69, 83)], 2)); tambour(h, COUDE, 9.2, 19, 'chrome'); ajoute(h, 'carrosse', bloc(40, 50, 67.5, 84.5, 10.5, 16, 1.4)); ajoute(h, 'chrome', cyl((26, 72, 36), (56, 72, 38), 2.3, seg=18)); ajoute(h, 'cuivre', tube([(24, 80, 32), (36, 82, 42), (50, 80, 40), (60, 79, 34)], 1.3, 8, smo=6)); ajoute(h, 'graphite', bloc(6, 46, 66, 84, 42, 46.4, 1)); ajoute(h, 'boulon', *[vis((x, 78, 42), (0, 0, -1), 2.2, creuse=True) for x in (12, 42)])
    # ---- avant-bras : plaque noire sur le devant, deux tiges, bague du poignet
    h = d.setdefault('avbras', {}); ajoute(h, 'graphite', bloc(72.5, 127.5, 67, 84.8, 7.4, 9.4, .4)); ajoute(h, 'carrosse', cv([(x, y, z) for x, y0, y1 in ((76, 71, 81), (82, 68.6, 83.4), (112, 69.4, 82.6), (121, 72.5, 79.5)) for y, z in ((y0, 6.5), (y1, 6.5), (y0 + 2.2, 1.7), (y1 - 2.2, 1.7))], .8)); ajoute(h, 'alu_robot', *[bloc(84 + 9 * k, 88 + 9 * k, 73, 79, .9, 3, .5) for k in range(3)]); ajoute(h, 'chrome', *[cyl((74, y, 5), (126, y, 5), 1.3, seg=14) for y in (67.9, 84.1)]); ajoute(h, 'boulon', *[vis((x, 76, 6.5), (0, 0, -1), 2.2, creuse=True) for x in (74.5, 124.5)])
    ajoute(h, 'acier_robot', bloc(127.5, 131.6, 66.6, 85.1, 9.5, 12.2, .5), bloc(127.5, 131.6, 66.6, 85.1, 43.6, 46, .5)); ajoute(h, 'bronze', bloc(128.5, 131.9, 70, 82, 3, 8.5, .8)); ajoute(h, 'graphite', bloc(51, 71, 84, 85.8, 12, 41, .4))
    # ---- main : paume, trois doigts à deux phalanges, pouce
    h = d.setdefault('main', {}); ajoute(h, 'acier_robot', bloc(97, 115, 69.5, 82.5, 15, 41, 1.8)); ajoute(h, 'carrosse', bloc(101, 114, 81.5, 84.6, 17, 39, 1.))
    for z in (19.2, 28, 36.8): ajoute(h, 'alu_robot', cv([(x, y, z + dz) for x, y in ((114, 73.5), (114, 82), (123, 72), (123, 79.5)) for dz in (-3.4, 3.4)], 1.)); ajoute(h, 'graphite', cv([(x, y, z + dz) for x, y in ((122.5, 71.5), (122.5, 78.8), (131, 68.2), (131, 72.6)) for dz in (-2.9, 2.9)], 1.)); ajoute(h, 'chrome', cyl((114.5, 77.5, z - 3.8), (114.5, 77.5, z + 3.8), 2.4, seg=14), cyl((123, 75.5, z - 3.5), (123, 75.5, z + 3.5), 2.1, seg=14))
    ajoute(h, 'alu_robot', cv([(x, y, z) for x, z in ((104, 16), (112, 16), (118, 12.6), (121, 14.6)) for y in (70.5, 76)], 1.))
    # ---- cuisse : deux tambours, âme, plaque noire, deux vérins
    h = d.setdefault('cuisse', {}); G2 = GENOU + [COURSE, 0, 0]; tambour(h, HANCHE, 12.2, 28); tambour(h, G2, 12.2, 28, 'chrome'); ajoute(h, 'acier_robot', bloc(108, 168, 22.5, 39.5, 19, 39, 2)); ajoute(h, 'carrosse', cv([(x, y, z) for x, y0, y1 in ((116, 21, 41), (122, 17.6, 44.4), (152, 18.6, 43.4), (161, 23, 39)) for y, z in ((y0, 19), (y1, 19), (y0 + 2.5, 13.2), (y1 - 2.5, 13.2))], 1.)); ajoute(h, 'alu_robot', *[bloc(126 + 9 * k, 130 + 9 * k, 25, 37, 12.6, 15, .5) for k in range(3)])
    for y in (19.4, 42.6): ajoute(h, 'graphite', cyl((114, y, 31), (138, y, 31), 3.1, seg=18)); ajoute(h, 'chrome', cyl((136, y, 31), (164, y, 31), 1.9, seg=16))
    meca_(h, (138, 31, 39), (0, 0, 1), (1, 0, 0), 15, 50, 21, 1.3, 4.5)
    # ---- jambe : genouillère, tibia noir à trois côtes, tiges, mécanique à l'intérieur de la cheville
    h = d.setdefault('tibia', {}); ajoute(h, 'alu_robot', cv([(x, y, z) for x, y0, y1, z in ((54, 21, 41, 7.5), (54, 23, 39, 3), (63.5, 17, 45, 7.5), (62, 20, 42, 1.7), (57, 22, 40, 1.7))  for y in (y0, y1)], .8)); ajoute(h, 'bronze', cyl((59, 31, 4), (59, 31, .9), 4.2, seg=6))
    ajoute(h, 'graphite', bloc(64.6, 123.6, 10.5, 54.5, 7, 9, .4)); ajoute(h, 'carrosse', cv([(x, y, z) for x, y0, y1 in ((67, 20, 42), (75, 14.5, 48), (106, 16.5, 46.5), (121, 23, 41)) for y, z in ((y0, 7.5), (y1, 7.5), (y0 + 3, 1.7), (y1 - 3, 1.7))], 1.)); ajoute(h, 'alu_robot', *[bloc(80 + 11 * k, 85 + 11 * k, 23 + k, 40 - k, .9, 3.4, .6) for k in range(3)]); ajoute(h, 'chrome', *[cyl((66, y, 5), (122, y, 5), 1.5, seg=14) for y in (12.4, 52.4)]); ajoute(h, 'boulon', *[vis((x, y, 6.9), (0, 0, -1), 2.1, creuse=True) for x in (69, 119) for y in (14, 50.5)], vis((62, 63.2, 28), (0, 1, 0), 6, creuse=True))
    meca_(h, (148, 2.8, 29), (0, -1, 0), (1, 0, 0), 32, 56, 33, 1.5, 2.2); ajoute(h, 'graphite', bloc(127, 183, 4, 84, 14.6, 16, .3))
    ajoute(h, 'carrosse', cv([(x, y, z) for x, y0, y1, z in ((129, 20, 42, 14.6), (136, 11, 51, 14.6), (178, 7, 57, 14.6), (133, 23, 39, 9.4), (140, 16, 46, 8.9), (174, 12, 52, 8.9)) for y in (y0, y1)], 1.), cv([(x, y, z) for x, y0, y1, z in ((146, 64, 74, 14.6), (178, 64, 80, 14.6), (150, 66, 72, 9.4), (174, 66, 76, 9.4)) for y in (y0, y1)], 1.)); ajoute(h, 'alu_robot', *[bloc(144 + 9 * k, 148.5 + 9 * k, 22 - k, 40 + k, 8.3, 10, .5) for k in range(3)]); ajoute(h, 'chrome', *[cyl((128, y, 11.5), (180, y, 11.5), 1.7, seg=14) for y in (6.6, 60.4)])
    # flanc de la jambe, caché par le bras quand l'appareil est fermé
    ajoute(h, 'graphite', bloc(68.4, 115.6, 59, 60.6, 11.4, 45.6, .3)); ajoute(h, 'carrosse', cv([(x, y, z) for x, z0, z1 in ((80, 18, 38), (86, 14.5, 42), (106, 14.5, 42), (113, 19, 37)) for y, k in ((60.4, 0), (62.9, 2)) for z in (z0 + k, z1 - k)], .6)); ajoute(h, 'alu_robot', *[bloc(88 + 7 * k, 91.5 + 7 * k, 62, 63.4, 19, 37, .4) for k in range(3)]); ajoute(h, 'boulon', *[vis((x, 60.6, z), (0, 1, 0), 2., creuse=True) for x in (72, 112) for z in (14.5, 42.5)])
    # ---- pied : trois griffes et un ergot extérieur, sur une charnière ; l'envers, caché dans l'appareil, sera le dessus
    h = d.setdefault('orteil', {}); ajoute(h, 'acier_robot', bloc(140, 181, 5, 61, 2.6, 6.2, .8), bloc(150, 181, 66, 86, 2.6, 6.2, .8), bloc(168, 181, 60, 67, 3, 6, .5)); ajoute(h, 'chrome', cyl((180, 4, 6), (180, 86.6, 6), 2.3, seg=18))
    for y0, y1, x0 in ((5.5, 22.5, 131), (24.5, 41.5, 128), (43.5, 60.5, 131), (66.5, 85.5, 140)): ym = (y0 + y1) / 2; ajoute(h, 'carrosse', cv([(x0 + 5, y0 + 4, 1.8), (x0 + 5, y1 - 4, 1.8), (x0, ym - 3, 3), (x0, ym + 3, 3), (x0 + 18, y0, 2.2), (x0 + 18, y1, 2.2), (x0 + 8, y0 + 3, 7), (x0 + 8, y1 - 3, 7), (x0 + 24, y0 + 1, 8.2), (x0 + 24, y1 - 1, 8.2), (x0 + 24, y0, 2.2), (x0 + 24, y1, 2.2)], .9)); ajoute(h, 'alu_robot', bloc(x0 + 26, 174, y0 + 3, y1 - 3, 5.8, 7.6, .5)); ajoute(h, 'boulon', vis((169, ym, 7.4), (0, 0, 1), 2., creuse=True))
    for k, h in d.items():
        for c in 'dg':
            q = g.setdefault(f'{k}_{c}', {})
            for m, L in h.items(): ajoute(q, m, *[x if c == 'd' else mirror(x) for x in L])


def interieur(g):
    """Torse, bassin, tête."""
    # ---- torse : dessous et dos, visibles une fois debout ; fond du logement de la tête ; rails du bassin
    h = g['thorax']; ajoute(h, 'graphite', bloc(6.2, 48.8, -55.8, 55.8, 4, 6, .3), bloc(48.6, 50.4, -56.8, 56.8, 6.2, 49.8, .3)); [meca_(h, (28, s * 37, 5), (0, 0, -1), (1, 0, 0), 34, 38, 41 + s, 1.5, 3.2) for s in (1, -1)]; ajoute(h, 'chrome', *[bloc(4, 52, s * 18 - 1.8, s * 18 + 1.8, 1.8, 5, .5) for s in (1, -1)])
    ajoute(h, 'graphite', *[place(ring([(4, 0), (4, 1.2), (13, 3.4), (15.5, 3.4), (15.5, 0)], .4, 48), (50, s * 34, 28), AX) for s in (1, -1)]); ajoute(h, 'chrome', *[place(ring([(15.6, 0), (15.6, 2.6), (17.4, 2.6), (17.4, 0)], .4, 48), (50, s * 34, 28), AX) for s in (1, -1)]); ajoute(h, 'laiton', *[place(turn([(0, 0), (4.2, 0), (3.2, 2.6), (0, 3.4)], .4, 28), (50, s * 34, 28), AX) for s in (1, -1)]); meca_(h, (50.2, 0, 28), AX, (0, 0, 1), 26, 42, 47, 1.5, 2.); ajoute(h, 'boulon', *[vis((50.2, s * y, z), AX, 2., creuse=True) for s in (1, -1) for y in (17, 53) for z in (9.5, 46.5)])
    h = g.setdefault('ventre', {}); ajoute(h, 'acier_robot', cv([(x, y, z) for x in (6.5, 11) for y, z in ((-40, 46), (40, 46), (-40, 36), (40, 36), (-25, 7), (25, 7))], 1)); ajoute(h, 'carrosse', cv([(x, y, z) for x, k in ((7, 0), (4, 2)) for y, z in ((-27 + k, 34 - k), (27 - k, 34 - k), (-17 + k, 9 + k), (17 - k, 9 + k))], .8)); ajoute(h, 'chrome', *[cyl((5, s * 30.5, 37), (5, s * 20.5, 10), 1.5, seg=14) for s in (1, -1)]); ajoute(h, 'alu_robot', *[bloc(3.4, 5, -13 + k, 13 - k, 14 + 6 * k, 17 + 6 * k, .4) for k in range(3)], bloc(4, 7, -34, 34, 37.5, 44, .8))
    h = g.setdefault('chariot', {}); ajoute(h, 'acier_robot', bloc(45, 51, -19.5, 19.5, 2.2, 6.4, .6)); ajoute(h, 'chrome', cyl((52, -14, 6), (52, 14, 6), 3.2, seg=20)); ajoute(h, 'laiton', *[cyl((52, s * 13, 6), (52, s * 16, 6), 4, seg=6) for s in (1, -1)])
    h = g['bassin']; ajoute(h, 'acier_robot', bloc(54, 99, -10.5, 10.5, 12, 50, 1.8), bloc(55, 88, -13, 13, 49.4, 51.4, .4)); tambour(h, HANCHE * [1, 0, 1], 13, 28, 'chrome'); ajoute(h, 'acier_robot', cyl((104, -18, 28), (104, 18, 28), 5, seg=24)); ajoute(h, 'carrosse', cv([(x, y, z) for x, y0 in ((60, 12.4), (84, 11), (100, 6)) for y, z in ((-y0, 12.5), (y0, 12.5), (-y0 + 2, 6.4), (y0 - 2, 6.4))], .9)); ajoute(h, 'bronze', bloc(66, 80, -5, 5, 5.2, 8, .7)); ajoute(h, 'cuivre', *[tube([(56, s * 12, 30), (70, s * 13.6, 36), (88, s * 13, 34), (98, s * 11.5, 40)], 1.3, 8, smo=6) for s in (1, -1)])
    for s, c in ((1, 'd'), (-1, 'g')): h = g[f'volet_{c}']; ajoute(h, 'graphite', bloc(14, 48, min(s * 2, s * 30), max(s * 2, s * 30), 49.6, 51.4, .4)); ajoute(h, 'alu_robot', bloc(18, 44, min(s * 7, s * 25), max(s * 7, s * 25), 48.6, 50, .4)); ajoute(h, 'chrome', cyl((14, s * 31.2, 53.4), (48, s * 31.2, 53.4), 1.3, seg=14)); ajoute(h, 'boulon', *[vis((x, s * 16, 48.7), (0, 0, -1), 1.9, creuse=True) for x in (21, 41)])
    # ---- cou et tête : casque noir, arceau et écouteurs, deux yeux ronds, grille de haut-parleur pour bouche
    h = g.setdefault('cou', {}); ajoute(h, 'chrome', cyl((31, 0, 7), (31, 0, 44), 5.2, seg=28)); ajoute(h, 'graphite', *[ring([(5, z), (5, z + 2), (8.4, z + 2), (8.4, z)], .5, 32, o=(31, 0, 0)) for z in (8, 12, 16, 20, 24, 28)]); ajoute(h, 'cuivre', *[tube([(24, s * 7, 8), (23, s * 9, 20), (25, s * 8, 34)], 1.1, 8, smo=6) for s in (1, -1)])
    h = g.setdefault('tete', {}); ajoute(h, 'carrosse', sous(cv([(x, s * y, z) for s in (-1, 1) for x, y, z in ((19, 15, 12), (19, 18.5, 20), (17.5, 18.5, 38), (21, 15, 45.5), (34, 14, 47), (44, 12, 42), (46, 16, 30), (44, 15, 14), (30, 19.4, 24), (30, 18, 38))], 1.6), bloc(8, 20.5, -17, 17, 12.5, 38, 0)))      # casque, visage en creux
    ajoute(h, 'graphite', bloc(19.5, 22, -17, 17, 13, 37.5, .4)); ajoute(h, 'alu_robot', cv([(x, s * y, z) for s in (-1, 1) for x, y, z in ((19.6, 11.5, 11.5), (19.6, 14.5, 21), (15.4, 9, 12.5), (15.8, 12.5, 20.5), (18, 4, 9.5))], .9)); ajoute(h, 'graphite', *[bloc(14.9, 17, -7 + .6 * k, 7 - .6 * k, 18.3 - 2.2 * k, 19.3 - 2.2 * k, .2) for k in range(3)])
    ajoute(h, 'alu_robot', cv([(x, y, z) for x, y, z in ((14.6, -3.4, 40), (14.6, 3.4, 40), (16, -2.4, 33), (16, 2.4, 33), (19, -5, 46.5), (19, 5, 46.5), (21, -5, 36), (21, 5, 36), (30, -3.6, 49), (30, 3.6, 49), (40, -3, 46.4), (40, 3, 46.4))], .8), cv([(x, y, z) for x, y, z in ((16.2, -17, 39.5), (16.2, 17, 39.5), (20, -18.5, 39), (20, 18.5, 39), (15.6, -14, 36.6), (15.6, 14, 36.6), (20, -18, 36), (20, 18, 36))], .5))
    for s in (1, -1): c = v3(18.6, s * 8.4, 27.6); ajoute(h, 'acier_robot', place(ring([(4.6, -1), (4.6, 1.8), (5.2, 2.4), (6.9, 1.6), (6.9, -1)], .3, 44), c, (-1, 0, 0))); ajoute(h, 'graphite', place(turn([(0, 0), (4.8, 0), (4.8, .5), (0, .5)], .1, 40), c, (-1, 0, 0))); ajoute(g.setdefault('yeux', {}), 'radio_oeil', place(ring([(1.5, .5), (1.5, 1.3), (3.7, 1.1), (4., .5)], .15, 40), c, (-1, 0, 0)), place(turn([(0, .5), (.9, .5), (.8, 1.2), (0, 1.3)], .1, 20), c, (-1, 0, 0))); ajoute(h, 'carrosse', cv([(x, s * y, z) for x, y, z in ((19, .8, 31), (19, 17.6, 35.5), (19, .8, 38), (19, 17.6, 38.5), (12.6, 1.6, 31.2), (13.4, 15, 35.2), (13.6, 1.6, 34), (14.4, 15, 37.6))], .5))
    for s in (1, -1):
        P = lambda m: place(m, (32, s * 18, 27), (0, s, 0), (0, 0, 1)); ajoute(h, 'plastique_noir', P(ring([(0.01, 0), (0.01, 7), (7.6, 7), (10.6, 4.6), (10.6, 0)], 1., 48))); ajoute(h, 'chrome', P(ring([(7.7, 6.2), (7.7, 9), (9.4, 8.2), (9.4, 6)], .4, 48))); ajoute(h, 'alu_robot', P(ring([(3.2, 6.6), (3.2, 9.6), (4.6, 9.6), (4.6, 6.6)], .3, 36)), *[P(rot(bloc(4.4, 7.8, -.55, .55, 6.8, 8.4, .2), 'z', 45 * k)) for k in range(8)]); ajoute(h, 'laiton', P(cyl((0, 0, 6), (0, 0, 10.4), 2.4, seg=6)))
    a = np.radians(np.linspace(0, 180, 25)); ajoute(h, 'acier_robot', tube([(33, 22.4 * np.cos(t), 30 + 18.2 * np.sin(t)) for t in a], 1.9, 10)); ajoute(h, 'caoutchouc', tube([(33, 21.6 * np.cos(t), 30 + 18.9 * np.sin(t)) for t in a[7:18]], 2.3, 10))
    h = g.setdefault('antenne0', {}); ajoute(h, 'acier_robot', cyl((42, 24, 20), (42, 24, 25), 3.3, seg=24)); ajoute(h, 'chrome', cyl((42, 24, 22), (42, 24, 48), 1.9, seg=16)); ajoute(g.setdefault('antenne1', {}), 'chrome', cyl((42, 24, 23), (42, 24, 48.6), 1.35, seg=14)); ajoute(g.setdefault('antenne2', {}), 'chrome', cyl((42, 24, 23), (42, 24, 48.8), .9, seg=12), sphere((42, 24, 49.4), 1.9, 14))


def construire():
    from avant import trait
    from shapely.geometry import LineString
    f = lambda pg, h, x, b=0.: place(extrude(pg, h, b), (x, 0, 0), (-1, 0, 0), (0, 0, 1))      # polygone (-y, z) -> façade ; x : cote du dessous
    R = lambda y0, z0, y1, z1, r=0.: rect(-y1, z0, -y0, z1, r)
    ecrit = lambda t, h, y, z, x, larg=.62, ep=.16: place(extrude(trait(t, h, larg, ep, .24), .3, 0), (x, y, z), (-1, 0, 0), (0, 0, 1))
    g, D = {}, {}
    # ---- boîtier de tôle zinguée : ouïes, bourrelets, vis, étiquette
    o = [R(y, 14 + 8 * k, y + 26, 17.4 + 8 * k, 1.6) for y in (-70, -36, -2) for k in range(3)]; ajoute(g, 'alu_robot', cv([(x, y, z) for x in (2, P_) for y in (-B_, B_) for z in (1.5, H_ - 1.5)], 2.6))
    ajoute(g, 'acier_robot', *[cv([(x, y, z) for x in (x0, x0 + 5) for y in (-B_ - .8, B_ + .8) for z in (.6, H_ - .6)], 1.) for x0 in (8, P_ - 12)], *[box(30 + 13 * k, -64, H_ - 1.8, 36 + 13 * k, 20, H_ - .2, .6) for k in range(10)])
    ajoute(g, 'graphite', *[box(31.4 + 13 * k, -61, H_ - .4, 34.6 + 13 * k, 17, H_ + .05, .2) for k in range(10)], *[box(26 + 12 * k, s * B_ - .9, 14, 30 + 12 * k, s * B_ + .9, 42, .6) for k in range(11) for s in (-1, 1)])
    ajoute(g, 'blanc_plaque', box(60, 34, H_ - 1.6, 140, 76, H_ - 1.1, .2)); ajoute(g, 'graphite', *[box(66 + 9 * k, 38, H_ - 1.2, 69 + 9 * k, 38 + w, H_ - .95, .1) for k, w in enumerate((32, 20, 34, 26, 12, 30, 22, 34))]); ajoute(g, 'boulon', *[vis((x, y, H_ - 1.4), (0, 0, 1), 3.4, creuse=True) for x in (14, 172) for y in (-78, 78)], *[vis((x, s * B_, 28), (0, s, 0), 3.4, creuse=True) for x in (20, 166) for s in (-1, 1)])
    # radiateur, prises et faisceau arraché
    h = D.setdefault('radiateur', {}); ajoute(h, 'graphite', box(P_ - 1, -46, 8, P_ + 16, -16, 48, 1.2), *[box(P_ + 14, -45.4 + 6.6 * k, 8, P_ + 27, -42.4 + 6.6 * k, 48, .7) for k in range(5)]); h = D.setdefault('prise', {}); ajoute(h, 'plastique_noir', box(P_ - 1, 16.4, 14, P_ + 13, 45.6, 44, 1.4)); w = D.setdefault('faisceau', {}); ajoute(w, 'plastique_noir', box(P_ + 12.4, 18, 17, P_ + 30, 44, 41, 2.)); ajoute(w, 'chrome', cyl((P_ + 2, 72, 30), (P_ + 16, 72, 30), 6.2, seg=28)); ajoute(w, 'laiton', cyl((P_ + 15, 72, 30), (P_ + 18, 72, 30), 2.4, seg=16))
    r = np.random.default_rng(12)
    for k in range(11):
        y, z = 18.5 + 5 * (k % 6), 24 + 9 * (k // 6); a = r.normal(0, 1, 6); L = 70 + 90 * r.random(); p = [(P_ + 28, y, z), (P_ + 44, y + 2 * a[0], z + 3 + 3 * abs(a[1])), (P_ + 66, y + 12 * a[2] + 8, 9 + 4 * abs(a[3])), (P_ + 66 + L * .5, y + 30 * a[4] + 14, 2.4), (P_ + 60 + L, y + 46 * a[5] + 20, 2.2)]; q = 1.5 + .5 * (k % 3 == 0); ajoute(w, ('rouge', 'durite', 'laiton', 'gaine', 'durite', 'cuivre')[k % 6], tube(p, q, 10, smo=8)); e = A(p[-1]) - A(p[-2]); e /= np.linalg.norm(e); ajoute(w, 'cuivre', *[tube([A(p[-1]), A(p[-1]) + e * 5 + r.normal(0, 1, 3), A(p[-1]) + e * 9 + r.normal(0, 2.4, 3) + [0, 0, 1.5]], .42, 6) for _ in range(5)])
    ajoute(w, 'durite', tube([(P_ + 18, 72, 30), (P_ + 40, 74, 27), (P_ + 70, 82, 8), (P_ + 120, 66, 3), (P_ + 170, 92, 3)], 2.6, 12, smo=10))
    # ---- façade
    fa = R(-91, -.5, 91, H_ + .5, 5); fe = R(-34, 14.5, 70, 23.5, 2); ec = R(-34, 27.5, 70, 50, 2)
    ajoute(g, 'plastique_noir', f(fa.difference(unary_union([fe, ec])), 11, 3, 1.8)); ajoute(g, 'graphite', f(fe.buffer(1), 2, 2)); ajoute(g, 'plastique_mat', f(R(-32, 15.5, 68, 18.2, .8), 5.5, 2, .6))
    ajoute(g, 'ecran', f(ec.buffer(.6), 3, 1.)); X0 = -8.
    x = -2.3; ajoute(g, 'afficheur', ecrit('102.4', 13.5, 24, 38.6, x, .58, .15), ecrit('FM', 5, -21, 44, x), ecrit('ST', 5, -21, 35, x), *[box(x - .3, 58 + 0 * k, 31 + 2.6 * k, x, 58 + 2.2 + 1.1 * k, 32.7 + 2.6 * k, .1) for k in range(6)]); xb = -8.
    for y, z, w, h, t in [(-24 + 19 * i, 7., 16, 6.6, str(i + 1)) for i in range(5)] + [(-52, 7., 20, 6.6, 'AM/FM'), (81, 45, 13, 7, 'SEEK'), (81, 34, 13, 7, 'SCAN'), (81, 23, 13, 7, 'EJ'), (81, 9, 13, 7, 'TAPE'), (-52, 45, 20, 7, 'PWR'), (-52, 34, 20, 7, 'SET'), (-52, 23, 20, 7, 'BAL')]:
        ajoute(g, 'plastique_gris', box(xb - 3, y - w / 2, z - h / 2, xb + 2, y + w / 2, z + h / 2, 1.1)); ajoute(g, 'blanc', ecrit(t, 2.5, y, z, xb - 3))
    n = 72; q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for z in (42, 16): m = extrude(Polygon(np.c_[(8.6 + .30 * np.cos(18 * q)) * np.cos(q), (8.6 + .30 * np.cos(18 * q)) * np.sin(q)]), 13, 1.4); ajoute(g, 'plastique_noir', place(m, (xb, -78, z), (-1, 0, 0), (0, 0, 1))); ajoute(g, 'chrome', place(ring([(9.2, 0), (9.2, 2), (11, 2), (11, 0)], .4, 60), (xb, -78, z), (-1, 0, 0), (0, 0, 1))); ajoute(g, 'blanc', box(xb - 13.4, -78.7, z + 2, xb - 12.9, -77.3, z + 7.4, .2))
    # une cassette à demi éjectée
    h = D.setdefault('cassette', {}); ajoute(h, 'plastique_translucide', box(-26, -30, 15.8, -11.6, 64, 22.6, 1.)); ajoute(h, 'blanc_plaque', box(-23, -22, 22.3, -12, 56, 22.9, .2)); ajoute(h, 'rouge', box(-18, -16, 22.8, -14, 50, 23.1, .1)); ajoute(h, 'graphite', box(-26.4, -8, 17, -25.8, 42, 21.5, .2))
    # pattes de fixation, une tordue
    for s in (-1, 1): ajoute(g, 'acier_robot', cv([(x, s * (B_ + d), z) for x in (10, 44) for d in (0, 1.6) for z in (20, 38)], .6), tube([(12, s * (B_ + 1), 29), (2, s * (B_ + 4), 29), (-6, s * (B_ + (16 if s > 0 else 9)), 32 if s > 0 else 26)], 1.6, 8, smo=4))
    # ---- le boîtier se creuse, puis tout se répartit
    C = _creux(); C = [A(b) if hasattr(b[0], '__len__') else A([(x, y, z) for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]) for b in C]; creuse = lambda m: sous(m, *[cv(b, 0) for b in C if (m[0].min(0) < b.max(0)).all() and (m[0].max(0) > b.min(0)).all()]); g['alu_robot'] = [creuse(m) for m in g['alu_robot']]; g['acier_robot'] = [creuse(m) if np.ptp(m[0][:, 1]) > 100 else m for m in g['acier_robot']]
    R = partager(g); R |= D; membres(R); interieur(R)
    for k, h in R.items(): piece('radio_' + k, 'bassin', h)


# ================= cinématique : secondes depuis la cassette avalée. Tout s'enchaîne ; rien ne part en même temps
def _s(t, a, b): x = min(max((t - a) / (b - a), 0.), 1.); return x * x * x * (x * (x * 6 - 15) + 10)
def _clac(t, a, b, depasse=.05):
    """Lancée par un moteur, arrêtée par une butée : la pièce dépasse un peu, revient, se verrouille."""
    x = min(max((t - a) / (b - a), 0.), 1.); return x ** 2 * (3 - 2 * x) + depasse * np.sin(np.pi * np.clip((t - b) / (.35 * (b - a) + .06), 0, 1)) * np.exp(-3 * max(0., t - b))
def _am(t, f, z): return float(np.exp(-z * 2 * np.pi * f * t) * np.sin(2 * np.pi * f * t)) if t > 0 else 0.
def _R(a, axe):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return A(dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[axe], float)
def _T(x=0., y=0., z=0.): M = np.eye(4); M[:3, 3] = (x, y, z); return M
def _A(R, c): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = A(c, float) - R @ A(c, float); return M
def _p(M, p): return (M @ np.r_[A(p, float), 1])[:3]
def _mir(p, s): return A(p, float) * [1, s, 1]
CAL = dict(cassette=(0., .17), prise=(.20, .46), glisse=(.40, .84), rentre=(.86, 1.06), epaule=(.84, 1.06), pousse=(1.02, 1.56), leve=(1.52, 2.08), chariot=(1.22, 1.54), ventre=(1.44, 1.72), main=(.98, 1.16), bras=(1.50, 2.12), trappe=(2.02, 2.34), tete=(2.30, 2.64), antenne=(2.74, 3.06), yeux=(2.60, 2.86), regard=(3.00, 3.45), sursaut=(4.42, 4.62), tourne=(4.55, 5.25))
DUREE = 7.
ECART = 15.      # mm, chaque pied vers l'extérieur
SOL = A([205., 0., 0.])      # le point du sol autour duquel il pivote
PAS = [('d', 2.94, 3.17, -24), ('g', 3.17, 3.38, -43), ('d', 3.38, 3.58, -43), ('d', 4.58, 4.85, -72), ('g', 4.85, 5.11, -106), ('d', 5.11, 5.36, -138), ('g', 5.36, 5.60, -138)]      # petits pas pour se tourner : pied, lever, poser, cap atteint


def _cap(c, t):
    """Cap du pied et hauteur au-dessus du sol."""
    a, h = 0., 0.
    for q, t0, t1, v in PAS:
        if q != c: continue
        if t >= t1: a = v
        elif t > t0: a += (v - a) * _s(t, t0 + .02, t1); h = 13. * np.sin(np.pi * (t - t0) / (t1 - t0)) ** 1.2
    return a, h
def _charniere(c, t):
    """Charnière des orteils sur la route : les pieds s'écartent un peu au premier pas."""
    s = 1 if c == 'd' else -1; a, h = _cap(c, t); e = ECART * _s(t, *[(x[1], x[2]) for x in PAS if x[0] == c][0]); R = _R(a, 'z'); return SOL + R @ A([ORTEIL[0] - SOL[0] + (4. if c == 'g' else -4.) * (e / ECART), s * (ORTEIL[1] + e), 0]) + [0, 0, ORTEIL[2] + h], a - s * 9. * (e / ECART)


def _hanches(t):
    """Milieu des hanches, lacet et inclinaisons du corps."""
    g = _clac(t, *CAL['glisse'], .025); u = _s(t, *CAL['pousse']); v = _s(t, *CAL['leve']); K0 = A([GENOU[0], GENOU[2]]); al = np.radians(180 - 84 * u); P1 = K0 + CUISSE * A([np.cos(al), np.sin(al)])
    tl = CAL['leve'][1]; acc = 74. - 22. * np.exp(-max(0, t - tl) * 7.) + 9. * _am(t - tl, 2.9, .24)      # il se reçoit genoux fléchis, rebondit, se redresse
    acc -= 15. * (_s(t, *CAL['sursaut']) - _s(t, CAL['sursaut'][1] + .10, CAL['sursaut'][1] + .75)) + 5. * sum(np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) for _, a, b, _ in PAS) + 1.6 * np.sin(2 * np.pi * .55 * t) * _s(t, 2.6, 3.4); KS = A([ORTEIL[0] + GENOU[2] - ORTEIL[2], ORTEIL[2] + ORTEIL[0] - GENOU[0]]); e = np.radians(acc); P3 = KS + CUISSE * A([np.cos(e), np.sin(e)]); P2 = A([104., 158.])
    P = (1 - v) ** 2 * P1 + 2 * v * (1 - v) * P2 + v * v * P3
    if u <= 0: P = A([HANCHE[0] - COURSE * g, HANCHE[2]])
    lac = -43. * _s(t, 2.96, 3.56) - 95. * _s(t, 4.56, 5.62); return P, g, lac, u, v


RETARD = .46      # s ; la transformation part au ralenti, le temps de comprendre, puis prend sa vitesse
def allure(t): s = min(max(t / 3., 0.), 1.); return t - RETARD * (1 - (1 - s) ** 2)
def etat(t): return _etat(allure(t))
def _etat(t):
    """{pièce: matrice} dans le repère de l'appareil posé (mm), et réglages (écran, yeux)."""
    D = {}; P, g, lac, u, v = _hanches(t); tl = CAL['leve'][1]
    secoue = 3.4 * abs(_am(t - .17, 4.2, .20)) + 2.2 * abs(_am(t - .84, 5., .25)); roule = 1.1 * _am(t - .17, 7., .16); saut = _T(0, 0, secoue * (1 - u) + 1.5 * abs(roule)) @ _A(_R(roule, 'x'), (20, 0, 0))      # l'appareil tressaute d'un bloc
    # ---- bassin et torse
    bw = 90. * _s(t, CAL['pousse'][0], CAL['leve'][0] + .12) - 9. * _s(t, 1.4, 1.75) * (1 - _s(t, 1.85, tl + .25)) - 5. * _am(t - tl, 2.6, .25) * (t > tl); tang = -15. * _s(t, 1.05, 1.45) * (1 - _s(t, 1.72, tl + .10)) + 7. * _am(t - tl, 2.3, .22) - 6. * (_s(t, *CAL['sursaut']) - _s(t, 4.9, 5.5)); Rc = _R(lac, 'z'); H = A([P[0], 0, P[1]])
    bal = 2.6 * np.sin(2 * np.pi * .41 * t) * _s(t, 2.4, 3.2); H3 = SOL + Rc @ (H - SOL) if u > 0 else H; H3 = H3 + Rc @ [0, bal + 7. * sum((1 if q == 'g' else -1) * np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) for q, a, b, _ in PAS), 0]      # le poids passe sur le pied qui reste
    Rb = Rc @ _R(bw, 'y'); B = np.eye(4); B[:3, :3] = Rb; B[:3, 3] = H3 - Rb @ (HANCHE * [1, 0, 1]); 
    if u <= 0: B = saut @ B
    D['bassin'] = B
    c = -39. * _clac(t, *CAL['chariot'], .03); tors = -20. * _s(t, 4.50, 5.15) - 9. * _s(t, 2.90, 3.25) * (1 - _s(t, 3.3, 3.7)); Rt = Rc @ _R(tors, 'z') @ _R(tang, 'y') @ _R(1.6 * np.sin(2 * np.pi * .41 * t + .6) * _s(t, 2.4, 3.2), 'x'); q = PIVOT + [c, 0, 0]; T = np.eye(4); T[:3, :3] = Rt; T[:3, 3] = _p(B, PIVOT) - Rt @ q; T = saut @ _T(*(H3 - HANCHE * [1, 0, 1])) if u <= 0 else T; D['thorax'] = T; D['chariot'] = T @ _T(c)
    D['ventre'] = T @ _T(0, 0, -43. * _clac(t, *CAL['ventre'], .05)); D['cassette'] = T @ _T(14.8 * _clac(t, *CAL['cassette'], .03))
    # ---- cou, tête, trappe, antenne
    x = _clac(t, *CAL['tete'], .07); az = -9. * _s(t, 3.05, 3.35) + 9. * _s(t, 3.7, 4.0) - 62. * _s(t, 4.42, 4.72) + 17. * _s(t, 4.84, 5.60) + 3.5 * _am(t - 4.72, 3.2, .3); el = 24. * _s(t, 2.5, 2.62) * (1 - _s(t, 2.72, 3.08)) - 7. * _s(t, 3.05, 3.4) * (1 - _s(t, 4.3, 4.5)) - 27. * _s(t, 4.46, 4.84); inc = 11. * _s(t, 3.50, 3.78) * (1 - _s(t, 4.34, 4.5)) - 8. * _s(t, 5.72, 6.15)
    L = T @ _T(0, 0, 56. * x); Te = L @ _A(_R(az, 'z') @ _R(-el, 'y') @ _R(inc, 'x'), (32, 0, 16)); D['tete'] = D['yeux'] = Te; D['cou'] = T @ _T(0, 0, 30. * x)
    for c_, s, d in (('d', 1, 0.), ('g', -1, .06)): D[f'volet_{c_}'] = T @ _A(_R(-s * 174. * _clac(t, CAL['trappe'][0] + d, CAL['trappe'][1] + d, .04), 'x'), (0, s * VOLET[0], VOLET[1]))
    f = 3. * _am(t - 3.06, 3.4, .10) + 7. * _am(t - 4.60, 3.1, .09) + 4. * _am(t - tl, 3.3, .1); An = Te @ _A(_R(-9. * _s(t, 2.66, 2.9) + f, 'x') @ _R(8. * _s(t, 2.66, 2.9) + .6 * f, 'y'), (42, 24, 23)); D['antenne0'] = An
    for k in (1, 2): D[f'antenne{k}'] = An @ _T(0, 0, 23. * k * _clac(t, CAL['antenne'][0] + .05 * (2 - k), CAL['antenne'][1], .05)) @ _T()
    # ---- jambes : orteils à plat sur la route, le tibia bascule autour de leur charnière, le genou s'en déduit
    for c_, s in (('d', 1), ('g', -1)):
        S0 = _mir(ORTEIL, s); k0 = _mir(GENOU, s); h0 = _mir(HANCHE, s)
        if u <= 0:
            d = saut; D[f'orteil_{c_}'] = D[f'tibia_{c_}'] = d; D[f'cuisse_{c_}'] = d @ _T(-COURSE * _clac(t, CAL['glisse'][0], CAL['glisse'][1], .025)); continue
        a_, cap = _charniere(c_, t); O = np.eye(4); O[:3, :3] = _R(cap, 'z'); O[:3, 3] = a_ - O[:3, :3] @ S0; D[f'orteil_{c_}'] = O; h = _p(B, h0); av, la = O[:3, :3] @ A([-1., 0, 0]), O[:3, :3] @ A([0., 1., 0]); d = h - a_; l = d @ la; r1 = np.hypot(ORTEIL[0] - GENOU[0], GENOU[2] - ORTEIL[2]); r2 = np.sqrt(max(CUISSE ** 2 - l * l, 1.)); a, b = d @ av, d[2]; q = np.hypot(a, b); ga = np.arccos(np.clip((r1 * r1 + q * q - r2 * r2) / (2 * r1 * q), -1, 1)); rho = np.degrees(np.arctan2(b, a) - ga) - np.degrees(np.arctan2(GENOU[2] - ORTEIL[2], ORTEIL[0] - GENOU[0])); rho = min(max(rho, 0.), 90.)
        M = O @ _A(_R(rho, 'y'), S0); D[f'tibia_{c_}'] = M; k = _p(M, k0); x_ = unit(k - h); y_ = M[:3, 1] - x_ * (x_ @ M[:3, 1]); y_ = unit(y_); R = np.c_[x_, y_, np.cross(x_, y_)]; C = np.eye(4); C[:3, :3] = R; C[:3, 3] = h - R @ h0; D[f'cuisse_{c_}'] = C
    r = _clac(t, *CAL['rentre'], .04); D['radiateur'] = D['tibia_g'] @ _T(-29.5 * r); D['prise'] = D['tibia_d'] @ _T(-14.5 * r)
    w = _clac(t, *CAL['prise'], .02); D['faisceau'] = _T(64. * w, 0, 0) @ _A(_R(5.8 * _s(t, .30, .50), 'y'), (P_ + 190, 0, 2))      # la prise saute et retombe derrière lui
    # ---- bras : ils poussent sur la route, puis pendent
    for c_, s in (('d', 1), ('g', -1)):
        d = .05 * (c_ == 'g'); e = _clac(t, CAL['epaule'][0] + d, CAL['epaule'][1] + d, .10); E = T @ _T(-5. * e, s * 9.5 * e, 5. * e); D[f'aile_{c_}'] = E @ _A(_R(s * 7. * e, 'z'), (2.5, s * 72, 0)); S_, C_ = _mir(EPAULE, s), _mir(COUDE, s); m = 25.5 * _clac(t, CAL['main'][0] + d, CAL['main'][1] + d, .05); l1, l2 = np.linalg.norm(COUDE - EPAULE), 72. + 24.
        # appui : la main reste sur la route à l'aplomb des genoux
        ph = _s(t, 1.0, 1.30); sh = _p(E, S_); cible = A([34., s * 92., 17. + 12. * (1 - _s(t, 1.20, 1.50))]); z = T[:3, :3].T @ (cible - sh); D_ = np.clip(np.hypot(z[0], z[2]), 30., l1 + l2 - .5); dirc = np.degrees(np.arctan2(-z[2], z[0])); al = np.degrees(np.arccos(np.clip((l1 * l1 + D_ * D_ - l2 * l2) / (2 * l1 * D_), -1, 1))); be = 180 - np.degrees(np.arccos(np.clip((l1 * l1 + l2 * l2 - D_ * D_) / (2 * l1 * l2), -1, 1))); a0 = np.degrees(np.arctan2(COUDE[2] - EPAULE[2], COUDE[0] - EPAULE[0]))
        pa, pc = dirc - al + a0 , be      # le coude reste au-dessus, l'avant-bras pique vers la route
        pend = _s(t, CAL['bras'][0] + d, CAL['bras'][1] + d); peur = _s(t, 4.44 + d, 4.66 + d) * (1 - .80 * _s(t, 5.85, 6.9)); vif = 9. * _am(t - tl - d, 2.0, .20); ha, hc = 84. + 9. * s * np.sin(2 * np.pi * .41 * t) * .25 + vif - 17. * peur + (8. if c_ == 'g' else 0.), 26. + .8 * vif + 44. * peur + (8. if c_ == 'd' else 0.)
        aa = (pa * ph) * (1 - pend) + ha * pend; cc = (pc * ph) * (1 - pend) + hc * pend; ec = s * (8. * pend + 13. * peur)
        Br = E @ _A(_R(ec, 'x') @ _R(aa, 'y'), S_); D[f'bras_{c_}'] = Br; Av = Br @ _A(_R(cc, 'y'), C_); D[f'avbras_{c_}'] = Av; D[f'main_{c_}'] = Av @ _T(m)
    y0, y1 = CAL['yeux']; yeux = 0. if t < y0 else (1. if y0 + .04 < t < y0 + .09 or y0 + .15 < t < y0 + .19 or t > y1 else .05); ec_ = 1. if t < 0 else .15 if t < .10 or .17 < t < .23 or .30 < t < .34 else 1.
    return D, dict(yeux=yeux, ecran=ec_)
if __name__ == '__main__': construire(); print({k: sum(len(x[1]) for x in v['geo'].values()) for k, v in G.items()})
