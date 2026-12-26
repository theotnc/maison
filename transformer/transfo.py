"""Chorégraphie voiture -> robot. corps(t) rend la matrice de chaque os, t de 0 (voiture) à 1 (robot debout). Les tôles suivent par mecanisme.modules(W, t).
Étapes : déverrouillage, accordéon du toit, trains et bras dehors, mains et pieds au sol, le corps se redresse, la tête sort par la trappe, les blindages se ferment."""
import numpy as np
import squelette as Q, mecanisme as M, animation as an
from squelette import mat, autour, euler, rx, ry, rz
from rig import matq, quat, slerp, lisse, rampe
from animation import cles, choc
A = np.asarray; XF = 1250.; DUREE = 7.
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
def _debout(t): return an.debout(XF, .6 * np.sin(t), -2., (0., 0.), .35)
# instants de chaque os : (début, fin) du passage de la pose repliée à la pose libre
TPS = {'torse': (.46, .69), 'dorsale': (.45, .69), 'lombaire': (.49, .72), 'clav': (.42, .56), 'epauliere': (.48, .66), 'bras': (.18, .36), 'avbras': (.20, .34), 'main': (.18, .29), 'cou': (.50, .67), 'tete': (.52, .70), 'cuisse': (.3, .5), 'tibia': (.3, .5), 'pied': (.3, .5), 'orteil': (.3, .5)}
def u_(o, t):
    b = o[:-2] if o.endswith(('_d', '_g')) else o; a, z = TPS.get(b, (.22, .36)); d = .014 if o.endswith('_g') else 0.; return float(lisse(rampe(t, a + d, z + d)))
def corps(t):
    W1, P1 = debout((t - 1) * DUREE); W = {}; P = {}
    # torse : posé sur ses roues, sursaut, poussée des bras, puis la verticale
    pt = Q.pivot('torse'); f = (W1['torse'] @ np.r_[pt, 1])[:3]; fr = np.degrees(np.arctan2(W1['torse'][0, 2], W1['torse'][0, 0]))
    # la caisse reste posée sur ses roues avant tant que les mains ne sont pas plantées, puis les bras poussent
    x = cles(t, [(0, _T0[0]), (.355, _T0[0]), (.44, -60.), (.52, 90.), (.60, 520.), (.68, 960.), (.76, f[0] - 50), (.83, f[0] + 25), (.90, f[0]), (1, f[0])]); z = cles(t, [(0, _T0[1]), (.355, _T0[1]), (.40, 560.), (.46, 1040.), (.52, 1440.), (.575, 1780.), (.63, 2280.), (.71, 3240.), (.78, f[2] + 52), (.84, f[2] - 48), (.91, f[2] + 6), (1, f[2])])
    pi = cles(t, [(0, 7.), (.35, 7.), (.42, 5.), (.50, -6.), (.58, -22.), (.65, -22.), (.72, -8.), (.79, 5.), (.86, -2.), (.93, fr), (1, fr)]); ro = cles(t, [(0, 0.), (.35, 0.), (.42, 3.), (.50, -3.), (.58, 2.), (.67, 0.), (1, 0.)]); ya = cles(t, [(0, 0.), (.35, 0.), (.43, -5.), (.53, 5.), (.62, -3.), (.71, 0.), (1, 0.)])
    y = cles(t, [(0, 0.), (.355, 0.), (.43, -70.), (.49, -40.), (.56, 90.), (.64, 30.), (.74, 0.), (1, f[1])]); R = rz(ya) @ ry(pi) @ rx(ro); R = R if t < .9 else matq(slerp(quat(R), quat(W1['torse'][:3, :3]), lisse(rampe(t, .9, 1.)))); W['torse'] = mat(R, A([x, y, z]) - R @ pt)
    # colonne, du torse vers le bassin
    for o in ('torse', 'dorsale', 'lombaire'): p, c = Q.OS[o]; q, d = mele(_L0[o], local(W1, o), u_(o, t)); W[p] = W[o] @ np.linalg.inv(remonte(q, d, c))
    libre = _libre(t)
    for o, (p, c) in Q.OS.items():
        if o in W: continue
        b = o[:-2] if o.endswith(('_d', '_g')) else o; g = libre.get(o); L1 = local(W1, o) if g is None else (quat(euler(g)), np.zeros(3))
        q, d = mele(_L0[o], L1, u_(o, t)); W[o] = W[p] @ remonte(q, d, c)
    _jambes(W, W1, t); _mains(W, t); DEFAUT.update({k: W.pop(k) for k in list(W) if k.startswith('defaut')}); return W
def _libre(t):
    """Bras libres : balancier d'équilibre puis pose ; doigts ouverts au contact du sol."""
    P = {}; a = cles(t, [(0, 46.), (.36, 46.), (.56, 40.), (.66, 22.), (.74, -14.), (.82, 5.), (.9, -3.), (1, -3.)]); b = cles(t, [(0, 30.), (.5, 26.), (.70, 27.), (.80, 14.), (.9, 12.), (1, 12.)]); e = cles(t, [(0, 30.), (.5, 46.), (.66, 40.), (.74, 24.), (.82, 36.), (.92, 27.), (1, 27.)]); an.cote(P, 'bras', (b, a, 5.)); an.cote(P, 'avbras', (0, e, 0)); an.cote(P, 'main', (0, 0, 0)); an.cote(P, 'clav', (0, 0, 0))
    for c in ('_d', '_g'): an.doigts(P, c, [cles(t - .008 * i, [(0, .9), (.24, .9), (.32, .05), (.55, .07), (.70, .75), (.80, .30 + .04 * i), (1, .34 + .04 * i)]) for i in range(4)], .8, cles(t, [(0, .8), (.3, .1), (.7, .6), (.85, .32), (1, .32)]))
    for c in ('_d', '_g'): P.pop('clav' + c) if t > .9 else None
    return P
DEFAUT = {}      # défaut d'allonge des jambes et des bras à la dernière pose calculée (mm)
PAS = {'_d': (.375, .495), '_g': (.500, .640)}; _H, _K, _C = (Q.pivot(o) for o in ('cuisse_d', 'tibia_d', 'pied_d'))
_RENTRE = np.linspace(0, 1, 41); _LONG = A([np.linalg.norm(_K + [0, 0, M.COURT * f] - _H) + np.linalg.norm(_C + [0, 0, M.RENTRE * f] - _K) for f in _RENTRE])      # longueur de la jambe selon la part rentrée
def _jambes(W, W1, t):
    """1. Les pieds descendent à plat entre les roues écartées. 2. Les genoux s'ouvrent vers l'extérieur, jambes encore rentrées. 3. Les pieds avancent l'un après l'autre sous le corps. 4. Cuisses et tibias s'allongent et poussent le corps debout."""
    for c, s in (('_d', 1), ('_g', -1)):
        t_ = t - (.012 if s < 0 else 0.); W['defaut' + c] = 0.
        if t_ <= .10: continue
        cp = Q.pivot('pied' + c); F1 = W1['pied' + c]; p1 = (F1 @ np.r_[cp, 1])[:3]; h = (W['cuisse' + c] @ np.r_[Q.pivot('cuisse' + c), 1])[:3]; p0 = (M.F['pied' + c] @ np.r_[cp, 1])[:3]; sol = A([2985., s * 455., cp[2] - Q.SOL]); pose = p0 + (sol - p0) * float(lisse(rampe(t_, .11, .235)))
        a, b = PAS[c]; q = rampe(t, a, b); m = float(lisse(q)); cib = pose + (p1 - pose) * m; cib[2] = pose[2] + (cp[2] - Q.SOL - pose[2]) * m + 330. * np.sin(np.pi * m) ** 1.2; tg = -9. * np.sin(np.pi * q) + 9. * np.sin(np.pi * rampe(t, a - .05, a + .05)); cib[2] += 590. * np.sin(np.radians(max(tg, 0.))) + 560. * np.sin(np.radians(max(-tg, 0.))); R = rz(-s * 13 * m) @ ry(-tg)
        D = np.linalg.norm(cib - h); base = cles(t, [(0, _LONG[-1]), (.50, _LONG[-1]), (.60, 2150.), (.74, _LONG[0]), (1, _LONG[0])]); mou = cles(t, [(0, 0.), (.43, 0.), (.51, 1.), (1, 1.)]); e_ = D * (1.012 + .018 * mou); L = (base + e_ + np.sqrt((base - e_) ** 2 + (50. + 190. * mou) ** 2)) / 2; f = float(np.interp(-L, -_LONG, _RENTRE)); w = float(lisse(rampe(t_, .10, .19))); f = 1 - w + f * w
        u = (cib - h) / D; n = np.cross(u, [0, 1., 0]); n /= np.linalg.norm(n); o = np.cross(n, u); o = o * s if o[1] > 0 else -o * s; ph = np.radians(cles(t_, [(0, 180.), (.16, 180.), (.29, 104.), (a, 104.), (b - .01, 140.), (b + .15, 171.), (1.1, 171.)]))
        P0 = {k: W[k + c].copy() for k in ('cuisse', 'tibia')}; W['defaut' + c] = Q.deux_os(W, 'cuisse' + c, 'tibia' + c, 'pied' + c, cib, n * np.cos(ph) + o * np.sin(ph), R, (M.COURT * f, M.RENTRE * f), 1); W['orteil' + c] = W['pied' + c] @ autour(ry(max(tg, 0.) * .8), Q.pivot('orteil' + c))
        if w < 1:
            for k in P0: v = Q.pivot(k + c); x = (P0[k] @ np.r_[v, 1])[:3] * (1 - w) + (W[k + c] @ np.r_[v, 1])[:3] * w; r = matq(slerp(quat(P0[k][:3, :3]), quat(W[k + c][:3, :3]), w)); W[k + c] = mat(r, x - r @ v)
def _trajet(t, K):
    """Courbe lisse (Hermite, tangentes par différences) par des points datés."""
    T = A([k for k, _ in K]); X_ = A([x for _, x in K], float); t = np.clip(t, T[0], T[-1]); i = min(max(np.searchsorted(T, t, 'right') - 1, 0), len(T) - 2); D = np.zeros_like(X_); D[1:-1] = (X_[2:] - X_[:-2]) / (T[2:] - T[:-2])[:, None]; h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (2 * u ** 3 - 3 * u * u + 1) * X_[i] + (u ** 3 - 2 * u * u + u) * h * D[i] + (3 * u * u - 2 * u ** 3) * X_[i + 1] + (u ** 3 - u * u) * h * D[i + 1]
def _plante(s):
    """Main posée sur le bout des doigts, paume vers le sol, pouce en dedans."""
    a = np.radians(33.); f = A([-np.cos(a), 0, -np.sin(a)]); n = A([np.sin(a), 0, -np.cos(a)]); F1 = np.c_[f, n, np.cross(f, n) * s]; F0 = np.c_[[0, 0, -1.], [0, -s, 0.], [-1., 0, 0]]; return rz(-s * 14.) @ F1 @ F0.T
def _mains(W, t):
    """Les bras sortent par l'ouverture des portières, contournent les ailes, les mains se plantent, poussent, puis lâchent."""
    for c, s, ta, t0, t1 in (('_d', 1, .170, .330, .508), ('_g', -1, .186, .346, .496)):
        k2 = float(lisse(rampe(t, t1, t1 + .12)))
        if t <= ta or k2 >= 1: continue
        cm = Q.pivot('main' + c); K = W['torse'] @ np.linalg.inv(M.F['torse']); au = lambda *p: (K @ np.r_[p, 1.])[:3]; pf = (K @ M.F['avbras' + c] @ np.r_[cm, 1])[:3]; sol = A([420. if s > 0 else 560., s * 1240., 464.]); d = t0 - ta
        lib = (W['main' + c] @ np.r_[cm, 1])[:3]; pl = _coude(W, c); R0 = W['main' + c][:3, :3]; g = {o: local(W, o) for o in Q.OS if o.endswith(c) and o.startswith(('doigt', 'pouce'))}
        b = _trajet(t, [(ta, pf), (ta + .30 * d, au(1480, s * 1010, 960)), (ta + .58 * d, au(1120, s * 1390, 860)), (ta + .82 * d, au(640, s * 1420, 640) * [1, 1, 0] + [0, 0, 720.]), (t0, sol)]); q = rampe(t, ta, t0); po = K[:3, :3] @ A([0., 0., 1.]) * (1 - lisse(rampe(q, .05, .9))) + A([.62, s * .80, .35]) * lisse(rampe(q, .05, .9))
        b = b + (lib - b) * k2; b[2] += 90 * np.sin(np.pi * k2); po = po * (1 - k2) + pl * k2; W['defaut_main' + c] = Q.deux_os(W, 'bras' + c, 'avbras' + c, 'main' + c, b, po, None); R1 = W['main' + c][:3, :3]; cb = _plante(s); Rm = matq(slerp(quat(R1), quat(cb), float(lisse(rampe(q, .55, 1.))))); Rm = Rm if k2 <= 0 else matq(slerp(quat(Rm), quat(R0), k2))
        e = M.MAIN * (1 - u_('main' + c, t)); pv = (W['main' + c] @ np.r_[cm, 1])[:3] + W['avbras' + c][:3, :3] @ A([0, 0, e]); W['main' + c] = mat(Rm, pv - Rm @ cm)
        for o, (q_, v) in g.items(): p, cc = Q.OS[o]; W[o] = W[p] @ remonte(q_, v, cc)
        m = W['clav' + c]; r = m[:3, :3].T @ W['bras' + c][:3, :3]; W['epauliere' + c] = m @ autour(matq(slerp(A([1., 0, 0, 0]), quat(r), .42 * u_('epauliere' + c, t))), Q.pivot('epauliere' + c))
def _coude(W, c):
    h, k, m = ((W[o + c] @ np.r_[Q.pivot(o + c), 1])[:3] for o in ('bras', 'avbras', 'main')); u = (m - h) / np.linalg.norm(m - h); v = k - h; v = v - u * (v @ u); n = np.linalg.norm(v); return v / n if n > 1 else A([.5, .8 if c == '_d' else -.8, .3])
