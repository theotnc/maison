"""Contrôles numériques du robot et de sa transformation, sur le modèle allégé : encombrements, pièces qui dépassent de la voiture, sol, rigidité et continuité des liaisons.
   python3 controles.py <dossier du modèle> encombrement|voiture|peau|mouvement"""
import sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/outils']
import squelette as Q, mecanisme as M
from rig import Rig
A = np.asarray
class Modele:
    def __init__(s, d):
        s.r = Rig(d + '/robot.json'); s.B = open(d + '/robot.bin', 'rb').read(); s.nom = [g['nom'] for g in s.r.G]; s.k = {n: i for i, n in enumerate(s.nom)}; s.V = {}
        for o in s.r.T['objets']: s.V.setdefault(o['g'], []).append(np.frombuffer(s.B, np.float32, o['n'] * 3, o['p']).reshape(-1, 3))
        s.V = {k: np.concatenate(v).astype(float) for k, v in s.V.items()}; s.F = {}
        for o in s.r.T['objets']: L = s.F.setdefault(o['g'], []); d = sum(n for n, _ in L); L.append((o['n'], np.frombuffer(s.B, np.uint32, o['i'], o['f']).reshape(-1, 3) + d))
        s.F = {k: np.concatenate([f for _, f in v]) for k, v in s.F.items()}; s.G = {g['nom']: g for g in s.r.G}; s.neuf = [n for n in s.V if s.G[n].get('neuf')]; s.tole = [n for n in s.V if not s.G[n].get('neuf')]
    def monde(s, W, t=None, noms=None, **k):
        """nom -> sommets dans le monde, en mm, repère de la voiture."""
        T = s.r.evaluer(W, t, **k); R = {}
        for n in noms or s.V:
            if n.startswith('~'): continue
            m = T[s.k[n]][:12].reshape(3, 4).astype(float); P = s.V[n] @ m[:, :3].T + m[:, 3]; R[n] = np.c_[P[:, 0], -P[:, 2], P[:, 1]] * 1000
        return R
def encombrement(m):
    P = m.monde(Q.cinematique({}), None)
    for n in m.tole + m.neuf:
        if n in P and not n.endswith('_g'): a, b = P[n].min(0), P[n].max(0); print(f"{n:20} {m.G[n]['os']:14} x {a[0]:6.0f} {b[0]:6.0f}  y {a[1]:6.0f} {b[1]:6.0f}  z {a[2]:6.0f} {b[2]:6.0f}")
def semer(V, F, pas=9.):
    """Points répartis sur les triangles, un par case de pas mm environ."""
    P = V[F]; L = np.sqrt(np.maximum(np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 0], axis=1)) ** 2); n = np.clip(np.ceil(L / pas), 1, 60).astype(int); R = [V]
    for k in np.unique(n):
        Q_ = P[n == k]; u, v = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k); g = u + v <= 1.0001; u, v = u[g], v[g]; R.append((Q_[:, None, 0] * (1 - u - v)[None, :, None] + Q_[:, None, 1] * u[None, :, None] + Q_[:, None, 2] * v[None, :, None]).reshape(-1, 3))
    return np.concatenate(R)
def carte(P, d, pas=12.):
    """Profondeur maximale de la peau vue dans la direction d (axe signé), par case."""
    a = abs(d) - 1; u, v = [i for i in range(3) if i != a]; h = P[:, a] * np.sign(d); i = np.floor((P[:, u] + 6000) / pas).astype(int), np.floor((P[:, v] + 6000) / pas).astype(int); C = np.full((1000, 1000), -1e9); np.maximum.at(C, i, h); B = C.copy()
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)): B = np.where(C < -1e8, np.maximum(B, np.roll(C, (x, y), (0, 1))), B)
    return B, a, u, v, pas
def voiture(m, seuil=6.):
    """À t = 0, aucune pièce du robot ne doit dépasser de la voiture (dessus, flancs, avant, arrière) ni toucher le sol."""
    import transfo as X, animation; animation.R0 = m.r; P = m.monde(X.corps(0.), 0.); S = np.concatenate([semer(P[n], m.F[n]) for n in m.tole if n not in ('ventre', 'boite', 'differentiel')]); D = {d: carte(S, d) for d in (3, 2, -2, 1, -1)}; bon = True
    for n in m.neuf:
        if n not in P: continue
        Q_ = P[n]; pire = (0, '')
        for d, (C, a, u, v, pas) in D.items():
            h = Q_[:, a] * np.sign(d) - C[np.floor((Q_[:, u] + 6000) / pas).astype(int).clip(0, 999), np.floor((Q_[:, v] + 6000) / pas).astype(int).clip(0, 999)]; h = np.where(h > 1e8, 999, h)
            if abs(d) != 3:      # par les passages de roue et sous les pare-chocs le regard passe : seul compte ce qui est juste devant la peau, ou plus haut que la voiture
                j = np.floor((Q_[:, u] + 6000) / pas).astype(int).clip(0, 999); haut = np.where(C > -1e8, np.arange(1000), -1).max(1)[j] * pas - 6000 + pas; h = np.where(Q_[:, 2] > haut + 4, Q_[:, 2] - haut, np.where(h > 200, 0, h)); h = np.where((Q_[:, 2] < 520) | ((a == 1) & (np.minimum(np.abs(Q_[:, 0]), np.abs(Q_[:, 0] - 2576)) < 440) & (Q_[:, 2] < 850)) | ((a == 0) & (Q_[:, 0] > -540) & (Q_[:, 0] < 3330)), 0, h)
            k = h.argmax()
            if h[k] > pire[0]: pire = (h[k], '?+-'[int(np.sign(d))] + 'xyz'[a], Q_[k].round())
        if pire[0] > seuil or Q_[:, 2].min() < 130: bon = False; print(f"{n:20} dépasse {pire[0]:4.0f} mm {pire[1]} en {pire[2] if len(pire) > 2 else ''}  sol {Q_[:, 2].min():4.0f}")
    print('voiture propre' if bon else 'à reprendre')
def peau(m, pas=4., seuil=.6):
    """Voiture repliée : organe qui affleure à travers une tôle, même de 1 mm. Carte fine de la peau extérieure, points des organes semés tous les 4 mm."""
    import transfo as X, animation; animation.R0 = m.r; P = m.monde(X.corps(0.), 0.); hors = ('ventre', 'boite', 'differentiel', 'roue_av_d', 'roue_av_g', 'roue_ar_d', 'roue_ar_g', 'antenne'); S = np.concatenate([semer(P[n], m.F[n], pas) for n in m.tole if n not in hors]); bon = True; N = 1600
    ix = lambda v: np.floor((v + 900) / pas).astype(int).clip(0, N - 1); carte_ = {}
    for d in (3, 2, -2, 1, -1):
        a = abs(d) - 1; u, v = [i for i in range(3) if i != a]; C = np.full((N, N), -1e9); np.maximum.at(C, (ix(S[:, u] + (1200 if u == 1 else 0)), ix(S[:, v] + (1200 if v == 1 else 0))), S[:, a] * np.sign(d)); B = C.copy()
        for x in (-1, 0, 1):
            for y in (-1, 0, 1): B = np.maximum(B, np.roll(C, (x, y), (0, 1)))
        carte_[d] = B, a, u, v
    for n in m.neuf:
        if n not in P: continue
        q = semer(P[n], m.F[n], pas); pire = (0, None, '')
        for d, (B, a, u, v) in carte_.items():
            h = q[:, a] * np.sign(d) - B[ix(q[:, u] + (1200 if u == 1 else 0)), ix(q[:, v] + (1200 if v == 1 else 0))]; dehors = {1: np.abs(q[:, 1]) > 780, 2: q[:, 2] > 880, 0: ((q[:, 0] < -430) | (q[:, 0] > 3250)) & (q[:, 2] > 480)}[a]; h = np.where((h < 12) & dehors, h, -1); k = h.argmax()      # au-delà de 12 mm, le regard passe par une ouverture
            if h[k] > pire[0]: pire = (h[k], q[k].round(), '?+-'[int(np.sign(d))] + 'xyz'[a])
        if pire[0] > seuil: bon = False; print(f"{n:20} affleure de {pire[0]:4.1f} mm vers {pire[2]} en {pire[1]}")
    print('peau nette' if bon else 'à reprendre')
def mouvement(m, n=113):
    """Toute la transformation : rien sous le sol, pièces rigides, pas de saut, pieds et mains posés qui ne glissent pas."""
    import transfo as X, animation; animation.R0 = m.r; R = np.random.default_rng(1); s = {k: v[R.choice(len(v), min(len(v), 260), False)] for k, v in m.V.items()}; ext = {k: np.concatenate([v[v[:, i].argsort()[[0, -1]]] for i in range(3)]) for k, v in m.V.items()}; Vx = {k: np.concatenate([s[k], ext[k]]) for k in s}
    K = [k for k in Vx if not k.startswith('~')]; bas = {}; saut = {}; det = 0; av = av2 = None; pied = {c: [] for c in ('pied_d', 'pied_g', 'main_d', 'main_g')}
    for i in range(n):
        t = i / (n - 1); W = X.corps(t); T = m.r.evaluer(W, t); P = {}
        for k in K:
            M_ = T[m.k[k]][:12].reshape(3, 4).astype(float); det = max(det, abs(np.linalg.det(M_[:, :3]) - 1)); p = (Vx[k] @ M_[:, :3].T + M_[:, 3]) * 1000; P[k] = p; b = p[:, 1].min()
            if b < bas.get(k, (0, 0))[0]: bas[k] = (b, t)
            if av2 is not None:
                a = np.linalg.norm(p - 2 * av[k] + av2[k], axis=1).max()
                if a > saut.get(k, (0, 0))[0]: saut[k] = (a, t)
        av2, av = av, P
        for c in pied: pied[c].append((W[c] @ np.r_[Q.pivot(c), 1])[:3])
    print('rigidité : écart de volume maximal', f'{det:.1e}'); print('sous le sol :', [(k, round(b), round(t, 2)) for k, (b, t) in sorted(bas.items(), key=lambda x: x[1][0])[:14] if b < -12] or 'rien')
    print('à-coups (mm par image au carré, 20 im/s) :', [(k, round(a), round(t, 2)) for k, (a, t) in sorted(saut.items(), key=lambda x: -x[1][0])[:8]])
    for c, l in pied.items():
        l = np.array(l); z = l[:, 2]; pose = np.abs(np.diff(z)) < .6; pose &= z[1:] < (480 if c.startswith('main') else Q.pivot('pied_d')[2] - Q.SOL + 4); g = np.linalg.norm(np.diff(l[:, :2], axis=0), axis=1)[pose]; print(c, 'posé', int(pose.sum()), 'images, glissement maximal', round(float(g.max()), 1) if len(g) else '-', 'mm par image')
if __name__ == '__main__': globals()[sys.argv[2]](Modele(sys.argv[1]))
