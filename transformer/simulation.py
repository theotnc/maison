"""Simulation simple des tôles articulées : chaque panneau est un corps rigide sur sa charnière, tenu par un vérin (ressort amorti).
1. contacts : à chaque instant on cherche l'angle le plus proche de la commande où le panneau ne touche rien ; la pièce lourde ne dévie pas, la tôle s'efface ;
2. inertie : le panneau traîne, dépasse, tape sa butée et rebondit ; chaque appui du robot au sol le secoue.
python simulation.py dossier_du_modele        écrit simulation.json, lu par mecanisme.py"""
import sys, os, json, numpy as np; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outils'))
import mecanisme as M, transfo as X, squelette as Q, animation as an
from mecanisme import mat, inv
A = np.array; D = os.path.dirname(os.path.abspath(__file__))
# module : (liaison, fréquence libre Hz, amortissement, débattement de contact, modules solidaires)
CORPS = {'porte_av': (3, 2.6, .16, 40, ('porte_av_epaule', 'porte_av_cadre')), 'porte_ar': (2, 2.4, .16, 40, ()), 'porte_ar_cadre': (0, 3.6, .15, 40, ()), 'porte_ar_epaule': (0, 4.4, .16, 25, ()), 'porte_ar_bavette': (0, 4.4, .16, 25, ()), 'porte_av_bavette': (0, 4.4, .16, 25, ()), 'aile_queue': (0, 3.2, .14, 45, ()),
         'capot_flanc': (0, 3., .16, 20, ()), 'petale': (0, 3.4, .16, 25, ()), 'toit1': (0, 2., .2, 0, ()), 'toit2': (0, 2.3, .18, 0, ()), 'toit3': (0, 2.6, .18, 0, ()), 'hayon': (0, 2.6, .16, 0, ()), 'hayon_flanc': (0, 4., .16, 25, ()), 'hayon_bas': (1, 3.6, .16, 25, ()), 'custode_haut': (0, 3.6, .15, 30, ()),
         'dosseret': (0, 3., .18, 0, ()), 'arriere': (3, 2.6, .2, 20, ()), 'montant_d': (0, 4., .15, 25, ()), 'retro': (0, 5., .12, 40, ()), 'talon_ext': (0, 4., .2, 0, ()), 'talon_int': (0, 4., .2, 0, ()), 'pc_flanc': (1, 3.6, .16, 15, ()), 'face': (0, 4., .2, 0, ()),
         'volet_mollet_e': (2, 4.5, .18, 0, ()), 'volet_mollet_i': (2, 4.5, .18, 0, ()), 'volet_manche_e': (1, 4.5, .18, 0, ()), 'volet_manche_i': (1, 4.5, .18, 0, ()), 'spalliere': (1, 5., .18, 0, ())}
PAS, SOUS, VOX = 1 / 48, 8, 30.
def corps(): return [(n + c, *v[:4], tuple(x + c for x in v[4])) for n, v in CORPS.items() for c in (('_d', '_g') if n + '_d' in M.MOD else ('',))]
def famille(n): F = {n}; [F.add(m) for _ in range(6) for m, v in M.MOD.items() if v[1] in F]; return F
def pivot_monde(W, n, i, t):
    """Repère monde du pivot, avant sa propre rotation : (matrice, point, axe)."""
    os_, par, L, mir, _ = M.MOD[n]; B = W[os_] @ inv(M.F[os_]) @ (np.eye(4) if par is None else M.J(par, t, W)); q = M._t(n, t); s = -1. if mir else 1.; S = np.diag([1., s, 1., 1.])
    for l in L[:i]: m = l.m(q); B = B @ (S @ m @ S if mir else m)
    l = L[i]; a = {'x': A([1., 0, 0]), 'y': A([0, 1., 0]), 'z': A([0, 0, 1.])}[l.axe]; p = l.p * [1, s, 1]; a = a * [1, s, 1] * s      # réflexion : l'axe est un pseudo-vecteur
    return (B @ np.r_[p, 1])[:3], B[:3, :3] @ a
def tourne(P, p, a, d): d = np.radians(d); v = P - p; return p + v * np.cos(d) + np.cross(a, v) * np.sin(d) + np.outer(v @ a, a) * (1 - np.cos(d))
def nuage(dossier, R, pas):
    """Points répartis sur les surfaces, par groupe, au repos (three.js, m)."""
    B = open(dossier + '/robot.bin', 'rb').read(); ix = {g['nom']: i for i, g in enumerate(R.G)}; V = []; G = []; r = np.random.RandomState(3)
    for o in R.T['objets']:
        if o['g'].startswith('~') or 'verin' in R.G[ix[o['g']]]: continue
        v = np.frombuffer(B, np.float32, o['n'] * 3, o['p']).reshape(-1, 3); f = np.frombuffer(B, np.uint32, o['i'], o['f']).reshape(-1, 3); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; s = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; n = int(s.sum() / pas ** 2) + 1; i = r.choice(len(f), n, p=s / s.sum()); u = r.rand(n, 2); k = u.sum(1) > 1; u[k] = 1 - u[k]; V.append(a[i] + (b - a)[i] * u[:, :1] + (c - a)[i] * u[:, 1:]); G.append(np.full(n, ix[o['g']]))
    return np.concatenate(V), np.concatenate(G)
def monde(E, V, G): m = E[G, :12].reshape(-1, 3, 4); w = np.einsum('nij,nj->ni', m[:, :, :3], V) + m[:, :, 3]; return np.c_[w[:, 0], -w[:, 2], w[:, 1]] * 1000.
cle_ = lambda P: ((np.floor(P / VOX).astype(np.int64) + 4096) * A([1 << 26, 1 << 13, 1])).sum(1)
def contacts(R, V, G, C, dt=.1):
    """Coût de contact (nombre de points gênés) par corps, instant et écart ; puis chemin le moins gênant, continu et le plus proche de la commande."""
    ong = [g['os'] for g in R.G]; os_g = {n: np.isin(np.arange(len(ong)), [i for i, o in enumerate(ong) if o in famille(n) | {x for l in S_ for x in famille(l)}]) for n, *_, S_ in C}; T = np.arange(0, X.DUREE + 1e-6, dt); O = {}; K = {}
    for n, i, f, z, deb, sol in C:
        if not deb: continue
        exc = os_g[n].copy(); par = M.MOD[n][1]; proche = {par, *(m for m, v in M.MOD.items() if v[0] == M.MOD[n][0] and v[1] == par and m.rsplit('_', 2)[0].startswith(n[:-2])), n[:-2] + '_platine' + n[-2:]}; exc |= np.isin(np.arange(len(ong)), [k for k, o in enumerate(ong) if o in proche]); mien = np.flatnonzero(os_g[n][G]); mien = mien[::max(1, len(mien) // 420)]; O[n] = (mien, ~exc[G], np.arange(-deb, deb + 1, 5.)); K[n] = np.zeros((len(T), len(O[n][2])))
    for k, s in enumerate(T):
        t = s / X.DUREE; W = X.corps(t); P = monde(R.evaluer(W, t), V, G); c = cle_(P); o = np.argsort(c); c = c[o]
        for n, i, *_ in C:
            if n not in O: continue
            m, ok, q = O[n]; h = c[ok[o]]; p, a = pivot_monde(W, n, i, M.ancien(s))
            for j, d in enumerate(q): x = cle_(tourne(P[m], p, a, d)); l = np.searchsorted(h, x); K[n][k, j] = (h[np.minimum(l, len(h) - 1)] == x).sum()
    R_ = {}
    for n, i, f, z, deb, sol in C:
        if n not in O: R_[n] = np.zeros(len(T)); continue
        q = O[n][2]; a, b = instants(n, i); c = K[n] * .14 + np.abs(q) * .09; c[(T <= a) | (T >= b), :] += np.where(q == 0, 0, 1e6); sg = sens(n, i)
        for e, (x, y) in zip(sg, ((a, a + .15), (b - .15, b))): c[(T > x) & (T < y)] += np.where(q * e < 0, 1e3, 0)
        saut = np.abs(q[:, None] - q[None]); saut = np.where(saut > 10, 1e5, saut * .10); B = c[0].copy(); P_ = []
        for k in range(1, len(T)): w = B[None] + saut; j = w.argmin(1); P_.append(j); B = w[np.arange(len(q)), j] + c[k]
        j = int(B.argmin()); ch = [j]
        for l in P_[::-1]: j = int(l[j]); ch.append(j)
        ch = ch[::-1]; R_[n] = q[ch]; av, ap = K[n][:, len(q) // 2].sum(), K[n][np.arange(len(T)), ch].sum()
        if np.abs(R_[n]).max() > 0: print(f'{n:20} écart {R_[n].min():4.0f} {R_[n].max():4.0f}°   points gênés {av:6.0f} -> {ap:6.0f}')
    return T, R_
def _sec(m): from scipy.optimize import brentq; return 0. if m <= 0 else X.DUREE if m >= 1 else brentq(lambda s: M.ancien(s) - m, 0, X.DUREE)
def instants(n, i):
    k = M.MOD[n][2][i].K; d = M.MOD[n][4]; f = lambda v: _sec(brent(lambda m: M._t(n, m) - v)); j = next(m for m, (u, v) in enumerate(zip(k, k[1:])) if abs(v[1] - u[1]) > .5); return f(k[j][0]), f(k[-1][0])
def brent(f): from scipy.optimize import brentq; return 0. if f(0.) >= 0 else 1. if f(1.) <= 0 else brentq(f, 0, 1)
def sens(n, i): l = M.MOD[n][2][i]; y = [M.cle(t, l.K) for t in np.linspace(l.K[0][0], l.K[-1][0], 60)]; g = lambda v: next((np.sign(x) for x in v if abs(x) > .5), 0.); return g([x - y[0] for x in y]), g([x - y[-1] for x in y[::-1]])
def inertie(R, V, G, C, T, cible):
    """Ressort amorti par charnière, secoué par l'accélération de son centre de masse ; butées à l'ouverture et à la fermeture."""
    n_ = int(round(X.DUREE / PAS)) + 1; S = np.arange(n_) * PAS; ong = A([g['os'] for g in R.G]); I = {n: (lambda j: j[::max(1, len(j) // 300)])(np.flatnonzero(np.isin(ong[G], list(famille(n)) + list(sol)))) for n, *_, sol in C}; H = {n: [] for n in I}
    S2 = S[::2]
    for s in S2:
        t = min(s / X.DUREE, 1.); W = X.corps(t); E = R.evaluer(W, t)
        for n, i, *_ in C: p, a = pivot_monde(W, n, i, M.ancien(s)); H[n].append(np.r_[monde(E, V[I[n]], G[I[n]]).mean(0), p, a])
    from scipy.interpolate import CubicSpline; res = {}
    for n, i, f, z, deb, sol in C:
        h = CubicSpline(S2, A(H[n]))(np.minimum(S, S2[-1])); g, p, a = h[:, :3], h[:, 3:6], h[:, 6:]; r = g - p; r = r - a * (r * a).sum(1, keepdims=True); L2 = np.maximum((r ** 2).sum(1), 150. ** 2); from scipy.ndimage import gaussian_filter1d as flou
        ac = np.gradient(np.gradient(flou(g, 1.2, axis=0), PAS, axis=0), PAS, axis=0); ac = np.clip(ac, -30000, 30000); al = np.degrees(-(np.cross(r, ac) * a).sum(1) / (L2 * 1.33)) * 1.3; ci = flou(np.interp(S, T, cible[n]), 3.); a0, b0 = instants(n, i); sa, sb = sens(n, i); w0 = 2 * np.pi * f; x = v = 0.; Y = np.zeros(n_); h_ = PAS / SOUS
        for k in range(n_):
            s = S[k]; libre = s > a0; clos = s >= b0; w = w0 * (2.6 if clos else 1.); zz = z * (1.3 if clos else 1.); e = (sb if clos or s > b0 - .10 else sa if s < a0 + .08 else 0.)
            for _ in range(SOUS):
                if not libre: x = v = 0.; continue
                v += h_ * (-w * w * (x - ci[k]) - 2 * zz * w * v + al[k]); x += h_ * v
                if e and x * e < 0: x = 0.; v = -v * .42 if v * e < 0 else v      # butée : rebond
                if abs(x - ci[k]) > 16: x = ci[k] + np.sign(x - ci[k]) * 16; v *= .3
            Y[k] = x
        res[n] = Y * np.clip((X.DUREE - .03 - S) / .35, 0, 1)
        for m in sol: res[m] = res[n]
        print(f'{n:20} {a0:5.2f}-{b0:5.2f} s   jeu {res[n].min():6.1f} {res[n].max():6.1f}°')
    return n_, res
if __name__ == '__main__':
    M.SIM.clear(); R = an.ouvrir(sys.argv[1] + '/robot.json'); V, G = nuage(sys.argv[1], R, .030); C = corps(); print(len(C), 'corps articulés,', len(V), 'points'); ch = os.environ.get('CONTACTS'); T, ci = (lambda d: (d['T'], {k: d[k] for k in d.files}))(np.load(ch)) if ch and os.path.exists(ch) else contacts(R, V, G, C); ch and np.savez(ch, **{**ci, 'T': T}); n, res = inertie(R, V, G, C, T, ci)
    li = {c[0]: c[1] for c in C}; li.update({m: c[1] for c in C for m in c[5]}); json.dump(dict(pas=PAS, n=n, ecarts={k: [li[k], np.round(v * 20).astype(int).tolist()] for k, v in res.items() if np.abs(v).max() > .05}), open(os.path.join(D, 'simulation.json'), 'w'), separators=(',', ':')); print(os.path.getsize(os.path.join(D, 'simulation.json')) // 1024, 'Ko')
