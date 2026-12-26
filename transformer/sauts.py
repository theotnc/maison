"""sauts.py modele [début fin nombre] : cherche les à-coups, os par os puis pièce par pièce.

Un os ne doit jamais changer de vitesse d'un coup : au-delà de 0,5 m/s en 1/96 s, l'œil voit un saut. Pour les pièces, on compare trois images à 48 i/s (mm)."""
import sys, os, json; I = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [I, I + '/outils']
import numpy as np, animation as an, transfo as X, squelette as Q
D = sys.argv[1]; a, b = (float(x) for x in (sys.argv[2:4] if len(sys.argv) > 3 else (0, 15.5))); N = int(sys.argv[4]) if len(sys.argv) > 4 else 12; R = an.ouvrir(D + '/robot.json'); O = [o for o in Q.OS if not o.startswith(('doigt', 'pouce'))]
ss = np.arange(a, b, 1 / 96); C = [[400, 0, 0], [0, 400, 0], [0, 0, 400]]; V = np.array([[[(W[o] @ np.r_[Q.pivot(o) + d, 1])[:3] for d in C] for o in O] for W in (X.corps(s / X.DUREE) for s in ss)]); d = np.linalg.norm(np.diff(V, 2, axis=0), axis=3).max(2) * 96 / 1000; vu = []
for k in np.argsort(-d.max(1)):
    if any(abs(k - x) < 8 for x in vu): continue
    vu.append(k); i = d[k].argsort()[::-1][:4]; print(f'{ss[k + 1]:6.2f} s ', ' '.join(f'{O[j]} {d[k, j]:.2f} m/s' for j in i))
    if len(vu) >= N: break
G = [g['nom'] for g in R.T['groupes']]; B = np.memmap(D + '/robot.bin', np.uint8, 'r'); P = {}
for o in R.T['objets']: v = np.frombuffer(B[o['p']:o['p'] + o['n'] * 12].tobytes(), np.float32).reshape(-1, 3); P.setdefault(o['g'], []).append([v.min(0), v.max(0)])
L = np.zeros((len(G), 8, 4)); ok = np.array([g in P for g in G])
for i, g in enumerate(G):
    if g in P: v = np.array(P[g]).reshape(-1, 3); m = [v.min(0), v.max(0)]; L[i] = [[m[x][0], m[y][1], m[z][2], 1] for x in (0, 1) for y in (0, 1) for z in (0, 1)]
ss = np.arange(a, b, 1 / 48); V = np.array([np.einsum('gij,gkj->gki', np.asarray(R.evaluer(X.corps(s / X.DUREE), min(s / X.DUREE, 1.))).reshape(len(G), -1)[:, :12].reshape(-1, 3, 4), L) for s in ss]) * 1000; d = np.linalg.norm(np.diff(V, 2, axis=0), axis=3).max(2) * ok
for i in d.max(0).argsort()[::-1][:N]: print(f'{G[i]:32} {d[:, i].max():5.0f} mm à {ss[d[:, i].argmax() + 1]:.2f} s')
