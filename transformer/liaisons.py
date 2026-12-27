"""Pièces de liaison entre la voiture et le robot : charnières, compas, bras de porte, axes télescopiques. Chaque tôle mobile est tenue par une pièce visible.
Les vérins sont dimensionnés tout seuls : longueurs mini et maxi relevées sur toute la transformation, puis nombre de fourreaux."""
from peau import *
from organes_robot import *
import functools, squelette as Q, mecanisme as M, transfo as X
from carapace_bras import vers_repos
BILAN = {}
@functools.lru_cache(None)
def _temps():
    R_ = []
    for t in np.linspace(0, 1, 91): W = X.corps(t); R_.append({**W, **M.modules(W, t)})
    return R_
def repos(n, p, voiture=True): return (M.pose_tole(n) @ np.r_[A(p, float), 1])[:3] if voiture else A(p, float)
def lien(id, a, pa, b, pb, r, cote='d', ax=(1, 0, 0), va=True, vb=True):
    """a, b : os ou module (« * » : central) ; points dans le repère de la voiture, ou du robot au repos si va/vb est faux."""
    n_ = lambda o: o[:-1] if o.endswith('*') else o + ('_d' if cote else ''); na, nb = n_(a), n_(b); qa, qb = repos(na, pa, va), repos(nb, pb, vb); L = A([np.linalg.norm((T[na] @ np.r_[qa, 1])[:3] - (T[nb] @ np.r_[qb, 1])[:3]) for T in _temps()]); l = max(L.min() * .985, r * 2.4); n = max(2, 1 + int(np.ceil((L.max() - l) / (l * .84)))); BILAN[id] = (round(L.min()), round(L.max()), n)
    colonne(id, a, qa, b, qb, r, n, l, cote, ax, .13 if n < 6 else .09)
def barillets(id, mod, x, z, ys, r=13, l=84, feuille=(), cote=''):
    """Charnière à piano : axe, nœuds alternés, platines vissées."""
    g = {}
    for y in ys:
        ajoute(g, 'boulon', cyl((x, y - l / 2 - 5, z), (x, y + l / 2 + 5, z), r * .5, seg=20)); ajoute(g, 'acier_robot', *[cyl((x, y - l / 2 + l * k / 5 + 1.5, z), (x, y - l / 2 + l * (k + 1) / 5 - 1.5, z), r, seg=28) for k in range(5)])
        for dx, dz in feuille: ajoute(g, 'alu_robot', cv([v3(x + u * dx + q * (dz != 0) * 4, y + s * l * .46, z + u * dz + q * (dz == 0) * 4) for u in (.1, 1) for s in (-1, 1) for q in (-1, 1)], 2.5)); ajoute(g, 'boulon', *[vis((x + dx * .7, y + s * l * .28, z + dz * .7 - 4 * (dz == 0)), (0, 0, -1) if dz == 0 else (1, 0, 0), 6, creuse=True) for s in (-1, 1)])
    piece(id, mod + ('*' if cote and mod in M.MOD else ''), vers_repos(mod + ('' if mod in M.MOD else '_d'), g), cote)
def construire():
    # accordéon du toit : le bloc est porté par quatre vérins, chaque panneau par des compas et des charnières
    lien('leve_baie', 'torse*', (300, 650, 760), 'baie*', (640, 700, 1130), 36, ax=(0, 1, 0)); lien('leve_baie2', 'torse*', (480, 560, 700), 'baie*', (700, 560, 1150), 28, ax=(0, 1, 0))
    for k, (x0, z0, x1) in enumerate(((905, 1435, 1150), (972, 1484, 1085))): lien(f'compas_toit{k}', 'baie*', (x0, 575, z0), 'toit1*', (x1, 575, 1530), 20 - 3 * k, ax=(0, 1, 0))
    lien('compas_pav0', 'toit2*', (2300, 560, 1530), 'toit3*', (2520, 560, 1530), 18, ax=(0, 1, 0)); lien('compas_pav1', 'toit2*', (2370, 200, 1545), 'toit3*', (2450, 200, 1545), 15, ax=(0, 1, 0)); lien('compas_hayon', 'toit3*', (2680, 540, 1440), 'hayon*', (3130, 540, 1545), 16, ax=(0, 1, 0))
    barillets('charn_toit', 'toit1', 1700, 1545, (-520, -200, 200, 520), feuille=((-60, 0),)); barillets('charn_hayon', 'toit3', 3092, 1566, (-420, 420), feuille=((-54, 0),))
    # capot : compas des flancs, des pétales et du dosseret
    lien('compas_capot', 'torse*', (-220, 640, 800), 'capot_flanc', (110, 610, 1050), 15, ax=(0, 1, 0)); lien('compas_petale', 'capot_flanc', (70, 440, 1040), 'petale', (70, 150, 1078), 11, ax=(1, 0, 0)); lien('compas_dosseret', 'torse*', (440, 170, 900), 'dosseret*', (350, 170, 1100), 13, ax=(0, 1, 0))
    # portières : platines de charnière portées par l'os, deux vérins chacune
    for n, os_, xs, y0, z0 in (('porte_ar', 'cuisse', (1790, 2090), 592, 700),):
        g = {}
        for x in xs: equerre(g, [(y0 - 30, z0 + 40), (y0 - 30, z0 - 70), (712, 452), (770, 452), (770, 520), (y0 + 40, z0 - 20), (y0 + 40, z0 + 40)], 14, v3(x, 0, 0), (1, 0, 0), (0, 0, 1), axes_=((742, 482), (y0 + 4, z0 + 4)), bord=12); ajoute(g, 'acier_robot', cyl((x - 40, 742, 470), (x + 40, 742, 470), 15, seg=30))
        piece(n + '_platines', n + '_platine', vers_repos(n + '_platine_d', g), 'd')
        for k, x in enumerate(xs): lien(f'{n}_verin{k}', os_, (x + 60, y0 - 40, z0 - 40), n, (x + 60, 800, 690), 19, ax=(1, 0, 0))
    # portières avant : deux charnières de montant, bras sur la cage, un vérin d'ouverture et un de levage
    g = {}
    for z in (560, 800): equerre(g, [(549 - 40, 640), (549 + 30, 640), (549 + 34, 832), (549 - 34, 832)], 26, v3(0, 0, z), (0, 0, 1), (0, 1, 0), axes_=((549, 808), (549, 664)), bord=13); ajoute(g, 'acier_robot', cyl((549, 808, z - 34), (549, 808, z + 60), 17, seg=32)); ajoute(g, 'boulon', cyl((549, 808, z - 44), (549, 808, z + 70), 9, seg=24))
    ajoute(g, 'acier_robot', cyl((549, 772, 560), (549, 772, 858), 15, seg=32), place(turn([(0, -12), (46, -12), (50, -8), (50, 8), (46, 12), (0, 12)], 1.5, 56), (549, 764, 860), (0, 1, 0))); ajoute(g, 'boulon', couronne((549, 776, 860), (0, 1, 0), 36, 8, 6))
    piece('porte_av_platines', 'porte_av_platine', vers_repos('porte_av_platine_d', g), 'd'); g = {}      # moyeu : la porte pivote dessus en ciseau
    ajoute(g, 'alu_robot', place(turn([(0, -4), (42, -4), (42, 5), (0, 5)], 1.5, 56), (549, 781, 860), (0, 1, 0)), *[cv([v3(x, y, z + s * h) for x, z, h in ((570, z0, 22), (720, z1, 13)) for s in (-1, 1) for y in (776, 785)], 2) for z0, z1 in ((872, 890), (846, 750))]); ajoute(g, 'boulon', *[vis((x, 776, z), (0, -1, 0), 7) for x, z in ((640, 881), (704, 888), (640, 803), (704, 760))])
    piece('moyeu_porte_av', 'porte_av', vers_repos('porte_av_d', g), 'd')
    lien('porte_av_verin0', 'torse*', (470, 600, 640), 'porte_av', (760, 790, 700), 21, ax=(0, 0, 1)); lien('porte_av_verin1', 'torse*', (500, 610, 860), 'porte_av', (820, 790, 840), 17, ax=(0, 0, 1))
    lien('compas_cadre_ar', 'porte_ar_epaule', (2000, 806, 940), 'porte_ar_cadre', (2000, 770, 1120), 10, ax=(1, 0, 0))
    lien('compas_epaule_ar', 'cuisse', (1700, 560, 760), 'porte_ar_epaule', (1700, 834, 940), 14, ax=(1, 0, 0)); lien('bras_platine_av', 'torse*', (470, 540, 760), 'porte_av_platine', (549, 660, 800), 20, ax=(0, 0, 1)); lien('compas_hayon_bas', 'hayon*', (3318, 470, 1180), 'hayon_bas*', (3352, 470, 1006), 13, ax=(0, 1, 0))
    # module arrière : axe télescopique et couronne d'orientation sur le tibia
    lien('axe_arriere', 'tibia', (2820, 470, 700), 'arriere', (2820, 700, 700), 66, ax=(0, 0, 1)); g = {}; c = v3(2820, 735, 700); ajoute(g, 'acier_robot', place(ring([(70, -22), (70, 22), (128, 22), (136, 14), (136, -14), (128, -22)], 3, 72), c, (0, 1, 0))); ajoute(g, 'boulon', couronne(c + v3(0, 22, 0), (0, 1, 0), 108, 16, 9)); pignon(g, c - v3(0, 34, 0), (0, 1, 0), 118, 18, 44, trous=0); moteur(g, c + v3(-150, -40, 40), (0, 1, 0), 34, 130); piece('couronne_ar', 'tibia', vers_repos('tibia_d', g), 'd'); g = {}; c = v3(2820, 716, 700); ajoute(g, 'acier_robot', place(ring([(44, -12), (44, 12), (84, 12), (84, -12)], 3, 56), c, (0, 1, 0)))
    for q in ((2990, 814, 880), (3110, 814, 720), (2960, 806, 590)): q = A(q, float); u = unit(q - c); w = unit(np.cross(u, (0, 1, 0))); p0 = c + u * 74; ajoute(g, 'acier_robot', cv([p + w * s * h + v3(0, d, 0) for p, h in ((p0, 26), (q, 17)) for s in (-1, 1) for d in (-7, 7)], 3)); ajoute(g, 'boulon', vis(q + v3(0, -8, 0), (0, -1, 0), 9), vis(p0 + v3(0, -8, 0), (0, -1, 0), 9))
    piece('bride_ar', 'arriere', vers_repos('arriere_d', g), 'd')
    # train arrière : deux bras de suspension (tibia -> fusée) et un tirant de cheville tiennent la roue pendant tout son trajet, puis servent d'amortisseurs
    lien('bras_roue0', 'tibia', (-100, 446, 300), 'roue_ar', (2640, 606, 400), 34, ax=(0, 1, 0), va=False); lien('bras_roue1', 'tibia', (-96, 500, 400), 'roue_ar', (2560, 606, 392), 28, ax=(0, 1, 0), va=False); lien('tirant_roue', 'pied', (150, 420, -520), 'roue_ar', (2640, 624, 320), 22, ax=(1, 0, 0), va=False)
    # moitié extérieure de la cheville : deux glissières du mollet à la fourche, deux tirants du pied au flasque
    lien('glissiere_fourche0', 'tibia', (100, 446, 600), 'fourche_e', (-60, 596, -40), 27, ax=(1, 0, 0), va=False, vb=False); lien('glissiere_fourche1', 'tibia', (100, 446, 500), 'fourche_e', (60, 596, -160), 22, ax=(1, 0, 0), va=False, vb=False)
    lien('tirant_flasque0', 'pied', (-250, 510, -330), 'flasque_e', (80, 600, -350), 22, ax=(1, 0, 0), va=False, vb=False); lien('tirant_flasque1', 'pied', (230, 510, -330), 'flasque_e', (-80, 600, -350), 22, ax=(1, 0, 0), va=False, vb=False)
    # colonne vertébrale télescopique, rail du différentiel
    lien('colonne_dos', 'bassin*', (70, 105, 2640), 'dorsale*', (330, 105, 2960), 44, ax=(0, 1, 0), va=False, vb=False); lien('rail_diff', 'bassin*', (-60, 90, 2600), 'differentiel*', (2500, 90, 380), 30, ax=(0, 1, 0), va=False)
    print('vérins de liaison (mini, maxi, fourreaux) :', BILAN)
