"""Rig du robot : combine la pose du squelette et l'avancement de la transformation, et rend une matrice par groupe de pièces."""
import json, numpy as np
import squelette as Q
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
        T = json.load(open(js)); s.T = T; s.G = T['groupes']; s.V = {v['id']: v for v in T['verins']}; s.c = {}; s.r = {}
        for o in T['objets']:
            if o.get('c'): s.c.setdefault(o['g'], []).append((o['n'], A(o['c'], float)))
        for g in s.G: L = s.c.get(g['nom']); s.c[g['nom']] = sum(n * c for n, c in L) / sum(n for n, _ in L) if L else np.zeros(3)
    def squelette(s, pose):
        """Cinématique, puis épaulières : elles suivent 45 % du mouvement du bras."""
        p = dict(pose)
        for c in ('_d', '_g'):
            if 'epauliere' + c not in p: p['epauliere' + c] = matq(slerp(A([1., 0, 0, 0]), quat(euler(p['bras' + c]) if np.ndim(p.get('bras' + c, (0, 0, 0))) == 1 else A(p['bras' + c])), .42)) if 'bras' + c in p else np.eye(3)
        return Q.cinematique(p)
    def telescope(s, W, trans):
        """Os pendant le déploiement : chaque segment part du bout déjà sorti du précédent, réduit et vrillé autour de son pivot. Rien ne flotte."""
        N = {}
        for o, (p, c) in Q.OS.items():
            u = float(trans(dict(nom='os' + (o[-2:] if o[-2:] in ('_d', '_g') else ''), os=o))); l = lisse(u); e = .22 + .78 * l; b = o[:-2]; chaine = b in ('avbras', 'main', 'tibia', 'pied', 'orteil') or b.startswith(('doigt', 'pouce'))
            t = (N[p] @ np.r_[c, 1])[:3] if chaine else (W[o] @ np.r_[c, 1])[:3]; e = min(e, s._e[p]) if chaine else e; s._e[o] = e
            N[o] = mat(W[o][:3, :3] @ rz(-70 * (1 - l) * (-1 if o.endswith('_g') else 1)) * e, t) @ mat(None, -c)
        return N
    def evaluer(s, W, trans=None, voiture=np.eye(4), loc=None, sec=None):
        """W : os -> matrice ; trans : fonction (groupe) -> avancement 0..1 (None : robot complet) ; loc : mouvements propres dans la voiture
        (rotation des roues, assiette) ; sec : petits déplacements secondaires par groupe. Rend un tableau (groupes, 26)."""
        out = np.zeros((len(s.G), 26), np.float32); s._e = {}; N = W if trans is None else s.telescope(W, trans)
        for k, g in enumerate(s.G):
            n = g['nom']; W0 = W[g['os']]; u = 1. if trans is None else trans(g); ass = 1.; vis = 1.
            if 'os2' in g: s._ecrire(out[k], 0, N[g['os']]); s._ecrire(out[k], 12, N[g['os2']]); out[k, 24] = 1. if u > .55 else 0.; out[k, 25] = 1; continue
            if 'verin' in g: M = s._verin(N, *g['verin']); vis = 1. if u > .02 else 0.; M = M @ np.diag([.35 + .65 * u] * 3 + [1.]) if u < 1 else M
            elif g.get('neuf'): M = N[g['os']]; vis = 1. if u > .02 else 0.
            else: M, ass, vis = s._panneau(g, W0, u, voiture @ loc.get(n, loc['*']) if loc else voiture)
            if sec is not None and n in sec: M = sec[n] @ M
            s._ecrire(out[k], 0, M); out[k, 24] = vis; out[k, 25] = ass
        return out
    def _panneau(s, g, W0, u, V):
        """Trajet d'un panneau : déverrouillage (sort), arc vers l'os avec rotation, verrouillage."""
        K = A(g['K']).reshape(4, 4); B = W0 @ K; vis = 1.
        if g.get('cache') is not None and u >= g['cache'] and g['cache'] > 0: vis = 0.
        if u >= 1: return B, 1., vis
        if u <= 0: return V.copy(), 0., 1.
        c = s.c[g['nom']]; so = A(g.get('sort', (0, 0, 0)), float); ar = A(g.get('arc', (0, 0, 0)), float)
        a = lisse(rampe(u, 0, .28)); m = lisse(rampe(u, .12, .90)); cA = (V @ np.r_[c + so * a, 1])[:3]; cB = (B @ np.r_[c, 1])[:3]; n = 4 * m * (1 - m)
        nB = A(g.get('verrou', so), float) * .32 * (1 - lisse(rampe(u, .82, 1.))) * m; cB = cB + (B[:3, :3] @ nB); R = matq(slerp(quat(V[:3, :3]), quat(B[:3, :3]), m)); p = cA + (cB - cA) * m + V[:3, :3] @ ar * n; e = 1 + (g.get('ech', 1.) - 1) * lisse(rampe(u, .35 * (g.get('cache') or 0.), g.get('cache') or 1.)); M = mat(R * e, p - R @ c * e)
        return M, float(m), vis
    def _verin(s, W, id, bout):
        from kit import frame
        v = s.V[id]; pa, pb = A(v['pa'], float), A(v['pb'], float); a = (W[v['a']] @ np.r_[pa, 1])[:3]; b = (W[v['b']] @ np.r_[pb, 1])[:3]; d = b - a; L = np.linalg.norm(d); d0 = pb - pa; d0 /= np.linalg.norm(d0); d = d / max(L, 1e-6)
        R0 = W[v['b' if bout else 'a']][:3, :3]; R0 = R0 / np.cbrt(np.linalg.det(R0)); F = frame(-d0 if bout else d0); r = Q._vers(R0 @ (-d0 if bout else d0), -d if bout else d) @ R0 @ F; return mat(r, b if bout else a)
    def _ecrire(s, l, o, M): R = P3 @ M[:3, :3] @ P3.T; t = P3 @ M[:3, 3] / 1000; l[o:o + 12] = np.c_[R, t].ravel()
