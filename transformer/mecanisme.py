"""Mécanisme voiture <-> robot : le robot est replié DANS la voiture ; chaque tôle est montée sur un os par des charnières et des rails, à l'échelle 1.
Repère de la voiture en mm (avant -X, droite +Y, haut +Z). Un module = une suite de liaisons R(axe, point, clés) ou P(vecteur, clés), clés = [(temps 0..1, valeur)].
F[os] : matrice repos du robot -> voiture. Une tôle à l'instant t : W[os] · F[os]^-1 · J(t) ; à t = 0, W = F et J = 1 : la voiture d'origine."""
import numpy as np
import squelette as Q
from squelette import mat, autour, rx, ry, rz
A = np.asarray; S = np.diag([1., -1., 1., 1.]); inv = np.linalg.inv; T_ = lambda *d: mat(None, d)
def lisse(x): x = np.clip(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10)
def cle(t, K):
    """Valeur d'une liaison : paliers reliés par un mouvement adouci, léger dépassement puis verrouillage."""
    if t <= K[0][0]: return K[0][1]
    for (a, u), (b, v) in zip(K, K[1:]):
        if t < b:
            x = (t - a) / (b - a); return u + (v - u) * (lisse(x) + .012 * np.sin(np.pi * np.clip((x - .72) / .28, 0, 1)) * np.sin(6.2832 * np.clip((x - .72) / .28, 0, 1)))
    return K[-1][1]
class R:
    def __init__(s, axe, point, *K): s.axe, s.p, s.K = axe, A(point, float), K
    def m(s, t): return autour({'x': rx, 'y': ry, 'z': rz}[s.axe](cle(t, s.K)), s.p)
class P:
    def __init__(s, vec, *K): s.v, s.K = A(vec, float), K
    def m(s, t): return mat(None, s.v * cle(t, s.K))
def bielles(p, a0, phi, *K):
    """Parallélogramme : deux bielles a0 depuis p tournent de phi, le module reste parallèle."""
    p = A(p, float); return [R('x', p, *[(t, phi * k) for t, k in K]), R('x', p + a0, *[(t, -phi * k) for t, k in K])]
# ================= squelette replié
INC = -7.; KT = mat(ry(INC), A([95., 0, 3685]) - ry(INC) @ A([0, 0, 700.])); BAISSE = (-20., 0., -2280.); RENTRE = 380.; COU = -650.; TETE = -136.; MAIN = 290.
def _replie():
    F = {'torse': inv(KT), 'dorsale': T_(*BAISSE)}; b = Q.pivot('bassin'); F['bassin'] = mat(ry(-90), A([1269., 0, 690.]) - ry(-90) @ b); F['lombaire'] = F['bassin']; F['cou'] = F['torse'] @ T_(0, 0, COU); F['tete'] = F['cou'] @ T_(0, 0, TETE)
    for c, s in (('_d', 1), ('_g', -1)):
        F['clav' + c] = F['epauliere' + c] = F['torse'] @ T_(0, -363 * s, 0); e = Q.pivot('bras' + c); q = (F['clav' + c] @ np.r_[e, 1])[:3]; F['bras' + c] = F['avbras' + c] = mat(ry(-90), q - ry(-90) @ e); F['main' + c] = F['avbras' + c] @ T_(0, 0, MAIN)
        F['cuisse' + c] = F['tibia' + c] = F['bassin']; F['pied' + c] = F['tibia' + c] @ T_(0, 0, RENTRE) @ autour(ry(90), Q.pivot('pied' + c)); F['orteil' + c] = F['pied' + c]
    for o, (p, _) in Q.OS.items():
        if o not in F: F[o] = F[p]
    return F
F = _replie()
# ================= modules (décrits à droite ; la gauche est le miroir, avec un léger retard)
MOD = {}      # nom -> (os, module parent ou None, liaisons propres, miroir, retard)
def module(nom, os_, J, parent=None, paire=True):
    if not paire: MOD[nom] = (os_, parent, J, False, 0.); return
    for c, m, d in (('_d', False, 0.), ('_g', True, .014)): MOD[nom + c] = (os_ + c if os_ not in ('torse', 'dorsale', 'lombaire', 'bassin') else os_, parent + c if parent and parent + '_d' in MOD else parent, J, m, d)
def J(nom, t):
    os_, par, L, mir, d = MOD[nom]; M = np.eye(4) if par is None else J(par, t)
    for l in L: m = l.m(t - d); M = M @ (S @ m @ S if mir else m)
    return M
# ---- accordéon : auvent et pare-brise, trois panneaux de pavillon, hayon
PLIE, DESC = (.07, .35), (.62, .80); RECUL = -300.
module('baie', 'torse', [P((RECUL, 0, -40), (DESC[0] + .08, 0.), (DESC[1] + .03, 1.)), R('y', (540, 0, 1080), (DESC[0], 0.), (DESC[1], 127.5))], paire=False)
module('toit1', 'torse', [R('y', (1010, 0, 1640), (PLIE[0], 0.), (PLIE[1], -90.), (DESC[0], -90.), (DESC[1], -217.5))], 'baie', False)
module('toit2', 'torse', [R('y', (1700, 0, 1545), (PLIE[0], 0.), (PLIE[1], 180.))], 'toit1', False)
module('toit3', 'torse', [R('y', (2410, 0, 1698), (PLIE[0], 0.), (PLIE[1], -180.))], 'toit2', False)
module('hayon', 'torse', [R('y', (3100, 0, 1600), (PLIE[0], 0.), (PLIE[1], 104.))], 'toit3', False)
module('hayon_flanc', 'torse', [R('z', (3300, 650, 0), (.38, 0.), (.50, 96.))], 'hayon')
module('custode_haut', 'torse', [R('x', (0, 702, 1512), (.10, 0.), (.26, -103.))], 'toit3')
# ---- capot : flancs, pétales, dosseret
module('capot_flanc', 'torse', [R('x', (0, 742, 1035), (.03, 0.), (.10, -7.), (.36, -7.), (.46, -24.), (.72, -24.), (.84, -13.))])
module('petale', 'torse', [R('x', (0, 262, 1118), (.40, 0.), (.50, -122.), (.70, -122.), (.82, -171.))], 'capot_flanc')
module('dosseret', 'torse', [R('y', (536, 0, 1128), (.38, 0.), (.48, 80.), (.74, 80.), (.85, 7.))], paire=False)
module('pc_flanc', 'torse', [P((-30, 0, 0), (.02, 0.), (.09, 1.)), R('z', (-560, 240, 0), (.50, 0.), (.60, -6.))])
module('pc_centre', 'torse', [P((-34, 0, 10), (.02, 0.), (.09, 1.))], paire=False)
module('pont_av', 'torse', [P((0, 0, 86), (.16, 0.), (.30, 1.))], paire=False)
# ---- aile et roue avant : double triangle
A0 = A([0., 234., -324.]); PB = A([0., 376., 704.])
module('aile', 'epauliere', [*bielles(PB, A0, 54., (.17, 0.), (.36, 1.)), R('x', (0, 610, 380), (.36, 0.), (.46, 9.))])
module('triangle', 'epauliere', [bielles(PB, A0, 54., (.17, 0.), (.36, 1.))[0]])
module('aile_queue', 'epauliere', [R('z', (386, 838, 0), (.30, 0.), (.42, 104.))], 'aile')
# ---- portes avant sur les avant-bras, arrière sur les cuisses : la porte s'ouvre, replie son cadre, se referme
def portes(n, os_, ecart, t0, dz):
    module(n, os_, [P((0, ecart, 0), (t0, 0.), (t0 + .06, 1.)), R('x', (0, 742, 470), (t0 + .02, 0.), (t0 + .12, -74.), (t0 + .27, -74.), (t0 + .38, 0.))])
    module(n + '_platine', os_, [P((0, ecart, 0), (t0, 0.), (t0 + .06, 1.))])
    module(n + '_bavette', os_, [R('x', (0, 846, 655), (t0 + .34, 0.), (t0 + .45, -38.))], n)
    module(n + '_epaule', os_, [R('x', (0, 836, 905), (t0 + .20, 0.), (t0 + .31, 46.))], n)
    module(n + '_cadre', os_, [R('x', (0, 806, 1004), (t0 + .08, 0.), (t0 + .22, 115.))], n + '_epaule')
portes('porte_av', 'avbras', 96., .10, 0); portes('porte_ar', 'cuisse', 26., .27, 0)
for n, os_, e in (('porte_av', 'avbras', (30, 6, 18)), ('porte_ar', 'cuisse', (8, 28, 14))):      # éventail : les lames se décalent d'un cran à la fin
    for k, q in enumerate(e): module(f'{n}{k + 1}', os_, [P((0, 1, 0), (.80 + .02 * k, 0.), (.87 + .02 * k, float(q)))], n)
module('retro', 'avbras', [R('z', (742, 846, 0), (.02, 0.), (.08, 78.))], 'porte_av_epaule')
# ---- module arrière : demi-tour sur le tibia
AX = (2820, 0, 700)
module('arriere', 'tibia', [P((0, 1, 0), (.15, 0.), (.21, 250.), (.50, 250.), (.58, 34.)), R('y', AX, (.18, 0.), (.38, -180.))])
module('montant_d', 'tibia', [R('x', (0, 818, 1002), (.20, 0.), (.32, 158.))], 'arriere')
# ---- talon : pare-chocs et jupe, rigides sur le pied ; retours latéraux
module('talon', 'pied', [P((0, 0, 0), (0, 0.), (1, 0.))])
module('talon_int', 'pied', [R('z', (3420, 232, 0), (.34, 0.), (.44, -96.))])
module('differentiel', 'bassin', [P((-1196, 0, 0), (.30, 0.), (.52, 1.))], paire=False)
module('boite', 'dorsale', [R('y', (372, 0, 540), (.60, 0.), (.74, 90.))], paire=False)
# organes neufs qui se déploient sur rail (posés au repos du robot : liaisons écrites dans le repère de la voiture)
module('guetre', 'tibia', [P((-430, 0, 0), (0., 1.), (.35, 1.), (.45, 0.))])
module('rotule', 'tibia', [P((0, 0, 118), (0., 1.), (.50, 1.), (.60, 0.))])
module('spalliere', 'epauliere', [P((0, -44, -122), (0., 1.), (.36, 1.), (.48, 0.)), R('x', (0, 560, 900), (0., -70.), (.40, -70.), (.54, 0.))])
def fixe(os_): return A(np.eye(4)) if os_ not in MOD else inv(F[MOD[os_][0]]) @ J(os_, 1.)
def pose_tole(os_):
    """Matrice voiture -> repos du robot, pour une tôle montée sur l'os ou le module."""
    return inv(F[os_]) if os_ in F else inv(F[MOD[os_][0]]) @ J(os_, 1.)
_FIN = {}
def modules(W, t):
    """Matrices repos -> monde de tous les modules, pour les os W."""
    o = {}
    for n, (os_, *_r) in MOD.items():
        if n not in _FIN: _FIN[n] = inv(J(n, 1.)) @ F[os_]
        o[n] = W[os_] @ inv(F[os_]) @ J(n, t) @ _FIN[n]
    return o
if __name__ == '__main__':
    p = lambda M, v: (M @ np.r_[v, 1])[:3].round().astype(int)
    for o in ('torse', 'dorsale', 'bassin', 'tete', 'bras_d', 'avbras_d', 'main_d', 'cuisse_d', 'tibia_d', 'pied_d', 'orteil_d'): print(o, p(F[o], Q.pivot(o)))
    for n, a, b in (('baie', (546, 0, 1198), (1035, 0, 1573)), ('toit1', (995, 0, 1550), (1697, 0, 1605)), ('toit2', (1700, 0, 1605), (2400, 0, 1618)), ('toit3', (2410, 0, 1618), (3100, 0, 1613)), ('hayon', (3110, 0, 1610), (3400, 0, 702)), ('custode_haut_d', (2600, 830, 1000), (2600, 700, 1560)), ('hayon_flanc_d', (3380, 650, 900), (3300, 823, 900)),
                    ('petale_d', (0, 250, 1100), (0, 0, 1130)), ('dosseret', (536, 0, 1130), (150, 0, 1120)), ('aile_d', (0, 739, 354), (0, 739, 713)), ('porte_av_d', (549, 830, 1000), (1625, 850, 655)), ('porte_av_cadre_d', (800, 830, 1000), (1200, 690, 1540)), ('porte_ar_cadre_d', (1800, 830, 1000), (1800, 690, 1540)), ('porte_ar_bavette_d', (1800, 850, 655), (1800, 780, 461)), ('arriere_d', (2576, 739, 354), (3299, 830, 1000)), ('pied_d', (3480, 610, 500), (3480, 610, 700)), ('talon_int_d', (3440, 0, 600), (3440, 232, 600)), ('differentiel', (2500, 0, 354), (2672, 0, 354)), ('boite', (372, 0, 540), (978, 0, 560)), ('dorsale', (-245, 0, 374), (375, 0, 1038)), ('retro_d', (742, 850, 1190), (742, 1100, 1190))):
        K = pose_tole(n); print(f'{n:18}', p(K, a), p(K, b))
