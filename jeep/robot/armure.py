"""Armure : chaque panneau ou organe de la Jeep est découpé dans le repère de la voiture, puis accroché à un os du robot par un déplacement rigide."""
import numpy as np
from squelette import rx, ry, rz, mat, autour
A = np.asarray
def couper(prims, plans):
    """Garde la partie n·p <= d de chaque demi-espace (n, d) ; triangles coupés proprement, attributs interpolés."""
    out = []
    for m, V, N, F in prims:
        V, N, F = V.astype(np.float64), N.astype(np.float64), F.astype(np.int64)
        for n, d in plans:
            if not len(F): break
            s = V @ A(n, float) - d; t = s[F]; dedans = (t <= 0).all(1); mixte = ~dedans & (t < 0).any(1); G = [F[dedans]]
            if mixte.any():
                f = F[mixte]; u = t[mixte]; k = (u < 0).sum(1); nv = len(V); nouvV, nouvN, o = [], [], nv
                for q in (1, 2):      # q sommets gardés
                    g, w = f[k == q], u[k == q]
                    if not len(g): continue
                    seul = (w < 0) if q == 1 else (w >= 0); r = seul.argmax(1); i = np.arange(len(g)); a, b, c = g[i, r], g[i, (r + 1) % 3], g[i, (r + 2) % 3]
                    for x, y in ((a, b), (a, c)): h = (s[x] / (s[x] - s[y]))[:, None]; nouvV.append(V[x] + (V[y] - V[x]) * h); z = N[x] + (N[y] - N[x]) * h; nouvN.append(z / np.maximum(np.linalg.norm(z, axis=1), 1e-9)[:, None])
                    ab, ac = o + i, o + len(g) + i; o += 2 * len(g)
                    G += [np.c_[a, ab, ac]] if q == 1 else [np.c_[ab, b, c], np.c_[ab, c, ac]]
                V = np.vstack([V, *nouvV]); N = np.vstack([N, *nouvN])
            F = np.vstack(G)
        if len(F): u, r = np.unique(F, return_inverse=True); out.append((m, V[u].astype(np.float32), N[u].astype(np.float32), r.reshape(-1, 3).astype(np.int32)))
    return out
# plans : x<, x>, y<, y>, z<, z>
def X(a=None, b=None): return [p for p in ((((-1, 0, 0), -a) if a is not None else None), (((1, 0, 0), b) if b is not None else None)) if p]
def Y(a=None, b=None): return [p for p in ((((0, -1, 0), -a) if a is not None else None), (((0, 1, 0), b) if b is not None else None)) if p]
def Z(a=None, b=None): return [p for p in ((((0, 0, -1), -a) if a is not None else None), (((0, 0, 1), b) if b is not None else None)) if p]
def pose(src, dst, R=np.eye(3)):
    """Le point src de la voiture arrive en dst du robot, tourné de R."""
    return mat(R, A(dst, float) - R @ A(src, float))
GR = []      # (nom, os, pièces [(id, plans)], K, dict d'animation)
def groupe(nom, os_, pieces, K, **k): GR.append(dict(nom=nom, os=os_, pieces=[(p, []) if isinstance(p, str) else p for p in pieces], K=K, **k))
def paire(nom, os_, pieces, K, **k):
    """pieces et K décrits à droite ; la gauche est le miroir (y -> -y)."""
    S = np.diag([1., -1., 1., 1.]); groupe(nom + '_d', os_ + '_d' if not os_.endswith('*') else os_[:-1], pieces, K, **k)
    def mir(p):
        i, pl = (p, []) if isinstance(p, str) else p; j = i[:-2] + '_g' if i.endswith('_d') else i[:-2] + '_d' if i.endswith('_g') else i[:-1] + 'g' if i.endswith(('_avd', '_ard')) else i
        return j, [((n[0], -n[1], n[2]), d) for n, d in pl]
    k = {a: (tuple(A(b, float) * [1, -1, 1]) if a in ('sort', 'arc') else A(b) * [-1, 1, -1] if a == 'tours' else b) for a, b in k.items()}
    groupe(nom + '_g', os_ + '_g' if not os_.endswith('*') else os_[:-1], [mir(p) for p in pieces], S @ K @ S, **k)
def pli(axe, point, angle):
    """Rabat : rotation (degrés) autour d'une ligne du panneau, dans le repère de la voiture."""
    return autour({'x': rx, 'y': ry, 'z': rz}[axe](angle), point)
# ---------- poitrine : la face avant monte d'un bloc
INC = -7.; TZ = 2985.; TX = 95.
def torse(R=None): return pose((0, 0, 700), (TX, 0, 700 + TZ), ry(INC) if R is None else R)
KT = torse()
FACE = ['calandre', 'porte_calandre', 'radiateur25', 'condenseur', 'echangeur_air25', 'buse_ventilateur25', 'ventilateur25', 'traverse_sup', 'support_optique_d', 'support_optique_g'] + [f'{n}_{c}' for n in ('phare', 'clignotant_av', 'feu_lateral') for c in 'dg']
groupe('face', 'torse', FACE, KT, sort=(-60, 0, 40), t=(0., .30), ordre=0)
MOTEUR = ['bloc25', 'couvre_culasse25', 'collecteur_adm25', 'carter_distrib25', 'courroie25', 'collecteur_eau25', 'carter_huile25', 'brides_culasse25', 'injecteurs25', 'tubes_hp25', 'separateur_huile25', 'boite_air_haut', 'boite_air_bas', 'conduit_air25', 'filtre_gazole', 'batterie', 'bac_batterie', 'boitier_fusibles', 'vase_expansion25', 'lave_glace', 'servofrein', 'maitre_cylindre', 'depression25', 'durites_air25', 'durite_sup25', 'durites_chauffage25', 'faisceau_moteur25', 'faisceau_batterie']
groupe('moteur', 'torse', MOTEUR, KT, t=(0., .30))
groupe('capot_nez', 'torse', [('capot', X(b=-300)), 'logo_capot'], KT, t=(0., .30))
paire('capot_flanc', 'torse*', [('capot', X(a=-300) + Y(a=175))], KT @ autour(rx(-17), (0, 560, 1100)) @ mat(None, (20, 105, 30)), sort=(0, 160, 260), t=(.08, .46))
groupe('capot_dos', 'torse', [('capot', X(a=-300) + Y(-175, 175))], pose((-300, 0, 1080), (640, 0, 4060), ry(97)), sort=(0, 0, 420), t=(.24, .62), arc=(420, 0, 380))
groupe('pc_centre', 'torse', [('pare_chocs_av', Y(-240, 240)), ('jupe_av', Y(-240, 240)), 'plaque_av'], KT @ mat(None, (25, 0, 18)), sort=(-120, 0, 0), t=(.09, .42))
paire('pc_flanc', 'torse*', [('pare_chocs_av', Y(a=240)), 'embout_pc_av_d', ('jupe_av', Y(a=240))], KT @ mat(None, (26, -4, -6)) @ autour(rx(9) @ rz(-5), (-690, 240, 610)), sort=(-160, 40, 0), t=(.07, .44))
groupe('auvent', 'torse', [('auvent', Y(-560, 560))], KT @ mat(None, (-40, 0, -20)), t=(0., .34))
# ---------- épaules : l'aile coiffe la roue avant
KE = pose((0, 739, 354), (40, 1268, 3655), rx(11) @ rz(-4))
paire('aile', 'epauliere', [('aile_av_d', X(b=385)), ('elargisseur_av_d', X(b=385)), ('baguette_aile_d', X(b=385)), 'repetiteur_d'], KE, sort=(0, 330, 60), t=(.06, .50), arc=(0, 380, 120))
paire('roue_av', 'epauliere', ['pneu_avd', 'jante_avd', 'cache_moyeu_avd', 'disque_d', 'moyeu_av_d', 'etrier_d', 'plaquettes_d'], KE @ mat(None, (0, -35, 0)), sort=(0, 260, 0), t=(.07, .50), arc=(0, 300, 60))
paire('aile_queue', 'bras', [('aile_av_d', X(a=385)), ('elargisseur_av_d', X(a=385)), ('baguette_aile_d', X(a=385))], pose((500, 800, 780), (235, 1080, 3420), rz(-62)), sort=(0, 300, 0), t=(.20, .60))
# ---------- avant-bras : bas des portes avant
KA = pose((549, 800, 828), (72, 1188, 3205), ry(90))
paire('porte_av', 'avbras', [('porte_av_d', Z(655, 905))], KA, sort=(0, 420, 0), t=(.04, .46), arc=(0, 520, 0))
paire('porte_av_pli', 'avbras', [('porte_av_d', Z(b=655)), 'baguette_porte_av_d'], KA @ pli('x', (1000, 846, 655), -62), sort=(0, 420, 0), t=(.07, .54), arc=(0, 560, 0))
paire('porte_av_dos', 'avbras', [('porte_av_d', Z(905, 1000)), 'poignee_ext_av_d', 'barillet_av_d'], KA @ pli('x', (1000, 838, 905), 48), sort=(0, 420, 0), t=(.05, .50), arc=(0, 560, 0))
paire('porte_av_haut', 'avbras', [('porte_av_d', Z(a=1000)), 'vitre_porte_av_d', 'coulisse_av_d', ('joint_porte_av_d', Z(a=1000))], KA @ mat(None, (0, -40, -420)), sort=(0, 380, -200), t=(.05, .45), cache=.72, ech=.3)
paire('retro', 'epauliere', ['retro_d'], KE @ pose((742, 800, 1190), (0, 640, 860), rz(180)), sort=(0, 200, 0), t=(.2, .7), cache=.8, ech=.3)
# ---------- cuisses : bas des portes arrière
KC = pose((1559, 800, 828), (-6, 668, 2215), ry(90))
paire('porte_ar', 'cuisse', [('porte_ar_d', Z(655, 905))], KC, sort=(0, 420, 0), t=(.22, .66), arc=(0, 460, 0))
paire('porte_ar_pli', 'cuisse', [('porte_ar_d', Z(b=655)), 'baguette_porte_ar_d'], KC @ pli('x', (1900, 846, 655), -66), sort=(0, 420, 0), t=(.25, .72), arc=(0, 480, 0))
paire('porte_ar_dos', 'cuisse', [('porte_ar_d', Z(905, 1000)), 'poignee_ext_ar_d'], KC @ pli('x', (1900, 838, 905), 48), sort=(0, 420, 0), t=(.23, .69), arc=(0, 480, 0))
paire('porte_ar_haut', 'cuisse', [('porte_ar_d', Z(a=1000)), 'vitre_porte_ar_d', 'coulisse_ar_d', 'vitre_fixe_ar_d', ('joint_porte_ar_d', Z(a=1000))], KC @ mat(None, (0, -60, -420)), sort=(0, 380, -200), t=(.2, .6), cache=.72, ech=.3)
# ---------- mollets : custodes et roues arrière
KM = pose((3200, 800, 700), (55, 712, 1392), ry(-90))
paire('custode', 'tibia', [('custode_d', Z(b=1000)), 'elargisseur_ar_d', 'feu_ar_d'], KM, sort=(0, 360, 0), t=(.26, .70), arc=(0, 380, 0))
paire('roue_ar', 'tibia', ['pneu_ard', 'jante_ard', 'cache_moyeu_ard'], KM @ mat(None, (0, -30, 0)), sort=(0, 300, 0), t=(.24, .68), arc=(0, 330, 0))
paire('custode_haut', 'tibia', [('custode_d', Z(a=1000)), 'vitre_custode_d'], KM @ mat(None, (0, -120, -350)), sort=(0, 300, -200), t=(.2, .6), cache=.70, ech=.3)
paire('genou', 'tibia', ['embout_pc_ar_g', ('pare_chocs_ar', Y(b=-420))], pose((3480, -610, 607), (-312, 452, 1452), rz(180) @ ry(-6)), sort=(260, 0, 0), t=(.34, .82), arc=(200, 200, 0))
# ---------- pavillon : quatre longues lames par côté
TO = ['rail_toit_d', 'barre_toit_1', 'barre_toit_2']
def lame_toit(nom, os_, x0, x1, y0, y1, extra, K, z=1632., a0=44., a1=44., w0=.24, w1=.24, bouts=(), **k):
    """Bande de pavillon pliée en jambière : âme, deux ailes rabattues, bouts cassés [(x, côté, angle)]."""
    c0, c1 = y0 + (y1 - y0) * w0, y1 - (y1 - y0) * w1; t0, t1 = k.pop('t'); X0, X1 = x0, x1
    for i, (xc, cote, ang) in enumerate(bouts):
        if cote > 0: X1 = xc
        else: X0 = xc
        paire(f'{nom}_b{i}', os_, [('pavillon', X(xc, x1) + Y(c0, c1)) if cote > 0 else ('pavillon', X(x0, xc) + Y(c0, c1))], K @ pli('y', (xc, 0, z), ang), t=(t0 + .05, t1 + .05), **k)
    paire(nom, os_, [('pavillon', X(X0, X1) + Y(c0, c1)), *extra], K, t=(t0, t1), **k)
    if a0: paire(nom + '_i', os_, [('pavillon', X(x0, x1) + Y(None if y0 == 0 and False else y0, c0))], K @ pli('x', (0, c0, z), a0), t=(t0 + .02, t1 + .04), **k)
    if a1: paire(nom + '_e', os_, [('pavillon', X(x0, x1) + Y(c1, y1 if y1 < 700 else None))], K @ pli('x', (0, c1, z), -a1), t=(t0 + .03, t1 + .06), **k)
lame_toit('toit_tibia', 'tibia', None, 1950, 0, 340, [('barre_toit_1', Y(0, 340))], pose((1470, 170, 1610), (-262, 452, 812), ry(-86)), bouts=[(1160, -1, 26)], sort=(0, 60, 420), t=(.28, .78), arc=(300, 300, 700))
lame_toit('toit_cuisse', 'cuisse', None, 1950, 340, 720, [('rail_toit_d', X(b=1950)), ('barre_toit_1', Y(a=340))], pose((1470, 520, 1600), (-268, 448, 1950), ry(-94)), bouts=[(1700, 1, 20)], w1=.22, sort=(0, 200, 420), t=(.24, .72), arc=(200, 500, 700))
lame_toit('toit_avbras', 'avbras', 1950, None, 340, 720, [('rail_toit_d', X(a=1950)), ('barre_toit_2', Y(a=340))], pose((2535, 520, 1610), (262, 1020, 2660), ry(90)), bouts=[(2300, -1, 14)], w1=.22, sort=(0, 200, 380), t=(.14, .62), arc=(0, 500, 500))
lame_toit('toit_ischio', 'cuisse', 1950, 2720, 0, 340, [('barre_toit_2', Y(0, 340))], pose((2330, 170, 1620), (262, 452, 2000), ry(90)), bouts=[(2560, 1, -24)], sort=(0, 60, 380), t=(.26, .74), arc=(300, 300, 600))
paire('toit_queue', 'torse*', [('pavillon', X(a=2720) + Y(0, 340))], pose((2720, 170, 1620), (560, 210, 3740), ry(80)), sort=(0, 60, 380), t=(.2, .62), arc=(300, 100, 500))
# ---------- dos, bassin, colonne
groupe('hayon', 'torse', [('hayon', Z(b=1130) + Y(-340, 340)), 'plaque_ar', 'jonc_plaque', 'poignee_hayon'], pose((3390, 0, 900), (690, 0, 3420), ry(6)), sort=(420, 0, 60), t=(.12, .58), arc=(500, 0, 300))
paire('hayon_flanc', 'torse*', [('hayon', Z(b=1130) + Y(a=340))], pose((3390, 340, 900), (684, 346, 3420), rz(-30) @ ry(6)), sort=(420, 80, 60), t=(.14, .62), arc=(500, 120, 260))
groupe('hayon_haut', 'torse', [('hayon', Z(a=1130)), 'lunette', 'feu_stop3', 'essuie_ar'], pose((3390, 0, 1130), (640, 0, 3630), ry(176)), sort=(420, 0, 60), t=(.08, .5), cache=.66, ech=.3)
groupe('pc_ar', 'bassin', [('pare_chocs_ar', Y(-420, 420))], pose((3480, 0, 600), (352, 0, 2440)), sort=(300, 0, 0), t=(.3, .75), arc=(300, 0, 200))
groupe('pont_ar', 'bassin', ['pont_ar_d35', 'tambour_d', 'tambour_g', 'plateau_ar_d', 'plateau_ar_g'], pose((2576, 0, 354), (30, 0, 2400), rz(180) @ ry(8)), t=(.18, .62), arc=(0, 0, 100))
groupe('boite', 'dorsale', ['carter_nv3550'], pose((663, 0, 520), (120, 0, 2975), ry(90)), t=(.1, .55))
groupe('pont_av', 'torse', ['pont_av_carter'], pose((60, 0, 354), (500, 0, 3790), ry(-20)), t=(.0, .42))
paire('ressort_av', 'tibia', ['ressort_av_d', 'amortisseur_av_d', 'coupelle_av_d'], pose((20, 455, 570), (268, 440, 640), ry(6)), t=(.3, .8), cache=0)
paire('lames', 'cuisse', ['ressort_ar_d'], pose((2630, 517, 470), (150, 300, 1880), ry(90)), t=(.25, .75), cache=.8, ech=.3)
groupe('silencieux', 'dorsale', ['silencieux'], pose((1954, 300, 408), (468, 0, 2950), ry(90)), t=(.2, .7))
# ---------- ce qui disparaît sous l'armure
groupe('vitres_av', 'torse', ['pare_brise', 'montant_a_d', 'montant_a_g', 'essuie_conducteur', 'essuie_passager', 'gouttiere_d', 'gouttiere_g', 'antenne'], pose((900, 0, 1300), (560, 0, 3700), ry(50)), t=(.04, .44), cache=.6, ech=.55)
groupe('restes', 'dorsale', ['plancher_av', 'plancher_ar', 'longeron_d', 'longeron_g', 'bas_caisse_d', 'bas_caisse_g', 'cote_caisse_d', 'cote_caisse_g', 'montant_b_d', 'montant_b_g', 'passage_roue_ar_d', 'passage_roue_ar_g', 'tablier', 'encadrement_hayon', 'jupe_ar', 'reservoir', 'doublure_aile_d', 'doublure_aile_g', 'custode_int_d', 'custode_int_g', 'caisson_feu_d', 'caisson_feu_g', 'arbre_trans_ar', 'traverse_inf', 'support_optique_d', 'ciel_toit'], pose((1900, 0, 800), (200, 0, 3000), ry(60)), t=(.0, .34), cache=.7, ech=.25)
groupe('habitacle', 'dorsale', ['siege_av_assise_d', 'siege_av_assise_g', 'siege_av_dossier_d', 'siege_av_dossier_g', 'siege_av_appuitete_d', 'siege_av_appuitete_g', 'banquette_assise', 'banquette_dossier', 'tdb_dessus', 'tdb_ossature', 'volant', 'garniture_porte_av_d', 'garniture_porte_av_g', 'garniture_porte_ar_d', 'garniture_porte_ar_g'], pose((1700, 0, 900), (200, 0, 3000)), t=(.0, .30), cache=.7, ech=.25)

groupe('trappe', 'tibia_g', ['trappe_carburant'], np.diag([1., -1., 1., 1.]) @ KM @ np.diag([1., -1., 1., 1.]), sort=(0, -360, 0), t=(.26, .70), arc=(0, -380, 0))
groupe('marque', 'torse', ['monogramme_hayon'], pose((3390, 0, 900), (690, 0, 3420), ry(6)), sort=(420, 0, 60), t=(.12, .58), arc=(500, 0, 300), cache=.5)
