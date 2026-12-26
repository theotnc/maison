"""Armure : chaque tôle ou organe de la Jeep est découpé dans le repère de la voiture, puis monté sur un module articulé (mecanisme.py) ou directement sur un os."""
import numpy as np
import squelette as Q, mecanisme as M
from squelette import rx, ry, rz, mat, autour
A = np.asarray
def couper(prims, plans):
    """Garde la partie n·p <= d de chaque demi-espace (n, d) ; triangles coupés proprement, attributs interpolés."""
    out = []
    for m, V, N, F in prims:
        V, N, F = V.astype(np.float64), N.astype(np.float64), F.astype(np.int64)
        for n, d in plans:
            d = d + .5      # les morceaux se recouvrent d'un demi-millimètre de chaque côté : pas de jour clair le long des découpes quand la voiture est fermée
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
def lisible(nom, prims):
    """Roues gauches : la voiture les tient d'une symétrie, qui met les inscriptions des flancs à l'envers ; retournées d'avant en arrière autour de leur axe, elles se lisent."""
    if nom == 'antenne':      # mât de 3 mm grossi à 6 : plus fin, il scintille à l'image
        return [(m, np.c_[(V[:, :2] - V[:, :2].mean(0)) * 1.8 + V[:, :2].mean(0), V[:, 2]].astype(np.float32), N, F) if m == 'chrome' else (m, V, N, F) for m, V, N, F in prims]
    if nom not in ('pneu_avg', 'pneu_arg', 'cache_moyeu_avg', 'cache_moyeu_arg'): return prims
    c = 0. if nom.endswith('avg') else 2576.; r = A([-1, 1, 1], np.float32); return [(m, V * r + A([2 * c, 0, 0], np.float32), N * r, F[:, ::-1]) for m, V, N, F in prims]
# plans : x<, x>, y<, y>, z<, z>
def X(a=None, b=None): return [p for p in ((((-1, 0, 0), -a) if a is not None else None), (((1, 0, 0), b) if b is not None else None)) if p]
def Y(a=None, b=None): return [p for p in ((((0, -1, 0), -a) if a is not None else None), (((0, 1, 0), b) if b is not None else None)) if p]
def Z(a=None, b=None): return [p for p in ((((0, 0, -1), -a) if a is not None else None), (((0, 0, 1), b) if b is not None else None)) if p]
GR = []      # (nom, module ou os, pièces [(id, plans)])
def groupe(nom, os_, pieces, **k): GR.append(dict(nom=nom, os=os_, pieces=[(p, []) if isinstance(p, str) else p for p in pieces], K=M.pose_tole(os_), **k))
def miroir(p):
    i, pl = (p, []) if isinstance(p, str) else p; j = i[:-2] + '_g' if i.endswith('_d') else i[:-2] + '_d' if i.endswith('_g') else i[:-1] + 'g' if i.endswith(('_avd', '_ard')) else i.replace('droit', 'gauche')
    return j, [((n[0], -n[1], n[2]), d) for n, d in pl]
def paire(nom, os_, pieces, **k):
    """Décrit à droite ; la gauche est le miroir (y -> -y)."""
    groupe(nom + '_d', os_ if os_ in Q.OS or os_ in M.MOD else os_ + '_d', pieces, **k); groupe(nom + '_g', os_ if os_ in Q.OS or os_ in M.MOD else os_ + '_g', [miroir(p) for p in pieces], **k)
def biais(x0, z0, x1, z1):
    """Garde le côté gauche du trait (x0, z0) -> (x1, z1), vu depuis la droite de la voiture (x vers l'arrière)."""
    d = A([x1 - x0, z1 - z0], float); n = A([d[1], -d[0]]) / np.linalg.norm(d); return [((n[0], 0, n[1]), float(n @ [x0, z0]))]
def oppose(pl): return [(tuple(-A(n, float)), -d) for n, d in pl]
# ================= poitrine : toute la face avant de la Jeep, à sa place
FACE = ['calandre', 'porte_calandre', 'radiateur25', 'condenseur', 'echangeur_air25', 'traverse_sup'] + [f'{n}_{c}' for n in ('phare', 'clignotant_av', 'feu_lateral', 'support_optique') for c in 'dg']
CENTRE = [i for i in FACE if not i.endswith(('_d', '_g'))]; groupe('face_c', 'torse', [(i, Y(-225, 225)) for i in CENTRE]); paire('face', 'face', [(i, Y(a=225)) for i in CENTRE] + [i for i in FACE if i.endswith('_d')])
groupe('baie_moteur', 'torse', ['filtre_gazole', 'vase_expansion25', 'servofrein', 'maitre_cylindre']); groupe('baie_air', 'baie_air', ['boite_air_haut', 'boite_air_bas', 'conduit_air25']); groupe('baie_elec', 'baie_elec', ['batterie', 'bac_batterie', 'boitier_fusibles', 'lave_glace'])
groupe('capot_nez', 'torse', [('capot', X(b=-300) + Y(-225, 225)), 'logo_capot']); paire('nez', 'nez', [('capot', X(b=-300) + Y(a=225))])
paire('capot_flanc', 'capot_flanc', [('capot', X(a=-300) + Y(a=262))]); paire('petale', 'petale', [('capot', X(-300, 150) + Y(0, 262))]); groupe('dosseret', 'dosseret', [('capot', X(a=150) + Y(-262, 262))])
groupe('pc_centre', 'pc_centre', [('pare_chocs_av', Y(-240, 240)), ('jupe_av', Y(-240, 240)), 'plaque_av']); paire('pc_flanc', 'pc_flanc', [('pare_chocs_av', Y(a=240)), 'embout_pc_av_d', ('jupe_av', Y(a=240))])
groupe('pont_av', 'pont_av', [('pont_av_carter', Y(-300, 300))]); paire('pont_bout', 'pont_bout', [('pont_av_carter', Y(a=300)), 'ressort_av_d', 'amortisseur_av_d', 'coupelle_av_d'])
# ================= accordéon du dos
groupe('baie', 'baie', ['pare_brise', 'auvent', 'essuie_conducteur', 'essuie_passager', ('montant_a_d', X(b=1040)), ('montant_a_g', X(b=1040))])
TO = ['pavillon', 'rail_toit_d', 'rail_toit_g', 'barre_toit_1', 'barre_toit_2', 'gouttiere_d', 'gouttiere_g']
for n, a, b in (('toit1', None, 1704), ('toit2', 1704, 2410), ('toit3', 2410, None)): groupe(n, n, [(i, X(a, b)) for i in TO])
groupe('hayon', 'hayon', [('hayon', Y(-650, 650) + Z(a=1060)), ('lunette', Y(-650, 650)), 'feu_stop3', 'essuie_ar']); groupe('hayon_bas', 'hayon_bas', [('hayon', Y(-650, 650) + Z(b=1060)), 'plaque_ar', 'jonc_plaque', 'poignee_hayon', 'monogramme_hayon', 'serrure_hayon']); paire('hayon_flanc', 'hayon_flanc', [('hayon', Y(a=650)), ('lunette', Y(a=650))])
BD = [((1, 0, 0), 3130.)]
paire('custode_haut', 'custode_haut', [('custode_d', X(2410, 3130) + Z(a=1000)), ('vitre_custode_d', X(a=2410))])
# ================= épaules
AV = ['aile_av_d', 'elargisseur_av_d', 'baguette_aile_d']
paire('aile', 'aile', [(i, X(b=386)) for i in AV] + ['repetiteur_d']); paire('aile_queue', 'aile_queue', [(i, X(a=386)) for i in AV])
groupe('antenne', 'aile_queue_g', ['antenne'])
paire('roue_av', 'aile', ['pneu_avd', 'jante_avd', 'cache_moyeu_avd', 'disque_d', 'moyeu_av_d', 'etrier_d', 'plaquettes_d'])
# ================= portes : cinq lames taillées en biais, une bavette, une épaule, un cadre
VO = X(b=852) + Z(1004, 1268)
def lames(n, os_, src, traits, z0=655., z1=905., plus=()):
    B = [biais(*t) for t in traits]
    for k in range(len(B) + 1): paire(f'{n}{k + 1}', f'{os_}{k + 1}', [(i, p + Z(z0, z1) + ([] if k == len(B) else B[k]) + (oppose(B[k - 1]) if k else [])) for i, p in src] + (list(plus) if k == 0 else []))
T1 = [(900, 655, 1010, 905), (1330, 655, 1220, 905)]; T2 = [(1790, 655, 1880, 905), (2130, 655, 2050, 905)]
lames('porte_av', 'porte_av', [('porte_av_d', [])], T1, plus=['monogramme_droit']); lames('porte_ar', 'porte_ar', [('porte_ar_d', []), ('custode_d', X(b=2250))], T2)
paire('porte_av_epaule', 'porte_av_epaule', [('porte_av_d', Z(905, 1004)), ('porte_av_d', VO), ('triangle_retro_d', []), 'poignee_ext_av_d', 'barillet_av_d']); paire('retro', 'retro', ['retro_d'])
paire('porte_av_bavette', 'porte_av_bavette', [('porte_av_d', Z(b=655)), 'baguette_porte_av_d', ('bas_caisse_d', X(b=1580))])
paire('porte_av_cadre', 'porte_av_cadre', [('porte_av_d', X(a=852) + Z(a=1004)), ('porte_av_d', X(b=852) + Z(a=1268)), 'vitre_porte_av_d', 'coulisse_av_d', ('montant_a_d', X(a=1040))])
paire('porte_ar_epaule', 'porte_ar_epaule', [('porte_ar_d', Z(905, 1004)), ('custode_d', X(b=2250) + Z(905, 1004))]); paire('porte_ar_bavette', 'porte_ar_bavette', [('porte_ar_d', Z(b=655)), ('custode_d', X(b=2250) + Z(b=655)), 'baguette_porte_ar_d', ('bas_caisse_d', X(a=1580)), ('elargisseur_ar_d', X(b=2250))])
paire('porte_ar_cadre', 'porte_ar_cadre', ['poignee_ext_ar_d', ('porte_ar_d', Z(a=1004)), ('custode_d', X(b=2410) + Z(a=1004)), 'vitre_porte_ar_d', 'coulisse_ar_d', 'vitre_fixe_ar_d', ('vitre_custode_d', X(b=2410))])
# ================= module arrière, talon
CU = [('custode_d', X(a=2250) + Z(b=1000)), ('elargisseur_ar_d', X(a=2250))]
groupe('trappe', 'arriere_g', ['trappe_carburant']); paire('custode', 'arriere', [*CU, 'feu_ar_d']); paire('montant_d', 'montant_d', [('custode_d', X(a=3130) + Z(a=1000))])
paire('roue_ar', 'roue_ar', ['pneu_ard', 'jante_ard', 'cache_moyeu_ard', 'tambour_d', 'plateau_ar_d']); paire('essieu', 'roue_ar', [('pont_ar_d35', Y(a=560))]); paire('trompette', 'trompette', [('pont_ar_d35', Y(300, 560))]); groupe('differentiel', 'differentiel', [('pont_ar_d35', Y(-300, 300))])
paire('talon', 'talon', [('pare_chocs_ar', Y(232, 640)), ('jupe_ar', Y(232, 640))]); paire('talon_ext', 'talon_ext', [('pare_chocs_ar', Y(a=640)), 'embout_pc_ar_d', ('jupe_ar', Y(a=640))]); paire('talon_int', 'talon_int', [('pare_chocs_ar', Y(0, 232)), ('jupe_ar', Y(0, 232))])
# ================= ventre : le bloc VM, entier, avec ses accessoires
VENTRE = [f'{n}25' for n in 'bloc plaque_adaptation brides_culasse couvre_culasse joint_couvre_culasse bouchon_huile vilebrequin pignon_vilo pignon_cames pignon_injection pompe_vide carter_distrib damper carter_huile support_filtre filtre_huile jauge rampe_huile collecteur_adm turbo ecran_turbo tubes_turbo coude_admission vanne_egr pompe_injection injecteurs tubes_hp retour_fuite bougies_prechauffage pompe_eau poulie_eau collecteur_eau boitier_thermostat courroie galet1_ galet2_ tendeur alternateur support_alternateur pompe_da support_da support_ventilateur poulie_ventilateur visco ventilateur demarreur separateur_huile compresseur'.split()]
VENTRE = [v.replace('_25', '_25') for v in VENTRE] + ['joint_culasse25_1', 'joint_culasse25_2', 'joint_culasse25_3', 'joint_culasse25_4']
groupe('ventre', 'dorsale', VENTRE); groupe('boite', 'boite', ['carter_nv3550'])
import ecailles
if any('_e0' in n for n in M.MOD): ecailles.monter(GR, M)
