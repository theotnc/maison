"""Pose chaque tête de vis sur la surface qu'elle serre.
Sur un anneau autour de l'axe, on cherche une surface tournée vers la tête : d'abord sur la pièce tenue, sinon sur ses voisines.
S'il n'y a rien sous la vis, on la décale latéralement jusqu'à trouver la pièce (40 mm au plus)."""
import numpy as np
ANG = np.radians(np.arange(6) * 60 + 15)
def _mesh(P, id):
    p = P[id]
    if p.get('ref'):
        V, F = _mesh(P, p['ref'][0]); V = V * [1, p['ref'][1], 1] + np.asarray(p['ref'][2], float)
        return V, (F[:, ::-1] if p['ref'][1] < 0 else F)
    if '_vf' not in p:
        vs, fs, n = [], [], 0
        for _, v, _, f in p['fini']: vs.append(v); fs.append(f + n); n += len(v)
        p['_vf'] = np.concatenate(vs).astype(float), np.concatenate(fs)
    return p['_vf']
def _coupes(T, uv):
    """Altitudes et sens des triangles T (n,3,3) (axe = z local) au-dessus des points uv (k,2) : liste de (k, z)."""
    lo, hi = T[:, :, :2].min(1), T[:, :, :2].max(1); g = ((lo <= uv.max(0)) & (hi >= uv.min(0))).all(1); T = T[g]
    if not len(T): return np.empty(0, int), np.empty(0)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); n = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = d > .45 * n; a, b, c, d = a[k], b[k], c[k], d[k]      # faces tournées vers la tête
    if not len(a): return np.empty(0, int), np.empty(0)
    px, py = uv[:, None, 0], uv[:, None, 1]
    v = ((px - a[:, 0]) * (c[:, 1] - a[:, 1]) - (py - a[:, 1]) * (c[:, 0] - a[:, 0])) / d; w = ((b[:, 0] - a[:, 0]) * (py - a[:, 1]) - (b[:, 1] - a[:, 1]) * (px - a[:, 0])) / d
    q, t = np.nonzero((v >= -1e-9) & (w >= -1e-9) & (v + w <= 1 + 1e-9)); return q, a[t, 2] + v[q, t] * (b[t, 2] - a[t, 2]) + w[q, t] * (c[t, 2] - a[t, 2])
def _siege(T, uv0, r, bas, haut, mini=3):
    q, z = _coupes(T, uv0 + r * np.c_[np.cos(ANG), np.sin(ANG)]); k = (z >= bas) & (z <= haut); q, z = q[k], z[k]
    if not len(z): return None
    best = None
    for c in z:
        s = np.abs(z - c) < max(1.2, r * .25); n = len(np.unique(q[s]))
        if n >= mini:
            m = float(np.median(z[s])); e = abs(m) - n * .8
            if best is None or e < best[0]: best = (e, m)
    return best and best[1]
def asseoir(PARTS, BOLTS):
    BB = {}; st = dict(posees=0, decalees=0, sans=0); restes = {}
    def bb(id):
        if id not in BB: V, _ = _mesh(PARTS, id); BB[id] = V.min(0), V.max(0)
        return BB[id]
    for b in BOLTS:
        if b['k'] == 'ring': continue
        o, a = np.array(b['o'], float), np.array(b['a'], float); u = np.cross(a, [0, 0, 1.] if abs(a[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); R = np.array([u, np.cross(a, u), a]); r = max(2.2, .82 * b['d']); L = b['L']
        def tris(id): V, F = _mesh(PARTS, id); return ((V - o) @ R.T)[F]
        own = tris(b['p']); z = _siege(own, np.zeros(2), r, -min(L * .8 + 6, 60), 30); d = np.zeros(2)
        if z is None:
            cf = PARTS[b['p']]['cfg']; lo, hi = o - 30, o + 30; vois = [i for i, p in PARTS.items() if i != b['p'] and p['cfg'] in (None, cf) and (bb(i)[0] <= hi).all() and (bb(i)[1] >= lo).all()]
            zs = [q for q in (_siege(tris(i), np.zeros(2), r, -min(L, 26), 12) for i in vois) if q is not None]
            if zs: z = min(zs, key=abs)
            else:
                for rr, r_, mini in ((6, r, 3), (12, r, 3), (18, r, 3), (25, r, 3), (0, r * .6, 2), (8, r * .6, 2), (16, r * .6, 2), (26, r * .6, 2), (40, r, 3)):
                    c = []
                    for t in np.arange(12) * np.pi / 6:
                        e = rr * np.array([np.cos(t), np.sin(t)]); q = _siege(own, e, r_, -26, 26, mini)
                        if q is not None: c.append((abs(q), q, e))
                    if c: _, z, d = min(c, key=lambda x: x[0]); break
        if z is None: st['sans'] += 1; restes[(b['p'], b['n'][:36])] = restes.get((b['p'], b['n'][:36]), 0) + 1; continue
        if abs(z) < .6 and not d.any(): continue
        b['o'] = [round(float(x), 1) for x in o + d[0] * R[0] + d[1] * R[1] + z * a]; st['decalees' if d.any() else 'posees'] += 1
    print('vis :', st); return restes
