"""Rig du robot : combine la pose du squelette et l'avancement de la transformation, et rend une matrice par groupe de pièces."""
import json, numpy as np
import squelette as Q, mecanisme as M
from squelette import mat, autour, euler, rx, ry, rz
A = np.asarray; P3 = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]])
def quat(R):
    """Matrice 3x3 -> quaternion (w, x, y, z)."""
    K = A([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0], [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]) / 3; w, v = np.linalg.eigh(K); q = v[[3, 0, 1, 2], -1]; return q if q[0] >= 0 else -q
def matq(q):
    w, x, y, z = q / np.linalg.norm(q); return A([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def slerp(a, b, u, long=False):
    d = a @ b
    if (d < 0) != long: b, d = -b, -d
    d = np.clip(d, -1, 1); th = np.arccos(d)
    if th < 1e-4: return a + (b - a) * u
    return (np.sin((1 - u) * th) * a + np.sin(u * th) * b) / np.sin(th)
def lisse(x): x = np.clip(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10)
def rampe(t, a, b): return np.clip((t - a) / max(b - a, 1e-6), 0, 1)
class Rig:
    def __init__(s, js):
        T = json.load(open(js)); s.T = T; s.G = T['groupes']; s.V = {v['id']: v for v in T['verins']}; s.c = {}; s.r = {}; s.tolerie = {o['g'] for o in T['objets'] if o['m'] in ('peinture', 'peinture_int')} - {g['nom'] for g in T['groupes'] if g.get('neuf')}
        for o in T['objets']:
            if o.get('c'): s.c.setdefault(o['g'], []).append((o['n'], A(o['c'], float)))
        for g in s.G: L = s.c.get(g['nom']); s.c[g['nom']] = sum(n * c for n, c in L) / sum(n for n, _ in L) if L else np.zeros(3)
    def squelette(s, pose):
        """Cinématique, puis épaulières : elles suivent 45 % du mouvement du bras."""
        p = dict(pose)
        for c in ('_d', '_g'):
            if 'epauliere' + c not in p: p['epauliere' + c] = matq(slerp(A([1., 0, 0, 0]), quat(euler(p['bras' + c]) if np.ndim(p.get('bras' + c, (0, 0, 0))) == 1 else A(p['bras' + c])), .42)) if 'bras' + c in p else np.eye(3)
        return Q.cinematique(p)
    def evaluer(s, W, t=None, X=None, sec=None):
        """W : os -> matrice ; t : avancement 0..1 de la transformation (None : robot) ; X : mouvements propres par groupe, dans le repère de la voiture (roues) ;
        sec : petits déplacements secondaires par groupe. Toute pièce est rigide et montée sur un os ou sur un module. Rend un tableau (groupes, 26)."""
        out = np.zeros((len(s.G), 26), np.float32); N = {**W, **M.modules(W, 1. if t is None else t)}
        for k, g in enumerate(s.G):
            n = g['nom']; out[k, 24:] = 1.; out[k, 25] = 1. if t is None or n not in s.tolerie else min(max((t - .62) / .2, 0.), 1.)      # ombre de la tôle : celle de la voiture, puis celle du robot
            if 'os2' in g: s._ecrire(out[k], 0, N[g['os']]); s._ecrire(out[k], 12, N[g['os2']]); continue
            if 'verin' in g: m = s._verin(N, *g['verin'])
            elif g.get('neuf'): m = N[g['os']]
            else: m = N[g['os']] @ A(g['K']).reshape(4, 4); m = m if X is None or n not in X else m @ X[n]
            if sec is not None and n in sec: m = sec[n] @ m
            s._ecrire(out[k], 0, m)
        return out
    def _verin(s, W, id, bout):
        from kit import frame
        v = s.V[id]; n = v.get('n'); pa, pb = A(v['pa'], float), A(v['pb'], float); a = (W[v['a']] @ np.r_[pa, 1])[:3]; b = (W[v['b']] @ np.r_[pb, 1])[:3]; d = b - a; L = np.linalg.norm(d)
        if n: a = a + d * bout * max(L - v['l'], 0.) / ((n - 1) * max(L, 1e-6)); bout = 0      # colonne télescopique : n fourreaux de longueur l
        d0 = pb - pa; d0 /= np.linalg.norm(d0); d = d / max(L, 1e-6)
        R0 = W[v['b' if bout else 'a']][:3, :3]; R0 = R0 / np.cbrt(np.linalg.det(R0)); F = frame(-d0 if bout else d0); r = Q._vers(R0 @ (-d0 if bout else d0), -d if bout else d) @ R0 @ F; return mat(r, b if bout else a)
    def _ecrire(s, l, o, M): R = P3 @ M[:3, :3] @ P3.T; t = P3 @ M[:3, 3] / 1000; l[o:o + 12] = np.c_[R, t].ravel()
