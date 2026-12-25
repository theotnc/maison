"""Noyau géométrique. Unités mm. X vers l'arrière depuis l'essieu avant, Y+ = droite du véhicule
(côté conducteur sur RHD), Z vers le haut depuis le sol. Un maillage = (V, F)."""
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, Point, LineString, box as sbox
from shapely.ops import unary_union
import shapely, shapely.affinity, triangle as tri_lib

A = np.asarray
def _f(v): return A(v, dtype=np.float64)

# ---------- assemblage / transformations ----------
def join(*ms):
    ms = [m for m in ms if m is not None and len(m[1])]
    if not ms: return (np.zeros((0, 3)), np.zeros((0, 3), int))
    V, F, o, N = [], [], 0, []
    for m in ms:
        v, f = m[0], m[1]; V.append(v); F.append(A(f) + o); o += len(v); N.append(m[2] if len(m) > 2 else np.full((len(v), 3), np.nan))
    r = (np.vstack(V), np.vstack(F)); return r + (np.vstack(N),) if any(len(m) > 2 for m in ms) else r
def move(m, x=0, y=0, z=0): return (m[0] + _f([x, y, z]), m[1], *m[2:])
def flip(m): return (m[0], m[1][:, ::-1], *[-n for n in m[2:]])
def mirror(m, ax=1):
    k = np.ones(3); k[ax] = -1; return (m[0] * k, m[1][:, ::-1], *[n * k for n in m[2:]])
def rotm(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    if isinstance(ax, str): ax = dict(x=[1, 0, 0], y=[0, 1, 0], z=[0, 0, 1])[ax]
    k = _f(ax) / np.linalg.norm(ax); K = A([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K
def rot(m, ax, deg, o=(0, 0, 0)):
    o = _f(o); R = rotm(ax, deg).T; return ((m[0] - o) @ R + o, m[1], *[n @ R for n in m[2:]])
def scale(m, sx, sy=None, sz=None):
    s = _f([sx, sx if sy is None else sy, sx if sz is None else sz]); v = m[0] * s
    return (v, m[1][:, ::-1] if np.prod(s) < 0 else m[1])
def frame(d, up=(0, 0, 1)):
    """Matrice dont la 3e colonne est d."""
    d = _f(d) / np.linalg.norm(d); u = _f(up)
    if abs(d @ u) > .95: u = _f([1, 0, 0])
    a = np.cross(u, d); a /= np.linalg.norm(a); b = np.cross(d, a)
    return np.stack([a, b, d], 1)
def place(m, o, d, up=(0, 0, 1)):
    """Amène l'axe Z local sur la direction d, origine en o."""
    R = frame(d, up).T; return (m[0] @ R + _f(o), m[1], *[n @ R for n in m[2:]])
def ax(m, a):
    """Local (u,v,w) -> axe a. Le polygone garde ses coordonnées naturelles : x:(y,z) y:(x,z) z:(x,y) ; le signe ne change que le sens de w."""
    v, f = m[:2]; u, q, w = v[:, 0], v[:, 1], v[:, 2]; s = -1 if a[0] == '-' else 1; k = a[-1]
    V = dict(x=(s * w, u, q), y=(u, s * w, q), z=(u, q, s * w))[k]; fl = (s < 0) != (k == 'y')
    return (np.stack(V, 1), f[:, ::-1] if fl else f)

# ---------- polylignes ----------
def fillet(pts, r, closed=False, seg=5, fix=0):
    """Arrondit les sommets d'une polyligne 2D/3D. r scalaire ou liste. fix : nombre de segments constant par congé (sections de loft)."""
    P = [_f(p) for p in pts]; n = len(P); out = []
    R = r if hasattr(r, '__len__') else [r] * n
    for i, p in enumerate(P):
        if (not closed and i in (0, n - 1)) or R[i] <= 0: out.append(p); continue
        a, b = P[i - 1], P[(i + 1) % n]; u, v = a - p, b - p; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-6 or lv < 1e-6: out += [p] * (fix + 1 if fix else 1); continue
        u, v = u / lu, v / lv; c = np.clip(u @ v, -1, 1); th = np.arccos(c)
        if th > np.pi - .02: out += [p] * (fix + 1 if fix else 1); continue
        t = min(R[i] / np.tan(th / 2), lu * .48, lv * .48); rr = t * np.tan(th / 2)
        bis = (u + v); bis /= np.linalg.norm(bis); cen = p + bis * rr / np.sin(th / 2)
        s, e = p + u * t - cen, p + v * t - cen; w = np.pi - th
        k = fix or max(2, int(np.ceil(seg * w / (np.pi / 2))))
        for j in range(k + 1):
            q = j / k; out.append(cen + (np.sin((1 - q) * w) * s + np.sin(q * w) * e) / max(np.sin(w), 1e-9))
    return A(out)
def smooth(pts, n=8, closed=False):
    """Catmull-Rom centripète."""
    P = _f(pts); m = len(P)
    if m < 3: return P
    if closed: Q = np.vstack([P[-1], P, P[0], P[1]])
    else: Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]
        t = [0]
        for a, b in ((p0, p1), (p1, p2), (p2, p3)): t.append(t[-1] + max(np.linalg.norm(b - a), 1e-6) ** .5)
        for s in np.linspace(t[1], t[2], n, endpoint=False):
            a1 = (t[1] - s) / (t[1] - t[0]) * p0 + (s - t[0]) / (t[1] - t[0]) * p1
            a2 = (t[2] - s) / (t[2] - t[1]) * p1 + (s - t[1]) / (t[2] - t[1]) * p2
            a3 = (t[3] - s) / (t[3] - t[2]) * p2 + (s - t[2]) / (t[3] - t[2]) * p3
            b1 = (t[2] - s) / (t[2] - t[0]) * a1 + (s - t[0]) / (t[2] - t[0]) * a2
            b2 = (t[3] - s) / (t[3] - t[1]) * a2 + (s - t[1]) / (t[3] - t[1]) * a3
            out.append((t[2] - s) / (t[2] - t[1]) * b1 + (s - t[1]) / (t[2] - t[1]) * b2)
    if not closed: out.append(P[-1])
    return A(out)
def interp(pts):
    """Fonction z=f(x) monotone par morceaux (PCHIP) à partir de points."""
    from scipy.interpolate import PchipInterpolator
    P = _f(sorted(pts)); g = PchipInterpolator(P[:, 0], P[:, 1], extrapolate=True)
    lo, hi = P[0, 0], P[-1, 0]; return lambda x: g(np.clip(x, lo, hi))

# ---------- formes 2D ----------
def circ(x, y, r, n=32):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); return Polygon(np.c_[x + r * np.cos(a), y + r * np.sin(a)])
def rect(x0, y0, x1, y1, r=0, seg=5):
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return Polygon(fillet(p, r, True, seg) if r else p)
def poly(pts, r=0, seg=5): return Polygon(fillet(pts, r, True, seg)) if (hasattr(r, '__len__') or r) else Polygon(pts)
def hull(*ps): return unary_union(ps).convex_hull
def union(*ps): return unary_union(ps)
def slot(x0, y0, x1, y1, r): return LineString([(x0, y0), (x1, y1)]).buffer(r, quad_segs=6)
def bolt_circle(r, n, a0=0): return [(r * np.cos(np.radians(a0) + 2 * np.pi * i / n), r * np.sin(np.radians(a0) + 2 * np.pi * i / n)) for i in range(n)]
def gear2d(r, n, h, frac=.5):
    a = np.linspace(0, 2 * np.pi, n * 4, endpoint=False); da = np.pi / n * .28
    pts = []
    for i in range(n):
        t = 2 * np.pi * i / n; w = np.pi / n
        for dt, rr in ((-w * .62, r - h), (-w * .32, r), (w * .32, r), (w * .62, r - h)): pts.append((rr * np.cos(t + dt), rr * np.sin(t + dt)))
    return Polygon(pts)

def _tri(pg, flags='pQ', extra=None):
    """Triangulation contrainte d'un polygone shapely -> (pts2d, faces)"""
    if isinstance(pg, MultiPolygon):
        V, F, o = [], [], 0
        for g in pg.geoms:
            v, f = _tri(g, flags); V.append(v); F.append(f + o); o += len(v)
        return np.vstack(V), np.vstack(F)
    pg = shapely.set_precision(pg, 1e-4)
    if isinstance(pg, MultiPolygon): return _tri(pg, flags, extra)
    rings = [pg.exterior] + list(pg.interiors); V, S, H, o = [], [], [], 0
    for i, r in enumerate(rings):
        c = A(r.coords)[:-1]; n = len(c); V.append(c); S.append(np.c_[np.arange(n), (np.arange(n) + 1) % n] + o); o += n
        if i: H.append(A(Polygon(r).representative_point().coords[0]))
    if extra is not None and len(extra): V.append(A(extra))
    d = dict(vertices=np.vstack(V), segments=np.vstack(S))
    if H: d['holes'] = A(H)
    t = tri_lib.triangulate(d, flags)
    v, f = t['vertices'], t['triangles']
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    e, g = b - a, c - a; neg = e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0] < 0; f = f.copy(); f[neg] = f[neg][:, ::-1]
    return v, f

# ---------- solides ----------
def _ring_strip(n, o0, o1, F):
    i = np.arange(n); j = (i + 1) % n
    F.append(np.c_[o0 + i, o0 + j, o1 + j]); F.append(np.c_[o0 + i, o1 + j, o1 + i])
def extrude(pg, h, bev=0, a='z', o=(0, 0, 0), bevb=None, simpl=.02):
    """Extrude un polygone (trous compris) de 0 à h suivant l'axe a, chanfreins haut/bas."""
    if not hasattr(pg, 'geom_type'): pg = Polygon(pg)
    if isinstance(pg, MultiPolygon): return join(*[extrude(g, h, bev, a, o, bevb) for g in pg.geoms])
    pg = shapely.geometry.polygon.orient(pg.simplify(simpl)); bevb = bev if bevb is None else bevb
    ms = []
    def inset(p, d):
        rings = []
        for k, r in enumerate([p.exterior] + list(p.interiors)):
            c = A(r.coords)[:-1]; n = len(c)
            e = np.roll(c, -1, 0) - c; e /= np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
            nl = np.c_[-e[:, 1], e[:, 0]]; m = nl + np.roll(nl, 1, 0); q = (m * m).sum(1)
            m = m * (2 / np.maximum(q, .6))[:, None]; rings.append(c + m * d)
        return rings
    base = [A(r.coords)[:-1] for r in [pg.exterior] + list(pg.interiors)]
    lev = []
    if bevb: lev.append((inset(pg, bevb), 0)); lev.append((base, bevb))
    else: lev.append((base, 0))
    if bev: lev.append((base, h - bev)); lev.append((inset(pg, bev), h))
    else: lev.append((base, h))
    V, F, off = [], [], 0; starts = []
    for rings, z in lev:
        s = []
        for r in rings: s.append(off); V.append(np.c_[r, np.full(len(r), z)]); off += len(r)
        starts.append(s)
    for k in range(len(lev) - 1):
        for q, r in enumerate(lev[k][0]): _ring_strip(len(r), starts[k][q], starts[k + 1][q], F)
    ms.append((np.vstack(V), np.vstack(F)))
    for (rings, z), up in ((lev[0], 0), (lev[-1], 1)):
        try:
            p = Polygon(rings[0], rings[1:]); v, f = _tri(p if p.is_valid else p.buffer(0))
        except Exception: v, f = _tri(pg)
        m = (np.c_[v, np.full(len(v), z)], f if up else f[:, ::-1]); ms.append(m)
    return move(ax(join(*ms), a), *o)
def box(x0, y0, z0, x1, y1, z1, r=1.5, bev=None):
    """Boîte à arêtes adoucies (extrusion en Z)."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0; r = min(r, dx * .45, dy * .45); bev = min(r * .7 if bev is None else bev, dz * .45, r * .7)
    return extrude(rect(x0, y0, x1, y1, r, 3), dz, bev, 'z', (0, 0, z0))
def cbox(c, d, r=1.5): return box(*(c[i] - d[i] / 2 for i in range(3)), *(c[i] + d[i] / 2 for i in range(3)), r)
TOL, MOULE = .055, (1., 1.)     # flèche admise sur les pièces rondes (mm) ; finesse des pièces moulées (maille, triangles)
def pas_rond(r, seg, tol=1.):
    """Nombre de facettes d'après le rayon et la flèche admise ; les formes volontairement polygonales (≤ 8) sont gardées."""
    if seg <= 8: return seg
    n = np.pi / np.arccos(np.clip(1 - TOL * tol / max(r, .3), 0, .99999)); return int(np.clip(np.ceil(n / 4) * 4, 12, 168))
def rev(prof, seg=40, a='z', o=(0, 0, 0), arc=360, closed=False):
    """Révolution d'un profil [(r,z)…] autour de l'axe. Profil orienté extérieur -> sens croissant de z = faces sortantes."""
    P = _f(prof); n = len(P); full = arc >= 360; seg = pas_rond(np.abs(P[:, 0]).max(), seg); seg = seg if full else max(4, int(np.ceil(seg * arc / 360))); k = seg if full else seg + 1
    t = np.radians(np.linspace(0, arc, k, endpoint=not full)); c, s = np.cos(t), np.sin(t)
    V = np.stack([np.outer(c, P[:, 0]), np.outer(s, P[:, 0]), np.tile(P[:, 1], (k, 1))], 2).reshape(-1, 3)
    F = []
    for i in range(seg):
        a0, a1 = i * n, ((i + 1) % k) * n; j = np.arange(n if closed else n - 1); jj = (j + 1) % n
        F.append(np.c_[a0 + j, a1 + j, a1 + jj]); F.append(np.c_[a0 + j, a1 + jj, a0 + jj])
    V, F = V, np.vstack(F); keep = np.ones(len(F), bool)
    p = V[F]; ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1); keep = ar > 1e-7
    return move(ax((V, F[keep]), a), *o)
def turn(prof, r=1, seg=40, a='z', o=(0, 0, 0)):
    """Pièce tournée pleine : profil (r,z) avec congés, fermé sur l'axe."""
    P = [_f(p) for p in prof]
    if P[0][0] > 0: P = [A([0, P[0][1]])] + P
    if P[-1][0] > 0: P = P + [A([0, P[-1][1]])]
    return rev(fillet(P, r, False, 3), seg, a, o)
def ring(prof, r=1, seg=40, a='z', o=(0, 0, 0)):
    """Pièce annulaire : profil (r,z) fermé."""
    P = fillet(prof, r, True, 3); ar = Polygon(P).exterior.is_ccw
    return rev(P if ar else P[::-1], seg, a, o, closed=True)
def cyl(p0, p1, r, r1=None, seg=24, bev=.8):
    p0, p1 = _f(p0), _f(p1); L = np.linalg.norm(p1 - p0); r1 = r if r1 is None else r1; b = min(bev, L * .4, r * .4, r1 * .4 if r1 else 9)
    pr = [(0, 0), (r - b, 0), (r, b), (r1, L - b), (r1 - b, L), (0, L)] if b > 0 else [(0, 0), (r, 0), (r1, L), (0, L)]
    return place(rev(pr, seg), p0, p1 - p0)
def pipe(p0, p1, r, ri, seg=28):
    p0, p1 = _f(p0), _f(p1); L = np.linalg.norm(p1 - p0); return place(ring([(ri, 0), (r, 0), (r, L), (ri, L)], .6, seg), p0, p1 - p0)
def sphere(c, r, seg=24):
    t = np.linspace(-np.pi / 2, np.pi / 2, seg // 2 + 1); return rev(np.c_[r * np.cos(t), r * np.sin(t)], seg, 'z', c)
def torus(c, R, r, a='z', seg=48, s2=12):
    s2 = pas_rond(r, s2, 1.5)
    t = np.linspace(0, 2 * np.pi, s2, endpoint=False); return rev(np.c_[R + r * np.cos(t), r * np.sin(t)], seg, a, c, closed=True)
def _frames(P, up=None):
    T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    n = np.cross(T[0], [0, 0, 1] if up is None else up)
    if np.linalg.norm(n) < .05: n = np.cross(T[0], [0, 1, 0])
    n /= np.linalg.norm(n); N = [n]
    for i in range(1, len(P)):
        v = N[-1] - T[i] * (N[-1] @ T[i]); N.append(v / max(np.linalg.norm(v), 1e-9))
    N = A(N); return T, N, np.cross(T, N)
def sweep(path, sec, closed_sec=True, cap=True, scales=None, up=None):
    """Balaye une section 2D (m,2) le long d'un chemin 3D."""
    P = _f(path); S = _f(sec); T, N, B = _frames(P, up); n, m = len(P), len(S)
    sc = np.ones(n) if scales is None else _f(scales)
    V = (P[:, None] + (S[None, :, :1] * N[:, None] + S[None, :, 1:] * B[:, None]) * sc[:, None, None]).reshape(-1, 3); F = []
    k = m if closed_sec else m - 1; j = np.arange(k); jj = (j + 1) % m
    for i in range(n - 1):
        a, b = i * m, (i + 1) * m; F.append(np.c_[a + j, a + jj, b + jj]); F.append(np.c_[a + j, b + jj, b + j])
    ms = [(V, np.vstack(F))]
    if cap and closed_sec:
        v, f = _tri(Polygon(S)); k = len(S)
        if len(v) == k:
            ms.append((V[:m], f[:, ::-1])); ms.append((V[-m:], f))
    return join(*ms)
def tube(pts, r, seg=14, bend=None, smo=0, cap=True, fs=5, scales=None, ri=None):
    P = _f(pts); seg = pas_rond(r, seg, 1.5)
    if bend: P = fillet(P, bend, False, max(fs, 8))
    if smo: P = smooth(P, smo)
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False); s = np.c_[r * np.cos(t), r * np.sin(t)]
    m = sweep(P, s, cap=cap and ri is None, scales=scales)
    if ri: 
        q = flip(sweep(P, s * ri / r, cap=False, scales=scales)); m = join(m, q)
        n = len(P)
        for e, fl in ((0, 0), ((n - 1) * seg, 1)):
            F = []; _ring_strip(seg, e, e + n * seg, F); f = np.vstack(F); m = join(m, (m[0], f if fl else f[:, ::-1]))
    return m
def spring(p0, p1, R, r, turns, seg=10, n=28, dead=.9, flat=True):
    """Ressort hélicoïdal, spires d'extrémité rapprochées."""
    p0, p1 = _f(p0), _f(p1); L = np.linalg.norm(p1 - p0); k = int(turns * n); t = np.linspace(0, turns, k + 1)
    z = np.interp(t, [0, dead, turns - dead, turns], [r, r + 2.2 * r * dead, L - r - 2.2 * r * dead, L - r]) if dead else r + (L - 2 * r) * t / turns
    a = 2 * np.pi * t; P = np.c_[R * np.cos(a), R * np.sin(a), z]; return place(tube(P, r, seg), p0, p1 - p0)
def loft(secs, cap=True, closed=True):
    """Relie des sections 3D de même nombre de points."""
    S = _f(secs); n, m, _ = S.shape; V = S.reshape(-1, 3); F = []; k = m if closed else m - 1; j = np.arange(k); jj = (j + 1) % m
    for i in range(n - 1):
        a, b = i * m, (i + 1) * m; F.append(np.c_[a + j, a + jj, b + jj]); F.append(np.c_[a + j, b + jj, b + j])
    ms = [(V, np.vstack(F))]
    if cap and closed:
        for s, up in ((S[0], 0), (S[-1], 1)):
            c = s.mean(0); f = np.c_[np.full(m, m), np.arange(m), (np.arange(m) + 1) % m]; ms.append((np.vstack([s, c]), f if up else f[:, ::-1]))
    return join(*ms)
def outward(m):
    """Oriente les faces vers l'extérieur (volume signé > 0)."""
    p = m[0][m[1]]; return m if np.einsum('ij,ij->', p[:, 0], np.cross(p[:, 1], p[:, 2])) > 0 else flip(m)
def boolean(a, b, op='-'):
    import manifold3d as M
    def mk(m):
        v, f = weld(outward(m), 4e-3); q = M.Mesh(v.astype(np.float32), f.astype(np.uint32)); q.merge(); return M.Manifold(q)
    A_, B_ = mk(a), mk(b); r = {'-': lambda: A_ - B_, '+': lambda: A_ + B_, '&': lambda: A_ ^ B_}[op](); g = r.to_mesh()
    return (A(g.vert_properties)[:, :3].astype(float), A(g.tri_verts).astype(int))

# ---------- finitions ----------
def weld(m, tol=1e-3, hint=False):
    v, f = m[:2]; k = np.round(v / tol).astype(np.int64); _, idx, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); f = inv.reshape(-1)[f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    if hint:
        h = np.full((len(idx), 3), np.nan)
        if len(m) > 2: good = ~np.isnan(m[2][:, 0]); h[inv.reshape(-1)[good]] = m[2][good]
        return v[idx], f[ok], h
    return v[idx], f[ok]
def finish(m, ang=38):
    """Normales pondérées par l'aire avec seuil d'angle -> (V,N,F) sommets dédoublés sur arêtes vives."""
    v, f, hn = weld(m, hint=True); p = v[f]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-9
    f, fn, ar = f[ok], fn[ok], ar[ok]; u = fn / ar[:, None]; nf = len(f)
    cv = f.reshape(-1); cf = np.repeat(np.arange(nf), 3); o = np.argsort(cv, kind='stable'); cv, cf = cv[o], cf[o]
    cnt = np.bincount(cv, minlength=len(v)); st = np.r_[0, np.cumsum(cnt)[:-1]]
    rep = cnt[cv]; ia = np.repeat(np.arange(len(cv)), rep); pos = np.arange(len(ia)) - np.repeat(np.r_[0, np.cumsum(rep)[:-1]], rep); ib = st[cv][ia] + pos
    fa, fb = cf[ia], cf[ib]; w = (np.einsum('ij,ij->i', u[fa], u[fb]) > np.cos(np.radians(ang)))
    N = np.zeros((len(cv), 3)); fb = fb[w]; ia = ia[w]
    for d in range(3): N[:, d] = np.bincount(ia, weights=fn[fb, d], minlength=len(cv))
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    H = hn[cv]; use = np.einsum('ij,ij->i', np.nan_to_num(H), u[cf]) > .55; N[use] = H[use]
    key = np.c_[cv, np.round(N * 60).astype(np.int64)]; _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    F = np.empty(nf * 3, int); F[o] = inv.reshape(-1); return v[cv[idx]], N[idx], F.reshape(-1, 3)
def decim(m, n):
    import fast_simplification as fs
    v, f = weld(m)
    if len(f) <= n: return (v, f)
    v2, f2 = fs.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1 - n / len(f), agg=4); return (v2.astype(float), f2.astype(int))

# ---------- champs de distance (pièces de fonderie) ----------
class S:
    def __init__(s, f, lo, hi): s.f, s.lo, s.hi = f, _f(lo), _f(hi)
    def __add__(a, b): return su(0, a, b)
    def __sub__(a, b): return S(lambda p: np.maximum(a.f(p), -b.f(p)), a.lo, a.hi)
def _bb(ps, r):
    P = _f(ps); return P.min(0) - r, P.max(0) + r
def sbx(c, d, r=3, R=None):
    c = np.float32(c); h = np.float32(d) / 2 - r
    def f(p):
        q = p - c
        if R is not None: q = q @ np.float32(R)
        q = np.abs(q) - h; return np.sqrt((np.maximum(q, 0) ** 2).sum(1)) + np.minimum(q.max(1), 0) - r
    e = np.linalg.norm(d) / 2 if R is not None else _f(d) / 2; return S(f, c - e, c + e)
def sb2(x0, y0, z0, x1, y1, z1, r=3): return sbx(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), r)
def scy(a, b, r, r2=None, rd=1.5):
    a, b = np.float32(a), np.float32(b); d = b - a; L = np.linalg.norm(d); d = d / L; r2 = r if r2 is None else r2
    def f(p):
        q = p - a; t = q @ d; rr = np.sqrt(np.maximum((q * q).sum(1) - t * t, 0)); w = r + (r2 - r) * np.clip(t / L, 0, 1)
        x = rr - w + rd; y = np.abs(t - L / 2) - L / 2 + rd; return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - rd
    lo, hi = _bb([a, b], max(r, r2)); return S(f, lo, hi)
def scap(a, b, r, r2=None):
    a, b = np.float32(a), np.float32(b); d = b - a; L2 = float(d @ d) or 1; r2 = r if r2 is None else r2
    def f(p):
        t = np.clip((p - a) @ d / L2, 0, 1); return np.sqrt(((p - a - t[:, None] * d) ** 2).sum(1)) - (r + (r2 - r) * t)
    lo, hi = _bb([a, b], max(r, r2)); return S(f, lo, hi)
def ssph(c, r, sq=(1, 1, 1)):
    c, sq = np.float32(c), np.float32(sq); return S(lambda p: (np.sqrt((((p - c) / sq) ** 2).sum(1)) - r) * sq.min(), c - r * sq, c + r * sq)
def stor(c, R, r, a='x'):
    i = 'xyz'.index(a); j = [k for k in range(3) if k != i]; c = np.float32(c)
    e = _f([R + r] * 3); e[i] = r; return S(lambda p: np.hypot(np.hypot(p[:, j[0]] - c[j[0]], p[:, j[1]] - c[j[1]]) - R, p[:, i] - c[i]) - r, c - e, c + e)
def spath(pts, r):
    return su(0, *[scap(pts[i], pts[i + 1], r if not hasattr(r, '__len__') else r[i], None if not hasattr(r, '__len__') else r[i + 1]) for i in range(len(pts) - 1)])
def sext(pts, a, lo, hi, r=2):
    """Extrusion d'un polygone 2D ; axe a : x -> (y,z), y -> (x,z), z -> (x,y)."""
    P = np.float32(pts); i = 'xyz'.index(a); j = [k for k in range(3) if k != i]
    if Polygon(P).exterior.is_ccw is False: P = P[::-1]
    P = np.float32(A(Polygon(P).buffer(-r, join_style=2).exterior.coords)[:-1]); lo_, hi_ = lo + r, hi - r
    B = np.roll(P, -1, 0)
    def f(p):
        q = p[:, j]; d = np.full(len(q), 1e9, np.float32); ins = np.zeros(len(q), bool)
        for a_, b_ in zip(P, B):
            e = b_ - a_; w = q - a_; t = np.clip(w @ e / (e @ e), 0, 1); dd = ((w - t[:, None] * e) ** 2).sum(1); d = np.minimum(d, dd)
            c = (a_[1] <= q[:, 1]) != (b_[1] <= q[:, 1])
            if e[1] != 0: ins ^= c & (q[:, 0] < a_[0] + (q[:, 1] - a_[1]) * e[0] / e[1])
        d = np.sqrt(d) * np.where(ins, -1, 1); z = np.maximum(lo_ - p[:, i], p[:, i] - hi_)
        return np.hypot(np.maximum(d, 0), np.maximum(z, 0)) + np.minimum(np.maximum(d, z), 0) - r
    Q = _f(pts); l, h = np.zeros(3), np.zeros(3); l[j], h[j] = Q.min(0), Q.max(0); l[i], h[i] = lo, hi; return S(f, l, h)
def su(k, *ss):
    """Union (lisse sur k mm)."""
    ss = [s for s in ss if s is not None]; lo = np.min([s.lo for s in ss], 0); hi = np.max([s.hi for s in ss], 0)
    def f(p):
        d = np.full(len(p), 1e6, np.float32)
        for s in ss:
            m = ((p > s.lo - 3 * k - 25) & (p < s.hi + 3 * k + 25)).all(1)
            if not m.any(): continue
            e = np.full(len(p), 1e6, np.float32); e[m] = s.f(p[m])
            if k: h = np.maximum(k - np.abs(d - e), 0) / k; d = np.minimum(d, e) - h * h * k * .25
            else: d = np.minimum(d, e)
        return d
    return S(f, lo, hi)
def scut(k, a, *bs):
    b = su(0, *bs)
    def f(p):
        x, y = a.f(p), -b.f(p)
        if not k: return np.maximum(x, y)
        h = np.maximum(k - np.abs(x - y), 0) / k; return np.maximum(x, y) + h * h * k * .25
    return S(f, a.lo, a.hi)
def cast(s, h=3., n=6000):
    """Maille un champ de distance (marching cubes creux) puis simplifie."""
    from skimage.measure import marching_cubes
    h, n = h * MOULE[0], int(n * MOULE[1])
    lo = s.lo - 2.5 * h; B = 8; nb = np.ceil((s.hi + 2.5 * h - lo) / (h * B)).astype(int) + 1; dims = nb * B + 1
    g = [np.arange(k) for k in nb]; G = np.stack(np.meshgrid(*g, indexing='ij'), -1).reshape(-1, 3); c = lo + (G + .5) * h * B
    dc = s.f(c.astype(np.float32)); near = np.abs(dc) < h * B * .87 * 1.35 + 2
    vol = np.repeat(np.repeat(np.repeat(np.sign(dc).reshape(nb).astype(np.float32) * h * 4, B, 0), B, 1), B, 2); vol = np.pad(vol, ((0, 1),) * 3, mode='edge')
    loc = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3); idx = G[near] * B
    for i in range(0, len(idx), 1500):
        q = (idx[i:i + 1500, None] + loc[None]).reshape(-1, 3); vol[q[:, 0], q[:, 1], q[:, 2]] = s.f((lo + q * h).astype(np.float32))
    vol[0] = vol[-1] = h; vol[:, 0] = vol[:, -1] = h; vol[:, :, 0] = vol[:, :, -1] = h
    v, f, _, _ = marching_cubes(vol, 0, spacing=(h,) * 3); v = v + lo; m = outward((v, f.astype(int)))
    v = m[0]
    for _ in range(2):
        d = s.f(v.astype(np.float32)); e = .4; gr = np.stack([s.f((v + e * np.eye(3)[k]).astype(np.float32)) - s.f((v - e * np.eye(3)[k]).astype(np.float32)) for k in range(3)], 1) / (2 * e)
        g2 = np.maximum((gr * gr).sum(1), .25); v = v - (np.clip(d, -h, h) / g2)[:, None] * gr * .8
    v, f = decim((v, m[1]), n)
    # normales : celles du champ là où la surface est lisse, celles des facettes (NaN) près des arêtes
    e = min(.5, h * .2); gr = np.stack([s.f((v + e * np.eye(3)[k]).astype(np.float32)) - s.f((v - e * np.eye(3)[k]).astype(np.float32)) for k in range(3)], 1).astype(float); gr /= np.maximum(np.linalg.norm(gr, axis=1), 1e-9)[:, None]
    q = v[f]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; pire = np.ones(len(v)); np.minimum.at(pire, f.reshape(-1), np.repeat(fn, 3, 0)[np.arange(len(f) * 3)].__mul__(gr[f.reshape(-1)]).sum(1)); gr[pire < .84] = np.nan
    return v, f, gr

# ---------- tôles : polygone tracé dans un espace (u,v) puis posé sur une surface f(u,v)->xyz ----------
def resample(ring_xy, step):
    P = A(ring_xy); out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step))); out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.vstack(out)
def surf_n(f, uv, e=.5):
    d = f(uv + [e, 0]) - f(uv - [e, 0]); g = f(uv + [0, e]) - f(uv - [0, e]); n = np.cross(d, g); return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
REFLET = [0.]      # écart admis (degrés) entre normale interpolée et normale vraie des tôles ; 0 = pas de raffinement
def affiner(f, inner, P, v, fa, NS, sgn, tol, lignes=None, tours=4, mini=2.2):
    """Ajoute des points là où la normale interpolée s'écarte de la surface : les reflets restent continus dans les plis."""
    for _ in range(tours):
        e = np.sort(np.vstack([fa[:, [0, 1]], fa[:, [1, 2]], fa[:, [2, 0]]]), axis=1); e, c = np.unique(e, axis=0, return_counts=True); e = e[c == 2]; a, b = v[e[:, 0]], v[e[:, 1]]; L = np.linalg.norm(a - b, axis=1); e, a, b, L = (x[L > mini] for x in (e, a, b, L))
        if not len(e): break
        m = (a + b) / 2; nv = surf_n(f, m) * sgn; ni = NS[e[:, 0]] + NS[e[:, 1]]; ni /= np.maximum(np.linalg.norm(ni, axis=1), 1e-9)[:, None]; k = (nv * ni).sum(1) < np.cos(np.radians(tol))
        if k.sum() < 4: break
        q = m[k]; q = q[np.unique(np.round(q / (mini * .6)), axis=0, return_index=True)[1]]; q = q[shapely.distance(shapely.points(q), inner.boundary) > mini * .4]
        if lignes is not None: q = q[shapely.distance(shapely.points(q), lignes) > 7]      # les rangées des lignes de forme restent intactes
        if len(q) < 1: break
        P = q if P is None else np.vstack([P, q]); v, fa = _tri(inner, 'pQ', P); NS = surf_n(f, v) * sgn
    return v, fa, NS
def anneaux(pg, ks, pas=14, lisse=2):
    """Contours parallèles au bord de pg, décalés de k vers l'intérieur, dont les points se font face d'un contour à l'autre :
    la triangulation suit les rangées sans en sauter. À passer dans extra de panel()."""
    c = resample(shapely.geometry.polygon.orient(pg).exterior.coords, pas)[:-1]; e = np.roll(c, -1, 0) - np.roll(c, 1, 0); e /= np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]
    for _ in range(lisse): n = n * .5 + (np.roll(n, 1, 0) + np.roll(n, -1, 0)) * .25; n /= np.linalg.norm(n, axis=1)[:, None]
    return [(np.vstack([c + n * k, (c + n * k)[:1]]), pas, 1, True) for k in ks]
def panel(f, pg, step=22, hem=3.5, skirt=14, sgn=1, extra=None, thick=0, estep=None, arr=(30, 60, 90)):
    """Tôle : surface f(uv), contour pg (shapely), bord roulé de rayon hem puis retour skirt vers l'intérieur.
    sgn oriente la normale extérieure. extra : lignes [(pts,step)] où densifier."""
    if isinstance(pg, MultiPolygon): return join(*[panel(f, g, step, hem, skirt, sgn, extra, thick, estep, arr) for g in pg.geoms])
    es = estep or step * .6; pg = Polygon(resample(pg.exterior.coords, es), [resample(r.coords, es) for r in pg.interiors])
    inner = pg.buffer(-hem, join_style=2) if hem else pg
    if inner.geom_type != 'Polygon' or inner.is_empty: inner = max(getattr(inner, 'geoms', [inner]), key=lambda g: g.area)
    inner = Polygon(resample(inner.exterior.coords, es), [resample(r.coords, es) for r in inner.interiors])
    x0, y0, x1, y1 = inner.bounds; hx, hy = step, step * .866; pts = []
    for j, y in enumerate(np.arange(y0, y1, hy)):
        xs = np.arange(x0 + (j % 2) * hx / 2, x1, hx); pts.append(np.c_[xs, np.full(len(xs), y)])
    pts = [np.vstack(pts)] if pts else []
    if extra:  # lignes de forme (pts, pas[, groupe]) : le groupe 1 prime ; aucun point libre au voisinage immédiat d'une ligne
        done = []
        for g_ in (1, 0):
            q = [e for e in extra if (e[2] if len(e) > 2 else 0) == g_]
            if not q: continue
            Pq = np.vstack([A(e[0]) if len(e) > 3 else resample(e[0], e[1]) for e in q])
            if done: Pq = Pq[shapely.distance(shapely.points(Pq), shapely.multilinestrings([shapely.linestrings(A(e[0])) for e in done])) > 8]
            pts.append(Pq); done += q
        if len(pts) > len(set(e[2] if len(e) > 2 else 0 for e in extra)): pts[0] = pts[0][shapely.distance(shapely.points(pts[0]), shapely.multilinestrings([shapely.linestrings(A(e[0])) for e in extra])) > min(e[1] for e in extra) * .62]
    core = inner.buffer(-step * .35)
    if pts and not core.is_empty:
        P = np.vstack(pts); P = P[shapely.contains_xy(core, P[:, 0], P[:, 1])]; P = P[np.unique(np.round(P / 1.5), axis=0, return_index=True)[1]]
    else: P = None
    v, fa = _tri(inner, 'pQ', P); NS = surf_n(f, v) * sgn
    if REFLET[0]: v, fa, NS = affiner(f, inner, P, v, fa, NS, sgn, REFLET[0], shapely.multilinestrings([shapely.linestrings(A(e[0])) for e in extra]) if extra else None)
    X = f(v); ms = [(X, fa if sgn > 0 else fa[:, ::-1], NS)]
    if hem or skirt:
        rings = [shapely.geometry.polygon.orient(pg).exterior] + list(shapely.geometry.polygon.orient(pg).interiors)
        irs = [shapely.geometry.polygon.orient(inner).exterior] + list(shapely.geometry.polygon.orient(inner).interiors)
        for r in irs:
            c = A(r.coords)[:-1]; n = len(c); e = np.roll(c, -1, 0) - np.roll(c, 1, 0); e /= np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
            o = np.c_[e[:, 1], -e[:, 0]]; N = surf_n(f, c) * sgn; X0 = f(c); T = f(c + o) - f(c - o); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
            L, H = [X0], [N]
            for a in (arr if hem else ()):
                q = np.radians(a); L.append(X0 + T * hem * np.sin(q) - N * hem * (1 - np.cos(q))); H.append(N * np.cos(q) + T * np.sin(q))
            if skirt: L.append(L[-1] - N * skirt); H.append(H[-1] * np.nan if not hem else T)
            V = np.vstack(L); F = []
            for k in range(len(L) - 1): _ring_strip(n, k * n, (k + 1) * n, F)
            F = np.vstack(F); ms.append((V, F[:, ::-1] if sgn > 0 else F, np.vstack(H)))
    m = join(*ms)
    if thick:
        m = join(m, (X - NS * thick, fa[:, ::-1] if sgn > 0 else fa, -NS))
    return m
def grid(f, us, vs, sgn=1):
    """Surface sur grille régulière."""
    U, W = np.meshgrid(us, vs, indexing='ij'); X = f(np.c_[U.ravel(), W.ravel()]); n, m = len(us), len(vs); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); a = (i * m + j).ravel()
    F = np.vstack([np.c_[a, a + m, a + m + 1], np.c_[a, a + m + 1, a + 1]]); return (X, F if sgn > 0 else F[:, ::-1])
