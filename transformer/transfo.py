"""Chorégraphie voiture -> robot. corps(t) rend la matrice de chaque os, t de 0 (voiture) à 1 (robot debout). Les tôles suivent par mecanisme.modules(W, t).
1. La voiture s'ouvre, les mains puis les pieds se posent, les bras soulèvent la caisse : c'est le torse qui mène (_sol).
2. Genou gauche au sol, pied droit devant, arrêt sous le poids, main sur la cuisse, poussée, le pied arrière rejoint : c'est le bassin qui mène (_lever).
Le lever suit une prise de vue réelle (CMU Mocap, sujet 114, prise 02 : se relever en passant par un genou ; sujet 111, prise 07 pour l'inclinaison du buste sous une charge) : ordre des appuis, hauteurs de bassin et inclinaisons
relevés image par image, puis ralentis de racine(3,0 m / 0,92 m) = 1,8, le rapport des durées entre deux corps de tailles différentes soumis à la même pesanteur."""
import numpy as np
import squelette as Q, mecanisme as M, animation as an, mains as Mn
from squelette import mat, autour, euler, rx, ry, rz
from rig import matq, quat, slerp, lisse, rampe
from animation import cles_posees as cles
from mecanisme import ancien, DUREE
A = np.asarray; XF = 304.
def local(W, o):
    p, c = Q.OS[o]; L = np.linalg.inv(W[p]) @ W[o]; return quat(L[:3, :3]), (L @ np.r_[c, 1])[:3] - c
def remonte(q, d, c): R = matq(q); return mat(R, A(c) + d - R @ c)
def mele(a, b, u): return slerp(a[0], b[0], u), a[1] + (b[1] - a[1]) * u
_T0 = (M.F['torse'] @ np.r_[Q.pivot('torse'), 1])[[0, 2]]; _L0 = {o: local(M.F, o) for o, (p, _) in Q.OS.items() if p}
class _Nu:      # squelette seul, quand aucun modèle n'est encore construit
    def squelette(s, p):
        from rig import Rig
        return Rig.squelette(s, p)
def debout(t=0.):
    if an.R0 is None: an.R0 = _Nu()
    return _debout(t)
# pose finale : poids sur la jambe droite, hanche poussée de ce côté, épaules penchées à l'inverse, jambe gauche souple et pied ouvert, dos un peu voûté, bras lourds et dissymétriques
POSE = dict(bassin=(4., 3., -7.), lombaire=(-2.6, -5., 2.5), dorsale=(-3.4, -7., 4.5), torse=(-2., -6., 4.5), cou=(1.4, -6., 2.), tete=(2.4, 17., 5.), y=96., z=-176.)
# bras libres : ils pendent. Angles dans le repère du sol, en secondes du film, jamais par rapport au buste : quand il se penche, ils restent sous l'épaule et balancent (écart, balancement vers l'avant, vrille, coude)
BRAS = {'_g': ([(7.0, 30.), (7.6, 29.), (8.3, 22.), (9.0, 17.), (10.2, 15.), (11.4, 14.), (12.6, 16.), (13.8, 12.5), (15.0, 13.)], [(7.0, 3.), (7.6, 6.), (8.2, 4.), (9.4, -13.), (10.3, -21.), (11.1, -17.), (11.9, -6.), (12.85, 4.), (14.1, -1.5), (15.4, .5)], 7., [(7.0, 37.), (7.6, 35.), (8.3, 24.), (9.4, 15.), (10.4, 13.), (11.5, 17.), (12.9, 25.), (14.2, 20.5), (15.5, 22.)]),
        '_d': ([(8.6, 26.), (10.4, 24.), (11.1, 18.), (12.5, 17.5), (13.8, 14.5), (15.0, 15.)], [(8.6, 4.), (10.4, 6.), (11.1, 0.), (11.95, -6.), (13.15, 5.), (14.4, -.5), (15.6, 1.)], 4., [(8.6, 40.), (10.4, 36.), (11.2, 28.), (12.05, 25.), (13.3, 32.), (14.5, 29.), (15.7, 30.)])}
PREND = {'_g': (6.7, 7.7), '_d': (8.7, 9.3)}      # passage de la pose clé à la pose pendante ; à droite, la main tient alors le genou
def _pend(c, W, vrai):
    """Rotation du bras dans son parent et flexion du coude, bras pendant sous l'épaule."""
    g = 1 if c == '_d' else -1; e, b, v, k = BRAS[c]; r, p, q = _vie(vrai - DUREE - .25); t = W['torse'][:3, :3]; cap = np.degrees(np.arctan2(t[1, 0], t[1, 1])); return W['clav' + c][:3, :3].T @ rz(cap) @ euler((g * (cles(vrai, e) + 1.2 * r), cles(vrai, b) + 1.8 * p + 1.2 * q * g, g * v)), cles(vrai, k) + 2.6 * q + 1.4 * r
LACET = {'_d': 11., '_g': 27.}      # ouverture des pieds
def _vie(t):
    """Ce qui continue de bouger quand il est debout : respiration, report du poids, regard. t : secondes après DUREE ; commence avant la fin du lever, pour qu'il ne se fige jamais."""
    a = float(lisse(rampe(t, -1.6, .6))); r = lambda T, f: np.sin(2 * np.pi * (t / T + f)); return a * r(3.4, .05), a * r(6.1, .30), a * r(4.7, .62)
def _clav_fin(g, r): return (g * -(1.2 + 1.5 * r), 0, 0)
def _tete_fin(t):
    r, p, q = _vie(t - .1); k = float(lisse(rampe(t, .2, 1.7))); c, h = POSE['cou'], POSE['tete']; return (c[0], c[1] - .9 * r, c[2] + 2.2 * q + 1.5 * k), (h[0] - 1.6 * p - 1.5 * k, h[1] + .5 * r - 1.5 * k, h[2] + 4. * q - 3. * k)      # il finit par regarder devant lui
def _debout(t):
    """Pose finale, vivante. t : secondes après DUREE, négatif pendant le lever."""
    r, p, q = _vie(t); o = POSE; P = {'racine': ((o['bassin'][0] + 1.2 * p, o['bassin'][1] + .3 * r, o['bassin'][2] + .9 * q), (XF - 7. * q, o['y'] + 44. * p, o['z'] + 8. * r - 14. * p * p))}
    for n, kr, kt, kl in (('lombaire', -.6, -.3, -.5), ('dorsale', -.8, 1.0, -.9), ('torse', -.4, 1.3, -.8)): e = o[n]; P[n] = (e[0] + kr * p, e[1] + kt * r, e[2] + kl * q)
    P['+dorsale'] = P['+torse'] = (0, 0, -55.); P['+cou'] = (0, 0, -70.); P['cou'], P['tete'] = _tete_fin(t)
    for c, g in (('_d', 1), ('_g', -1)): P['clav' + c] = _clav_fin(g, r); an.doigts(P, c, [.34, .38, .42, .46], .6, .32)
    W = an.R0.squelette(P)
    for c in ('_d', '_g'): P['bras' + c], k = _pend(c, W, t + DUREE); P['avbras' + c] = (0, k, 0)
    W = an.R0.squelette(P)
    for c, g in (('_d', 1), ('_g', -1)):
        M_ = an.pied(c, (XF + 76 - g * 130, g * 730), 0., -g * LACET[c]); f = np.radians(LACET[c] * .75 + 4.); Q.deux_os(W, 'cuisse' + c, 'tibia' + c, 'pied' + c, (M_ @ np.r_[Q.pivot('pied' + c), 1])[:3], A([-np.cos(f), g * np.sin(f), 0]), M_[:3, :3]); P['orteil' + c] = (0, 0., 0)
    Q.enfants(W, P, ['pied_d', 'pied_g']); return W, P
# instants de chaque os : (début, fin) du passage de la pose repliée à la pose libre
TPS = {'torse': (.46, .69), 'dorsale': (.45, .69), 'lombaire': (.49, .72), 'clav': (.352, .428), 'epauliere': (.355, .435), 'bras': (.18, .36), 'avbras': (.20, .34), 'main': (.18, .29), 'cou': (.50, .67), 'tete': (.52, .70), 'cuisse': (.3, .5), 'tibia': (.3, .5), 'pied': (.3, .5), 'orteil': (.3, .5)}
def u_(o, t):
    b = o[:-2] if o.endswith(('_d', '_g')) else o; a, z = TPS.get(b, (.22, .36)); d = .014 if o.endswith('_g') else 0.; return float(lisse(rampe(t, a + d, z + d)))
def corps(t, mains=True):
    """Matrice de chaque os. t > 1 : le robot debout, immobile. mains=False : bras seuls, avant le jeu des poignets et des doigts (mains.py)."""
    s = t * DUREE; W1, P1 = debout(s - DUREE)
    if s > DUREE: W = W1
    else: W = _sol(s) if s <= S_H else _lever(s, W1, P1); DEFAUT.clear(); DEFAUT.update({k: W.pop(k) for k in list(W) if k.startswith('defaut')})
    return Mn.applique(W, s) if mains else W
S_H = 5.2      # passage du torse au bassin comme racine (s)
def _membres(W, t, L1):
    """Os pendus au corps : de la pose repliée à la pose donnée (L1 : os -> transformation locale)."""
    for o, (p, c) in Q.OS.items():
        if o in W: continue
        q, d = mele(_L0[o], L1(o), u_(o, t)); W[o] = W[p] @ remonte(q, d, c)
def _sol(s):
    """La caisse reste posée sur ses roues avant tant que les mains ne sont pas plantées ; la main droite se pose la première, la caisse penche, puis les deux bras poussent."""
    t = ancien(s); W1, _ = debout(0.); W = {}; pt = Q.pivot('torse')
    x = cles(s, [(0, _T0[0]), (3.95, _T0[0]), (4.7, -70.), (5.2, -50.), (5.6, -30.)]); z = cles(s, [(0, _T0[1]), (3.95, _T0[1]), (4.25, 400.), (4.45, 415.), (4.9, 660.), (5.2, 850.), (5.6, 1090.)])
    pi = cles(s, [(0, 7.), (3.95, 7.), (4.4, 3.), (4.9, 6.), (5.3, 3.), (5.6, 1.)]); ro = cles(s, [(0, 0.), (3.6, 0.), (4.3, 4.5), (4.8, 1.), (5.3, -2.), (5.6, -2.)]); ya = cles(s, [(0, 0.), (3.9, 0.), (4.5, -4.), (5.2, 1.), (5.6, 2.)]); y = cles(s, [(0, 0.), (3.95, 0.), (4.5, -70.), (5.2, -40.), (5.6, -60.)])
    R = rz(ya) @ ry(pi) @ rx(ro); W['torse'] = mat(R, A([x, y, z]) - R @ pt)
    for o in ('torse', 'dorsale', 'lombaire'): p, c = Q.OS[o]; q, d = _L0[o]; W[p] = W[o] @ np.linalg.inv(remonte(q, d, c))
    lib = _libre(s, None); _membres(W, t, lambda o: (quat(euler(lib[o])), np.zeros(3)) if o in lib else local(W1, o))
    for c in ('_d', '_g'): _jambe_repliee(W, c, t)
    _mains(W, t, s); return W
def _pose(W):
    """Bassin : position du pivot et angles (tangage, roulis, lacet), sans blocage à 90°."""
    R = W[:3, :3]; r = np.arcsin(np.clip(-R[1, 2], -1, 1)); return (W @ np.r_[Q.pivot('bassin'), 1])[:3], np.degrees([np.arctan2(R[0, 2], R[2, 2]), r, np.arctan2(R[1, 0], R[1, 1])])
def _bati(e): return ry(e[0]) @ rx(e[1]) @ rz(e[2])
class _Dep:      # état mesuré au changement de racine : la suite en repart avec la même vitesse
    d = None
def _depart():
    if _Dep.d is None:
        a, b = _sol(S_H - .02), _sol(S_H); f = {}
        for n, g in (('bassin', lambda W: np.r_[_pose(W['bassin'])]), ('torse', lambda W: _pose(W['torse'])[1])):
            u, v = (np.concatenate([np.ravel(k) for k in g(x)]) if n == 'bassin' else g(x) for x in (a, b)); f[n] = v, (v - u) / .02
        for c in ('_d', '_g'): f['genou' + c] = (b['tibia' + c] @ np.r_[Q.pivot('tibia' + c), 1])[:3], ((b['tibia' + c] @ np.r_[Q.pivot('tibia' + c), 1])[:3] - (a['tibia' + c] @ np.r_[Q.pivot('tibia' + c), 1])[:3]) / .02
        _Dep.d = f
    return _Dep.d
def _courbe(s, K, v0=None):
    """Clés datées, tangentes monotones ; v0 : vitesse imposée au départ, éteinte en une demi-seconde."""
    y = cles(s, K); return y if v0 is None or s >= K[0][0] + .6 else y + A(v0) * (s - K[0][0]) * (1 - (s - K[0][0]) / .6) ** 2 - _pente(K) * (s - K[0][0]) * (1 - (s - K[0][0]) / .6) ** 2
def _pente(K): return (cles(K[0][0] + .004, K) - cles(K[0][0], K)) / .004
# ================= le lever, en secondes
GENOU_G = A([1101., -520., 432.]); POINTE = 2535.      # genou gauche au sol ; pivot des orteils arrière, posé depuis la voiture
T_GENOU, T_LEVE, T_POSE, T_POUSSE, T_DECOLLE, T_REJOINT = 6.35, 6.55, 7.95, 9.75, 11.45, 12.8      # genou au sol, pied droit levé, posé, début de poussée, pied gauche décollé, posé
def _choc(s, *L):
    """Le corps encaisse un appui : il s'enfonce, remonte, se tasse. L'effort monte en .3 s, la vitesse ne saute pas."""
    return sum(an.choc(s, t0, a, *(f or (1.35, .38))) * float(lisse(rampe(s, t0 - .02, t0 + (.55 if f else .30)))) for t0, a, *f in L)
_TEMPO = ((7.9, 7.9), (8.3, 8.3), (8.55, 8.62), (8.75, 9.05), (8.95, 9.65), (9.2, 10.22), (9.55, 10.62), (9.95, 10.96), (10.5, 11.4), (11.1, 11.92), (11.65, 12.33), (12.25, 12.8), (12.95, 13.3), (14.5, 14.5))
def _tempo():
    from scipy.interpolate import PchipInterpolator
    f = PchipInterpolator(*zip(*_TEMPO)); return lambda s: float(f(s)) if 7.9 < s < 14.5 else s
tempo = _tempo()      # secondes du film -> secondes des clés du lever : la main prend le genou, le buste plonge aussitôt et la montée part dans cet élan, puis dure
def reel(v):
    """Instant du film où tombe la clé v."""
    from scipy.optimize import brentq; return brentq(lambda s: tempo(s) - v, 7.9, 14.5) if 7.9 < v < 14.5 else v
R_REJOINT = reel(T_REJOINT)
def _lever(s, W1, P1):
    t = ancien(s); vrai = s; s = tempo(s); W = {}; D = _depart(); fin, fe = _pose(W1['bassin']); (d0, v0), (e0, w0) = D['bassin'], D['torse']; ft = _pose(W1['torse'])[1]
    k = lambda i, *K: _courbe(s, [(S_H, d0[i]), *K], v0[i])
    x = k(0, (5.9, 1235.), (6.35, 1185.), (7.2, 1150.), (7.95, 1100.), (8.5, 1132.), (9.2, 1172.), (9.7, 1186.), (10.35, 1075.), (10.9, 890.), (11.45, 680.), (12.1, 470.), (12.8, 345.), (13.6, fin[0] + 12), (DUREE, fin[0]))
    y = k(1, (5.9, -90.), (6.45, -170.), (7.2, -215.), (7.95, -120.), (8.6, -84.), (9.2, -52.), (9.75, -8.), (10.35, 74.), (10.9, 190.), (11.45, 265.), (12.1, 270.), (12.8, 150.), (13.5, -20.), (DUREE, fin[1]))
    z = k(2, (5.85, 1500.), (6.35, 1745.), (7.0, 1770.), (7.95, 1790.), (8.6, 1758.), (9.2, 1722.), (9.65, 1700.), (10.2, 1762.), (10.6, 1900.), (11.0, 2180.), (11.45, 2580.), (11.95, 2900.), (12.5, fin[2] - 25), (12.8, fin[2] - 10), (13.6, fin[2] + 4), (DUREE, fin[2])) + _choc(vrai, (T_GENOU, 46.), (T_POSE, 60.), (R_REJOINT, 40., .85, .5))
    p = k(3, (5.9, -80.), (6.35, -62.), (7.2, -30.), (7.95, -14.), (8.35, -11.5), (9.2, -13.5), (9.75, -17.), (10.35, -24.), (10.9, -27.), (11.45, -20.), (12.1, -9.), (12.8, -3.), (DUREE, fe[0])); r = k(4, (6.35, 5.), (7.2, 8.), (7.95, 3.), (9.2, -.5), (10.35, -4.), (11.0, -7.), (11.7, -6.), (12.4, -8.), (12.8, -2.), (13.4, 2.), (DUREE, fe[1])); l = k(5, (6.35, -3.), (7.2, 9.), (7.95, 13.), (9.2, 11.), (10.35, 9.), (11.45, 6.), (12.3, -8.), (12.8, -9.), (13.6, -1.), (DUREE, fe[2]))
    R = _bati((p, r, l)); pb = Q.pivot('bassin'); W['bassin'] = mat(R, A([x, y, z]) - R @ pb)
    # buste : il part vers l'avant avant le bassin, reste penché pendant la poussée et se redresse en dernier
    h = lambda i, *K: _courbe(s, [(S_H, e0[i]), *K], w0[i])
    tp = h(0, (5.9, -3.), (6.35, -13.), (7.2, -17.), (7.95, -13.), (8.6, -18.), (9.2, -24.), (9.75, -31.), (10.35, -39.), (10.9, -42.), (11.45, -35.), (12.1, -24.), (12.8, -17.), (13.5, ft[0] - 4.), (DUREE, ft[0])) + _choc(vrai, (T_GENOU, 2.5), (T_POSE, 5.), (R_REJOINT, 2.2, .85, .5))
    tr = h(1, (5.9, 2.), (6.35, -3.), (7.2, 6.), (7.95, 1.), (9.2, -3.), (10.35, -5.), (11.0, -3.), (11.8, 3.), (12.8, 2.), (13.4, -1.), (DUREE, ft[1])) + _choc(vrai, (T_POSE + .05, 2.5), (R_REJOINT + .05, -1.4, .85, .5)); tl = h(2, (5.9, 3.), (6.6, -7.), (7.4, -9.), (8.2, 3.), (9.2, 7.), (10.35, 11.), (11.2, 8.), (12.2, -5.), (12.8, -6.), (13.7, 1.), (DUREE, ft[2]))
    rel = R.T @ _bati((tp, tr, tl)); w = lisse(rampe(s, 5.7, 8.6)); parts = A([0., 90 / 97, 7 / 97]) * (1 - w) + A([.30, .40, .30]) * w; M_ = W['bassin']; fait = 0.
    for o, part, (a, b) in zip(('lombaire', 'dorsale', 'torse'), parts, ((6.1, 7.6), (6.35, 8.3), (7.0, 8.9))):      # la colonne se redéploie étage par étage
        g = matq(slerp(A([1., 0, 0, 0]), quat(rel), fait)).T @ matq(slerp(A([1., 0, 0, 0]), quat(rel), min(fait + part, 1.))); fait += part; q, d = slerp(quat(g), local(W1, o)[0], float(lisse(rampe(s, 13., 14.4)))), mele(_L0[o], local(W1, o), float(lisse(rampe(s, a, b))))[1]; M_ = W[o] = M_ @ remonte(q, d, Q.OS[o][1])
    lib = _libre(s, P1, vrai)
    def tenue(o):
        if o not in lib: return local(W1, o)
        q, c = quat(euler(lib[o])), o[-2:]; w = float(lisse(rampe(vrai, *PREND[c]))) if o[:-2] in ('bras', 'avbras') else 0.
        if w > 0: b, k = _pend(c, W, vrai); q = slerp(q, quat(b if o[:-2] == 'bras' else ry(k)), w)      # la gravité prend la main sur les clés
        return q, local(W1, o)[1] if o in ('cou', 'tete') else np.zeros(3)
    _membres(W, t, tenue)
    _jambe_avant(W, W1, s, t); _jambe_arriere(W, W1, s, t); _mains(W, t, s); _cuisse(W, s, vrai)
    for c in ('_d', '_g'): m = W['clav' + c]; W['epauliere' + c] = m @ autour(Q.epaule(m[:3, :3].T @ W['bras' + c][:3, :3], u_('epauliere' + c, t)), Q.pivot('epauliere' + c))
    return W
def _libre(s, P1, vrai=0.):
    """Bras libres, chacun à son rythme : le droit va chercher la cuisse, le gauche fait balancier. Doigts ouverts au contact."""
    P = {}; K = {'_d': ([(0, 30.), (6.2, 30.), (7.2, 34.), (8.4, 20.), (11.6, 16.), (12.6, 19.), (13.6, 11.), (DUREE, 12.)], [(0, 46.), (5.9, 46.), (6.7, 24.), (7.5, 30.), (8.4, 48.), (11.0, 40.), (11.8, 6.), (12.6, -14.), (13.4, 2.), (DUREE, -3.)], [(0, 30.), (5.9, 40.), (7.4, 62.), (8.4, 58.), (11.2, 34.), (12.2, 40.), (13.2, 24.), (DUREE, 27.)]),
                 '_g': ([(0, 30.), (6.4, 32.), (7.3, 44.), (8.3, 27.), (9.2, 25.), (10.5, 38.), (11.6, 34.), (12.7, 17.), (13.8, 13.), (DUREE, 12.)], [(0, 46.), (6.3, 44.), (7.1, 8.), (8.0, 17.), (9.2, -10.), (10.2, -35.), (10.9, -41.), (11.7, 4.), (12.5, 22.), (13.4, -8.), (DUREE, -3.)], [(0, 30.), (6.2, 36.), (7.2, 40.), (8.4, 30.), (9.6, 34.), (10.8, 20.), (12.0, 48.), (13.0, 30.), (DUREE, 27.)])}
    for c, g in (('_d', 1), ('_g', -1)):
        b, a, e = (cles(s, k) for k in K[c]); P['bras' + c] = (g * b, a, g * 5.); P['avbras' + c] = (0, e, 0); P['main' + c] = (0, 0, 0); P['clav' + c] = (0, 0, 0)
        o = [(0, .9), (2.6, .9), (3.5, .05), (6.2, .07), (7.4, .30), (8.2, .22), (8.7, .40), (10.9, .44), (11.4, .30), (12.0, .5), (13.2, .30), (DUREE, .34)] if g > 0 else [(0, .9), (2.8, .9), (3.9, .05), (6.5, .07), (7.5, .55), (9.2, .40), (10.4, .86), (11.4, .80), (12.6, .30), (13.6, .40), (DUREE, .34)]
        an.doigts(P, c, [cles(s - .06 * i, o) + .04 * i * lisse(rampe(s, 12.5, DUREE)) for i in range(4)], .8, cles(s, [(0, .8), (3.4, .1), (6.5, .1), (8.0, .3), (DUREE, .32)]))
    if P1 is None: return P
    # l'épaule droite monte sous l'effort ; la tête regarde le genou, puis devant elle dès que le corps monte, puis le pied qui se pose
    P['clav_d'] = (-cles(s, [(8.4, 0.), (9.6, 5.), (10.7, 4.), (11.6, 0.)]), 0, 0); P['clav_g'] = (cles(s, [(8.0, 0.), (9.4, -2.), (10.9, 3.), (12.2, 0.)]), 0, 0)
    P['cou'] = (cles(s, [(7.0, 0.), (8.3, -3.), (9.6, 2.), (11.4, 3.), (12.6, -2.), (13.4, 1.)]), cles(s, [(5.9, 0.), (7.1, 5.), (7.8, -3.), (8.5, -9.), (9.2, -4.), (10.1, 9.), (11.0, 15.), (11.9, 8.), (12.6, -5.), (13.4, -3.)]), cles(s, [(6.4, 0.), (7.2, 5.), (8.2, -9.), (9.2, -6.), (10.2, 3.), (11.3, -3.), (12.4, 9.), (13.3, 3.)]))
    P['tete'] = (cles(s, [(7.0, 0.), (8.3, -4.), (9.7, 3.), (12.5, -3.), (13.5, 2.)]), cles(s, [(5.9, 0.), (7.1, 9.), (7.8, -5.), (8.45, -13.), (9.2, -5.), (10.2, 15.), (11.1, 24.), (12.0, 12.), (12.7, -4.), (13.5, 11.)]), cles(s, [(6.4, 0.), (7.2, 8.), (8.2, -14.), (9.2, -8.), (10.3, 5.), (11.3, -4.), (12.45, 15.), (13.4, 4.)]))
    f = float(lisse(rampe(s, 12.6, 14.3))); u = vrai - DUREE
    if f > 0:
        r_ = _vie(u)[0]; B = dict(zip(('cou', 'tete'), _tete_fin(u)))
        for c, g in (('_d', 1), ('_g', -1)): B['clav' + c] = _clav_fin(g, r_)
        for o, v in B.items(): P[o] = tuple(A(P[o]) * (1 - f) + A(v) * f)
    return P
DEFAUT = {}      # défaut d'allonge des jambes et des bras à la dernière pose calculée (mm)
_H, _K, _C = (Q.pivot(o) for o in ('cuisse_d', 'tibia_d', 'pied_d')); _RENTRE = np.linspace(0, 1, 81)
_LT = A([np.linalg.norm(_K + [0, 0, M.COURT * f] - _H) for f in _RENTRE]); _LS = A([np.linalg.norm(_C + [0, 0, M.RENTRE * f] - _K) for f in _RENTRE])      # longueurs de la cuisse et de la jambe selon la part rentrée
def _pied(c, s, tg, pli=None, x=None, y=None, lacet=0.):
    """Pied qui roule sur ses orteils posés en x : tg < 0 talon levé. Rend cheville, orientation, pli des orteils."""
    g = 1 if c == '_d' else -1; R = rz(lacet) @ ry(tg); o = Q.pivot('orteil' + c) - Q.pivot('pied' + c); return A([x, y, 138.]) - R @ o, R, -tg if pli is None else pli
def _mini(x, lo, e=130.): return x if x > lo + e else lo if x < lo - e else lo + (x - lo + e) ** 2 / (4 * e)      # butée de coulisse abordée en douceur
def _pose_jambe(W, c, G, C, Rp, pli, e_=130.):
    """Jambe donnée par le genou et la cheville : cuisse et tibia coulissent pour les joindre."""
    h = (W['cuisse' + c] @ np.r_[Q.pivot('cuisse' + c), 1])[:3]; f = np.interp(-_mini(np.linalg.norm(G - h), _LT[-1], e_), -_LT, _RENTRE); e = np.interp(-_mini(np.linalg.norm(C - G), _LS[-1], e_), -_LS, _RENTRE); W['defaut' + c] = max(Q.deux_os(W, 'cuisse' + c, 'tibia' + c, 'pied' + c, C, G - h, Rp, (M.COURT * f, M.RENTRE * e), 1), 0.); W['orteil' + c] = W['pied' + c] @ autour(ry(pli), Q.pivot('orteil' + c)); W['genou' + c] = G
def _genou(h, C, lt, ls, avant, souple=0.):
    """Genou au bout d'une cuisse lt et d'une jambe ls, du côté donné ; les longueurs grandissent, en douceur, avant que la jambe soit tendue : un genou qui passe par la ligne droite sauterait."""
    d = C - h; D = np.linalg.norm(d); u = d / D; L = lt + ls; D_ = D * (1.012 + .02 * souple); k = (L + D_ + np.sqrt((L - D_) ** 2 + (70. + 250. * souple) ** 2)) / 2 / L; lt, ls = lt * k, ls * k; n = avant - u * (avant @ u); n /= np.linalg.norm(n); a = np.clip((lt * lt + D * D - ls * ls) / (2 * D * lt), -1, 1); return h + lt * (u * a + n * np.sqrt(1 - a * a))
def _jambe_repliee(W, c, t):
    """Voiture : les pieds descendent à plat entre les roues écartées, puis les genoux s'ouvrent vers l'extérieur, jambes rentrées."""
    g = 1 if c == '_d' else -1; t_ = t - (.020 if g < 0 else 0.); W['defaut' + c] = 0.
    if t_ <= .10: return
    cp = Q.pivot('pied' + c); h = (W['cuisse' + c] @ np.r_[Q.pivot('cuisse' + c), 1])[:3]; p0 = (M.F['pied' + c] @ np.r_[cp, 1])[:3]; sol = A([2985., g * 455., cp[2] - Q.SOL]); cib = p0 + (sol - p0) * float(lisse(rampe(t_, .11, .235))); w = float(lisse(rampe(t_, .10, .19))); D = np.linalg.norm(cib - h)
    u = (cib - h) / D; n = np.cross(u, [0, 1., 0]); n /= np.linalg.norm(n); o = np.cross(n, u); o = o * g if o[1] > 0 else -o * g; ph = np.radians(cles(t_, [(0, 180.), (.16, 180.), (.29, 104.), (.44, 112.)])); lt, ls = _LT[-1], _LS[-1]; L = (lt + ls + D * 1.012 + np.sqrt((lt + ls - D * 1.012) ** 2 + 50. ** 2)) / 2; f = float(np.interp(-L, -(_LT + _LS), _RENTRE)); f = 1 - w + f * w
    P0 = {k: W[k + c].copy() for k in ('cuisse', 'tibia')}; W['defaut' + c] = Q.deux_os(W, 'cuisse' + c, 'tibia' + c, 'pied' + c, cib, n * np.cos(ph) + o * np.sin(ph), ry(0.), (M.COURT * f, M.RENTRE * f), 1); W['orteil' + c] = W['pied' + c].copy()
    if w < 1:
        for k in P0: v = Q.pivot(k + c); x = (P0[k] @ np.r_[v, 1])[:3] * (1 - w) + (W[k + c] @ np.r_[v, 1])[:3] * w; r = matq(slerp(quat(P0[k][:3, :3]), quat(W[k + c][:3, :3]), w)); W[k + c] = mat(r, x - r @ v)
def _allonge(s, a, b): f = float(lisse(rampe(s, a, b))); return _LT[-1] * (1 - f) + _LT[0] * f, _LS[-1] * (1 - f) + _LS[0] * f
def _jambe_avant(W, W1, s, t):
    """Droite : prend appui sur ses orteils, passe devant genou en tête, se pose talon d'abord, puis porte tout le poids."""
    c = '_d'; h = (W['cuisse_d'] @ np.r_[Q.pivot('cuisse_d'), 1])[:3]; D = _depart(); F = W1['pied_d']; cp = Q.pivot('pied_d'); fin = (F @ np.r_[cp, 1])[:3]; tg = cles(s, [(S_H, 0.), (5.7, -8.), (T_LEVE, -46.), (6.95, -34.), (7.55, 8.), (T_POSE - .06, 13.), (T_POSE + .12, 0.), (DUREE, 0.)]); q = rampe(s, T_LEVE, T_POSE); C, R, pli = _pied(c, s, tg, None, POINTE, 455., 0.); pli = max(pli, 0.) * (1 - float(lisse(rampe(s, T_LEVE, 7.3))))
    if q > 0: C = _trajet(s, [(T_LEVE, C if q <= 0 else _pied(c, s, -46., None, POINTE, 455.)[0]), (7.0, (1750., 640., 760.)), (7.5, (820., 760., 640.)), (T_POSE - .06, fin + [30, 0, 62.]), (T_POSE + .12, fin)]) if s < T_POSE + .12 else fin; R = matq(slerp(quat(R), quat(rz(-LACET['_d'] * lisse(q)) @ ry(tg)), 1.))
    R = R if s < T_POSE + .12 else matq(slerp(quat(rz(-LACET['_d'])), quat(F[:3, :3]), lisse(rampe(s, T_POSE + .12, T_POSE + .6))))
    lt, ls = _allonge(s, 6.3, 7.7); v = A([-1., .30, 0.]) + A([.45, .55, -.55]) * (1 - lisse(rampe(s, S_H, 6.5))); G = _genou(h, C, lt, ls, v, float(lisse(rampe(s, 5.9, 6.4)) * (1 - lisse(rampe(s, 6.9, 7.8))))); f_ = lisse(rampe(s, 13.2, 14.3)); G = G * (1 - f_) + (W1['tibia_d'] @ np.r_[Q.pivot('tibia_d'), 1])[:3] * f_; w = lisse(rampe(s, S_H, 5.95)); G = D['genou_d'][0] + D['genou_d'][1] * (s - S_H) * (1 - w) if w <= 0 else (D['genou_d'][0] + D['genou_d'][1] * min(s - S_H, .3)) * (1 - w) + G * w; _pose_jambe(W, c, G, C, R, pli, 1. + 129. * float(lisse(rampe(s, S_H, S_H + .3))))
def _jambe_arriere(W, W1, s, t):
    """Gauche : le genou se pose, porte le corps, puis les orteils poussent ; le pied décolle quand la jambe avant est presque tendue."""
    c = '_g'; h = (W['cuisse_g'] @ np.r_[Q.pivot('cuisse_g'), 1])[:3]; D = _depart(); F = W1['pied_g']; cp = Q.pivot('pied_g'); fin = (F @ np.r_[cp, 1])[:3]; tg = cles(s, [(S_H, 0.), (5.6, -16.), (T_GENOU, -65.), (9.7, -65.), (10.6, -54.), (T_DECOLLE, -66.), (11.95, -38.), (12.5, 6.), (T_REJOINT - .06, 9.), (T_REJOINT + .12, 0.), (DUREE, 0.)]); C, R, pli = _pied(c, s, tg, None, POINTE, -455., 0.); pli = max(pli, 0.) * (1 - float(lisse(rampe(s, T_DECOLLE, 12.3))))
    if s > T_DECOLLE: C = _trajet(s, [(T_DECOLLE, _pied(c, s, -66., None, POINTE, -455.)[0]), (11.95, (1930., -560., 830.)), (12.42, (1010., -690., 580.)), (T_REJOINT - .06, fin + [92, 0, 92.]), (T_REJOINT + .12, fin)]) if s < T_REJOINT + .12 else fin; q = lisse(rampe(s, T_DECOLLE, T_REJOINT)); R = rz(LACET['_g'] * q) @ ry(tg)
    R = R if s < T_REJOINT + .12 else matq(slerp(quat(rz(LACET['_g'])), quat(F[:3, :3]), lisse(rampe(s, T_REJOINT + .12, T_REJOINT + .6))))
    G = _genou(h, C, _LT[0], _LS[0], A([-1., -.22, 0.])); f_ = lisse(rampe(s, 13.2, 14.3)); G = G * (1 - f_) + (W1['tibia_g'] @ np.r_[Q.pivot('tibia_g'), 1])[:3] * f_; w = lisse(rampe(s, T_POUSSE + .1, T_POUSSE + .95)); G = GENOU_G * (1 - w) + G * w
    if s < T_GENOU: w = lisse(rampe(s, S_H, T_GENOU)); g0 = D['genou_g'][0] + D['genou_g'][1] * min(s - S_H, .3) * (1 - w); G = g0 * (1 - w) + GENOU_G * w
    _pose_jambe(W, c, G, C, R, pli, 1. + 129. * float(lisse(rampe(s, S_H, S_H + .3))))
def _cuisse(W, s, vrai):
    """Main droite sur le genou avant, doigts refermés sur la rotule : elle pousse pendant le lever, se déroule et lâche."""
    k = float(lisse(rampe(vrai, 7.35, 8.52)) * (1 - lisse(rampe(s, 10.9, 11.7))))
    if k <= 0: return
    c = '_d'; H = W['cuisse_d']; cm = Q.pivot('main_d'); R0 = W['main_d'][:3, :3]; lib = (W['main_d'] @ np.r_[cm, 1])[:3]; pl = _coude(W, c); g = {o: local(W, o) for o in Q.OS if o.endswith(c) and o.startswith(('doigt', 'pouce'))}
    Ap = Mn.appui_genou(); Ap = mat(None, A(APPUI) + Q.pivot('cuisse_d') - cm) if Ap is None else Ap; tl = cles(vrai, [(7.6, 20.), (8.40, 13.), (8.66, -1.), (8.80, 3.), (8.96, 0.)]); pl_ = cles(s, [(10.85, 0.), (11.3, 26.), (11.7, 8.)])      # la paume arrive talon en avant, s'écrase ; elle part en se déroulant sur les doigts
    G = (H if Mn.appui_genou() is None else W['tibia_d']) @ Ap @ autour(rx(tl), cm - [0, 60., 70.]) @ autour(rx(-pl_), cm - [0, 60., 330.]) ; Rm = G[:3, :3]; b = (G @ np.r_[cm, 1])[:3]
    x = lib * (1 - k) + b * k; x = x + H[:3, :3] @ A([-150., 40., 0.]) * np.sin(np.pi * k) * .8; vr = _vrille(W, c, lib, pl)
    W['defaut_main' + c] = Q.deux_os(W, 'bras' + c, 'avbras' + c, 'main' + c, x, pl * (1 - k) + A([.42, .85, .30]) * k, None); _devrille(W, c, vr, 1 - k); R1 = matq(slerp(quat(R0), quat(Rm), k)); pv = (W['main' + c] @ np.r_[cm, 1])[:3]; W['main' + c] = mat(R1, pv - R1 @ cm)
    for o, (q_, v) in g.items(): p, cc = Q.OS[o]; W[o] = W[p] @ remonte(q_, v, cc)
APPUI = (-395., 60., -1090.)      # poignet droit dans le repère de la cuisse, main en appui
def _vrille(W, c, cible, pli):
    """Écart de vrillage (repère de l'os) entre le bras animé librement et le même bras posé par sa main."""
    V = {k: v for k, v in W.items()}; Q.deux_os(V, 'bras' + c, 'avbras' + c, 'main' + c, cible, pli, None); return {o: quat(V[o + c][:3, :3].T @ W[o + c][:3, :3]) for o in ('bras', 'avbras')}
def _devrille(W, c, vr, part):
    """Rend au bras posé une part du vrillage libre : la main prend et lâche sans que le bras tourne d'un coup."""
    for o, q in vr.items(): p = Q.pivot(o + c); x = (W[o + c] @ np.r_[p, 1])[:3]; R = W[o + c][:3, :3] @ matq(slerp(A([1., 0, 0, 0]), q, float(part))); W[o + c] = mat(R, x - R @ p)
def _trajet(t, K):
    """Courbe lisse (Hermite, tangentes par différences) par des points datés."""
    T = A([k for k, _ in K]); X_ = A([x for _, x in K], float); t = np.clip(t, T[0], T[-1]); i = min(max(np.searchsorted(T, t, 'right') - 1, 0), len(T) - 2); D = np.zeros_like(X_); D[1:-1] = (X_[2:] - X_[:-2]) / (T[2:] - T[:-2])[:, None]; h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (2 * u ** 3 - 3 * u * u + 1) * X_[i] + (u ** 3 - 2 * u * u + u) * h * D[i] + (3 * u * u - 2 * u ** 3) * X_[i + 1] + (u ** 3 - u * u) * h * D[i + 1]
MAIN_SOL = {'_d': (29., 1820.), '_g': (129., -1800.)}      # points du sol sous les articulations des doigts, larges, devant les épaules
# sortie du bras, angles en degrés dans le repère de la voiture (part du trajet, valeur) : lacet et plongée du bras puis de l'avant-bras
_SORTIE = dict(lb=[(0, 0.), (.12, 4.), (.36, 16.), (.7, 21.), (1, 26.)], pb=[(0, 0.), (.3, 5.), (.7, 9.), (1, 6.)], la=[(0, 0.), (.14, 3.), (.34, 34.), (.56, 92.), (.78, 138.), (1, 146.)], pa=[(0, 0.), (.3, 3.), (.6, 6.), (.8, 12.), (1, 20.)])
def _mains(W, t, s):
    """Le bras se déplie à plat par l'ouverture de la portière relevée : le coude s'écarte, l'avant-bras balaie l'extérieur jusque devant, la main se plante. Puis il pousse, et lâche."""
    sec = s
    for c, g_, ta, t0, t1 in (('_d', 1, .160, .312, 5.72), ('_g', -1, .188, .350, 5.98)):      # départ, pose (temps mécanique), lâcher (s)
        k2 = float(lisse(rampe(sec, t1, t1 + 1.15)))
        if t <= ta or k2 >= 1: continue
        ce, cm = Q.pivot('avbras' + c), Q.pivot('main' + c); K = W['torse'] @ np.linalg.inv(M.F['torse']); h = (W['bras' + c] @ np.r_[Q.pivot('bras' + c), 1])[:3]; q = (t - ta) / (t0 - ta); w = float(lisse(rampe(q, .60, 1.)))
        d = {k: np.radians(cles(q, v)) for k, v in _SORTIE.items()}; u = lambda l, p_: K[:3, :3] @ A([np.cos(l) * np.cos(p_), g_ * np.sin(l) * np.cos(p_), -np.sin(p_)]); L1, L2 = np.linalg.norm(ce - Q.pivot('bras' + c)), np.linalg.norm(cm - ce); y0 = K[:3, :3] @ (M.F['bras' + c][:3, :3] @ (ce - Q.pivot('bras' + c)) / L1 - A([1., 0, 0])) * (1 - rampe(q, 0, .3))
        E = h + L1 * (u(d['lb'], d['pb']) + y0); H = E + L2 * u(d['la'], d['pa']); Rs, sol = Mn.paume_sol(c, sec, MAIN_SOL[c]); b = H * (1 - w) + sol * w; b[2] += 260 * np.sin(np.pi * w) * (1 - w); po = E - h
        part = float(lisse(rampe(q, 0., .22))); av_ = {o: local(W, o + c) for o in ('bras', 'avbras', 'main')} if part < 1 else {}
        lib = (W['main' + c] @ np.r_[cm, 1])[:3]; pl = _coude(W, c); R0 = W['main' + c][:3, :3]; g = {o: local(W, o) for o in Q.OS if o.endswith(c) and o.startswith(('doigt', 'pouce'))}
        k = lisse(rampe(sec, 4.2, 5.6)); po = _normal(po, b - h) * (1 - k) + A([.75, g_ * .55, .2]) * k; b = b + (lib - b) * k2; b[2] += 90 * np.sin(np.pi * k2); po = po * (1 - k2) + pl * k2; al = .985 * (L1 + L2); b = h + (b - h) * (1 + (_borne(np.linalg.norm(b - h) / al) - 1) * float(lisse(rampe(sec, 4.4, 5.4)))); yl = W['bras' + c][:3, :3] @ [0, 1., 0]; W['defaut_main' + c] = Q.deux_os(W, 'bras' + c, 'avbras' + c, 'main' + c, b, po, None)
        if w <= 0 and k <= 0:      # bras presque droit : le coude est déjà connu, le calcul par la main le ferait trembler autour de la ligne droite
            for o, x_, v_ in (('avbras', E, ce), ('main', b, cm)): R_ = W[o + c][:3, :3]; W[o + c] = mat(R_, x_ - R_ @ v_)
        _axe_coude(W, c, g_, K[:3, :3], q, sec, yl); R1 = W['main' + c][:3, :3]; Rm = matq(slerp(quat(R1), quat(Rs), float(lisse(rampe(q, .55, 1.))))); Rm = Rm if k2 <= 0 else matq(slerp(quat(Rm), quat(R0), k2))
        e = M.MAIN * (1 - u_('main' + c, t)); pv = (W['main' + c] @ np.r_[cm, 1])[:3] + W['avbras' + c][:3, :3] @ A([0, 0, e]); W['main' + c] = mat(Rm, pv - Rm @ cm)
        for o, l in av_.items(): p, cc = Q.OS[o + c]; q_, v = mele(l, local(W, o + c), part); av_[o] = (q_, v)
        for o, (q_, v) in av_.items(): p, cc = Q.OS[o + c]; W[o + c] = W[p] @ remonte(q_, v, cc)
        for o, (q_, v) in g.items(): p, cc = Q.OS[o]; W[o] = W[p] @ remonte(q_, v, cc)
        m = W['clav' + c]; r = m[:3, :3].T @ W['bras' + c][:3, :3]; W['epauliere' + c] = m @ autour(Q.epaule(r, u_('epauliere' + c, t)), Q.pivot('epauliere' + c))
def _borne(r):
    """Allonge maximale : au-delà, la main suit l'épaule (arrivée douce sur le bras tendu)."""
    return 1. if r < .94 else (.94 + .06 * np.tanh((r - .94) / .06)) / r
def _axe_coude(W, c, g_, K, q, sec, yl):
    """Axe de charnière du coude suivi sans retournement : horizontal bras replié, vertical pendant le balayage, puis celui du plan du bras dès que le coude est franchement plié."""
    h, e, m = ((W[o + c] @ np.r_[Q.pivot(o + c), 1])[:3] for o in ('bras', 'avbras', 'main')); u = (e - h) / np.linalg.norm(e - h); v = (m - e) / np.linalg.norm(m - e); n = np.cross(u, v); a = np.radians(78. * float(lisse(rampe(q, .02, .30)))); r = K @ A([0, np.cos(a), g_ * np.sin(a)])
    k = float(lisse(rampe(sec, 4.6, 5.5))); r = r * (1 - k) + A([-.5, .76, .24 * g_]) * [g_, 1, 1] * k; k = float(lisse(rampe(sec, 5.6, 6.6))); r = r * (1 - k) + yl * k; r /= np.linalg.norm(r)
    p = np.linalg.norm(n); w = float(lisse(rampe(p, .30, .70))) * (1 - .8 * float(lisse(rampe(sec, 5.5, 6.2)))); n = n * np.sign(n @ r) / max(p, 1e-6); r = r * (1 - w) + n * w
    for o, a0, a1, p0, d in (('bras', 'bras', 'avbras', h, u), ('avbras', 'avbras', 'main', e, v)):
        x0 = Q.pivot(a1 + c) - Q.pivot(a0 + c); x0 = x0 / np.linalg.norm(x0); y0 = _normal(A([0, 1., 0]), x0); y1 = _normal(r, d); R = np.c_[d, y1, np.cross(d, y1)] @ np.c_[x0, y0, np.cross(x0, y0)].T; W[o + c] = mat(R, p0 - R @ Q.pivot(o + c))
    e_ = Q.pivot('main' + c); W['main' + c] = mat(W['avbras' + c][:3, :3], m - W['avbras' + c][:3, :3] @ e_)
def _normal(v, d): d = d / np.linalg.norm(d); v = v - d * (v @ d); return v / max(np.linalg.norm(v), 1e-6)
def _coude(W, c):
    h, k, m = ((W[o + c] @ np.r_[Q.pivot(o + c), 1])[:3] for o in ('bras', 'avbras', 'main')); u = (m - h) / np.linalg.norm(m - h); v = k - h; v = v - u * (v @ u); n = np.linalg.norm(v); return v / n if n > 1 else A([.5, .8 if c == '_d' else -.8, .3])
