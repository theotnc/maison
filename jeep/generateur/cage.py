"""Cages : maillages de contrôle légers, tout en quadrilatères, lissés par subdivision de Catmull-Clark.

Même règle que le modificateur « Subdivision de surface » de Blender : la page web affiche le niveau 2, le fichier Blender
garde la cage. Une tôle se dessine en trois temps : un Plan (blocs de quadrilatères dans l'espace de la forme), un bord roulé
ajouté tout autour, puis un ajustement qui pose la surface lissée sur la forme exacte et son bord sur le contour."""
import numpy as np, shapely
from scipy.sparse import coo_matrix, identity, vstack, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
A = np.asarray
# ---------- subdivision ----------
def topo(Q, n):
    """Arêtes uniques, arêtes de chaque face, nombre de faces par arête."""
    a, b = Q.ravel().astype(np.int64), np.roll(Q, -1, 1).ravel().astype(np.int64); u, inv, ct = np.unique(np.minimum(a, b) * n + np.maximum(a, b), return_inverse=True, return_counts=True)
    if ct.max() > 2: raise ValueError(f'{(ct > 2).sum()} arêtes portent plus de deux faces')
    return np.c_[u // n, u % n], inv.reshape(-1, 4), ct
def _m(i, j, w, s): return coo_matrix((np.broadcast_to(w, np.shape(i)).ravel().astype(float), (np.ravel(i), np.ravel(j))), shape=s).tocsr()
def raffiner(Q, n):
    """Un niveau de Catmull-Clark : matrice (sommets nouveaux × anciens) et nouvelles faces."""
    E, fe, ct = topo(Q, n); m, e = len(Q), len(E); F = _m(np.repeat(np.arange(m), 4), Q, .25, (m, n)); M = _m(np.repeat(np.arange(e), 2), E, .5, (e, n)); bd = ct == 1
    EF = _m(fe, np.repeat(np.arange(m), 4), .5, (e, m)); Ep = diags(np.where(bd, 1., .5)) @ M + diags(np.where(bd, 0., .5)) @ EF @ F
    k = np.bincount(E.ravel(), minlength=n).astype(float); kf = np.maximum(np.bincount(Q.ravel(), minlength=n), 1); vb = np.zeros(n, bool); vb[E[bd]] = True
    nb = np.bincount(E[bd].ravel(), minlength=n)
    if (nb > 2).any(): raise ValueError(f'bord pincé en {np.nonzero(nb > 2)[0][:5]}')
    k = np.maximum(k, 1); VF = _m(Q, np.repeat(np.arange(m), 4), 1., (n, m)); VE = _m(E, np.repeat(np.arange(e), 2), 1., (n, e)); i = np.where(vb, 0., 1.)
    Vi = diags(i / k) @ (diags(1 / kf) @ VF @ F + 2 * diags(1 / k) @ VE @ M + diags(k - 3)); B = E[bd]; Vb = diags(np.where(vb, .75, 0.)) + _m(np.r_[B[:, 0], B[:, 1]], np.r_[B[:, 1], B[:, 0]], .125, (n, n))
    f = np.arange(m) + n + e; q = [np.c_[Q[:, j], n + fe[:, j], f, n + fe[:, (j + 3) % 4]] for j in range(4)]
    return vstack([Vi + Vb, Ep, F]).tocsr(), np.stack(q, 1).reshape(-1, 4)
def limite(Q, n):
    """Matrices donnant la position limite de chaque sommet et deux tangentes (nulles sur les bords)."""
    E, fe, ct = topo(Q, n); bd = ct == 1; vb = np.zeros(n, bool); vb[E[bd]] = True; k = np.maximum(np.bincount(E.ravel(), minlength=n), 1).astype(float); w = np.where(vb, 0., 1 / (k * (k + 5)))
    v, nx, di, pv = (np.roll(Q, -j, 1).ravel() for j in range(4)); ne, nd = _m(np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]], 1., (n, n)), _m(v, di, 1., (n, n)); B = E[bd]
    L = diags(w) @ (diags(k * k) + 4 * ne + nd) + diags(np.where(vb, 4 / 6, 0.)) + _m(np.r_[B[:, 0], B[:, 1]], np.r_[B[:, 1], B[:, 0]], 1 / 6, (n, n))
    cle = v.astype(np.int64) * n + nx; o = np.argsort(cle); suiv = o[np.minimum(np.searchsorted(cle[o], v.astype(np.int64) * n + pv), len(o) - 1)]     # coin suivant autour du sommet
    c = np.full(n, -1); c[v] = np.arange(len(v)); s = np.nonzero(~vb & (c >= 0))[0]; c = c[s]; K = k[s]; T = [([], [], []), ([], [], [])]; a_ = 1 + np.cos(2 * np.pi / K) + np.cos(np.pi / K) * np.sqrt(2 * (9 + np.cos(2 * np.pi / K)))
    for t in range(int(K.max()) if len(K) else 0):
        g = t < K; q0, q1 = 2 * np.pi * t / K[g], 2 * np.pi * (t + 1) / K[g]
        for (i, j, z), h in zip(T, (np.cos, np.sin)): i += [s[g], s[g]]; j += [nx[c[g]], di[c[g]]]; z += [a_[g] * h(q0), h(q0) + h(q1)]
        c = suiv[c]
    T = [coo_matrix((np.concatenate(z), (np.concatenate(i), np.concatenate(j))), shape=(n, n)).tocsr() for i, j, z in T] if len(s) else [coo_matrix((n, n)).tocsr()] * 2
    return L.tocsr(), T[0], T[1], vb
def cr2(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
def unit(x): return x / np.maximum(np.linalg.norm(x, axis=1), 1e-12)[:, None]
def normales(V, Q):
    N = np.zeros_like(V); f = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    for j in range(4): np.add.at(N, Q[:, j], f)
    return unit(N)
def trianguler(V, Q):
    """Deux triangles par face, coupés suivant la diagonale la plus courte (à égalité, toujours la même)."""
    a, b, c, d = Q.T; g = np.linalg.norm(V[a] - V[c], axis=1) <= np.linalg.norm(V[b] - V[d], axis=1) * 1.02
    return np.where(g[:, None], np.c_[a, b, c, a, c, d], np.c_[a, b, d, b, c, d]).reshape(-1, 3)
class Lisse:
    """Opérateurs de lissage d'une topologie : S (positions limites au niveau voulu), quadrilatères, normales."""
    def __init__(s, Q, n, niv=2):
        S = identity(n).tocsr(); q = Q; m = n
        for _ in range(niv): R, q = raffiner(q, m); S = R @ S; m = R.shape[0]
        L, T1, T2, s.vb = limite(q, m); s.S, s.T1, s.T2, s.Q = (L @ S).tocsr(), T1 @ S, T2 @ S, q
    def __call__(s, V): X = s.S @ V; N = unit(np.cross(s.T1 @ V, s.T2 @ V)); f = normales(X, s.Q); N = np.where(((N * f).sum(1) < .2)[:, None] | s.vb[:, None], f, N); return X, N
class Cage(tuple):
    """Maillage (sommets, triangles, normales) issu d'une cage V, Q ; .V et .Q gardent la cage, .niv le niveau de subdivision."""
    def __new__(cls, V, Q, niv=2, op=None):
        V, Q = A(V, float), A(Q, int); u, r = np.unique(Q, return_inverse=True); 
        if len(u) < len(V): V, Q, op = V[u], r.reshape(-1, 4), None
        op = op or Lisse(Q, len(V), niv); X, N = op(V); o = tuple.__new__(cls, (X, trianguler(X, op.Q), N)); o.V, o.Q, o.niv, o.op = V, Q, niv, op; return o
    def deplacee(s, R=None, t=(0, 0, 0)): V = s.V if R is None else s.V @ A(R, float).T; return Cage(V + A(t, float), s.Q, s.niv, s.op)
    def retournee(s): return Cage(s.V, s.Q[:, ::-1], s.niv)
    def miroir(s): return Cage(s.V * [1, -1, 1], s.Q[:, ::-1], s.niv)
    def au_niveau(s, k): return Cage(s.V, s.Q, k)
def unir(*C):
    """Plusieurs cages en une seule."""
    o = np.cumsum([0] + [len(c.V) for c in C]); return Cage(np.vstack([c.V for c in C]), np.vstack([c.Q + k for c, k in zip(C, o)]), C[0].niv)
# ---------- lignes ----------
class Pas:
    """Répartition de points : écarts imposés au départ et à l'arrivée (mm depuis le bout), n intervalles réguliers entre les deux."""
    def __init__(s, deb=(), n=1, fin=()): s.d, s.n, s.f = list(deb), n, list(fin)
    def __call__(s, L):
        d, f = s.d, s.f; t = (d[-1] if d else 0) + (f[0] if f else 0) if f and f[0] > f[-1] else (d[-1] if d else 0) + (f[-1] if f else 0); k = min(1., .82 * L / t) if t else 1.
        d, f = [x * k for x in d], sorted((x * k for x in f), reverse=True); a, b = d[-1] if d else 0., L - (f[0] if f else 0.); return np.r_[0. if d else [], d, np.linspace(a, b, s.n + 1)[1 if d else 0:-1 if f else None], [L - x for x in f], L if f else []]
    def nb(s): return len(s(1e4))
class Courbe(Pas):
    """Comme Pas, mais les n intervalles se resserrent là où la ligne tourne ; à passer à sur() qui fournit la polyligne."""
    def suivant(s, c):
        l = longueur(c); L = l[-1]; t = np.linspace(0, L, 801); p = np.stack([np.interp(t, l, c[:, k]) for k in (0, 1)], 1); h = L / 800; w = max(3, int(10 / h)) | 1; g = lambda x: np.convolve(np.pad(x, w, 'edge'), np.ones(w) / w, 'same')[w:-w]
        a = np.unwrap(np.arctan2(*np.gradient(np.stack([g(p[:, 0]), g(p[:, 1])], 1), axis=0).T[::-1])); k = g(np.abs(np.gradient(a, h))); m = np.maximum(np.sqrt(k), .22 * np.sqrt(k).max()) + 1e-6; m = g(g(m)); M = np.r_[0, np.cumsum((m[1:] + m[:-1]) / 2)]
        a0, b0 = (s.d[-1] if s.d else 0), L - (max(s.f) if s.f else 0); q = np.interp(np.linspace(np.interp(a0, t, M), np.interp(b0, t, M), s.n + 1), M, t); return np.r_[0. if s.d else [], s.d, q[1 if s.d else 0:-1 if s.f else None], [L - x for x in sorted(s.f, reverse=True)], L if s.f else []]
def longueur(c): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
def sur(c, pas):
    """Points d'une polyligne aux abscisses données par pas (Pas, liste d'abscisses en mm ou nombre d'intervalles)."""
    c = A(c, float); s = longueur(c); t = pas.suivant(c) if isinstance(pas, Courbe) else pas(s[-1]) if callable(pas) else np.linspace(0, s[-1], pas + 1) if np.isscalar(pas) else A(pas, float); return np.stack([np.interp(t, s, c[:, k]) for k in range(c.shape[1])], 1)
def _anneau(r): return A((r.exterior if hasattr(r, 'exterior') else r).coords if hasattr(r, 'geom_type') else r, float)[:, :2]
def arc(r, a, b, via=None):
    """Portion du contour fermé r allant du point le plus proche de a à celui de b, par le côté le plus court (ou celui qui passe par via)."""
    c = _anneau(r); ouvert = isinstance(r, np.ndarray) and not np.allclose(c[0], c[-1]); s = longueur(c); L = shapely.LineString(c); ta, tb = (L.project(shapely.Point(*p)) for p in (a, b)); T = s[-1]
    def av(t0, t1): k = (s > t0 + 1e-6) & (s < t1 - 1e-6) if t1 > t0 else (s > t0 + 1e-6) | (s < t1 - 1e-6); q = np.nonzero(k)[0]; q = q if t1 > t0 else np.r_[q[s[q] > t0], q[(s[q] < t1)]]; m = c[q]; pt = lambda t: A(L.interpolate(t).coords[0]); m = np.vstack([pt(t0)[None], m, pt(t1)[None]]); k = np.r_[True, np.linalg.norm(np.diff(m, axis=0), axis=1) > 1e-6]; return m[k]
    if ouvert: return av(ta, tb) if ta < tb else av(tb, ta)[::-1]
    x, y = av(ta, tb), av(tb, ta)[::-1]
    if via is None: return x if longueur(x)[-1] <= longueur(y)[-1] else y
    d = lambda m: shapely.LineString(m).distance(shapely.Point(*via)); return x if d(x) < d(y) else y
def tour(r, coins, pas, via=None):
    """Contour fermé échantillonné côté par côté entre les coins ; pas : une répartition par côté. Rend (points, indices des coins)."""
    out, ic = [], []
    for i, a in enumerate(coins): p = sur(arc(r, a, coins[(i + 1) % len(coins)], via and via[i]), pas[i]); ic.append(sum(map(len, out))); out.append(p[:-1])
    return np.vstack(out), ic
def coons(bas, haut, gauche, droite):
    """Grille (n, m) remplissant quatre bords : bas et haut de gauche à droite, gauche et droite de bas en haut."""
    B, H, G, D = (A(x, float) for x in (bas, haut, gauche, droite)); n, m = len(B), len(G)
    if len(H) != n or len(D) != m: raise ValueError(f'bords inégaux : {n}/{len(H)} et {m}/{len(D)}')
    e = max(np.abs(B[0] - G[0]).max(), np.abs(B[-1] - D[0]).max(), np.abs(H[0] - G[-1]).max(), np.abs(H[-1] - D[-1]).max())
    if e > .5: raise ValueError(f'coins disjoints de {e:.1f} mm : {B[0]}/{G[0]} {B[-1]}/{D[0]} {H[0]}/{G[-1]} {H[-1]}/{D[-1]}')
    f = lambda c: longueur(c) / longueur(c)[-1]; ub, uh, vg, vd = f(B)[:, None], f(H)[:, None], f(G)[None], f(D)[None]; u = (ub + vg * (uh - ub)) / (1 - (uh - ub) * (vd - vg)); v = vg + u * (vd - vg); u, v = u[..., None], v[..., None]
    return (1 - v) * B[:, None] + v * H[:, None] + (1 - u) * G[None] + u * D[None] - (1 - u) * (1 - v) * B[0] - u * (1 - v) * B[-1] - (1 - u) * v * H[0] - u * v * H[-1]
def regle(a, b, t):
    """Grille réglée entre deux lignes de même nombre de points, aux fractions t."""
    a, b = A(a, float), A(b, float); t = A(t, float)[None, :, None]; return a[:, None] * (1 - t) + b[:, None] * t
# ---------- plan ----------
class Plan:
    """Assemblage de blocs de quadrilatères ; les points confondus se soudent à la fin."""
    def __init__(s): s.P, s.Q, s.n = [], [], 0
    def _aj(s, P, Q): s.P.append(A(P, float)); s.Q.append(A(Q, int) + s.n); s.n += len(P); return s
    def grille(s, G, trous=(), ferme=False):
        """G (n, m, k) ; trous : rectangles d'indices (i0, i1, j0, j1) laissés vides ; ferme : la première direction boucle."""
        n, m = G.shape[:2]; ok = np.ones((n if ferme else n - 1, m - 1), bool)
        for i0, i1, j0, j1 in trous: ok[i0:i1, j0:j1] = False
        i, j = np.nonzero(ok); k = (i + 1) % n; return s._aj(G.reshape(n * m, -1), np.c_[i * m + j, k * m + j, k * m + j + 1, i * m + j + 1])
    def bloc(s, bas, haut, gauche, droite): return s.grille(coons(bas, haut, gauche, droite))
    def anneau(s, *L, ferme=True): return s.grille(np.stack([A(x, float) for x in L], 1), ferme=ferme)
    def fin(s, tol=.06):
        P, Q = np.vstack(s.P), np.vstack(s.Q); e = cKDTree(P).query_pairs(tol, output_type='ndarray'); l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P),) * 2), directed=False)[1]; u, i, r = np.unique(l, return_index=True, return_inverse=True); P, Q = P[i], r.reshape(-1)[Q]
        k = np.array([len(set(q)) == 4 for q in Q.tolist()]); Q = Q[k]; q = P[Q][..., :2]; a = cr2(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); Q[a < 0] = Q[a < 0][:, ::-1]; return P, Q
def boucles(Q, n):
    """Contours libres : listes de sommets, dans le sens des faces."""
    a, b = Q.ravel(), np.roll(Q, -1, 1).ravel(); k = np.minimum(a, b).astype(np.int64) * n + np.maximum(a, b); u, inv, ct = np.unique(k, return_inverse=True, return_counts=True); g = ct[inv] == 1; S = dict(zip(a[g].tolist(), b[g].tolist())); L = []
    if len(S) < g.sum(): raise ValueError('bord pincé')
    while S:
        d = next(iter(S)); c = [d]; x = S.pop(d)
        while x != d: c.append(x); x = S.pop(x)
        L.append(A(c))
    return L
def controle(P, Q, nom=''):
    """Signale les quadrilatères retournés ou très aplatis du plan."""
    q = P[Q][..., :2]; e = unit((np.roll(q, -1, 1) - q).reshape(-1, 2)).reshape(-1, 4, 2); s = cr2(np.roll(e, 1, 1), e); m = s.min(1); i = np.nonzero(m < .12)[0]
    if len(i): print(f'   {nom} : {len(i)} quadrilatères douteux', [(P[Q[k], :2].mean(0).round().tolist(), round(float(m[k]), 2)) for k in i[np.argsort(m[i])][:6]])
    return m
def poser(V, Q, att, cible, contour=None, tours=40, bord=None):
    """Ajuste la cage : la surface lissée passe sur cible(att), les sommets marqués bord ont leur (u, v) lissé sur le contour."""
    n = len(V); M = limite(Q, n)[0]; att = att.copy(); V = V.copy()
    if contour is not None and bord is not None and len(bord):
        for _ in range(25):
            p = (M @ att)[bord, :2]; pt = shapely.points(p); q = shapely.get_coordinates(shapely.line_interpolate_point(contour, shapely.line_locate_point(contour, pt))) if contour.geom_type != 'MultiLineString' else shapely.get_coordinates(shapely.shortest_line(pt, contour)).reshape(-1, 2, 2)[:, 1]
            d = q - p; k = np.linalg.norm(d, axis=1); d[k > 4] *= 0; att[bord, :2] += d
        V = cible(att)
    T = cible(M @ att)
    for _ in range(tours): V = V + (T - M @ V)
    return V, att
ECART = {}
def tole(plan, f, pg, hem=3.5, retour=14., sgn=1, nom='', ep=0., coins=35., niv=2, tours=40):
    """Tôle en cage : plan (espace u, v), forme f(uv) -> xyz, contour pg. Bord roulé de rayon hem puis retour vers l'intérieur ;
    ep > 0 ferme la tôle par une seconde peau (vitrages). sgn oriente la normale extérieure."""
    from kit import surf_n
    P, Q = plan.fin() if isinstance(plan, Plan) else plan; controle(P, Q, nom); n = len(P); P = P[:, :2]; B = boucles(Q, n); E = topo(Q, n)[0]; vois = [[] for _ in range(n)]
    for a, b in E.tolist(): vois[a].append(b); vois[b].append(a)
    att = np.c_[P, np.zeros(n)]; at = [att]; F = [Q]; N = n; bord = []; ctr = pg if pg.geom_type.endswith('LineString') else pg.boundary; dos = {}
    for c in B:
        p = P[c]; e1, e2 = unit(p - np.roll(p, 1, 0)), unit(np.roll(p, -1, 0) - p); n1, n2 = np.c_[-e1[:, 1], e1[:, 0]], np.c_[-e2[:, 1], e2[:, 0]]; m = (n1 + n2) / np.maximum(1 + (n1 * n2).sum(1), .35)[:, None]; an = np.degrees(np.arccos(np.clip((e1 * e2).sum(1), -1, 1))); nn = unit(n1 + n2)
        for i, v in enumerate(c):      # le premier rang suit la ligne qui arrive au bord
            w = [x for x in vois[v] if x != c[i - 1] and x != c[(i + 1) % len(c)]]
            if len(w) == 1 and an[i] < coins: t = P[w[0]] - p[i]; t = t / max(np.linalg.norm(t), 1e-9); k = float(t @ nn[i]); m[i] = t / k if k > .75 else m[i]
        hi = np.minimum(hem, .45 * np.array([min([np.linalg.norm(P[x] - P[v]) for x in vois[v] if x not in (c[i - 1], c[(i + 1) % len(c)])] or [1e9]) for i, v in enumerate(c)])); at[0][c, :2] = p + m * hi[:, None]; k = len(c); r = np.arange(k); lignes = [(p, hem), (p, hem + retour)] if not ep else [(p, hem), (p, ep - hem)]; prec = c
        for q, d in lignes:
            at.append(np.c_[q, np.full(k, d)]); s = np.arange(N, N + k); N += k; F.append(np.c_[np.roll(prec, -1), prec, s, np.roll(s, -1)]); prec = s; bord += [x for x, a in zip(s, an) if a < coins]
        dos[tuple(c)] = prec
    if ep:      # seconde peau : même plan, retournée, soudée aux bords
        libre = np.ones(n, bool); k = np.arange(n) + N; at.append(np.c_[at[0][:, :2], np.full(n, ep)]); F.append(k[Q][:, ::-1]); N += n
        for c, s in dos.items(): c = A(c); F.append(np.c_[np.roll(s, -1), s, k[c], np.roll(k[c], -1)])
    att, F = np.vstack(at), np.vstack(F)
    def cible(a): uv = a[:, :2]; return f(uv) - surf_n(f, uv) * sgn * a[:, 2:3]
    V, att = poser(cible(att), F, att, cible, ctr, tours, A(bord, int)); F = F if sgn > 0 else F[:, ::-1]; C = Cage(V, F, niv); a2 = C.op.S @ (att if len(C.V) == len(att) else att[np.unique(F)]); k = a2[:, 2] < .3; d = np.abs(((C[0][k] - cible(a2[k])) * C[2][k]).sum(1)); b = a2[(a2[:, 2] > hem * 1.5) & (a2[:, 2] < hem + retour + 1) if not ep else (a2[:, 2] > .3 * ep) & (a2[:, 2] < .7 * ep)][:, :2]; e = shapely.distance(ctr, shapely.points(b)); i, j = d.argmax(), e.argmax(); ECART[nom] = (len(Q), float(d[i]), a2[k][i, :2].round().tolist(), float(np.percentile(d, 99)), float(e[j]), b[j].round().tolist(), float(np.percentile(e, 95))); return C
def nappe(G, ferme=(False, False), bouts=(False, False), tours=40, niv=2, sgn=1):
    """Cage dont la surface lissée passe par la grille de points G (n, m, 3) ; ferme : directions qui bouclent ; bouts : ferme les extrémités de la première direction (section fermée)."""
    n, m = G.shape[:2]; i, j = np.meshgrid(np.arange(n if ferme[0] else n - 1), np.arange(m if ferme[1] else m - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); k, l = (i + 1) % n, (j + 1) % m; Q = [np.c_[i * m + j, k * m + j, k * m + l, i * m + l]]; T = G.reshape(-1, 3).astype(float); V = [T]; N = n * m
    for ok, r, s in ((bouts[0], 0, 1), (bouts[1], n - 1, -1)):
        if ok: a = min(range(m), key=lambda a: sum(np.linalg.norm(G[r, (a + j) % m] - G[r, (a + m - 1 - j) % m]) for j in range(m // 2))); q = fond(m, a) + r * m; Q.append(q[:, ::-1] if s > 0 else q)
    Q = np.vstack(Q); Q = Q if sgn > 0 else Q[:, ::-1]; M = limite(Q, N)[0]; V = T.copy()
    for _ in range(tours): V = V + (T - M @ V)
    return Cage(V, Q, niv)
def fond(m, a=0):
    """Ferme un contour de m points (pair) par des bandes de quadrilatères en travers, à partir du point a."""
    if m % 2: raise ValueError('contour impair'); 
    return A([[(a + j) % m, (a + m - 1 - j) % m, (a + m - 2 - j) % m, (a + j + 1) % m] for j in range(m // 2 - 1)])
