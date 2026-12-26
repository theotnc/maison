"""Chorégraphie voiture -> robot. corps(t) rend la matrice de chaque os, t de 0 (voiture) à 1 (robot debout). Les tôles suivent par mecanisme.modules(W, t).
Étapes : déverrouillage, accordéon du toit, trains et bras dehors, mains et pieds au sol, le corps se redresse, la tête sort par la trappe, les blindages se ferment."""
import numpy as np
import squelette as Q, mecanisme as M, animation as an
from squelette import mat, autour, euler, rx, ry, rz
from rig import matq, quat, slerp, lisse, rampe
from animation import cles, choc
A = np.asarray; XF = 760.; DUREE = 5.6
def local(W, o):
    p, c = Q.OS[o]; L = np.linalg.inv(W[p]) @ W[o]; return quat(L[:3, :3]), (L @ np.r_[c, 1])[:3] - c
def remonte(q, d, c): R = matq(q); return mat(R, A(c) + d - R @ c)
def mele(a, b, u): return slerp(a[0], b[0], u), a[1] + (b[1] - a[1]) * u
_T0 = (M.F['torse'] @ np.r_[Q.pivot('torse'), 1])[[0, 2]]; _L0 = {o: local(M.F, o) for o, (p, _) in Q.OS.items() if p}
def debout(t=0.): return an.debout(XF, .6 * np.sin(t), -2., (0., 0.), .35)
# instants de chaque os : (début, fin) du passage de la pose repliée à la pose libre
TPS = {'torse': (.36, .60), 'dorsale': (.32, .60), 'lombaire': (.40, .66), 'clav': (.17, .30), 'epauliere': (.30, .55), 'bras': (.18, .36), 'avbras': (.20, .34), 'main': (.18, .29), 'cou': (.50, .67), 'tete': (.52, .70), 'cuisse': (.3, .5), 'tibia': (.3, .5), 'pied': (.3, .5), 'orteil': (.3, .5)}
def u_(o, t):
    b = o[:-2] if o.endswith(('_d', '_g')) else o; a, z = TPS.get(b, (.22, .36)); d = .014 if o.endswith('_g') else 0.; return float(lisse(rampe(t, a + d, z + d)))
def corps(t):
    W1, P1 = debout((t - 1) * DUREE); W = {}; P = {}
    # torse : posé sur ses roues, sursaut, poussée des bras, puis la verticale
    pt = Q.pivot('torse'); f = (W1['torse'] @ np.r_[pt, 1])[:3]; fr = np.degrees(np.arctan2(W1['torse'][0, 2], W1['torse'][0, 0]))
    x = cles(t, [(0, _T0[0]), (.10, _T0[0]), (.22, -40.), (.32, 40.), (.42, 170.), (.52, 330.), (.62, 470.), (.72, f[0] - 60), (.80, f[0] + 20), (.88, f[0]), (1, f[0])]); z = cles(t, [(0, _T0[1]), (.035, 286.), (.075, 400.), (.12, 372.), (.22, 470.), (.32, 760.), (.42, 1230.), (.52, 1720.), (.60, 2120.), (.70, 2900.), (.775, f[2] + 46), (.83, f[2] - 46), (.90, f[2] + 6), (1, f[2])])
    pi = cles(t, [(0, 7.), (.04, 7.8), (.08, 4.5), (.14, 6.), (.26, 9.), (.36, 2.), (.46, -14.), (.56, -27.), (.64, -24.), (.72, -8.), (.79, 5.), (.86, -2.), (.93, fr), (1, fr)]); ro = cles(t, [(0, 0.), (.3, 0.), (.38, 3.), (.46, -3.), (.56, 2.), (.66, 0.), (1, 0.)]); ya = cles(t, [(0, 0.), (.3, 0.), (.40, -5.), (.50, 5.), (.60, -3.), (.70, 0.), (1, 0.)])
    y = cles(t, [(0, 0.), (.34, 0.), (.42, 46.), (.52, -46.), (.62, 24.), (.74, 0.), (1, f[1])]); R = rz(ya) @ ry(pi) @ rx(ro); R = R if t < .9 else matq(slerp(quat(R), quat(W1['torse'][:3, :3]), lisse(rampe(t, .9, 1.)))); W['torse'] = mat(R, A([x, y, z]) - R @ pt)
    # colonne, du torse vers le bassin
    for o in ('torse', 'dorsale', 'lombaire'): p, c = Q.OS[o]; q, d = mele(_L0[o], local(W1, o), u_(o, t)); W[p] = W[o] @ np.linalg.inv(remonte(q, d, c))
    libre = _libre(t)
    for o, (p, c) in Q.OS.items():
        if o in W: continue
        b = o[:-2] if o.endswith(('_d', '_g')) else o; g = libre.get(o); L1 = local(W1, o) if g is None else (quat(euler(g)), np.zeros(3))
        q, d = mele(_L0[o], L1, u_(o, t)); W[o] = W[p] @ remonte(q, d, c)
    _jambes(W, W1, t); _mains(W, t); return W
def _libre(t):
    """Bras libres : balancier d'équilibre puis pose ; doigts ouverts au contact du sol."""
    P = {}; a = cles(t, [(0, 46.), (.36, 46.), (.56, 40.), (.66, 22.), (.74, -14.), (.82, 5.), (.9, -3.), (1, -3.)]); b = cles(t, [(0, 30.), (.5, 26.), (.70, 27.), (.80, 14.), (.9, 12.), (1, 12.)]); e = cles(t, [(0, 30.), (.5, 46.), (.66, 40.), (.74, 24.), (.82, 36.), (.92, 27.), (1, 27.)]); an.cote(P, 'bras', (b, a, 5.)); an.cote(P, 'avbras', (0, e, 0)); an.cote(P, 'main', (0, 0, 0)); an.cote(P, 'clav', (0, 0, 0))
    for c in ('_d', '_g'): an.doigts(P, c, [cles(t - .008 * i, [(0, .9), (.24, .9), (.32, .10), (.58, .14), (.70, .75), (.80, .30 + .04 * i), (1, .34 + .04 * i)]) for i in range(4)], .8, cles(t, [(0, .8), (.3, .1), (.7, .6), (.85, .32), (1, .32)]))
    for c in ('_d', '_g'): P.pop('clav' + c) if t > .9 else None
    return P
PAS = {'_d': (.40, .53), '_g': (.47, .60)}
def _jambes(W, W1, t):
    """Les pieds dorment à plat sous le coffre et le restent : ils se posent, puis avancent l'un après l'autre sous le corps."""
    for c, s in (('_d', 1), ('_g', -1)):
        cp = Q.pivot('pied' + c); F1 = W1['pied' + c]; p1 = (F1 @ np.r_[cp, 1])[:3]; p0 = (W['tibia' + c] @ np.r_[cp + [0, 0, M.RENTRE], 1])[:3]; a, b = PAS[c]; e = M.RENTRE * (1 - float(lisse(rampe(t, a - .12, a + .02)))); k = float(lisse(rampe(t, .20, .31)))
        sol = A([2960., s * 520., 330.]); q = rampe(t, a, b); m = float(lisse(q)); pas = sol + (p1 - sol) * m; pas[2] = 330. + 300. * np.sin(np.pi * m) ** 1.2; cib = p0 + (pas - p0) * k; tg = -9. * np.sin(np.pi * q) + 14. * np.sin(np.pi * rampe(t, a - .05, a + .05)); lac = -s * 9 * m; R = rz(lac) @ ry(-tg); h = (W['cuisse' + c] @ np.r_[Q.pivot('cuisse' + c), 1])[:3]; u = (cib - h) / np.linalg.norm(cib - h)
        if k <= 0: continue
        r0 = W['tibia' + c].copy(); d0 = W['cuisse' + c].copy(); Rb = W['bassin'][:3, :3]; pole = Rb @ A([-1., s * .55 * (1 - m * .7), .25 + .5 * np.sin(np.pi * m)]); Q.deux_os(W, 'cuisse' + c, 'tibia' + c, 'pied' + c, cib + u * e, pole, R)
        ax = W['tibia' + c][:3, :3] @ A([0, 0, 1.]); v = (W['tibia' + c] @ np.r_[cp, 1])[:3] + ax * e; W['pied' + c] = mat(R, v - R @ cp); W['orteil' + c] = W['pied' + c] @ autour(ry(max(tg, 0.) * .8), Q.pivot('orteil' + c))
def _mains(W, t):
    """Les mains se plantent en avant des portières, poussent, puis lâchent."""
    for c, s, t0, t1 in (('_d', 1, .325, .545), ('_g', -1, .345, .565)):
        k = float(lisse(rampe(t, t0 - .13, t0))) * (1 - float(lisse(rampe(t, t1, t1 + .11))))
        if k <= 0: continue
        cm = Q.pivot('main' + c); lib = (W['main' + c] @ np.r_[cm, 1])[:3]; sol = A([420. if s > 0 else 560., s * 1240., 335.]); b = lib + (sol - lib) * k; b[2] += 150 * np.sin(np.pi * k); P = {}; R0 = W['main' + c][:3, :3]; g = {d: local(W, d) for d in Q.OS if d.endswith(c) and d.startswith(('doigt', 'pouce'))}
        Q.deux_os(W, 'bras' + c, 'avbras' + c, 'main' + c, b, A([.62, s * .80, .35]) * k + _coude(W, c) * (1 - k), None); R1 = W['main' + c][:3, :3]; cb = Q._vers(R1 @ A([0, 0, -1.]), A([-.32, 0, -.95])) @ R1; Rm = matq(slerp(quat(R1), quat(cb), k)); pv = (W['main' + c] @ np.r_[cm, 1])[:3]; W['main' + c] = mat(Rm, pv - Rm @ cm)
        for d, (q, v) in g.items(): p, cc = Q.OS[d]; W[d] = W[p] @ remonte(q, v, cc)
        m = W['clav' + c]; r = m[:3, :3].T @ W['bras' + c][:3, :3]; W['epauliere' + c] = m @ autour(matq(slerp(A([1., 0, 0, 0]), quat(r), .42 * u_('epauliere' + c, t))), Q.pivot('epauliere' + c))
def _coude(W, c):
    h, k, m = ((W[o + c] @ np.r_[Q.pivot(o + c), 1])[:3] for o in ('bras', 'avbras', 'main')); u = (m - h) / np.linalg.norm(m - h); v = k - h; v = v - u * (v @ u); n = np.linalg.norm(v); return v / n if n > 1 else A([.5, .8 if c == '_d' else -.8, .3])
