"""Assemblage : supprime les croisements entre pièces, une fois tous les modules construits. Quatre gestes, listés dans regles.py :
tailler  la pièce perd le volume occupé par l'obstacle (portée usinée, logement, perçage) ;
pousser  la surface est ramenée du bon côté de l'obstacle, suivant une direction (moquette, garniture, tôle d'habillage) ;
glisser  la pièce entière est déplacée d'autant ;
ecarter  une durite ou un faisceau contourne l'obstacle.
Une pièce copiée ou symétrique partage son maillage : on la corrige une fois, avec les obstacles de tous ses exemplaires."""
import numpy as np, re, time
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
import kit, reg
from cage import Cage
from occlusion import scene
A = np.asarray; MONDE = {}
def finis(p):
    """[(matière, sommets, faces, normales connues)] : une entrée par matière, sommets soudés."""
    G = {}
    for mat, v, n, f in p['fini'][len(p.get('cages', ())):]: G.setdefault(mat, []).append((v.astype(float), reg._deoct(n), f))
    out = []
    for mat, L in G.items():
        o = np.cumsum([0] + [len(x[0]) for x in L]); V = np.vstack([x[0] for x in L]); N = np.vstack([x[1] for x in L]); F = np.vstack([x[2] + k for x, k in zip(L, o)])
        k = np.floor(V / 1e-3 + .5).astype(np.int64); _, i, r = np.unique(k, axis=0, return_index=True, return_inverse=True); r = r.reshape(-1); S = np.zeros((len(i), 3))
        for d in range(3): S[:, d] = np.bincount(r, weights=N[:, d], minlength=len(i))
        c = np.bincount(r, minlength=len(i)); l = np.linalg.norm(S, axis=1); S[l < .9999 * c] = np.nan; out.append((mat, V[i], r[F], S / np.maximum(l, 1e-9)[:, None]))
    return out
def emballer(p, L, court=.6):
    p['fini'] = p['fini'][:len(p.get('cages', ()))]      # une cage n'est jamais taillée
    for mat, v, f, h in L:
        if len(f): p['fini'] += reg.decouper(mat, (v, f, h), p.get('ang', 38), p['id'], court)
    p.pop('_vf', None); MONDE.clear() if len(MONDE) > 900 else None
def maille(P, id):
    """Maillage soudé de la pièce, en place sur la voiture."""
    p = P[id]; s = p['ref'][0] if p.get('ref') else id; k = (s, id)
    if k not in MONDE:
        v, f, o = [], [], 0
        for _, a, _, b in P[s]['fini']: v.append(a); f.append(b + o); o += len(a)
        v, f = np.vstack(v).astype(float), np.vstack(f)
        if p.get('ref'): v = v * [1, p['ref'][1], 1] + A(p['ref'][2], float); f = f[:, ::-1] if p['ref'][1] < 0 else f
        MONDE[k] = (v, f, v.min(0), v.max(0))
    return MONDE[k]
def oublier(s): [MONDE.pop(k) for k in list(MONDE) if k[0] == s]
def obstacles(P, src, motif, marge=2., exclus=None):
    """Pièces nommées par motif qui touchent un exemplaire de src, ramenées dans le repère de src."""
    ex = [(i, 1, np.zeros(3)) if i == src else (i, P[i]['ref'][1], A(P[i]['ref'][2], float)) for i in P if i == src or (P[i].get('ref') and P[i]['ref'][0] == src)]; R = []; m = re.compile(motif + r'\Z'); vu = set()
    noms = [i for i in P if m.match(i) and not any(i == e[0] for e in ex)]
    for i, my, t in ex:
        _, _, lo, hi = maille(P, i)
        for o in noms:
            v, f, a, b = maille(P, o)
            if (np.minimum(hi, b) - np.maximum(lo, a) < -marge).any(): continue
            w = (v - t) * [1, my, 1]; c = (o, my, tuple(np.round(t)))
            q = tuple(np.round(np.r_[w.min(0), w.max(0)]))
            if q in vu: continue
            vu.add(q); R.append((o, w, f[:, ::-1] if my < 0 else f))
    return R
def souder(v, f): return kit.weld((v, f))[:2]
def corps(v, f):
    """Composantes connexes d'un maillage soudé."""
    n, l = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(v),) * 2), directed=False); g = l[f[:, 0]]; o = np.argsort(g, kind='stable'); return [f[k] for k in np.split(o, np.nonzero(np.diff(g[o]))[0] + 1)]
def solide(v, f):
    import manifold3d as M
    u, r = np.unique(f, return_inverse=True); q = M.Mesh(v[u].astype(np.float32), r.reshape(-1, 3).astype(np.uint32))
    try: q.merge(); m = M.Manifold(q); return m if m.status() == M.Error.NoError and m.volume() > 0 else None
    except M.ManifoldError: return None
def boucher(v, f):
    """Ferme les bouts ouverts d'un tube, d'une durite ou d'un boîtier (servira d'outil de coupe, jamais de pièce). None pour une tôle : ses bouchons seraient aussi grands qu'elle."""
    E = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); K = np.sort(E, 1); _, inv, c = np.unique(K, axis=0, return_inverse=True, return_counts=True); b = E[c[inv.reshape(-1)] == 1]
    if not len(b) or c.max() > 2: return None
    nx = {}
    for x, y in b.tolist():
        if y in nx: return None
        nx[y] = x      # bord parcouru à l'envers
    B = []
    while nx:
        d = x = next(iter(nx)); L = [x]; x = nx.pop(x)
        while x != d:
            L.append(x); x = nx.pop(x, None)
            if x is None: return None
        B.append(L)
    if len(B) > 8: return None
    V, F, bouche = [v], [f], 0.; n = len(v)
    for L in B:
        L = np.array(L); m = np.roll(L, -1); c_ = v[L].mean(0); bouche += np.linalg.norm(np.cross(v[L] - c_, v[m] - c_), axis=1).sum(); V.append(c_[None]); F.append(np.c_[L, m, np.full(len(L), n)]); n += 1
    q = v[f]; return (np.vstack(V), np.vstack(F).astype(int)) if bouche < .22 * np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() else None
def outil(v, f):
    m = solide(v, f)
    if m is None and (b := boucher(v, f)) is not None: m = solide(*b)
    return m
def presque_ferme(f):
    """Volume fermé à quelques défauts près : la règle « première face vue de dos » y reste sûre."""
    _, c = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0, return_counts=True); return (c == 1).sum() < .02 * len(c)
def solides(R, jeu=0., enveloppe=False):
    """Réunion des volumes fermés des obstacles, gonflés de jeu ; enveloppe : coque convexe de chaque pièce. Les volumes imparfaits sont rendus à part."""
    import manifold3d as M; L = []; perdus = []
    for _, v, f in R:
        if enveloppe: L.append(M.Manifold.hull_points(v.astype(np.float32))) if not jeu else L.append(M.Manifold.hull_points(gonfle(v, f, jeu).astype(np.float32))); continue
        v, f = souder(v, f)
        for g in corps(v, f):
            w = gonfle(v, g, jeu) if jeu else v; m = outil(w, g) or (outil(v, g) if jeu else None)
            if m is None: perdus += [('', w, g)] if presque_ferme(g) else []
            else: L.append(m)
    return (M.Manifold.batch_boolean(L, M.OpType.Add) if L else None), perdus
def gonfle(v, f, jeu):
    p = v[f]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); N = np.zeros_like(v)
    for k in range(3): np.add.at(N, f[:, k], n)
    return v + N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None] * jeu
def de_manifold(m): g = m.to_mesh(); return A(g.vert_properties)[:, :3].astype(float), A(g.tri_verts).astype(int)
RAYS = np.array([(.31, .22, .925), (-.71, .61, -.35), (.12, -.93, .35)], np.float32); RAYS /= np.linalg.norm(RAYS, axis=1)[:, None]
def dedans(sc, FN, p):
    """Points à l'intérieur d'un ensemble de volumes fermés : la première face rencontrée est vue de dos."""
    c = np.zeros(len(p), int)
    for d in RAYS: h = sc.run(p.astype(np.float32), np.tile(d, (len(p), 1)), query='INTERSECT'); k = A(h) >= 0; c[k] += (FN[A(h)[k]] @ d > 0)
    return c >= 2
def fusion(R):
    v, f, o = [], [], 0
    for _, a, b in R: v.append(a); f.append(b + o); o += len(a)
    v, f = np.vstack(v), np.vstack(f); q = v[f]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); return v, f, n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
def segments(v, f):
    e = np.unique(np.sort(np.concatenate([f[:, :2], f[:, 1:], f[:, [2, 0]]]), 1), axis=0); a, b = v[e[:, 0]], v[e[:, 1]]; g = np.linalg.norm(b - a, axis=1) > 1e-3; return a[g], b[g]
def perces(sc, a, b):
    """Facettes de la scène percées par des segments."""
    w = b - a; l = np.linalg.norm(w, axis=1); r = sc.run(a.astype(np.float32), (w / l[:, None]).astype(np.float32), output=1); return np.unique(A(r['primID'])[(A(r['tfar']) < l) & (A(r['primID']) >= 0)].astype(int))
def rogner(v, f, h, ov, of, fn, pas=12.):
    """Coupe une tôle (surface ouverte) à la frontière d'un volume fermé : les arêtes sont coupées au point exact."""
    sc = scene(ov, of); lo, hi = ov.min(0) - 1, ov.max(0) + 1
    T_ = cKDTree(np.vstack([ov, ov[of].mean(1)]))
    for _ in range(5):       # affine les facettes voisines de la coupe
        t = v[f]; g = np.nonzero(((t.min(1) < hi) & (t.max(1) > lo)).all(1))[0]; L = np.linalg.norm(np.roll(t[g], -1, 1) - t[g], axis=2).max(1); g, L = g[L > pas], L[L > pas]
        if not len(g): break
        t = v[f[g]]; q = np.concatenate([t, (t + np.roll(t, -1, 1)) / 2, t.mean(1, keepdims=True)], 1); d = dedans(sc, fn, q.reshape(-1, 3)).reshape(-1, 7); e = T_.query(q.reshape(-1, 3), distance_upper_bound=60.)[0].reshape(-1, 7).min(1); g = g[(d.any(1) & ~d.all(1)) | (~d.all(1) & (e < L * .3))]
        if not len(g): break
        v, f, h = couper_aretes(v, f, h, g, pas)
    oa, ob = segments(ov, of)
    for fin in (6., 3., 1.5, 1.5, .8):       # ce qui perce une facette sans en toucher les coins : affiné sur place
        t = v[f]; z = np.nonzero(((t.min(1) < hi) & (t.max(1) > lo)).all(1))[0]
        if not len(z): break
        g = [z[perces(scene(v, f[z]), oa, ob)]]; q = f[z]; a_, b_ = v[q].reshape(-1, 3), v[np.roll(q, -1, 1)].reshape(-1, 3); w = b_ - a_; l = np.linalg.norm(w, axis=1); k = l > 1e-3; t_ = np.full(len(l), np.inf); t_[k] = A(sc.run(a_[k].astype(np.float32), (w[k] / l[k, None]).astype(np.float32), query='DISTANCE')); g.append(z[(t_ < l).reshape(-1, 3).any(1)])
        g = np.unique(np.concatenate(g)); g = g[(dedans(sc, fn, v[f[g]].reshape(-1, 3)).reshape(-1, 3).sum(1) == 0) & (np.linalg.norm(np.roll(v[f[g]], -1, 1) - v[f[g]], axis=2).max(1) > fin)] if len(g) else g
        if not len(g): continue
        v, f, h = couper_aretes(v, f, h, g, fin)
    for _ in range(3):       # contour de coupe assez fin pour suivre un arrondi
        d = dedans(sc, fn, v); s = d[f].sum(1); g = np.nonzero((s == 1) | (s == 2))[0]; g = g[np.linalg.norm(np.roll(v[f[g]], -1, 1) - v[f[g]], axis=2).max(1) > 5.]
        if not len(g): break
        v, f, h = couper_aretes(v, f, h, g, 5.)
    return decoupe(v, f, h, dedans(sc, fn, v), sc)
def decoupe(v, f, h, d, sc, recul=0.):
    """Retire les points d ; les arêtes à cheval sont coupées là où elles rencontrent la scène."""
    s = d[f].sum(1)
    if not s.any(): return v, f, h, 0
    garde = f[s == 0]; F = [garde]; mi = np.nonzero((s == 1) | (s == 2))[0]; q = f[mi]; un = s[mi] == 1; dd = d[q]; k = np.where(un, dd.argmax(1), (~dd).argmax(1)); r = np.arange(len(q)); a, b, c = q[r, k], q[r, (k + 1) % 3], q[r, (k + 2) % 3]   # a : sommet isolé
    E = np.vstack([np.c_[a, b], np.c_[a, c]]); K, inv = np.unique(np.sort(E, 1), axis=0, return_inverse=True); inv = inv.reshape(-1); de = d[K[:, 0]]; o_, i_ = np.where(de, K[:, 1], K[:, 0]), np.where(de, K[:, 0], K[:, 1]); w = v[i_] - v[o_]; l = np.linalg.norm(w, axis=1)
    if len(K): t_ = A(sc.run(v[o_].astype(np.float32), (w / l[:, None]).astype(np.float32), query='DISTANCE')); x = v[o_] + w * np.clip((np.where(t_ > l * 1.01, l, t_) - recul) / l, 0, 1)[:, None]
    else: x = np.zeros((0, 3))
    n = len(v); v2 = np.vstack([v, x]); h2 = np.vstack([h, (h[K[:, 0]] + h[K[:, 1]]) if len(K) else np.zeros((0, 3))]); l_ = np.linalg.norm(h2[n:], axis=1); h2[n:] /= np.maximum(l_, 1e-9)[:, None]; m = len(q); ab, ac = n + inv[:m], n + inv[m:]
    F += [np.c_[ab, b, c][un], np.c_[ab, c, ac][un], np.c_[a, ab, ac][~un]]; return v2, np.vstack(F), h2, int(s.sum())
def emonde(v, f, h, ov, of, part=.2):
    """Tôle contre tôle : coupe le morceau de v qui dépasse de l'autre côté de la surface o, s'il est petit et bien séparé du reste."""
    sc = scene(ov, of); lo, hi = ov.min(0) - 1, ov.max(0) + 1; oa, ob = segments(ov, of); v0, f0, h0 = v, f, h
    def coupees(a, b): w = b - a; l = np.linalg.norm(w, axis=1); k = l > 1e-3; t = np.full(len(l), np.inf); t[k] = A(sc.run(a[k].astype(np.float32), (w[k] / l[k, None]).astype(np.float32), query='DISTANCE')); return t < l
    for fin in (24., 12., 6., 4.):
        t = v[f]; z = np.nonzero(((t.min(1) < hi) & (t.max(1) > lo)).all(1))[0]
        if not len(z): return v0, f0, h0, 0
        q = f[z]; x = coupees(v[q].reshape(-1, 3), v[np.roll(q, -1, 1)].reshape(-1, 3)).reshape(-1, 3).any(1); x[perces(scene(v, q), oa, ob)] = True; g = z[x]; g = g[np.linalg.norm(np.roll(v[f[g]], -1, 1) - v[f[g]], axis=2).max(1) > fin]
        if len(g): v, f, h = couper_aretes(v, f, h, g, fin)
    E = np.unique(np.sort(np.concatenate([f[:, :2], f[:, 1:], f[:, [2, 0]]]), 1), axis=0); x = coupees(v[E[:, 0]], v[E[:, 1]])
    if not x.any(): return v0, f0, h0, 0
    G = E[~x]; n, l = connected_components(coo_matrix((np.ones(len(G)), (G[:, 0], G[:, 1])), shape=(len(v),) * 2), directed=False); q = v[f]; a = np.bincount(l[f].ravel(), np.repeat(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1), 3), n); petit = a < part * a.sum(); touche = np.zeros(n, bool); touche[l[E[x].ravel()]] = True; d = (petit & touche)[l]
    if not d.any() or a[petit & touche].sum() > part * a.sum(): return v0, f0, h0, 0
    return decoupe(v, f, h, d, sc, .8)
def emonder(P, id, motif, R=None, part=.2, essai=False):
    R = obstacles(P, id, motif) if R is None else R; p = P[id]; L0 = L = finis(p); tot = 0
    for _, ov, of, *_ in R:
        N = []; lo, hi = ov.min(0), ov.max(0)
        for mat, v, f, h in L:
            V, F, H, o = [], [], [], 0
            for g in corps(v, f):
                u, r = np.unique(g, return_inverse=True); a, b, c = v[u], r.reshape(-1, 3), h[u]
                if ((a.max(0) > lo) & (a.min(0) < hi)).all(): a, b, c, k = emonde(a, b, c, ov, of, part); tot += k
                if len(b): V.append(a); F.append(b + o); H.append(c); o += len(a)
            if V: N.append((mat, np.vstack(V), np.vstack(F), np.vstack(H)))
        L = N
    if tot and not essai: emballer(p, alleger(L0, L, R), 1.); oublier(id)
    return tot
def couper_aretes(v, f, h, g, pas):
    """Partage au milieu les arêtes plus longues que pas des triangles g ; les voisins suivent."""
    E = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1); K, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); L = np.linalg.norm(v[K[:, 0]] - v[K[:, 1]], axis=1); c = np.zeros(len(K), bool); c[inv[g].ravel()] = True; c &= L > pas
    for _ in range(8):       # la plus longue arête d'un triangle coupé l'est aussi : pas de triangle étiré
        t = c[inv].any(1); m = inv[t, L[inv[t]].argmax(1)]; z = c.sum(); c[m] = True
        if c.sum() == z: break
    ids = np.full(len(K), -1); ids[c] = len(v) + np.arange(c.sum()); x = (v[K[c, 0]] + v[K[c, 1]]) / 2; hx = h[K[c, 0]] + h[K[c, 1]]; hx /= np.maximum(np.linalg.norm(hx, axis=1), 1e-9)[:, None]; M = ids[inv]; n = (M >= 0).sum(1); F = [f[n == 0]]
    r = np.nonzero(n == 3)[0]; a, b, c_ = f[r].T; x0, x1, x2 = M[r].T; F += [np.c_[a, x0, x2], np.c_[x0, b, x1], np.c_[x2, x1, c_], np.c_[x0, x1, x2]]
    r = np.nonzero(n == 1)[0]; k = M[r].argmax(1); i = np.arange(len(r)); a, b, c_, x0 = f[r, k], f[r, (k + 1) % 3], f[r, (k + 2) % 3], M[r, k]; F += [np.c_[a, x0, c_], np.c_[x0, b, c_]]
    r = np.nonzero(n == 2)[0]; k = (M[r] < 0).argmax(1); a, b, c_ = f[r, k], f[r, (k + 1) % 3], f[r, (k + 2) % 3]; x1, x2 = M[r, (k + 1) % 3], M[r, (k + 2) % 3]; vv = np.vstack([v, x]); s = np.linalg.norm(vv[a] - vv[x1], axis=1) < np.linalg.norm(vv[b] - vv[x2], axis=1)
    F += [np.c_[x1, c_, x2], np.where(s[:, None], np.c_[a, b, x1], np.c_[a, b, x2]), np.where(s[:, None], np.c_[a, x1, x2], np.c_[b, x1, x2])]; return vv, np.vstack(F).astype(int), np.vstack([h, hx])
def ecart_bord(p, B):
    """Plus grande distance des points p au contour B (segments), échantillonné tous les 0,4 mm."""
    if not len(p) or not len(B): return 0.
    k = np.ceil(np.linalg.norm(B[:, 1] - B[:, 0], axis=1) / .4).astype(int) + 1; r = np.repeat(np.arange(len(k)), k); t = ((np.arange(len(r)) - np.repeat(np.r_[0, np.cumsum(k)[:-1]], k)) / np.maximum(k[r] - 1, 1))[:, None]; return cKDTree(B[r, 0] * (1 - t) + B[r, 1] * t).query(p)[0].max()
def alleger(L0, L, R=()):
    """Après une coupe, rend à la zone recoupée la densité qu'elle avait : seules les facettes nouvelles sont simplifiées."""
    import pymeshlab as ml; O = {m: (v, f) for m, v, f, _ in L0}; S = []; ob = [segments(x[1], x[2]) for x in R]; oc = [scene(x[1], x[2]) for x in R]; aire = lambda v, f: np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum(); croise = lambda v, f: sum(len(perces(scene(v, f), *x)) for x in ob) + sum(len(perces(x, *segments(v, f))) for x in oc)
    for mat, v, f, h in L:
        if mat in O:
            v0, f0 = O[mat]; v1, f1, h1 = kit.weld((v, f, h), hint=True); neuf = cKDTree(v0).query(v1, distance_upper_bound=.01)[0] > .005; z = neuf[f1].any(1)
            # une facette d'origine a trois points d'origine, mais aussi l'aire d'une facette d'origine
            if z.sum() > 300 and len(f1) > 1.04 * len(f0):
                K = np.sort(np.concatenate([f1[z][:, [0, 1]], f1[z][:, [1, 2]], f1[z][:, [2, 0]]]), 1); c = np.unique(K, axis=0, return_counts=True)[1]; n = int(max(len(f0) - (~z).sum(), 0) * 1.05 + .8 * (c == 1).sum())
                bord = lambda v, f: (lambda K: v[(lambda u, c: u[c == 1])(*np.unique(K, axis=0, return_counts=True))])(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1))
                a1, c1 = aire(v1, f1), croise(v1, f1); B1 = bord(v1, f1); B1 = np.concatenate([B1[:, 0], B1.mean(1)])
                while n < .85 * z.sum():       # le contour de coupe ne doit pas bouger de plus de 0,35 mm
                    M = ml.MeshSet(); M.add_mesh(ml.Mesh(v1, f1.astype(np.int32), f_scalar_array=z.astype(float))); M.compute_selection_by_condition_per_face(condselect='fq>0.5')
                    M.meshing_decimation_quadric_edge_collapse(targetfacenum=n, qualitythr=.5, planarquadric=True, planarweight=.02, preservenormal=True, preserveboundary=True, boundaryweight=12., preservetopology=True, optimalplacement=True, selected=True); c = M.current_mesh(); v2, f2 = c.vertex_matrix().copy(), c.face_matrix().astype(int).copy()
                    B2 = bord(v2, f2); e = ecart_bord(B1, B2)
                    if e < .4 and abs(aire(v2, f2) - a1) < .002 * a1 and croise(v2, f2) <= c1 + 2 and cKDTree(v1).query(v2)[0].max() < 12: d, i = cKDTree(v1).query(v2); h = np.where((d < 1.5)[:, None], h1[i], np.nan); v, f = v2, f2; break
                    n = int(n * 1.5)
        S.append((mat, v, f, h))
    return S
def tailler(P, id, motif, jeu=.15, enveloppe=False, mats=None, pas=12., R=None):
    R = obstacles(P, id, motif) if R is None else R
    if not R: return 0
    p = P[id]; R = [x for x in R if len(x[2])]; B, X = solides(R, jeu, enveloppe); L0 = L = finis(p); tot = 0; J = []
    if B is not None and not B.is_empty(): B = B.simplify(.12 if jeu > .1 else .04); J.append((B, *fusion([('', *de_manifold(B))])))
    if X: J.append((None, *fusion(X)))
    for B, bv, bf, fn in J:
        lo, hi = bv.min(0), bv.max(0); N = []
        for mat, v, f, h in L:
            if mats and not re.match(mats + r'\Z', mat): N.append((mat, v, f, h)); continue
            V, F, H, o = [], [], [], 0
            for g in corps(v, f):
                u, r = np.unique(g, return_inverse=True); a, b, c = v[u], r.reshape(-1, 3), h[u]
                if ((a.max(0) > lo) & (a.min(0) < hi)).all():
                    m = solide(a, b) if B is not None else None
                    if m is not None:
                        c_ = m - B; dv = m.volume() - c_.volume()
                        if dv > .5:
                            tot += 1; w, b = de_manifold(c_)
                            if not len(b): continue
                            d, i = cKDTree(a).query(w); c = np.where((d < 2e-3)[:, None], c[i], np.nan); a = w
                    else: a, b, c, k = rogner(a, b, c, bv, bf, fn, pas); tot += k
                if len(b): V.append(a); F.append(b + o); H.append(c); o += len(a)
            if V: N.append((mat, np.vstack(V), np.vstack(F), np.vstack(H)))
        L = N
    if tot: emballer(p, alleger(L0, L, R), 1.6); oublier(id)      # les points serrés le long de la coupe sont fondus
    return tot
def direction(d, v):
    """d : vecteur, 'int' (vers l'axe de la voiture) ou 'ext' ; éventuellement (sens, x, z) pour incliner ; ('rad', x, y) : en s'éloignant d'un axe vertical."""
    if d[0] == 'rad': D = np.c_[v[:, 0] - d[1], v[:, 1] - np.where(v[:, 1] >= 0, d[2], -d[2]), np.zeros(len(v))]; return D / np.maximum(np.linalg.norm(D, axis=1), 1e-6)[:, None]
    if isinstance(d, str): d = (d, 0, 0)
    if isinstance(d[0], str): s = np.where(v[:, 1] >= 0, 1., -1.) * (-1 if d[0] == 'int' else 1); D = np.c_[np.full(len(v), float(d[1])), s, np.full(len(v), float(d[2]))]
    else: D = np.tile(A(d, float), (len(v), 1))
    return D / np.linalg.norm(D, axis=1)[:, None]
def besoin(v, D, R, jeu, dmax):
    """Distance dont chaque sommet doit avancer suivant D pour passer devant l'obstacle."""
    ov, of, _ = fusion(R); h = A(scene(ov, of).run((v + D * dmax).astype(np.float32), (-D).astype(np.float32), query='DISTANCE')); s = dmax - h + jeu; return np.where((h < dmax + jeu) & (s > 0), s, 0.)
def etaler(v, D, s, R):
    """Raccorde le déplacement s aux sommets voisins, sur un rayon R mesuré en travers de D."""
    k = s > 0
    if not R or not k.any(): return s
    d0 = D[k].mean(0) if np.linalg.norm(D[k].mean(0)) > .5 else None
    if d0 is None: q = v * [1, 1, 1.]
    else: d0 /= np.linalg.norm(d0); q = v - (v @ d0)[:, None] * d0
    if d0 is None: q = np.c_[v[:, 0], np.sign(v[:, 1]) * 500, v[:, 2]]
    i = np.nonzero(k)[0]; _, u = np.unique(np.floor(q[i] / max(R / 12, .8)).astype(int), axis=0, return_inverse=True); u = u.reshape(-1); o = np.argsort(-s[i], kind='stable'); _, pr = np.unique(u[o], return_index=True); i = i[o[pr]]      # le plus grand besoin de chaque case suffit
    M = cKDTree(q[i]).sparse_distance_matrix(cKDTree(q), R, output_type='coo_matrix'); w = np.cos(np.clip(M.data / R, 0, 1) * np.pi / 2) ** 2; out = s.copy(); np.maximum.at(out, M.col, s[i][M.row] * w); return out
def suivre_cage(c, T, tours=30):
    """Points de contrôle d'une cage c pour que sa surface limite passe par T."""
    from cage import limite
    M = limite(c.Q, len(c.V))[0]; V = c.V + T - M @ c.V
    for _ in range(tours): V = V + (T - M @ V)
    return V
def pousser(P, id, motif, d, jeu=1., dmax=40., R=0., mats=None, zone=None):
    O = obstacles(P, id, motif, marge=2.)
    if not O: return 0
    p = P[id]; L = finis(p); CG = [Cage(V, Q, n) for _, V, Q, n in p.get('cages', ())]; V = np.vstack([c[0] for c in CG] + [x[1] for x in L]); D = direction(d, V); s = besoin(V, D, O, jeu, dmax); ok = np.ones(len(V), bool)
    if zone: ok &= A(zone(V), bool)
    s[~ok] = 0
    if not s.any(): return 0
    s = etaler(V, D, s, R); W = V + D * s[:, None]; out, o = [], 0; g = np.nan_to_num(np.abs(s) > .02)
    for k, c in enumerate(CG):      # la cage suit : sa surface lissée passe par les points déplacés
        n = len(c.V); mat, _, _, niv = p['cages'][k]; W_ = suivre_cage(c, W[o:o + n]); p['cages'][k] = (mat, W_, c.Q, niv); p['fini'][k] = reg._lisser(mat, W_, c.Q, niv); o += len(c[0])
    for mat, v, f, h in L:
        n = len(v); h = h.copy(); m = g[o:o + n]; t = m[f]; e = np.zeros(n, bool); e[f[t.any(1)].ravel()] = True; h[e] = np.nan; w = W[o:o + n] if not mats or re.match(mats + r'\Z', mat) else v; out.append((mat, w, f, h)); o += n
    emballer(p, out); oublier(id); return round(float(s.max()), 1)
def glisser(P, id, motif, d, jeu=1., dmax=60., avec=()):
    """Translation d'ensemble ; avec : pièces qui suivent."""
    O = obstacles(P, id, motif)
    if not O: return 0
    V = np.vstack([x[1] for x in P[id]['fini']]).astype(float); D = direction(d, V); s = besoin(V, D, O, jeu, dmax)
    if not s.any(): return 0
    deplacer(P, [id, *avec], direction(d, V[s.argmax()][None])[0] * s.max()); return round(float(s.max()), 1)
def deplacer(P, ids, t):
    for i in ids:
        for x in P[i]['fini']: x[1][:] = (x[1] + A(t)).astype(np.float32)
        if P[i].get('cages'): P[i]['cages'] = [(m, V + A(t), Q, n) for m, V, Q, n in P[i]['cages']]
        P[i]['glisse'] = [float(a + b) for a, b in zip(P[i].get('glisse', (0, 0, 0)), t)]; P[i].pop('_vf', None); oublier(i)      # les vis suivront
def ecarter(P, id, motif, jeu=2., R=45., tours=14, dmax=70., mats=None):
    O = obstacles(P, id, motif)
    if not O: return 0
    ov, of, fn = fusion(O); L = finis(P[id]); V = np.vstack([x[1] for x in L]); V0 = V.copy(); lo, hi = V.min(0) - 30, V.max(0) + 30; q = ov[of]; k = ((q.max(1) > lo) & (q.min(1) < hi)).all(1); q, n = q[k], fn[k]
    if not len(q): return 0
    a = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2; m = np.clip(np.ceil(a / 7), 1, 60).astype(int); i = np.repeat(np.arange(len(q)), m); r = np.random.default_rng(0).random((len(i), 2)); z = r.sum(1) > 1; r[z] = 1 - r[z]; S = q[i, 0] + (q[i, 1] - q[i, 0]) * r[:, :1] + (q[i, 2] - q[i, 0]) * r[:, 1:]; T = cKDTree(S); sc = scene(ov, of); tot = 0.
    for _ in range(tours):
        d, j = T.query(V, distance_upper_bound=dmax); pr = np.isfinite(d); ins = np.zeros(len(V), bool); ins[pr] = dedans(sc, fn, V[pr]); j = np.where(pr, j, 0); u = np.zeros_like(V); c = n[i[j]]
        u[ins] = (S[j] - V + c * jeu)[ins]; b = pr & ~ins & (d < jeu); u[b] = ((V - S[j]) / np.maximum(d, 1e-6)[:, None] * (jeu - d)[:, None])[b]; k = np.linalg.norm(u, axis=1); w = np.nonzero(k > .15)[0]
        if not len(w): break
        o = w[np.argsort(-k[w])]; _, pr_ = np.unique(np.floor(V[o] / 3).astype(int), axis=0, return_index=True); o = o[pr_]; M = cKDTree(V[o]).sparse_distance_matrix(cKDTree(V), R, output_type='coo_matrix'); c = np.cos(np.clip(M.data / R, 0, 1) * np.pi / 2) ** 2; e = c * k[o][M.row]
        num = np.zeros_like(V); den = np.zeros(len(V)); mx = np.zeros(len(V)); np.add.at(num, M.col, u[o][M.row] * e[:, None]); np.add.at(den, M.col, e); np.maximum.at(mx, M.col, c); V = V + num / np.maximum(den, 1e-9)[:, None] * mx[:, None]
    s = np.linalg.norm(V - V0, axis=1)
    if s.max() < .1: return 0
    out, o = [], 0
    for mat, v, f, h in L:
        nn = len(v); g = s[o:o + nn] > .02; h = h.copy(); e = np.zeros(nn, bool); e[f[g[f].any(1)].ravel()] = True; h[e] = np.nan; out.append((mat, V[o:o + nn] if not mats or re.match(mats + r'\Z', mat) else v, f, h)); o += nn
    emballer(P[id], out); oublier(id); return round(float(s.max()), 1)
# ---------- emboîtements : pour chaque couple restant, une des deux pièces cède la place
SOL = {}
def volume(P, id):
    """Volumes fermés de la pièce, en place : (réunion, volume, nombre de morceaux, part de surface fermée)."""
    if id not in SOL:
        import manifold3d as M
        v, f, *_ = maille(P, id); v, f = souder(v, f); L, a, t = [], 0., 0.
        for g in corps(v, f):
            q = v[g]; s_ = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum(); t += s_; m = outil(v, g)
            if m is not None: L.append(m); a += s_
        u = M.Manifold.batch_boolean(L, M.OpType.Add) if L else None; SOL[id] = (u, u.volume() if L else 0., len(L), a / max(t, 1e-9))
    return SOL[id]
def ferme(P, id): return volume(P, id)[3] > .6
def bouge(P, id): return P[id].get('cin') is not None
def traverse(m, tout): return sum(x.volume() > max(60., .03 * tout) for x in m.decompose())
def cede(id, cache, visible):
    """Part de matière qu'une pièce peut perdre : très peu quand elle se voit."""
    import regles; p = G_['P'][id] if 'P' in G_ else {}; p = G_['P'][p['ref'][0]] if p.get('ref') else p
    if p.get('cages') and len(p['cages']) == len(p['fini']): return 0.      # tôle en cage : c'est toujours l'autre pièce qui cède
    return visible if re.match(regles.INTACTES, id) else cache
def part_dedans(v, f, ov, of, fn, pas=8.):
    """Part de la surface v, f qui se trouve dans le volume o."""
    t = v[f]; tot = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum(); lo, hi = ov.min(0), ov.max(0); sc = scene(ov, of)
    for _ in range(7):
        t = t[((t.min(1) < hi) & (t.max(1) > lo)).all(1)]; g = np.linalg.norm(np.ptp(t, axis=1), axis=1) > pas
        if not g.any() or len(t) > 60000: break
        x = t[g]; m = (x + np.roll(x, -1, 1)) / 2; t = np.concatenate([t[~g], np.stack([x[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], x[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], x[:, 2]], 1), m])
    if not len(t): return 0.
    return np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)[dedans(sc, fn, t.mean(1))].sum() / tot
def arbitre(ab):
    """Laquelle des deux pièces cède la place ? Rend (perdante, gagnante, jeu) ou None. Une tige qui traverse perce ; une pièce posée prend l'empreinte de la plus grosse ; une pièce mobile n'est jamais entamée."""
    P = G_['P']; a, b = ab; fa, fb = ferme(P, a), ferme(P, b)
    if bouge(P, a) and bouge(P, b): return None
    if not fa and not fb: return arbitre_toles(P, a, b)
    if fa and fb:
        A_, B_ = volume(P, a), volume(P, b); x = A_[0] ^ B_[0]
        if x.volume() < 25: return None
        (s, S), (l, L) = sorted(((a, A_), (b, B_)), key=lambda t: t[1][1]); perce, pose = (l, s, .4), (s, l, .05)
        if bouge(P, s): T = [(l, s, 1.)]
        elif bouge(P, l): T = [(s, l, 1.)]
        else: c = S[0] - L[0]; T = [perce, pose] if c.volume() < .5 * S[1] or traverse(c, S[1]) > traverse(S[0], S[1]) else [pose, perce]
        return next((t for t in T if x.volume() <= cede(t[0], .12, .03) * volume(P, t[0])[1]), None)      # sinon trop de matière partirait : le croisement reste
    k, t = (a, b) if fa else (b, a)
    if bouge(P, t): return None
    v, f, lo, hi = maille(P, t); _, _, a_, b_ = maille(P, k); q = np.vstack([v, v[f].mean(1), v[f[:, :2]].mean(1), v[f[:, 1:]].mean(1)]); q = q[((q > a_) & (q < b_)).all(1)]
    ov, of, fn = fusion([('', *de_manifold(volume(P, k)[0]))])
    if len(q) and dedans(scene(ov, of), fn, q).any(): return (t, k, .9) if part_dedans(v, f, ov, of, fn) <= cede(t, .035, .004) else None
    e = np.unique(np.sort(np.concatenate([of[:, :2], of[:, 1:]]), 1), axis=0); x, y = ov[e[:, 0]], ov[e[:, 1]]; g = ((np.minimum(x, y) < hi) & (np.maximum(x, y) > lo)).all(1); x, y = x[g], y[g]; w = y - x; l = np.linalg.norm(w, axis=1); g = l > 1e-3; x, w, l = x[g], w[g], l[g]
    if not len(x): return None
    r = A(scene(v, f).run(x.astype(np.float32), (w / l[:, None]).astype(np.float32), query='DISTANCE')); return (t, k, .9) if (r < l).any() else None      # une tige passe au milieu d'une grande facette
def arbitre_toles(P, a, b):
    """Deux tôles : la moins visible perd le bout qui dépasse. Le vitrage et les panneaux extérieurs ne sont jamais entamés."""
    import regles; R = []
    for t, o in ((a, b), (b, a)):
        if re.match(regles.INTACTES, t) or bouge(P, t): continue
        v, f, lo, hi = maille(P, t); w, g, lo2, hi2 = maille(P, o); x = v[f]; z = ((x.min(1) < hi2) & (x.max(1) > lo2)).all(1)
        if not z.any() or not (len(perces(scene(v, f[z]), *segments(w, g))) or len(perces(scene(w, g), *segments(v, f[z])))): continue
        Q = dict(P); Q[t] = dict(P[t]); src = P[t].get('ref')
        if src: individualiser(Q, t)
        k = emonder(Q, t, '', [(o, w, g)], part=.07, essai=True); oublier(t)
        if k: R.append((k, t, o))
    return min(R)[1:] + (-1,) if R else None
G_ = {}
def charger_(f): import pickle; G_['P'] = pickle.load(open(f, 'rb'))
def un_(a):
    id, R = a; P = dict(G_['P']); P[id] = dict(P[id], fini=list(P[id]['fini'])); n = 0; t = time.time()
    for jeu in sorted({r[3] for r in R}, reverse=True):      # les tôles (-1) en dernier
        L = [r[:3] for r in R if r[3] == jeu]
        try: n += tailler(P, id, '', jeu=jeu, R=L) if jeu >= 0 else emonder(P, id, '', L, part=.07)
        except Exception as e: print('   emboîtement impossible :', id, [r[0] for r in L][:4], repr(e)[:80], flush=True)
    return id, P[id]['fini'] if n else None, n, time.time() - t
def emboiter(P, sauf, propre=26000):
    """Règle tous les croisements restants entre volumes, hors couples listés dans sauf (expressions régulières sur « a b »)."""
    import os, pickle, tempfile, multiprocessing as mp      # processus neufs : la bibliothèque de volumes ne survit pas à un fork
    SOL.clear(); G_['P'] = P; ids = list(P); B = np.array([np.r_[maille(P, i)[2], maille(P, i)[3]] for i in ids]); Q = []; no = [re.compile(x) for x in sauf]
    for i in range(len(ids)):
        g = np.nonzero((np.minimum(B[i, 3:], B[i + 1:, 3:]) - np.maximum(B[i, :3], B[i + 1:, :3]) > .4).all(1))[0] + i + 1; Q += [(ids[i], ids[j]) for j in g if not any(x.search(f'{ids[i]} {ids[j]}') or x.search(f'{ids[j]} {ids[i]}') for x in no)]
    ctx = mp.get_context('spawn'); tmp = tempfile.mkdtemp(); f1, f2 = f'{tmp}/a.pkl', f'{tmp}/b.pkl'; pickle.dump(P, open(f1, 'wb'))
    with ctx.Pool(os.cpu_count(), charger_, (f1,)) as ex: V = [x for x in ex.imap_unordered(arbitre, sorted(Q), chunksize=24) if x]
    D = {}
    for l, w, j in V: D.setdefault(l, {})[w] = j
    src = lambda i: P[i]['ref'][0] if P[i].get('ref') else i; ex_ = {}
    for i in P: ex_.setdefault(src(i), []).append(i)
    T = {}
    for s, L in ex_.items():
        if not any(i in D for i in L): continue
        def loc(i, w):       # obstacle w vu par l'exemplaire i, dans le repère de la source
            v, f, *_ = maille(P, w); r = P[i].get('ref'); v = (v - A(r[2], float)) * [1, r[1], 1] if r else v; return (w, v, f[:, ::-1] if r and r[1] < 0 else f, D[i][w])
        O = {i: [loc(i, w) for w in D.get(i, {})] for i in L}; sig = lambda x: tuple(np.round(np.r_[x[1].min(0), x[1].max(0)] / 3).astype(int)); E = {i: {sig(x) for x in O[i]} for i in L}; com = set.intersection(*E.values())
        if len(L) > 1 and any(E[i] - com for i in L):
            n = sum(len(x[3]) for x in P[s]['fini'])
            if n < propre:       # obstacles propres à un côté : chaque exemplaire reçoit son maillage
                for i in L:
                    if i != s: individualiser(P, i)
                for i in L: T[i] = [(w, *maille(P, w)[:2], D[i][w]) for w in D.get(i, {})]
                continue
            O = {i: [x for x in O[i] if sig(x) in com] for i in L}
        T[s] = O[s] if s in O and O[s] else next((x for x in O.values() if x), [])
    J = []; T = {k: x for k, x in T.items() if x}; pickle.dump(P, open(f2, 'wb'))
    with ctx.Pool(os.cpu_count(), charger_, (f2,)) as ex:
        for id, fini, n, dt in ex.imap_unordered(un_, sorted(T.items(), key=lambda t: -sum(len(x[2]) for x in t[1])), chunksize=1):
            if n: P[id]['fini'] = fini; P[id].pop('_vf', None); oublier(id)
            J.append(('emboiter', id, ' '.join(x[0] for x in T[id]), n, dt))
    SOL.clear(); [os.remove(x) for x in (f1, f2)]; os.rmdir(tmp); return J
def individualiser(P, id):
    """Donne son propre maillage à une pièce symétrique ou copiée."""
    p = P[id]; s, my, t = p['ref']; p['fini'] = [(mat, (v * [1, my, 1] + A(t, float)).astype(np.float32), reg._oct(reg._deoct(n) * [1, my, 1]), f[:, ::-1] if my < 0 else f.copy()) for mat, v, n, f in P[s]['fini']]; p['ref'] = None; p.update(cages=[(m, V * [1, my, 1] + A(t, float), Q[:, ::-1] if my < 0 else Q, n) for m, V, Q, n in P[s]['cages']]) if P[s].get('cages') else None; p.setdefault('ang', P[s].get('ang', 38)); oublier(id); MONDE.pop((id, id), None)
GESTES = dict(tailler=tailler, pousser=pousser, glisser=glisser, ecarter=ecarter)
def appliquer(P, strict=True):
    """Applique regles.REGLES dans l'ordre ; rend le compte rendu [(geste, pièce, obstacles, effet, secondes)]."""
    import regles; J = []
    for geste, cibles, motif, *r in regles.REGLES:
        k = dict(r[-1]) if r and isinstance(r[-1], dict) else {}; a = [x for x in r if not isinstance(x, dict)]; m = re.compile(cibles + r'\Z')
        L = [i for i in P if m.match(i) and not P[i].get('ref')]
        if not L and strict: raise KeyError('règle sans pièce : ' + cibles)
        for i in L:
            t = time.time()
            try: e = GESTES[geste](P, i, motif, *a, **k)
            except Exception as x: raise RuntimeError(f'{geste} {i} {motif}') from x
            J.append((geste, i, motif, e, time.time() - t))
    return J + (emboiter(P, regles.SAUF) if strict else [])
