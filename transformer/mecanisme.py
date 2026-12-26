"""Mécanisme voiture <-> robot : le robot est replié DANS la voiture ; chaque tôle est montée sur un os par des charnières et des rails, à l'échelle 1.
Repère de la voiture en mm (avant -X, droite +Y, haut +Z). Un module = une suite de liaisons R(axe, point, clés) ou P(vecteur, clés), clés = [(temps 0..1, valeur)].
F[os] : matrice repos du robot -> voiture. Une tôle à l'instant t : W[os] · F[os]^-1 · J(t) ; à t = 0, W = F et J = 1 : la voiture d'origine."""
import numpy as np
import squelette as Q
from squelette import mat, autour, rx, ry, rz
A = np.asarray; S = np.diag([1., -1., 1., 1.]); inv = np.linalg.inv; T_ = lambda *d: mat(None, d)
def lisse(x): x = np.clip(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10)
def cle(t, K, brusque=False):
    """Valeur d'une liaison : paliers reliés par un mouvement adouci, léger dépassement puis verrouillage."""
    if brusque: return claque(t, K)
    if t <= K[0][0]: return K[0][1]
    for (a, u), (b, v) in zip(K, K[1:]):
        if t < b:
            x = (t - a) / (b - a); return u + (v - u) * (lisse(x) + .012 * np.sin(np.pi * np.clip((x - .72) / .28, 0, 1)) * np.sin(6.2832 * np.clip((x - .72) / .28, 0, 1)))
    return K[-1][1]
DUREE = 14.5      # secondes, voiture -> robot debout
_HORLOGE = ((0., 0.), (1.1, .10), (2.45, .235), (3.4, .312), (3.95, .350), (5.2, .425), (6.6, .51), (8.4, .64), (10.4, .76), (12.8, .90), (14.4, 1.), (DUREE, 1.))
def _horloge():
    from scipy.interpolate import PchipInterpolator
    f = PchipInterpolator(*zip(*_HORLOGE)); return lambda s: float(f(min(max(s, 0.), DUREE)))
ancien = _horloge()      # secondes -> temps mécanique 0..1, celui des clés ci-dessous
def claque(t, K):
    """Petite plaque sur ressort : elle part doucement, tombe sur sa butée, rebondit deux fois."""
    a, b = K[0][0], K[-1][0]; x = float(np.clip((t - a) / (b - a), 0, 1)); c = .66; y = (x / c) ** 2.6 if x < c else 1 - .07 * np.sin(np.pi * (x - c) / .19) if x < c + .19 else 1 - .018 * np.sin(np.pi * (x - c - .19) / (1 - c - .19)); return K[0][1] + (K[-1][1] - K[0][1]) * y
class R:
    def __init__(s, axe, point, *K): s.axe, s.p, s.K = axe, A(point, float), K
    def m(s, t, d=0.): return autour({'x': rx, 'y': ry, 'z': rz}[s.axe](cle(t, s.K, getattr(s, 'claque', False)) + d), s.p)
class P:
    def __init__(s, vec, *K): s.v, s.K = A(vec, float), K
    def m(s, t): return mat(None, s.v * cle(t, s.K, getattr(s, 'claque', False)))
class RV:
    """Pivot autour d'un axe quelconque."""
    def __init__(s, axe, point, *K): s.a, s.p, s.K = A(axe, float), A(point, float), K
    def m(s, t): q = np.radians(cle(t, s.K, getattr(s, 'claque', False))); x, y, z = s.a; k = A([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return autour(np.eye(3) + np.sin(q) * k + (1 - np.cos(q)) * k @ k, s.p)
def bielles(p, a0, phi, *K):
    """Parallélogramme : deux bielles a0 depuis p tournent de phi, le module reste parallèle."""
    p = A(p, float); return [R('x', p, *[(t, phi * k) for t, k in K]), R('x', p + a0, *[(t, -phi * k) for t, k in K])]
# ================= squelette replié
INC = -7.; KT = mat(ry(INC), A([95., 0, 3685]) - ry(INC) @ A([0, 0, 700.])); BAISSE = (-20., 0., -2280.); RENTRE = 808.; COURT = 300.; GUETRE = 1.; COU = -650.; TETE = -136.; MAIN = 330.
def _replie():
    F = {'torse': inv(KT), 'dorsale': T_(*BAISSE)}; b = Q.pivot('bassin'); F['bassin'] = mat(ry(-90), A([1269., 0, 690.]) - ry(-90) @ b); F['lombaire'] = F['bassin']; F['cou'] = F['torse'] @ T_(0, 0, COU); F['tete'] = F['cou'] @ T_(0, 0, TETE)
    for c, s in (('_d', 1), ('_g', -1)):
        F['clav' + c] = F['epauliere' + c] = F['torse'] @ T_(0, -363 * s, 0); e = Q.pivot('bras' + c); q = (F['clav' + c] @ np.r_[e, 1])[:3]; F['bras' + c] = F['avbras' + c] = mat(ry(-90), q - ry(-90) @ e); F['main' + c] = F['avbras' + c] @ T_(0, 0, MAIN)
        F['cuisse' + c] = F['bassin']; F['tibia' + c] = F['bassin'] @ T_(0, 0, COURT); F['pied' + c] = F['tibia' + c] @ T_(0, 0, RENTRE) @ autour(ry(90), Q.pivot('pied' + c)); F['orteil' + c] = F['pied' + c]
    for o, (p, _) in Q.OS.items():
        if o not in F: F[o] = F[p]
    return F
F = _replie()
# ================= modules (décrits à droite ; la gauche est le miroir, avec un léger retard)
MOD = {}      # nom -> (os, module parent ou None, liaisons propres, miroir, retard)
RETARD = (.014, .055)      # le côté gauche suit de près à l'ouverture, puis prend son propre rythme
def _gauche(t, d): return t - d[0] - (d[1] - d[0]) * float(lisse((t - .36) / .22))
def module(nom, os_, J, parent=None, paire=True, gauche=None, retard=RETARD):
    """gauche : autres liaisons pour le côté gauche (mêmes positions finales, autres instants) ; retard : décalage au début et à la fin."""
    if not paire: MOD[nom] = (os_, parent, J, False, (0., 0.)); return
    for c, m, d, j in (('_d', False, (0., 0.), J), ('_g', True, retard, gauche or J)): MOD[nom + c] = (os_ + c if os_ not in ('torse', 'dorsale', 'lombaire', 'bassin') else os_, parent + c if parent and parent + '_d' in MOD else parent, j, m, d)
def decale(L, *paires):
    """Copie d'une suite de liaisons dont les instants sont déplacés : ((ancien début, ancienne fin), (nouveau début, nouvelle fin))."""
    import copy; R_ = []
    for l in L:
        l = copy.copy(l); l.K = [(next((c + (t - a) * (d - c) / (b - a) for (a, b), (c, d) in paires if a <= t <= b), t), v) for t, v in l.K]; R_.append(l)
    return R_
def _suivi(nom, W, t):
    """Deux modules lisent la pose : la guêtre coulisse avec le pied ; le train arrière reste posé au sol, tenu par son bras, puis rejoint le tibia."""
    c = nom[-2:]
    if nom[:-2] == 'guetre': p = Q.pivot('pied' + c); q = (inv(W['tibia' + c]) @ W['pied' + c] @ np.r_[p, 1])[2] - p[2]; return T_(-GUETRE * q, 0, 0)
    if nom[:-2] == 'roue_ar': _LACHE, o = (.245, .285), 'pied'
    else: _LACHE, o = (.25, .37), 'tibia'
    u = float(lisse((_t(nom, t) - _LACHE[0]) / (_LACHE[1] - _LACHE[0]))); s = 1. if c == '_d' else -1.
    if u >= 1: return None
    from rig import quat, matq, slerp
    a = inv(W[o + c] @ inv(F[o + c])) @ T_(0, s * MOD[nom][2][1].m(_t(nom, t))[1, 3], 0); b = J(nom, t); h = np.r_[2576., s * 739., 354., 1.]; r = matq(slerp(quat(a[:3, :3]), quat(b[:3, :3]), u)); x = (a @ h)[:3] * (1 - u) + (b @ h)[:3] * u + [0, 0, (70. if o == 'tibia' else 24.) * np.sin(np.pi * u)]; return mat(r, x - r @ h[:3])
# écarts calculés par simulation.py : inertie, butées et contacts des tôles articulées (degrés, ajoutés à l'angle commandé)
SIM = {}
def _ecart(nom, t):
    if nom not in SIM or not 0. < t < 1.: return None
    i, x, y = SIM[nom]; return i, float(np.interp(t, x, y))
def charge_simulation():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'simulation.json'); SIM.clear()
    if not os.path.exists(f): return
    d = json.load(open(f)); x = A([ancien(k * d['pas']) for k in range(d['n'])])
    for n, (i, y) in d['ecarts'].items(): SIM[n] = (i, x, A(y, float) / 20.)
def _t(nom, t): d = MOD[nom][4]; return t if d[1] == 0. else _gauche(t, d)
def J(nom, t, W=None):
    if W is not None and nom[:-2] in ('guetre', 'arriere', 'roue_ar'):
        m = _suivi(nom, W, t)
        if m is not None: return m
    os_, par, L, mir, d = MOD[nom]; M = np.eye(4) if par is None else J(par, t, W)
    t0 = t; t = _t(nom, t)
    d = _ecart(nom, t0)
    for i, l in enumerate(L): m = l.m(t) if d is None or i != d[0] else l.m(t, d[1]); M = M @ (S @ m @ S if mir else m)
    return M
# ---- accordéon : auvent et pare-brise, trois panneaux de pavillon, hayon
_s = ancien      # instants donnés en secondes
PLIE, DESC = (.07, .35), (_s(8.9), _s(11.3)); RECUL = -120.
module('baie', 'torse', [P((RECUL, 0, 120), (DESC[0] + .08, 0.), (DESC[1] + .03, 1.)), R('y', (540, 0, 1080), (DESC[0], 0.), (DESC[1], 127.5))], paire=False)
module('toit1', 'torse', [R('y', (1010, 0, 1640), (PLIE[0], 0.), (PLIE[1], -90.), (DESC[0], -90.), (DESC[1], -217.5))], 'baie', False)
module('toit2', 'torse', [R('y', (1700, 0, 1545), (PLIE[0], 0.), (PLIE[1], 180.))], 'toit1', False)
module('toit3', 'torse', [R('y', (2410, 0, 1698), (PLIE[0], 0.), (PLIE[1], -180.))], 'toit2', False)
module('hayon', 'torse', [R('y', (3100, 0, 1600), (PLIE[0], 0.), (.16, -8.), (PLIE[1], 104.))], 'toit3', False)
module('hayon_flanc', 'torse', [R('z', (3300, 650, 0), (.38, 0.), (.50, 96.))], 'hayon')
module('hayon_bas', 'torse', [P((26, 0, 0), (.30, 0.), (.38, 1.)), R('y', (3424, 0, 1074), (.34, 0.), (.50, -201.))], 'hayon', False)      # le bas du hayon se rabat par-dehors sur la lunette, face mécanique visible
module('custode_haut', 'torse', [R('x', (0, 702, 1512), (.085, 0.), (.165, -103.))], 'toit3')
# ---- capot : flancs, pétales, dosseret
module('capot_flanc', 'torse', [R('x', (0, 742, 1035), (.03, 0.), (.10, -7.), (.36, -7.), (.46, -24.), (_s(10.2), -24.), (_s(11.2), -13.))], retard=(.014, .065))
module('petale', 'torse', [R('x', (0, 262, 1118), (.40, 0.), (.50, -122.), (_s(9.5), -122.), (_s(10.5), -182.))], 'capot_flanc', retard=(.014, .065))
module('dosseret', 'torse', [R('y', (536, 0, 1128), (.38, 0.), (.48, 80.), (_s(11.7), 80.), (_s(12.9), 7.))], paire=False)
module('pc_flanc', 'torse', [P((-30, 0, 0), (.02, 0.), (.09, 1.)), R('z', (-600, 240, 0), (.50, 0.), (.62, -52.))])
# ---- calandre en trois pans : le centre reste, les ailes de poitrine se replient vers l'arrière et cassent la façade
module('baie_air', 'torse', [P((110, -350, 0), (.45, 0.), (.57, 1.))], paire=False); module('baie_elec', 'torse', [P((110, 330, 0), (.45, 0.), (.57, 1.))], paire=False)      # boîte à air et batterie glissent au centre, à la place du moteur, avant que les coins de la face se replient
module('face', 'torse', [R('z', (-620, 225, 0), (.48, 0.), (.62, -36.))])
module('nez', 'torse', [P((0, 0, -16), (.44, 0.), (.50, 1.))], 'face')
module('pc_centre', 'torse', [P((-34, 0, 10), (.02, 0.), (.09, 1.))], paire=False)
module('pont_av', 'torse', [P((0, 0, 86), (.39, 0.), (.50, 1.))], paire=False); module('pont_bout', 'torse', [P((0, -210, 0), (.45, 0.), (.55, 1.))], 'pont_av')      # demi-trompettes rentrées dans le carter
# ---- aile et roue avant : double triangle
AILE = (20, 118, 150)      # la roue finit centrée sur l'axe de l'épaule, à plat contre le bras
A0 = A([0., 234., -324.]); PB = A([0., 376., 704.])
VOIE = P((0, 105, 0), (.085, 0.), (.155, 1.), (.315, 1.), (.365, 0.))      # la voie s'élargit : l'aile et la roue s'écartent pour laisser sortir le bras
module('aile', 'epauliere', [VOIE, P(AILE, (.37, 0.), (.445, 1.)), *bielles(PB, A0, 54., (.355, 0.), (.44, 1.)), R('x', (0, 610, 380), (.42, 0.), (.48, 9.))])
module('triangle', 'epauliere', [VOIE, P(AILE, (.37, 0.), (.445, 1.)), bielles(PB, A0, 54., (.355, 0.), (.44, 1.))[0]])
module('aile_queue', 'epauliere', [R('z', (386, 838, 0), (.10, 0.), (.17, 172.), (_s(6.35), 172.), (_s(7.3), 104.))], 'aile')
# ---- portes avant sur les avant-bras, arrière sur les cuisses : la porte s'ouvre, replie son cadre, se referme
def portes(n, os_, ecart, t0, dz):
    SERRE = P((0, -140, 0), (t0 + .24, 0.), (t0 + .38, 1.)); module(n, os_, [P((0, ecart, 0), (.085, 0.), (.12, 1.)), SERRE, R('x', (0, 742, 470), (.095, 0.), (.178, -86.), (.212, -100.), (.245, -108.), (.30, -92.), (t0 + .10, -86.), (t0 + .27, -74.), (t0 + .38, 0.))])      # elle s'abat avant la sortie du bras, qui passe au-dessus
    module(n + '_platine', os_, [P((0, ecart, 0), (.085, 0.), (.12, 1.)), SERRE])
    module(n + '_bavette', os_, [R('x', (0, 846, 655), (t0 + .34, 0.), (t0 + .45, -38.))], n)
    module(n + '_epaule', os_, [R('x', (0, 836, 905), (t0 + .20, 0.), (t0 + .31, 46.))], n)
    module(n + '_cadre', os_, [R('x', (0, 806, 1004), (t0 + .08, 0.), (t0 + .22, 115.))], n + '_epaule')
portes('porte_ar', 'cuisse', 26., .27, 0)
# portes avant : elles restent sur leur charnière de montant ; relevées pour laisser sortir les bras, elles finissent en ailes dans le dos
VENTAIL = [P((0, 78, 0), (.02, 0.), (.07, 1.)), P((0, 0, 285), (.05, 0.), (.14, 1.), (_s(7.7), 1.), (_s(9.2), 0.)), R('z', (549, 830, 0), (.03, 0.), (.10, 10.), (_s(7.4), 10.), (_s(8.6), 30.)), R('y', (549, 0, 860), (.05, 0.), (.15, -92.), (_s(7.6), -92.), (_s(9.5), -17.))]
_VG = decale(VENTAIL, ((.45, .75), (.45 + .075, .75 + .075)))      # l'aile gauche se rabat une seconde après la droite
for _n, _k in (('porte_av', 4), ('porte_av_platine', 3), ('porte_av_epaule', 4), ('porte_av_cadre', 4)): module(_n, 'torse', VENTAIL[:_k], gauche=_VG[:_k], retard=(.014, .014))
module('porte_av_bavette', 'torse', [R('x', (0, 846, 655), (_s(8.8), 0.), (_s(9.9), 34.))], 'porte_av', retard=(.014, .085))
for n, os_, e in (('porte_av', 'torse', (0, 0, 0)), ('porte_ar', 'cuisse', (8, 28, 14))):      # éventail : les lames se décalent d'un cran à la fin
    for k, q in enumerate(e): a_, g_ = (10.4, 12.0) if os_ == 'torse' else (9.2, 13.1); module(f'{n}{k + 1}', os_, [P((0, 1, 0), (_s(a_ + .33 * k), 0.), (_s(a_ + .5 + .33 * k), float(q)))], n, gauche=[P((0, 1, 0), (_s(g_ + .27 * k), 0.), (_s(g_ + .45 + .27 * k), float(q)))], retard=(0., 0.))
module('retro', 'torse', [R('z', (742, 846, 0), (.02, 0.), (.08, 78.))], 'porte_av_epaule')
# ---- module arrière : demi-tour sur le tibia
AX = (2820, 0, 700)
module('arriere', 'tibia', [P((-85, 0, 0), (.40, 0.), (.50, 1.), (.62, 0.)), P((70, 0, 290), (.41, 0.), (.54, 1.)), P((0, 1, 0), (.04, 0.), (.115, 250.), (.54, 250.), (.62, 45.)), R('y', AX, (.31, 0.), (.47, 180.))])      # jusqu'à _LACHE, son bras à deux axes le garde posé au sol : voir _suivi
module('montant_d', 'tibia', [R('x', (0, 818, 1002), (.20, 0.), (.32, 158.))], 'arriere')
# ---- talon : pare-chocs et jupe, rigides sur le pied ; retours latéraux
_C = (3408., 436., 612.); _B = (F['tibia_d'] @ np.r_[Q.pivot('tibia_d') + A([470., 16., -470.]), 1.])[:3]
module('talon', 'tibia', [P((_B[0] - _C[0], 0, 0), (.24, 0.), (.36, 1.)), P((0, _B[1] - _C[1], _B[2] - _C[2]), (.10, 0.), (.25, 1.)), R('y', _C, (.05, 0.), (.15, -90.))])      # le pare-chocs passe derrière le mollet
module('talon_ext', 'tibia', [R('z', (3408, 640, 0), (.36, 0.), (.46, 84.))], 'talon')
module('talon_int', 'tibia', [R('z', (3420, 232, 0), (.34, 0.), (.44, -96.))], 'talon')
_L = (F['pied_d'] @ np.r_[Q.pivot('pied_d'), 1.])[:3] - A([2576., 739., 354.])
module('roue_ar', 'pied', [P((_L[0], 0, _L[2]), (0., 1.), (1., 1.)), P((0, 1, 0), (.04, 0.), (.115, 250.), (.292, 250.), (.33, _L[1])), P((430, 0, 0), (.252, 0.), (.292, 1.), (.328, 1.), (.366, 0.))])
module('differentiel', 'bassin', [P((-1196, 0, 0), (.30, 0.), (.52, 1.))], paire=False)
module('trompette', 'bassin', [P((0, -140, 0), (.04, 0.), (.10, 1.))], 'differentiel')
module('boite', 'dorsale', [R('y', (372, 0, 540), (.60, 0.), (.74, 90.))], paire=False)
# organes neufs qui se déploient sur rail (posés au repos du robot : liaisons écrites dans le repère de la voiture)
module('guetre', 'tibia', [P((-RENTRE * GUETRE, 0, 0), (0., 1.), (1., 0.))])      # suit le pied : voir _suivi
module('rotule', 'tibia', [P((0, 0, 118), (0., 1.), (.22, 1.), (.32, 0.))])
module('spalliere', 'epauliere', [P((0, -44, -122), (0., 1.), (.52, 1.), (.62, 0.)), R('x', (0, 560, 900), (0., -70.), (.54, -70.), (.66, 0.))])
# volets de carrure : coques de mollet poussées vers l'extérieur puis basculées, manches d'avant-bras qui tournent autour du bras sur leurs bagues
_a = lambda o, *p: (F[o] @ np.r_[Q.pivot(o) + A(p, float), 1.])[:3]
_mollet = lambda y, a, b, x: [P((0, y, 0), (0., 1.), (_s(b), 1.), (_s(b + .34), 0.)), P((0, 0, -60), (_s(b - .3), 0.), (_s(b), 1.), (_s(b + .34), 1.), (_s(b + .75), 0.)), R('x', _a('tibia_d', -250, x, 0), (0., 0.), (_s(b), 0.), (_s(b + .30), a), (_s(b + .45), a), (_s(b + .80), 0.))]      # sortie d'un coup, puis verrouillage
module('volet_mollet_e', 'tibia', _mollet(-190, 9., 8.0, 290), gauche=_mollet(-190, 9., 12.75, 290), retard=(0., 0.))
module('volet_mollet_i', 'tibia', _mollet(120, -9., 8.45, -270), gauche=_mollet(120, -9., 13.1, -270), retard=(0., 0.))
module('volet_manche_e', 'avbras', [P((0, -200, 0), (0., 1.), (.36, 1.), (.44, 0.)), R('x', _a('avbras_d', 0, 0, 0), (0., 96.), (.37, 96.), (.47, 0.)), P((0, 78, 0), (.34, 0.), (.38, 1.), (.47, 1.), (.52, 0.))])
module('volet_manche_i', 'avbras', [P((0, 60, 0), (0., 1.), (_s(5.25), 1.), (_s(5.6), 0.)), R('x', _a('avbras_d', 0, 0, 0), (0., -40.), (_s(5.25), -40.), (_s(5.9), 0.)), P((0, -80, 0), (_s(5.0), 0.), (_s(5.25), 1.), (_s(5.9), 1.), (_s(6.3), 0.))])
# pied : la moitié extérieure (flasque et bras de fourche) monte sur sa glissière, la roue arrière passe dessous et se loge dans la cheville, puis tout redescend et se verrouille
ECART_F = P((0, 270, 0), (.165, 0.), (.214, 1.), (.372, 1.), (.398, 0.))      # la flasque sort d'abord du mollet, monte, redescend, se plaque
OUVRE = P((0, 0, 790), (.212, 0.), (.262, 1.), (.325, 1.), (.375, 0.))
module('flasque_e', 'pied', [P((0, -150, 0), (0., 1.), (.13, 1.), (.20, 0.)), ECART_F, OUVRE]); module('fourche_e', 'tibia', [P((0, -110, 0), (0., 1.), (.13, 1.), (.20, 0.)), ECART_F, OUVRE], 'guetre')
module('dome', 'pied', [P((-110, 0, 0), (0., 1.), (.14, 1.), (.22, 0.))]); module('volet_pied_e', 'pied', [P((0, -190, 0), (0., 1.), (.36, 1.), (.42, 0.))]); module('volet_pied_i', 'pied', [P((0, 60, 0), (0., 1.), (.22, 1.), (.31, 0.))])
for n, s, k in (('bequille_i', -1, (.19, .28)), ('bequille_e', 1, (.365, .44))): module(n, 'pied', [R('y', _a('pied_d', 84 * Q.PIED, 0, (176 - 330) * Q.PIED), (0., -104.), (k[0], -104.), (k[1], 0.))], 'flasque_e' if s > 0 else None)
module('volet_bras_e', 'bras', [P((0, -270, -70), (0., 1.), (_s(5.35), 1.), (_s(5.7), 0.))], retard=(.014, .045)); module('volet_bras_i', 'bras', [P((0, 30, -70), (0., 1.), (_s(5.9), 1.), (_s(6.25), 0.))], retard=(.014, .045))
module('organes_bras', 'bras', [P((0, 0, -230), (0., 1.), (_s(6.5), 1.), (_s(6.9), 0.))], retard=(.014, .045))
def fixe(os_): return A(np.eye(4)) if os_ not in MOD else inv(F[MOD[os_][0]]) @ J(os_, 1.)
# ---- écailles des tôles (dessin : ecailles.py ; courses relevées sur la tôle : ecailles.json)
# vagues (secondes, à droite puis à gauche) : la jambe d'appui d'abord, la poitrine pendant l'arrêt, le dos pendant la poussée, les bras dès qu'ils sont libres, l'autre jambe une fois posée
VAGUES = dict(porte_ar=((8.7, 10.6), (13.0, 14.35)), arriere=((9.2, 10.4), (13.2, 14.3)), nez=((8.3, 9.9), (9.1, 10.9)), torse=((9.4, 11.0),) * 2, aile=((11.6, 13.3), (9.3, 11.2)), aile_queue=((12.2, 13.6), (10.2, 11.6)), porte_av=((10.6, 12.4), (12.1, 14.0)),
              capot_flanc=((11.3, 12.9), (12.2, 13.7)), petale=((10.7, 11.9), (11.6, 12.9)), dosseret=((12.9, 14.2),) * 2, hayon=((11.2, 11.9),) * 2, toit3=((11.3, 12.7),) * 2, toit2=((12.0, 13.4),) * 2, toit1=((12.7, 14.2),) * 2)
def _ecailles():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ecailles.json'); D = np.random.RandomState(5)
    for r in json.load(open(f)) if os.path.exists(f) else []:
        par = r['base'] if r['base'] + ('_d' if r['paire'] else '') in MOD else None; os_ = MOD[r['base'] + ('_d' if r['paire'] else '')][0] if par else r['base']; os_ = os_[:-2] if r['paire'] and os_.endswith('_d') else os_
        v = VAGUES[max((k for k in VAGUES if r['base'].startswith(k)), key=len)]; C = []
        for a, b in v:      # chaque plaque a son départ et sa durée : coulissement seul, ou retournement qui claque sur sa butée
            d = .32 + .55 * D.rand() ** 1.5; t0 = a + (b - a - d) * D.rand(); C.append([P(r['v'], (_s(t0), 0.), (_s(t0 + d * .8), 1.))] + ([RV(r['axe'], r['p'], (_s(t0 - .03), 0.), (_s(t0 + d), 180.))] if 'axe' in r else [])); C[-1][-1].claque = True
            if 'n' in r: C[-1].insert(0, P(A(r['n']) * r['l'] * .95, (_s(t0 - .08), 0.), (_s(t0 + d * .30), 1.), (_s(t0 + d * .46), 1.), (_s(t0 + d * .68), 0.)))      # la trappe sort de son logement avant de basculer
        module(r['nom'], os_, C[0], par, r['paire'], gauche=C[1], retard=(0., 0.))
_ecailles()
def _verifie():
    for n, (o, p, L, m, d) in MOD.items():
        f = max([k[0] for l in L for k in l.K if l.K[-1][0] == k[0]] or [0.]); g = _t(n, 1.)
        if n[:-2] not in ('guetre', 'roue_ar') and f > g + 1e-6: raise SystemExit(f'{n} : dernière clé {f:.3f} après la fin {g:.3f}')
_verifie()
def pose_tole(os_):
    """Matrice voiture -> repos du robot, pour une tôle montée sur l'os ou le module."""
    return inv(F[os_]) if os_ in F else inv(F[MOD[os_][0]]) @ J(os_, 1.)
_FIN = {}
charge_simulation()
def modules(W, t):
    """Matrices repos -> monde de tous les modules, pour les os W, t = secondes / DUREE."""
    o = {}; t = ancien(t * DUREE)
    for n, (os_, *_r) in MOD.items():
        if n not in _FIN: _FIN[n] = inv(J(n, 1.)) @ F[os_]
        o[n] = W[os_] @ inv(F[os_]) @ J(n, t, W) @ _FIN[n]
    return o
if __name__ == '__main__':
    p = lambda M, v: (M @ np.r_[v, 1])[:3].round().astype(int)
    for o in ('torse', 'dorsale', 'bassin', 'tete', 'bras_d', 'avbras_d', 'main_d', 'cuisse_d', 'tibia_d', 'pied_d', 'orteil_d'): print(o, p(F[o], Q.pivot(o)))
    for n, a, b in (('baie', (546, 0, 1198), (1035, 0, 1573)), ('toit1', (995, 0, 1550), (1697, 0, 1605)), ('toit2', (1700, 0, 1605), (2400, 0, 1618)), ('toit3', (2410, 0, 1618), (3100, 0, 1613)), ('hayon', (3110, 0, 1610), (3400, 0, 702)), ('custode_haut_d', (2600, 830, 1000), (2600, 700, 1560)), ('hayon_flanc_d', (3380, 650, 900), (3300, 823, 900)),
                    ('petale_d', (0, 250, 1100), (0, 0, 1130)), ('dosseret', (536, 0, 1130), (150, 0, 1120)), ('aile_d', (0, 739, 354), (0, 739, 713)), ('porte_av_d', (549, 830, 1000), (1625, 850, 655)), ('porte_av_cadre_d', (800, 830, 1000), (1200, 690, 1540)), ('porte_ar_cadre_d', (1800, 830, 1000), (1800, 690, 1540)), ('porte_ar_bavette_d', (1800, 850, 655), (1800, 780, 461)), ('arriere_d', (2576, 739, 354), (3299, 830, 1000)), ('pied_d', (3480, 610, 500), (3480, 610, 700)), ('talon_int_d', (3440, 0, 600), (3440, 232, 600)), ('differentiel', (2500, 0, 354), (2672, 0, 354)), ('boite', (372, 0, 540), (978, 0, 560)), ('dorsale', (-245, 0, 374), (375, 0, 1038)), ('retro_d', (742, 850, 1190), (742, 1100, 1190))):
        K = pose_tole(n); print(f'{n:18}', p(K, a), p(K, b))
