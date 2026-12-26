"""Animation du robot : arrivée de la Jeep, transformation, gros plans, marche et pose finale. Rend, image par image, les matrices de tous les groupes,
la caméra et les événements (chocs, fumée). Unités : mm et repère de la voiture (X vers l'arrière, Y à droite, Z en haut) ; la caméra est en mètres, repère de l'écran."""
import numpy as np
from scipy.interpolate import PchipInterpolator
import squelette as Q
from squelette import mat, autour, euler, rx, ry, rz
from rig import Rig, lisse, rampe
A = np.asarray; IPS = 24
def cles(t, K):
    """Courbe à clés [(temps, valeur ou vecteur)] : tangentes monotones, sans dépassement parasite."""
    T = [k[0] for k in K]; Y = A([np.atleast_1d(k[1]) for k in K], float); v = PchipInterpolator(T, Y, axis=0)(np.clip(t, T[0], T[-1])); return float(v[0]) if v.size == 1 else v
def cles_posees(t, K):
    """Les mêmes clés, vitesse nulle à la première et à la dernière : un mouvement ne démarre ni ne s'arrête jamais d'un coup."""
    return cles(t, [(K[0][0] - 1., K[0][1]), *K, (K[-1][0] + 1., K[-1][1])])
def choc(t, t0, amp, f=2.2, z=.28):
    """Réponse amortie à un choc : part de zéro, plonge, remonte."""
    x = np.maximum(t - t0, 0.); w = 2 * np.pi * f; return -amp * np.exp(-z * w * x) * np.sin(w * x * np.sqrt(1 - z * z))
def bruit(t, f, s): return sum(np.sin(t * f * k * 6.2832 + s * 7.1 * k + 1.3 * j) / k for j, k in enumerate((1., 1.73, 2.61, 4.07))) / 2.2
def cote(P, os_, e, m=True):
    """Pose symétrique : e donné à droite."""
    P[os_ + '_d'] = tuple(e); P[os_ + '_g'] = (-e[0], e[1], -e[2]) if m else tuple(e)
def doigts(P, c, plie, ecart=0., pouce=None):
    """plie : 0 ouvert, 1 poing ; une valeur ou quatre."""
    q = np.broadcast_to(plie, 4); s = 1 if c == '_d' else -1; po = float(np.mean(q)) if pouce is None else pouce
    for i in range(4): x = q[i]; P[f'doigt{i}a{c}'] = (-s * 82 * x + 0., (i - 1.5) * -5 * ecart * (1 - x), 0); P[f'doigt{i}b{c}'] = (-s * 96 * x, 0, 0); P[f'doigt{i}c{c}'] = (-s * 66 * x, 0, 0)
    P['pouce_a' + c] = (-s * 20 * po, -34 * po, s * 34 * po); P['pouce_b' + c] = (-s * 24 * po, -30 * po, 0); P['pouce_c' + c] = (-s * 30 * po, -34 * po, 0)
CHEV = {c: Q.pivot('pied' + c) for c in ('_d', '_g')}; ORT = {c: Q.pivot('orteil' + c) for c in ('_d', '_g')}
def pied(c, sol, tangage=0., lacet=0., appui='talon', leve=0.):
    """Matrice du pied posé en sol (x, y du pivot de cheville à plat), tourné autour du talon ou de l'articulation des orteils."""
    a = CHEV[c]; R = rz(lacet) @ ry(tangage); p = A([a[0] + 290 * Q.PIED, a[1], Q.SOL]) if appui == 'talon' else A([*ORT[c][:2], Q.SOL]); M = mat(None, (sol[0] - a[0], sol[1] - a[1], leve - Q.SOL)); return M @ autour(rz(lacet), a) @ autour(ry(tangage), p)
def jambes(W, P, pieds, pole=(-1, .16, 0)):
    d = 0.
    for c, (M, orteil) in pieds.items():
        a = (M @ np.r_[CHEV[c], 1])[:3]; s = 1 if c == '_d' else -1; f = A([pole[0], s * pole[1], pole[2]]); d = max(d, Q.deux_os(W, 'cuisse' + c, 'tibia' + c, 'pied' + c, a, f, M[:3, :3])); P['orteil' + c] = (0, orteil, 0)
    Q.enfants(W, P, ['pied_d', 'pied_g']); return d
def _coude(W, c):
    """Direction du coude dans la pose courante (monde, ramenée au côté droit)."""
    h, k, m = ((W[o + c] @ np.r_[Q.pivot(o + c), 1])[:3] for o in ('bras', 'avbras', 'main')); u = (m - h) / np.linalg.norm(m - h); v = k - h; v = v - u * (v @ u); v /= max(np.linalg.norm(v), 1e-6); return v * [1, 1 if c == '_d' else -1, 1]
def bras_ik(W, P, c, cible, R=None, pole=(.8, .55, -.1), monde=False):
    """La main vient en cible (pivot du poignet, monde)."""
    s = 1 if c == '_d' else -1; d = Q.deux_os(W, 'bras' + c, 'avbras' + c, 'main' + c, cible, (np.eye(3) if monde else W['torse'][:3, :3]) @ A([pole[0], s * pole[1], pole[2]]), R); Q.enfants(W, P, ['main' + c])
    from rig import matq, slerp, quat
    M = W['clav' + c]; r = M[:3, :3].T @ W['bras' + c][:3, :3]; W['epauliere' + c] = M @ autour(Q.epaule(r), Q.pivot('epauliere' + c)); return d
# ================= la Jeep : trajectoire, dérapage, suspension
CG = A([1290., 0, 0]); RP = 354.; TF, TS = 1.45, 3.0; V0 = 11200.
def _route():
    t = np.linspace(-1, TS, 1601); v = np.where(t < TF, V0, V0 * np.clip((TS - t) / (TS - TF), 0, 1) ** .92); s = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t))]; reste = s[-1] - s
    psi = A([cles(x, [(0, -13.), (2500, -12.), (9000, -2.), (18000, 9.), (40000, 12.)]) for x in reste]); d = A([rz(p) @ A([-1., 0, 0]) for p in psi]); P = np.zeros((len(t), 3)); ds = np.diff(s)[:, None]; P[:-1] = -np.cumsum(((d[1:] + d[:-1]) / 2 * ds)[::-1], 0)[::-1]; return t, P, psi, v, s
_R = _route()
def voiture(t):
    """Matrice de la voiture et mouvements propres (roues, assiette) à l'instant t."""
    T, P, psi, v, s = _R; f = lambda y: np.interp(t, T, y); p = A([f(P[:, k]) for k in range(3)]); beta = cles(t, [(TF - .12, 0.), (TF + .34, 11.), (TF + .85, 30.), (TS - .22, 18.), (TS, 13.)]); lacet = f(psi) + beta; V = mat(None, p) @ autour(rz(lacet), CG); u = max(t - TS, 0)
    frein = lisse(rampe(t, TF - .02, TF + .22)); tang = -1.9 * frein if t < TS else -1.9 * np.exp(-u * 3.4) * np.cos(u * 10.6); roul = -cles(t, [(TF, 0.), (TF + .6, 3.4), (TS - .1, 2.4), (TS, 2.)]) if t < TS else -2.0 * np.exp(-u * 3.0) * np.cos(u * 9.2)
    haut = bruit(t, 1.9, 3) * 5 * min(f(v) / V0, 1) + (bruit(t, 11., 5) * 1.1); cg = A([1290., 0, 620.]); B = mat(None, (0, 0, haut - 16 * abs(tang) / 1.9 * .5)) @ autour(ry(-tang) @ rx(roul), cg); loc = {'*': B}
    spin = f(s) / RP; bloc = np.interp(min(t, TF + .16), T, s) / RP; braq = -np.clip(beta * .95, 0, 28) if t < TS else -np.clip(13 * .95 * np.exp(-u * 5), 0, 28)
    for c, y in (('d', 1), ('g', -1)):
        av, ar = A([0., y * 739., RP]), A([2576., y * 739., RP]); S = autour(rz(braq), av); loc['roue_av_' + c] = S @ autour(ry(-np.degrees(min(spin, 1e9) if t < TS else f(s) / RP)), av); loc['roue_ar_' + c] = autour(ry(-np.degrees(bloc)), ar)
    loc['pont_av'] = loc['pont_ar'] = np.eye(4); return V, loc, dict(v=f(v), lacet=lacet, p=p)
# ================= transformation
DT = 3.9; OSX = {'torse': (.05, .32), 'dorsale': (.06, .34), 'lombaire': (.07, .35), 'bassin': (.05, .32), 'clav': (.06, .30), 'epauliere': (.07, .34), 'bras': (.02, .185), 'avbras': (.025, .19), 'main': (.03, .195), 'cuisse': (.03, .24), 'tibia': (.035, .25), 'pied': (.04, .26), 'orteil': (.06, .28), 'cou': (.48, .74), 'tete': (.50, .78)}
def avance(tau):
    """Avancement de chaque groupe à tau secondes du début ; les pièces du côté gauche suivent de 60 ms."""
    x = tau / DT
    def f(g):
        n, o = g['nom'], g['os']; b = o[:-2] if o[-2:] in ('_d', '_g') else o; w = g.get('t') or (OSX.get(b) or ((.05 + .008 * int(b[5]) if b[5:6].isdigit() else .05, .22) if b.startswith(('doigt', 'pouce')) else (0., .5)))
        d = .016 if n.endswith('_g') else 0.; return float(rampe(x, w[0] * 1.0 + d + .03, w[1] + d + .03))
    return f
def corps(tau):
    """Mouvement du corps pendant la transformation : quatre appuis, poussée des jambes, redressement, tassement."""
    P = {}; K = lambda *k: cles(tau, k)
    x = K((0, 2120.), (.45, 2060.), (1.15, 1640.), (1.75, 1500.), (2.5, 1420.), (3.1, 1330.), (3.5, 1300.), (6, 1300.)); z = K((0, 840.), (.30, 800.), (.62, 940.), (1.15, 1180.), (1.7, 1130.), (2.05, 1230.), (2.7, 1960.), (3.12, 2392.), (3.40, 2420.), (3.72, 2352.), (4.1, 2372.), (6, 2366.))
    inc = K((0, -30.), (.62, -34.), (1.15, -40.), (1.7, -44.), (2.2, -40.), (2.8, -16.), (3.2, 2.), (3.55, 3.), (3.9, -2.), (6, -2.)); y = K((0, 0.), (1.1, 0.), (1.6, 60.), (2.2, -50.), (2.9, 20.), (3.4, 0.), (6, 0.)); lac = K((0, 0.), (1.1, -4.), (1.7, 7.), (2.3, -6.), (3.0, 4.), (3.6, 0.), (6, 0.))
    P['racine'] = ((K((0, 0.), (1.4, 2.5), (2.1, -2.5), (3.0, 0.), (6, 0.)), inc, lac), (x, y, z - 2480 + choc(tau, 3.42, 22, 1.7, .3))); r = K((0, 1.), (.7, .9), (1.6, 1.), (2.3, .72), (2.9, .12), (3.25, -.32), (3.7, .10), (6, .04))
    P['lombaire'] = (0, -11 * r, -lac * .3); P['dorsale'] = (0, -13 * r, -lac * .5); P['torse'] = (0, -12 * r, -lac * .7); e = K((0, 1.), (1.4, .9), (2.6, .5), (3.2, -.25), (3.8, .08), (6, 0.)); cote(P, 'clav', (-6 * e + 3 * K((0, 0.), (3.0, 0.), (3.3, 1.), (3.8, 0.), (6, 0.)), 0, 10 * e))
    P['cou'] = (0, K((0, -26.), (2.6, -26.), (3.2, 10.), (3.7, 2.), (6, 0.)), 0); P['tete'] = (0, K((0, -36.), (2.8, -34.), (3.3, 8.), (3.8, -3.), (6, -2.)), K((0, 0.), (3.2, 0.), (3.6, -9.), (4.3, 5.), (6, 5.)))
    # bras libres : balancier puis garde
    f = lambda t: (cles(t, [(0, 60.), (1.8, 62.), (2.5, 34.), (3.05, -16.), (3.5, 4.), (4.1, -3.), (6, -2.)]), cles(t, [(0, 24.), (2.2, 20.), (3.0, 26.), (3.5, 15.), (4.2, 11.), (6, 11.)]), cles(t, [(0, 70.), (1.8, 62.), (2.6, 58.), (3.1, 30.), (3.6, 42.), (4.3, 26.), (6, 26.)]))
    for c, s, d in (('_d', 1, 0.), ('_g', -1, .07)): a, b, q = f(tau - d); P['bras' + c] = (s * b, a, 0); P['avbras' + c] = (0, q, 0); P['main' + c] = (0, 0, 0); doigts(P, c, [cles(tau - d - .05 * i, [(0, .9), (1.4, .55), (2.4, .10), (3.1, .16), (3.7, .52), (4.3, .34), (6, .34)]) for i in range(4)], 1., cles(tau - d, [(0, .8), (2.4, .1), (3.7, .5), (6, .3)]))
    W = R0.squelette(P); H = (1.10, 1.42); pieds = {}
    for c, s, tp in (('_d', 1, 1.10), ('_g', -1, 1.42)):
        k = lisse(rampe(tau, tp - .62, tp)); lv = 150 * (1 - k) + 210 * np.sin(np.pi * k) * (1 - k * .5); px = cles(tau, [(0, 1900.), (tp, 1360. - s * 90), (6, 1360. - s * 90)]); py = cles(tau, [(0, s * 430.), (tp, s * 545.), (6, s * 545.)]); pt = (1 - k) * -10 + 10 * np.sin(np.pi * k); pieds[c] = (pied(c, (px, py), pt, -s * 9 * k, 'talon', lv), 0.)
    jambes(W, P, pieds, (-.62, .16, .78))
    # les mains poussent sur le sol puis lâchent
    for c, s, t0, t1 in (('_d', 1, .82, 2.02), ('_g', -1, .98, 1.86)):
        k = lisse(rampe(tau, t0 - .5, t0)) * (1 - lisse(rampe(tau, t1, t1 + .5)))
        if k > 0:
            lib = (W['main' + c] @ np.r_[Q.pivot('main' + c), 1])[:3]; sol = A([240. if s > 0 else 330., s * 1120., 330.]); b = lib + (sol - lib) * k; b[2] += 180 * np.sin(np.pi * k) * (1 - k); bras_ik(W, P, c, b, None, tuple(A((.55, .75, .35)) * k + _coude(W, c) * (1 - k)), True); M = W['main' + c]; R = M[:3, :3]; q = rz(-s * 90) @ ry(0) @ rx(0)
            from rig import matq, slerp, quat
            P['main' + c] = (0, 0, 0); cib = Q._vers(R @ A([0, 0, -1.]), A([-.35, 0, -.94])) @ R; Rm = matq(slerp(quat(R), quat(cib), k)); pv = (M @ np.r_[Q.pivot('main' + c), 1])[:3]; W['main' + c] = mat(Rm, pv - Rm @ Q.pivot('main' + c)); Q.enfants(W, P, ['main' + c])
    return W, P
CHOCS_T = [(.05, 14, 'car'), (.82, 20, 'main'), (.98, 18, 'main'), (1.10, 46, 'pied'), (1.42, 42, 'pied'), (3.42, 26, 'verrou')]
# ================= marche
PAS_L, PAS_T = 1560., .96
def marche(t, x0=0., y0=0., n=6, t0=0., vers=0.):
    """Marche pesante, départ arrêté puis arrêt : n pas. Attaque talon, déroulé, poussée des orteils, transfert latéral, chocs dans la colonne."""
    q = (t - t0) / PAS_T; P = {}; pieds = {}; dx = PAS_L; tc = lambda k: k + .0     # contact du pas k (k = 1..n) à q = k
    def pose_pied(c):
        par = 1 if c == '_d' else 0; s = 1 if c == '_d' else -1; ks = [k for k in range(1, n + 1) if k % 2 == par]; pos = lambda k: 0. if k <= 0 else (k * dx - dx / 2 if k < n else (k - 1) * dx)
        prev = 0
        for k in ks:
            if q >= k: prev = k
        nxt = next((k for k in ks if k > prev), None); X = -pos(prev) if prev else 0.
        lac = -s * 7.
        if nxt is not None:
            leve0 = nxt - .80; talon0 = nxt - 1.18
            if q > leve0:
                u = (q - leve0) / .80; av = lisse(rampe(u, .0, 1.)) * .55 + .45 * np.clip(u, 0, 1) ** 1.15; Xn = X + (-pos(nxt) - X) * av; ta = cles(u, [(0, -30.), (.22, -36.), (.55, -6.), (.85, 17.), (1, 15.)]); lv = cles(u, [(0, 0.), (.25, 120.), (.5, 235.), (.78, 150.), (1, 0.)]); po = (x0 + CHEV[c][0] + Xn, y0 + s * 430); b = lisse(rampe(u, .05, .75)); return pied(c, po, ta, lac, 'orteil', lv) * (1 - b) + pied(c, po, ta, lac, 'talon', lv) * b, (cles(u, [(0, 28.), (.3, 14.), (.6, 0.), (1, 0.)]))
            if q > talon0 and prev + nxt > 1 and q > .02: u = (q - talon0) / (leve0 - talon0); a = 30 * lisse(u) ** 1.2; return pied(c, (x0 + CHEV[c][0] + X, y0 + s * 430), -a, lac, 'orteil'), a * .95
        if prev and q - prev < .16: return pied(c, (x0 + CHEV[c][0] + X, y0 + s * 430), 15 * (1 - lisse((q - prev) / .16)), lac, 'talon'), 0.
        return pied(c, (x0 + CHEV[c][0] + X, y0 + s * 430), 0., lac, 'talon'), 0.
    pieds = {c: pose_pied(c) for c in ('_d', '_g')}
    act = lisse(rampe(q, .05, .9)) * (1 - lisse(rampe(q, n - .35, n + .9))); fin_ = (n - 1) * dx; av = cles(q, [(-1, 0.), (0, 0.), (.45, .05 * dx), (1, .33 * dx)] + [(k, (k - .94) * dx) for k in range(2, n)] + [(n, fin_ - .20 * dx), (n + .8, fin_), (n + 3, fin_)])
    ph = np.pi * q; lat = -np.sin(np.pi * (q - .36)) * 1.0; lat = cles(q, [(-1, 0.), (0, 0.)] + [(k + .42, (1. if k % 2 else -1.)) for k in range(0, n)] + [(n + .9, 0.), (n + 4, 0.)]); lat = -lat if False else lat
    cho = sum(choc(t, t0 + k * PAS_T, 46 if k < n else 34, 1.75, .30) for k in range(1, n + 1)); bob = -34 * np.cos(2 * np.pi * (q - .10)) * act; z = -158 * (.45 + .55 * act) + bob + cho; lacet = np.cos(np.pi * (q - .02)) * -8 * act; roul = lat * 2.6 * act
    P['racine'] = ((roul, -5.5 * act - 1.0, lacet), (x0 - av, y0 + lat * 118 * act, z)); ch2 = sum(choc(t, t0 + k * PAS_T + .05, 3.2, 1.9, .3) for k in range(1, n + 1)); ch3 = sum(choc(t, t0 + k * PAS_T + .10, 3.4, 1.6, .28) for k in range(1, n + 1))
    P['lombaire'] = (-roul * .5, ch2 * .6, -lacet * .45); P['dorsale'] = (-roul * .5, ch2 * .7, -lacet * .7); P['torse'] = (-roul * .25, ch2 * .5 - 2, -lacet * .75); P['cou'] = (0, -ch2 * .6 + 2, lacet * .35); P['tete'] = (0, -ch2 * .8 + 3 + vers, lacet * .45)
    for c, s in (('_d', 1), ('_g', -1)):
        b = -s * np.cos(np.pi * (q - .14)) * act; b2 = -s * np.cos(np.pi * (q - .26)) * act; P['clav' + c] = (s * (-2 - ch3 * .5), 0, -b * 4 * s); P['bras' + c] = (s * (13 + ch3 * .5), b * 19 - 3, s * 4); P['avbras' + c] = (0, 26 + 13 * max(b2, -.4) + ch3, 0); P['main' + c] = (0, 4 * b2, 0); doigts(P, c, [.38 + .05 * i + .06 * b2 for i in range(4)], .6, .35)
    W = R0.squelette(P); jambes(W, P, pieds); return W, P
# ================= poses posées
def debout(x=1300., resp=0., tourne=0., regard=(0., 0.), appui=0., extra=None):
    """Pose d'attente en contrapposto léger."""
    P = {'racine': ((1.8 * appui, -1.5, tourne * .25), (x, 34 * appui, -96 + resp * 7))}; P['lombaire'] = (-1.4 * appui, -1, tourne * .15); P['dorsale'] = (-1.4 * appui, resp * .8, tourne * .25); P['torse'] = (-.6 * appui, resp * 1.0 - 1, tourne * .35); P['cou'] = (0, regard[0] * .35, regard[1] * .4); P['tete'] = (0, regard[0] * .65, regard[1] * .6)
    P['+dorsale'] = P['+torse'] = (0, 0, -55.); P['+cou'] = (0, 0, -70.)      # abdomen et cou ramassés : les lames se recouvrent
    cote(P, 'clav', (-1.6 * resp, 0, 0)); cote(P, 'bras', (12., -3., 5.)); cote(P, 'avbras', (0, 27., 0)); [doigts(P, c, [.34, .38, .42, .46], .6, .32) for c in ('_d', '_g')]
    if extra: P.update(extra)
    W = R0.squelette(P); jambes(W, P, {c: (pied(c, (x + 76 - s * 130, s * 730), 0., -s * 15), 0.) for c, s in (('_d', 1), ('_g', -1))}); return W, P
R0 = None
def ouvrir(js): global R0; R0 = Rig(js); return R0
# ================= mouvement secondaire : tôles sur silentblocs
SEC = {'aile': (6.5, .16), 'aile_queue': (7.5, .16), 'porte_av': (7., .2), 'porte_av_pli': (7., .2), 'porte_av_dos': (7., .2), 'capot_flanc': (6., .16), 'capot_dos': (5.5, .16), 'hayon': (5.5, .18), 'hayon_flanc': (5.5, .18), 'toit_avbras': (7., .16), 'toit_avbras_i': (7., .16), 'toit_avbras_e': (7., .16), 'toit_avbras_b0': (7., .16), 'custode': (8., .18), 'elarg': (7., .2), 'pc_flanc': (7.5, .2), 'pc_centre': (7.5, .2), 'toit_queue': (6., .16), 'silencieux': (5., .14)}
def secondaire(suite, dt, ass, sous=4):
    """suite : liste de W ; ass(k, g) : avancement. Intègre un ressort par tôle, renvoie une liste de {nom: matrice monde}."""
    G = [(g, SEC[g['nom'][:-2] if g['nom'][-2:] in ('_d', '_g') else g['nom']]) for g in R0.G if (g['nom'][:-2] if g['nom'][-2:] in ('_d', '_g') else g['nom']) in SEC]; out = [{} for _ in suite]
    for g, (f, z) in G:
        c = (A(g['K']).reshape(4, 4) @ np.r_[R0.c[g['nom']], 1]); P = A([(W[g['os']] @ c)[:3] for W in suite]); n = len(P)
        if n < 4: continue
        acc = np.gradient(np.gradient(P, dt, axis=0), dt, axis=0); acc = np.clip(acc, -45000, 45000); x = np.zeros(3); v = np.zeros(3); w = 2 * np.pi * f; h = dt / sous
        for k in range(n):
            for _ in range(sous): v += h * (-w * w * x - 2 * z * w * v - acc[k]); x += h * v
            L = np.linalg.norm(x); y = x * min(1., 24. / max(L, 1e-6)); u = ass(k, g); y = y * (1. if u >= 1 else 0.); o = (suite[k][g['os']] @ c)[:3]; r = y / 620.; bras = o - (suite[k][g['os']] @ np.r_[Q.pivot(g['os']), 1])[:3]; bras /= max(np.linalg.norm(bras), 1e-6); ax = np.cross(bras, r); a = np.degrees(np.linalg.norm(ax))
            Rm = np.eye(3) if a < 1e-4 else _axe(ax / np.linalg.norm(ax), a * .9); out[k][g['nom']] = mat(None, y * .55) @ autour(Rm, o - bras * 300)
    return out
def _axe(n, a): K = A([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]]); a = np.radians(a); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
