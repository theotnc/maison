"""Occlusion ambiante par lancer de rayons (Embree) : part de ciel vue par chaque sommet, voiture montée puis pièce seule."""
import numpy as np, os
from concurrent.futures import ProcessPoolExecutor
SC, ARG = {}, {}
VITRES = ('verre', 'verre_teinte', 'verre_optique', 'ampoule')
def dirs(n, g=0):
    """Directions pondérées en cosinus (suite de Fibonacci) autour de +Z."""
    i = np.arange(n) + .5; r = np.sqrt(i / n); a = i * 2.39996323 + g; return np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)].astype(np.float32)
def scene(V, F):
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    s = rs.EmbreeScene(); TriangleMesh(s, V.astype(np.float32), F.astype(np.int32)); return s
def base(N):
    s = np.where(N[:, 2] >= 0, 1., -1.); a = -1 / (s + N[:, 2]); b = N[:, 0] * N[:, 1] * a
    return np.c_[1 + s * N[:, 0] ** 2 * a, s * b, -s * N[:, 0]].astype(np.float32), np.c_[b, s + N[:, 1] ** 2 * a, -N[:, 1]].astype(np.float32)
def sol(x, y):
    """Clarté du sol en (x, y) d'après la carte déjà calculée."""
    M = ARG.get('sol')
    if M is None: return np.ones(len(x), np.float32)
    x0, y0, x1, y1 = ARG['cadre']; h, w = M.shape; i = np.clip((x - x0) / (x1 - x0) * w, 0, w - 1).astype(int); j = np.clip((y1 - y) / (y1 - y0) * h, 0, h - 1).astype(int); ok = (x > x0) & (x < x1) & (y > y0) & (y < y1); return np.where(ok, M[j, i], 1).astype(np.float32)
def calcul(sc, V, N, n, far=None, z0=None, eps=.25, rebond=.1):
    """Moyenne des visibilités ; far : portée en mm ; z0 : altitude du sol, dont la clarté est lue dans la carte."""
    D = dirs(n); U, W = base(N); out = np.zeros(len(V), np.float32); O = (V + N * eps).astype(np.float32); nf = N.astype(np.float32); B = max(1, 1500000 // n)
    for i in range(0, len(V), B):
        u, w, q, o = U[i:i + B], W[i:i + B], nf[i:i + B], O[i:i + B]; k = len(o); d = (u[:, None] * D[None, :, 0:1] + w[:, None] * D[None, :, 1:2] + q[:, None] * D[None, :, 2:3]).reshape(-1, 3); oo = np.repeat(o, n, 0)
        if far: h = sc.run(oo, d, np.full(len(d), far, np.float32), query='DISTANCE'); v = np.clip(h / far, 0, 1) ** .7
        else:
            t = sc.run(oo, d, query='OCCLUDED'); v = np.where(np.asarray(t) < 0, 1., rebond).astype(np.float32)
            if z0 is not None: b = (v == 1) & (d[:, 2] < -.02); tt = (z0 - oo[b, 2]) / d[b, 2]; v[b] = sol(oo[b, 0] + d[b, 0] * tt, oo[b, 1] + d[b, 1] * tt)
        out[i:i + B] = v.reshape(k, n).mean(1)
    return out
def _un(a):
    k, V, N, F, n = a; S = scene(V, F); seul = calcul(S, V, N, 32, far=140.); return k, calcul(SC['tout'], V, N, n, z0=0.), seul
def cuire(P, n=int(os.environ.get('AO', 112)), cadre=(-4400, -4000, 7000, 4000), px=25):
    """P : liste (clé, V, N, F, vitrée ?, occulte ?). Rend {clé: (montée, seule)} en octets, et la carte du sol."""
    Q = [p for p in P if p[5]]; o = 0; VV, FF = [], []
    for _, V, N, F, *_r in Q: VV.append(V); FF.append(F + o); o += len(V)
    SC['tout'] = scene(np.vstack(VV), np.vstack(FF)); x0, y0, x1, y1 = cadre; w, h = (x1 - x0) // px, (y1 - y0) // px
    X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * px, y1 - (np.arange(h) + .5) * px); G = np.c_[X.ravel(), Y.ravel(), np.full(w * h, .5)]; g = calcul(SC['tout'], G, np.tile([0., 0, 1], (len(G), 1)), 400, rebond=0).reshape(h, w); ARG.update(sol=g, cadre=cadre)
    T = [(p[0], p[1], p[2], p[3], n) for p in P]; T.sort(key=lambda t: -len(t[1])); R = {}
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for k, a, b in ex.map(_un, T, chunksize=4): R[k] = (np.round(np.clip(a, 0, 1) * 63).astype(np.uint8), np.round(np.clip(b, 0, 1) * 63).astype(np.uint8))
    return R, g
