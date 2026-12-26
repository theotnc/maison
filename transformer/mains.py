"""Mains : ce que font les poignets et les doigts, seconde par seconde.

Chaque doigt a ses propres clés, décalées des voisins. Au sol, la main touche du bout des doigts, la paume s'écrase, puis elle se déroule et les doigts quittent le sol en dernier. Sur le genou, chaque phalange se referme jusqu'à toucher la tôle. Entre les deux, doigts et poignets sont de petites masses sur ressort : ils traînent derrière le bras et le dépassent quand il s'arrête.

`python mains.py <modele>` calcule tout cela et l'écrit dans mains.json, relu par transfo.corps. À relancer après tout changement du mouvement des bras."""
import json, os, sys
_I = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (_I, _I + '/outils') if p not in sys.path]
import numpy as np, squelette as Q
from squelette import rx, ry, rz, euler, mat, autour
from rig import lisse, rampe
from animation import cles_posees as cles
A = np.array; FIN = 17.6; HZ = 48; COTES = ('_d', '_g'); INDEX = {n: i for i, n in enumerate([f'{j}{i}' for i in range(4) for j in 'aebc'] + ['pa', 'pb', 'pc', 'po', 'wf', 'wd', 'wr'])}; ND = len(INDEX)
# ================= poses : flexion des trois articulations par doigt (index, majeur, annulaire, auriculaire), écartement, pouce (racine, milieu, bout : 1 = refermé ; ouverture en degrés)
POSES = dict(plie=([74] * 4, [86] * 4, [59] * 4, .4, (.8, .8, .8, 0)), tendue=([-10, -6, -6, -12], [9, 13, 12, 8], [3, 5, 5, 3], 8., (-.25, -.1, -.1, 10)), sol=([-8] * 4, [14, 18, 17, 12], [5, 7, 7, 4], 8., (-.2, .1, .1, 8)),
             lache=([20, 26, 31, 34], [34, 40, 44, 46], [20, 24, 27, 28], 1.5, (.25, .3, .3, 0)), repos=([13, 19, 26, 33], [26, 33, 39, 46], [12, 17, 21, 26], 2.6, (.24, .32, .30, 0)), ouverte=([-4, 1, 2, -3], [15, 19, 18, 14], [6, 9, 9, 7], 6.5, (-.15, .05, .05, 8)),
             prise=([32, 34, 34, 32], [38] * 4, [24] * 4, 4., (.45, .5, .5, 6)), serre=([58, 63, 67, 70], [72, 76, 80, 83], [44, 48, 51, 53], .6, (.70, .85, .85, 0)), poing=([79, 81, 82, 82], [93, 95, 96, 96], [62, 64, 66, 66], .1, (.98, 1., 1., 0)))
def _pose(n):
    a, b, c, e, p = POSES[n]; v = np.zeros(ND)
    for i in range(4): v[i * 4:i * 4 + 4] = a[i], -(i - 1.5) * e, b[i], c[i]
    v[16:20] = [100 * x for x in p[:3]] + [p[3]]; return v
_P = {n: _pose(n) for n in POSES}
# ================= clés : instant (s), pose, décalage d'un doigt au suivant (> 0 : l'index part le premier, < 0 : l'auriculaire)
CLES = {'_d': [(0, 'plie', 0), (2.45, 'plie', 0), (3.0, 'tendue', .05), (3.5, 'tendue', 0), (5.72, 'sol', 0), (6.28, 'lache', -.06), (7.15, 'repos', .04), (7.9, 'ouverte', .05), (8.45, 'ouverte', 0), (8.95, 'prise', .06), (10.92, 'prise', 0), (11.22, 'ouverte', -.03), (11.75, 'lache', -.06), (12.25, 'repos', .05), (12.72, 'repos', 0), (12.98, 'ouverte', .02), (13.6, 'repos', .08), (15.2, 'repos', 0), (16.2, 'lache', -.07), (17.3, 'lache', 0)],
        '_g': [(0, 'plie', 0), (2.95, 'plie', 0), (3.5, 'tendue', .05), (4.05, 'tendue', 0), (5.98, 'sol', 0), (6.55, 'lache', -.06), (7.3, 'repos', .04), (7.88, 'repos', 0), (8.12, 'ouverte', .02), (8.95, 'repos', .08), (9.7, 'repos', 0), (10.3, 'serre', .09), (11.1, 'serre', 0), (11.6, 'ouverte', -.06), (12.55, 'ouverte', 0), (13.4, 'repos', .08), (14.4, 'repos', 0), (15.2, 'ouverte', -.07), (16.4, 'repos', .09), (17.4, 'repos', 0)]}
POIGNET = {'_d': dict(wf=[(5.7, 0), (6.35, 34), (7.1, 6), (7.9, -16), (8.5, 0), (11.1, 0), (11.65, 26), (12.4, -9), (13.05, 13), (13.9, 6)], wd=[(5.7, 0), (6.5, 6), (7.6, 0), (11.2, 0), (12.0, -6), (13.0, 0)], wr=[(11.2, 0), (13.2, 12)]),
           '_g': dict(wf=[(5.95, 0), (6.6, 36), (7.3, 8), (8.1, -26), (9.2, -4), (10.3, 22), (11.2, 12), (11.8, -18), (12.6, -20), (13.4, 13), (14.2, 6)], wd=[(5.95, 0), (7.4, 0), (8.2, -7), (9.4, 0), (11.2, 0), (11.9, 8), (13.2, 0)], wr=[(6.0, 0), (7.5, 10), (8.2, 24), (9.5, 10), (10.5, 0), (11.8, 28), (12.7, 20), (13.6, 12)])}
def commande(s, c):
    v = np.zeros(ND); K = CLES[c]; y = lambda j, k: float(cles(s, k(j)))
    for i in range(5):      # quatre doigts puis le pouce, qui suit le majeur ; les phalanges du bout partent un peu après
        r = i if i < 4 else 1.5
        for j, d in enumerate((0., 0., .035, .07) if i < 4 else (0., .035, .07, 0.)):
            q = i * 4 + j; T = []; k_ = []
            for t, n, dt in K: t_ = t + d * (t > 0) + (dt * r if dt >= 0 else -dt * (3 - r)); T.append(max(t_, T[-1] + .02 if T else 0.)); k_.append((T[-1], _P[n][q]))
            v[q] = cles(s, k_)
    for n, k in POIGNET[c].items(): v[INDEX[n]] = cles(s, k)
    return v
# ================= appui au sol : la main tourne autour de la ligne des articulations, restée au même endroit
APPUI_SOL = {'_d': (3.40, 5.72), '_g': (3.95, 5.98)}; FACE = 88.; _SEM = A([[x, y, z] for y, z in ((-92., -330.), (-111., -60.), (-88., 40.)) for x in (-150., 150.)])
def paume_sol(c, s, B):
    """Orientation de la main et place du poignet pendant l'appui. B : point du sol sous les articulations des doigts."""
    g = 1 if c == '_d' else -1; t0, t1 = APPUI_SOL[c]; h = 4.35 if g > 0 else 4.64; f = cles(s, [(t0 - .3, 38.), (t0, 34.), (t0 + .18, 19.), (t0 + .30, 9.), (t0 + .42, 14.), (t0 + .56, 11.), (max(h, t0 + .62), 11.5), (h + .17, 1.), (h + .28, 5.), (h + .42, 2.), (t1 - .62, 3.), (t1 - .34, 13.), (t1, 34.), (t1 + .35, 56.)])      # du bout des doigts à la paume entrouverte ; elle s'écrase quand le poids arrive
    a = np.radians(f); u = A([-np.cos(a), 0, -np.sin(a)]); n = A([np.sin(a), 0, -np.cos(a)]); F1 = np.c_[u, n, np.cross(u, n) * g]; F0 = np.c_[[0, 0, -1.], [0, -g, 0.], [-1., 0, 0]]; R = rz(-g * 14.) @ F1 @ F0.T
    k = R @ [-20., 0., -331.]; z = -((_SEM * [1, g, 1]) @ R[2]).min() + 2.; return R, A([B[0] - k[0], B[1] - k[1], z])
# ================= application
_D = None
def _lit():
    global _D
    if _D is None:
        p = _I + '/mains.json'; _D = json.load(open(p)) if os.path.exists(p) else {}
        if _D: _D['v'] = A(_D['v'], float).reshape(-1, 2, ND) / 10
    return _D
def appui_genou():
    """Main droite dans le repère du tibia, paume au contact de la rotule (matrice 4x4), ou None tant que rien n'est calculé."""
    d = _lit(); return A(d['appui']).reshape(4, 4) if d.get('appui') else None
def angles(s, k):
    d = _lit()
    if 'v' not in d: return commande(s, COTES[k])
    x = min(max(s * HZ, 0.), len(d['v']) - 1.001); i = int(x); return d['v'][i, k] * (1 - x + i) + d['v'][i + 1, k] * (x - i)
def locales(v, g):
    """Rotations locales des douze phalanges, puis du poignet."""
    R = {}
    for i in range(4): a, e, b, c = v[i * 4:i * 4 + 4]; R[f'doigt{i}a'] = ry(e) @ rx(-g * a); R[f'doigt{i}b'] = rx(-g * b); R[f'doigt{i}c'] = rx(-g * c)
    a, b, c, o = v[16] / 100, v[17] / 100, v[18] / 100, v[19]; R['pouce_a'] = euler((-g * 20 * a, -34 * a + o, g * 34 * a)); R['pouce_b'] = euler((-g * 24 * b, -30 * b, 0)); R['pouce_c'] = euler((-g * 30 * c, -34 * c, 0)); return R, rx(-g * v[20]) @ ry(v[21]) @ rz(g * v[22])
def applique(W, s, v=None):
    for k, c in enumerate(COTES):
        R, w = locales(angles(s, k) if v is None else v[k], 1 if k == 0 else -1); m = 'main' + c; W[m] = W[m] @ autour(w, Q.pivot(m))
        for n, r in R.items(): o = n + c; W[o] = W[Q.OS[o][0]] @ autour(r, Q.pivot(o))
    return W
# ================= calcul
def _nuages(m):
    """Points des phalanges, de la paume (repère de repos, mm) et champ de distance de la cuisse et du tibia droits."""
    import controles as K, transfo as X, mecanisme as M; from scipy.ndimage import distance_transform_edt
    rep = lambda n: np.c_[m.V[n][:, 0], -m.V[n][:, 2], m.V[n][:, 1]] * 1000; D = {}
    for g in m.r.G:
        n, o = g['nom'], g['os']
        if n in m.V and n[0] != '~' and o.startswith(('doigt', 'pouce')): p = K.semer(rep(n), m.F[n], 14.); q = np.unique((p / 11).round().astype(int), axis=0, return_index=True)[1]; D[o] = np.concatenate([D[o], p[q]]) if o in D else p[q]
    def racine(o):
        while o in M.MOD: o = M.MOD[o][1] or M.MOD[o][0]
        return o
    G = {g['nom']: racine(g['os']) for g in m.r.G}; s = X.reel(9.4); W = X.corps(s / X.DUREE, mains=False); P = m.monde(W, s / X.DUREE); C = {}
    for o in ('cuisse_d', 'tibia_d'):
        T = np.linalg.inv(W[o]); S = np.concatenate([K.semer(P[n], m.F[n], 14.) for n in m.V if n in P and n[0] != '~' and G[n] == o]) @ T[:3, :3].T + T[:3, 3] - Q.pivot('tibia_d'); lo, pas, N = A([-560., -620., -640.]), 13., A([76, 96, 98]); i = ((S - lo) / pas).astype(int); k = ((i >= 0) & (i < N)).all(1) & (S > lo).all(1); V = np.ones(N, bool); V[tuple(i[k].T)] = False; C[o] = (lo, pas, N, distance_transform_edt(V) * pas, S[k])
    return D, C, W
def _loin(C, W, P):
    """Distance de points du monde (mm) à la jambe droite."""
    d = np.full(P.shape[:-1], 200.)
    for o, (lo, pas, N, E, _) in C.items():
        T = np.linalg.inv(W[o]); q = P @ T[:3, :3].T + T[:3, 3] - Q.pivot('tibia_d'); i = ((q - lo) / pas).astype(int); k = ((i >= 0) & (i < N)).all(-1); j = np.clip(i, 0, N - 1); d = np.minimum(d, np.where(k, E[j[..., 0], j[..., 1], j[..., 2]], 200.))
    return d
PRISE = (60., -205., 5., 8.)      # place de la paume sur le genou : travers, avance, lacet, dévers
def _appui(m, C, W, place=PRISE, dit=True):
    """Pose la paume sur le tambour du genou et le haut de la rotule : plan d'appui (programme linéaire). Rend la main dans le repère du tibia."""
    from scipy.optimize import linprog; import controles as K; kg = Q.pivot('tibia_d'); B = np.linalg.inv(W['tibia_d']) @ W['cuisse_d']
    v = np.c_[m.V['paume_d'][:, 0], -m.V['paume_d'][:, 2], m.V['paume_d'][:, 1]] * 1000; p = K.semer(v, m.F['paume_d'], 12.) - Q.pivot('main_d'); S = np.concatenate([C['tibia_d'][4] + kg, (C['cuisse_d'][4] + kg) @ B[:3, :3].T + B[:3, 3]]); pas = 22.; lo, hi = A([-190., -380.]), A([180., -70.]); N = ((hi - lo) / pas).astype(int) + 1
    def carte(x, z, h): i, j = ((x - lo[0]) / pas).astype(int), ((z - lo[1]) / pas).astype(int); k = (x >= lo[0]) & (z >= lo[1]) & (i < N[0]) & (j < N[1]); Z = np.full(N, -1e9); np.maximum.at(Z, (i[k], j[k]), h[k]); return Z
    cp = carte(p[:, 0], p[:, 2], -p[:, 1]); a = np.radians(place[3]); n = A([np.cos(a), -np.sin(a), 0.]); e = A([0, 0, -1.]); l = np.cross(n, e); l = l if l[1] < 0 else -l; y = np.radians(place[2]); f = e * np.cos(y) + l * np.sin(y); R = np.c_[-np.cross(f, n), -n, -f]; O = kg + A([-260., place[0], place[1]]) - R @ [0, 0, -230.]; O = B[:3, :3] @ O + B[:3, 3]; R = B[:3, :3] @ R
    for _ in range(5):
        L = (S - O) @ R; ch = carte(L[:, 0], L[:, 2], L[:, 1]); ii, jj = np.nonzero((cp > 25) & (ch > -400)); x, z = lo[0] + (ii + .5) * pas, lo[1] + (jj + .5) * pas; b = cp[ii, jj] + ch[ii, jj]; q = linprog([1, x.mean(), z.mean()], A_ub=-np.c_[np.ones(len(x)), x, z], b_ub=-b, bounds=[(None, None), (-.2, .2), (-.4, .4)], method='highs').x
        X_, Z_ = A([1., q[1], 0]), A([0, q[2], 1.]); Z_ /= np.linalg.norm(Z_); X_ -= Z_ * (X_ @ Z_); X_ /= np.linalg.norm(X_); O = O + R @ [0, q[0], 0]; R = R @ np.c_[X_, np.cross(Z_, X_), Z_]
    e = np.sort(q[0] + q[1] * x + q[2] * z - b)
    if dit: print('paume sur le genou : écart médian', round(float(np.median(e))), 'mm, touche sur', round(float((e < 12).mean() * 100)), '%, poignet', (O - kg).round())
    M_ = np.eye(4); M_[:3, :3] = R; M_[:3, 3] = O; return M_ @ mat(None, -Q.pivot('main_d'))      # repos de la main -> repos du tibia
class Doigts:
    """Contacts d'une main : fermeture d'une phalange après l'autre jusqu'à toucher."""
    def __init__(s, D, c): s.c, s.g = c, 1 if c == '_d' else -1; s.P = {o: v for o, v in D.items() if o.endswith(c)}
    def points(s, M_, i, e, a, b, c):
        """a, b, c : vecteurs de même longueur n. Rend trois tableaux (n, points, 3)."""
        o = [f'doigt{i}{k}{s.c}' for k in 'abc']; p = [Q.pivot(k) for k in o]; n = len(a); T = np.tile(M_ @ autour(ry(e), p[0]), (n, 1, 1)); S = []
        for k, (q, pv) in enumerate(zip((a, b, c), p)):
            r = np.radians(-s.g * np.asarray(q, float)); co, si = np.cos(r), np.sin(r); L = np.tile(np.eye(4), (n, 1, 1)); L[:, 1, 1] = co; L[:, 1, 2] = -si; L[:, 2, 1] = si; L[:, 2, 2] = co; L[:, :3, 3] = pv - L[:, :3, :3] @ pv; T = T @ L; S.append(s.P[o[k]] @ T[:, :3, :3].transpose(0, 2, 1) + T[:, None, :3, 3])
        return S
    def sol(s, M_, i, e, b, c):
        """Flexion de la racine pour que le doigt touche le sol, ou None s'il ne l'atteint pas."""
        a = np.arange(-70., 62., 3.); S = s.points(M_, i, e, a, a * 0 + b, a * 0 + c); z = np.min([q[..., 2].min(1) for q in S], 0) - 4.; k = np.nonzero(z <= 0)[0]
        if not len(k): return None
        k = k[0]; return a[0] if k == 0 else a[k - 1] + 3. * z[k - 1] / (z[k - 1] - z[k])
    def pouce_sol(s, M_, b, c, o):
        """Rotation de la racine du pouce (en %) qui le garde au-dessus du sol."""
        for a in np.arange(60., -181., -8.):
            v = np.zeros(ND); v[16:20] = a, b, c, o; R = locales(v, s.g)[0]; T = M_; z = 1e9
            for k in 'abc': n = f'pouce_{k}{s.c}'; T = T @ autour(R[f'pouce_{k}'], Q.pivot(n)); z = min(z, (s.P[n] @ T[2, :3]).min() + T[2, 3])
            if z >= 3: break
        return a
    def prise(s, M_, i, e, loin, plafond):
        """Refermé sur la jambe : la racine se bloque la première, puis le milieu, puis le bout."""
        J = [-22., 6., 0.]; H = [plafond, 88., 62.]; lib = 0
        for k in range(3):
            q = np.arange(J[k], H[k] + .1, 2.5); v = [np.full(len(q), J[u]) for u in range(3)]; v[k] = q
            if k == 0: v[1] = 6 + (q + 22) * .25      # le doigt s'arrondit en se fermant
            d = np.stack([loin(x).min(1) for x in s.points(M_, i, e, *v)], 1); t = np.nonzero((d[:, k:] < 15.).any(1))[0]; n = t[0] if len(t) else len(q) - 1; J = [float(x[max(n - (n > 0), 0)]) for x in v]
        return J
def cuire(dossier):
    import time; t0 = time.time(); import controles as K, transfo as X, animation as an, rig; global _D
    m = K.Modele(dossier); an.R0 = m.r; _D = {}; D, C, W = _nuages(m); ap = _appui(m, C, W); _D['appui'] = ap.ravel().round(6).tolist(); H = 96; n = int(FIN * H) + 1; T = np.arange(n) / H; Do = [Doigts(D, c) for c in COTES]; CM = [commande_suite([X.tempo(x) for x in T], c) for c in COTES]; print('clés', round(time.time() - t0, 1), 's', flush=True)
    W = [X.corps(t / X.DUREE, mains=False) for t in T]; print('corps', round(time.time() - t0, 1), 's', flush=True); V = np.zeros((n, 2, ND)); journal = {}
    for k, c in enumerate(COTES):
        g = 1 if k == 0 else -1; t1, t2 = APPUI_SOL[c]; o = 'main' + c; pv = Q.pivot(o); F = np.stack([w['avbras' + c] for w in W]); M0 = np.stack([w[o] for w in W]); cs, x, vx = CM[k], CM[k][0].copy(), np.zeros(ND)
        # raideurs (Hz) et amortissements : racine, écartement, milieu, bout, puis pouce, poignet
        f = A([2.7, 3.2, 3.2, 3.8] * 4 + [2.6, 3.0, 3.4, 3.] + [1.9, 2.0, 2.4]); z = A([.42] * 16 + [.45] * 4 + [.52] * 3); prec = None; garde = {}
        ax = np.stack([M0[:, :3, :3] @ [-g, 0, 0.], M0[:, :3, :3] @ [0, 1., 0]], 1); bout = M0[:, :3, :3] @ [0, 0, -1.]      # axes de flexion et d'écart, direction de la main
        def derive(R, dt):      # vitesse de rotation dans le monde
            d = np.zeros((len(R), 3)); r = R[2:] @ R[:-2].transpose(0, 2, 1); d[1:-1] = np.stack([r[:, 2, 1] - r[:, 1, 2], r[:, 0, 2] - r[:, 2, 0], r[:, 1, 0] - r[:, 0, 1]], 1) / 2 / (2 * dt); return d
        from scipy.ndimage import gaussian_filter1d as gf; al = gf(np.gradient(gf(derive(F[:, :3, :3], 1 / H), 2.5, axis=0), 1 / H, axis=0), 2., axis=0).clip(-60, 60); pm = gf(M0[:, :3, :3] @ pv + M0[:, :3, 3], 2.5, axis=0) / 1000; ac = gf(np.gradient(np.gradient(pm, 1 / H, axis=0), 1 / H, axis=0), 2., axis=0).clip(-40, 40)
        nd = derive(M0[:, :3, :3], 1 / H); ah = gf(np.gradient(gf(nd, 2.5, axis=0), 1 / H, axis=0), 2., axis=0).clip(-60, 60); tire = lambda i, n_, a_, L: np.degrees(-(a_[i] @ n_) - 1.5 / L * (n_ @ np.cross(bout[i], ac[i])))
        for i, vrai in enumerate(T):
            s = X.tempo(vrai)
            ks = lisse(rampe(s, t1 - .35, t1)) * (1 - lisse(rampe(s, t2, t2 + .3))); kg = (lisse(rampe(vrai, 8.2, 8.55)) * (1 - lisse(rampe(s, 10.95, 11.3)))) if k == 0 else 0.; tenu = max(ks, kg); cib = cs[i].copy(); cib[20:] *= 1 - tenu; raide = f.copy(); raide[20:] *= 1 + 2 * tenu; pose = M0[i] @ autour(locales(x, g)[1], pv); lim = {}
            if t1 - .60 < s < t2 + .55:
                ch = float(lisse(rampe(s, *((4.3, 4.6) if g > 0 else (4.6, 4.9)))) * (1 - lisse(rampe(s, t2 - .6, t2))))      # part du poids portée : les doigts s'aplatissent et s'écartent
                for j in range(4):
                    q = j * 4; cib[q + 1] = -(j - 1.5) * (7.5 + 3. * ch); cib[q + 2] = [15, 20, 19, 13][j] * (1 - .55 * ch) + 5 * np.sin(2.1 * s + j) * ch; cib[q + 3] = [6, 8, 8, 5][j] * (1 - 1.3 * ch); a = Do[k].sol(pose, j, x[q + 1], x[q + 2], x[q + 3])
                    if a is not None and a < 48: w = float(lisse(rampe(s, t1 - .28 + .03 * j, t1 - .02 + .03 * j))) * (1 - float(lisse(rampe(s, t2 + .22 - .05 * j, t2 + .42 - .05 * j)))); cib[q] = cib[q] * (1 - w) + a * w; raide[q] *= 1 + 2.5 * w; raide[q + 1:q + 4] *= 1 + 1.2 * w; lim[q] = a
                if i % 2 == 0 or 16 not in garde: garde[16] = Do[k].pouce_sol(pose, x[17], x[18], x[19])
                lim[16] = garde[16]
            if k == 0 and vrai > 8.3 and s < 11.4:
                loin = lambda P: _loin(C, W[i], P); serre = float(lisse(rampe(s, 9.55, 10.0)) * (1 - lisse(rampe(s, 10.7, 11.0))))
                y = A([Do[0].prise(pose, j, x[j * 4 + 1], loin, 54. - 14. * serre) for j in range(4)]) if prec is None or i % 2 == 0 else brut; brut = y; prec = y if prec is None else prec + (y - prec) * .16
                for j in range(4):
                    q = j * 4; w = float(lisse(rampe(vrai, 8.42 + .07 * j, 8.74 + .07 * j)) * (1 - lisse(rampe(s, 11.00 - .05 * j, 11.36 - .05 * j)))); a, b, d = prec[j]; cib[q] = cib[q] * (1 - w) + a * w; cib[q + 2] = cib[q + 2] * (1 - w) + b * w; cib[q + 3] = cib[q + 3] * (1 - w) + d * w; raide[q:q + 4] *= 1 + .7 * w; jeu = 3 + 75 * (1 - float(lisse(rampe(vrai, 8.34 + .03 * j, 8.80 + .03 * j)) * (1 - lisse(rampe(s, 10.96, 11.36))))); lim.update({q: max(a, brut[j][0]) + jeu, q + 2: max(b, brut[j][1]) + jeu, q + 3: max(d, brut[j][2]) + jeu})      # la tôle arrête le doigt ; la butée se resserre à mesure que la main descend
            u = np.zeros(ND); L_ = .36; fl = tire(i, ax[i, 0], ah, .36); ec = tire(i, ax[i, 1], ah, .36); lib = 1 - .9 * tenu
            for j in range(4): u[j * 4:j * 4 + 4] = A([1.0, .35, .75, .5]) * [fl, ec, fl, fl] * lib * (1 + .12 * (j - 1.5))
            u[16:19] = fl * .5 * lib; u[20] = tire(i, ax[i, 0], al, .62) * 1.15 * (1 - tenu); u[21] = tire(i, ax[i, 1], al, .62) * .8 * (1 - tenu)
            for _ in range(4): w_ = 2 * np.pi * raide; vx += (w_ * w_ * (cib - x) - 2 * z * w_ * vx + u.clip(-2200, 2200)) / H / 4; vx = 520 * np.tanh(vx / 520); x += vx / H / 4
            e = A([20., 6., 24., 18.] * 4 + [22.] * 4 + [20., 14., 14.]); d = x - cib; tr = np.abs(d) > e; big = tr & (np.abs(cib - cs[max(i - 1, 0)]) < 4); x = np.where(big, cib + np.sign(d) * e, x); vx = np.where(big, vx * .3, vx)      # butées
            for q in range(0, 16, 4): lo, hi = A([-60., -14., 0., -14.]), A([86., 14., 98., 68.]); y = x[q:q + 4].clip(lo, hi); vx[q:q + 4] = np.where(y != x[q:q + 4], -.3 * vx[q:q + 4], vx[q:q + 4]); x[q:q + 4] = y
            for q, a in lim.items():      # le sol arrête le doigt
                if x[q] > a: x[q] = a; vx[q] = min(vx[q], 0.)
            V[i, k] = x
    v = V[::H // HZ]; json.dump(dict(appui=_D['appui'], v=(v * 10).round().astype(int).ravel().tolist()), open(_I + '/mains.json', 'w'), separators=(',', ':')); _D = None; print('mains.json', os.path.getsize(_I + '/mains.json') // 1024, 'Ko', round(time.time() - t0, 1), 's')
def commande_suite(T, c): return np.stack([commande(float(s), c) for s in T])
if __name__ == '__main__': cuire(sys.argv[1])
