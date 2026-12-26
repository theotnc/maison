"""Peau : enroule un motif dessiné à plat (mm) sur une surface facettée, avec plis adoucis. Sert à toute la carapace du robot : lames, jours, ouïes, nid d'abeille, trappes, vis."""
from meca import *
import relief as R_
def _plis(C, r):
    """Adoucit les plis de la grille le long de l'axe 0 ; rend la grille affinée."""
    out = [C[0]]
    for i in range(1, len(C) - 1):
        a, b = C[i] - C[i - 1], C[i + 1] - C[i]; la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1); c = np.einsum('ij,ij->i', a, b) / np.maximum(la * lb, 1e-9)
        if np.degrees(np.arccos(np.clip(c.min(), -1, 1))) < 5: out.append(C[i]); continue
        q = np.minimum(r, .42 * np.minimum(la, lb)); P0, P1 = C[i] - a / la[:, None] * q[:, None], C[i] + b / lb[:, None] * q[:, None]
        for t in (0, .36, .64, 1): out.append((1 - t) ** 2 * P0 + 2 * t * (1 - t) * C[i] + t * t * P1)
    return A(out + [C[-1]])
def trancher(m, k, c):
    """Coupe les triangles le long du plan coordonnée k = c, sans rien retirer."""
    v, f = m; d = v[:, k] - c; d = np.where(np.abs(d) < 1e-5, 0, d); t = d[f]; x = (t.min(1) < 0) & (t.max(1) > 0)
    if not x.any(): return m
    G, g, u = [f[~x]], f[x], t[x]; z = (u == 0).any(1); nv = len(v); N = []
    def rang(g, u, r): i = np.arange(len(g)); return [g[i, (r + j) % 3] for j in range(3)], [u[i, (r + j) % 3] for j in range(3)]
    def pt(a, b, da, db): return v[a] + (v[b] - v[a]) * (da / (da - db))[:, None]
    if z.any(): (a, b, c_), (da, db, dc) = rang(g[z], u[z], (u[z] == 0).argmax(1)); e = nv + np.arange(len(a)); N.append(pt(b, c_, db, dc)); nv += len(a); G += [np.c_[a, b, e], np.c_[a, e, c_]]
    if (~z).any():
        g, u = g[~z], u[~z]; p = u > 0; s = p.sum(1) == 1; r = np.where(s, p.argmax(1), (~p).argmax(1)); (a, b, c_), (da, db, dc) = rang(g, u, r); e1 = nv + np.arange(len(a)); e2 = e1 + len(a); N += [pt(a, b, da, db), pt(a, c_, da, dc)]; G += [np.c_[a, e1, e2], np.c_[e1, b, c_], np.c_[e1, c_, e2]]
    return np.vstack([v, *N]), np.vstack(G)
class Peau:
    """C : grille (lignes le long du membre, colonnes en travers). coeur : point intérieur, la normale s'en éloigne. Coordonnées du motif : x en travers (0 au milieu), y le long (0 en haut)."""
    def __init__(s, C, r=7., coeur=None):
        C = A(C, float); C = np.swapaxes(_plis(np.swapaxes(_plis(C, r), 0, 1), r), 0, 1); s.C = C
        X = np.linalg.norm(np.diff(C, axis=1), axis=2).mean(0); Y = np.linalg.norm(np.diff(C, axis=0), axis=2).mean(1); s.x = np.r_[0, np.cumsum(X)]; s.l = s.x[-1]; s.x = s.x - s.l / 2; s.y = np.r_[0, np.cumsum(Y)]; s.h = s.y[-1]
        n = np.cross(C[:-1, 1:] - C[1:, :-1], C[1:, 1:] - C[:-1, :-1]); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]; N = np.zeros_like(C)
        for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)): N[i:i + n.shape[0], j:j + n.shape[1]] += n
        N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; g = C.reshape(-1, 3).mean(0); s.coeur = g if coeur is None else A(coeur, float)
        if np.einsum('ijk,ijk->', N, C - s.coeur) < 0: N = -N
        s.N = N; i, j = len(C) // 2, C.shape[1] // 2; T = np.cross(C[min(i, len(C) - 2), min(j + 1, C.shape[1] - 1)] - C[min(i, len(C) - 2), j - 1], C[i + 1 if i + 1 < len(C) else i] [j] - C[i - 1][j]); s.droit = T @ N[i, j] > 0
        tw = np.linalg.norm(C[:-1, :-1] + C[1:, 1:] - C[1:, :-1] - C[:-1, 1:], axis=2).max(); s.pas = 60. if tw > 3 else 1e9
    def _uv(s, x, y):
        i = np.clip(np.searchsorted(s.x, x) - 1, 0, len(s.x) - 2); j = np.clip(np.searchsorted(s.y, y) - 1, 0, len(s.y) - 2); return i, j, (x - s.x[i]) / np.maximum(s.x[i + 1] - s.x[i], 1e-9), (y - s.y[j]) / np.maximum(s.y[j + 1] - s.y[j], 1e-9)
    def _bi(s, T, x, y): i, j, u, v = s._uv(x, y); u, v = u[:, None], v[:, None]; return (T[j, i] * (1 - u) + T[j, i + 1] * u) * (1 - v) + (T[j + 1, i] * (1 - u) + T[j + 1, i + 1] * u) * v
    def p(s, x, y, z=0.): x, y = np.atleast_1d(A(x, float)), np.atleast_1d(A(y, float)); return (s._bi(s.C, x, y) + s._bi(s.N, x, y) * np.reshape(z, (-1, 1)))[0]
    def n(s, x, y): x, y = np.atleast_1d(A(x, float)), np.atleast_1d(A(y, float)); return unit(s._bi(s.N, x, y)[0])
    def long(s, x, y): return unit(s.p(x, y - 4) - s.p(x, y + 4))
    def enroule(s, m):
        """Plie un maillage dessiné à plat (x, y, hauteur) sur la peau."""
        a, b = m[0].min(0), m[0].max(0)
        for k, L in ((0, s.x), (1, s.y)):
            L = [c for c in L[1:-1] if a[k] + .02 < c < b[k] - .02]
            if s.pas < 1e6: L += [c for c in np.arange(np.ceil(a[k] / s.pas) * s.pas, b[k], s.pas) if a[k] + .02 < c < b[k] - .02 and (not L or min(abs(c - q) for q in L) > 8)]
            for c in L: m = trancher(m, k, c)
        v, f = m; return s._bi(s.C, v[:, 0], v[:, 1]) + s._bi(s.N, v[:, 0], v[:, 1]) * v[:, 2:3], f if s.droit else f[:, ::-1]
    def forme(s, pts): return Polygon([(u * s.l / 2, v * s.h) for u, v in pts])
    def ligne(s, pts): return LineString([(u * s.l / 2, v * s.h) for u, v in pts])
    def solide(s, pg, z, ep, bev=2.4, bevb=0): return s.enroule(extrude(pg, ep, bev, o=(0, 0, z), bevb=bevb))
    def visse(s, x, y, z, r=6., creuse=True): return vis(s.p(x, y, z), s.n(x, y), r, creuse=creuse)
    def pose(s, m, x, y, z=0.):
        """Pose une petite pièce rigide (dessinée z vers l'extérieur, y vers le haut du membre)."""
        return place(m, s.p(x, y, z), s.n(x, y), s.long(x, y))
    def tube(s, pts, r, mat=None, seg=12): p = A([s.p(x, y, z) for x, y, z in smooth(A(pts, float), 8)]); return tube(p, r, seg)
def grille(a, b, secs):
    """Grille d'un membre : axe de a vers b, sections (t, [(dx, dy) ou (dx, dy, dz), …])."""
    a, b = A(a, float), A(b, float); return A([[a + (b - a) * t + v3(*q, *([0] if len(q) == 2 else [])) for q in S] for t, S in secs])
def _pieces(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > 90]
def coins(p, r=5.):
    """Coins cassés à 45°."""
    q = p.buffer(-r, join_style=2, mitre_limit=8).buffer(r, join_style=3); return q if not q.is_empty else p
def coupe(p0, p1, cran=0., ou=.5, l=None):
    """Ligne de découpe avec un décrochement à 45° (cran en mm)."""
    p0, p1 = A(p0, float), A(p1, float)
    if not cran: return LineString([p0, p1])
    d = p1 - p0; L = np.linalg.norm(d); d /= L; w = A([-d[1], d[0]]); m = p0 + d * L * ou; e = abs(cran) / 2; return LineString([p0, m - d * e, m + d * e + w * cran, p1 + w * cran])
def hexa(P, pas=13., jour=.80):
    """Plaque à nid d'abeille découpée dans le polygone P."""
    x0, y0, x1, y1 = P.bounds; bord = P.buffer(-3.2, join_style=2); H = []; dy = pas * .866
    for j in range(int((y1 - y0) / dy) + 2):
        for i in range(int((x1 - x0) / pas) + 2):
            c = (x0 + pas * (i + .5 * (j % 2)), y0 + dy * j); h = Polygon([(c[0] + pas * .577 * jour * np.cos(np.radians(60 * k + 30)), c[1] + pas * .577 * jour * np.sin(np.radians(60 * k + 30))) for k in range(6)])
            if bord.contains(h): H.append(h)
    return P.difference(unary_union(H)) if H else P
def blinde(geo, S, F, coupes=(), fen=(), grav=(), sur=(), mat='carrosse', ep=11., z=5., jour=4.6, dessous='acier_robot', lisere=None, vis_=True, rv=5.5, etages=(0, 3, 5, 1), bord=5., graine=1, deb=6., relief=None, amax=30000.):
    """Blindage complet posé sur la peau S. F : contour ; coupes : lignes de séparation ; fen : (type, polygone) ouïes, nid, meca, trappe, fente ; grav : lignes gravées ; sur : (polygone, épaisseur, matière) rapportés ; lisere : (matière, morceau du contour)."""
    rg = np.random.default_rng(graine); u = relief if relief is not None else float(np.clip(ep / 11., .36, 1.15)); garde = unary_union([p for _, p in fen] + [p for p, _, _ in sur] + [l.buffer(2) for l in grav] + [c.buffer(3) for c in coupes]); F0 = F
    if u: F = R_.encocher(F, rg, u, garde)
    if dessous: F, F0 = F0, F; ajoute(geo, dessous, S.solide(coins(F.buffer(deb, join_style=2, mitre_limit=3), 6), -9, 9 + z - 1.2, 2.2, 2.2)); F = F0
    J = [c.buffer(jour / 2, cap_style=2, join_style=2) for c in coupes] + [p.buffer(3.6, join_style=2) for _, p in fen]; C = F.difference(unary_union(J)) if J else F; V = []
    GR = unary_union([l.buffer(1.5, cap_style=2, join_style=2) for l in grav]) if grav else None
    for i, q in enumerate(sorted([p for q in _pieces(C) for p in (R_.fendre(q, amax * u * u, rg, u, jour, unary_union([p for _, p in fen] + [p for p, _, _ in sur] + list(grav))) if u else [q])], key=lambda q: -q.area)):
        q = coins(q, bord if q.area > 4000 else 2.5); e = etages[i % len(etages)]; h = ep + e
        for q in _pieces(q):
            if GR is not None and GR.intersects(q):
                ajoute(geo, mat, S.solide(q, z, h - 3.2, .6)); [ajoute(geo, mat, S.solide(k, z + h - 3.3, 3.3, 1.3)) for k in _pieces(q.difference(GR))]
            else: ajoute(geo, mat, S.solide(q, z, h, 2.6))
            if vis_ and q.area > 5000:
                r = q.buffer(-13, join_style=2)
                if r.geom_type == 'Polygon' and not r.is_empty:
                    P = []
                    for p in list(r.simplify(6).exterior.coords)[:-1]:
                        if all(np.hypot(p[0] - o[0], p[1] - o[1]) > 58 for o in P) and (GR is None or GR.distance(Point(p)) > rv * 1.4): P.append(p)
                    for p in P: ajoute(geo, 'boulon', S.visse(*p, z + h - 1.2, rv))
            if u and q.area > 5200 * u * u: R_.habiller(geo, S, q, z + h, mat, rg, u, unary_union([p for _, p in fen] + [p for p, _, _ in sur] + ([GR] if GR is not None else [])), ajoute, extrude, turn, cyl)
    for t, p in fen: fenetre(geo, S, t, p, z, ep, rg)
    for p, e, m in sur: ajoute(geo, m, S.solide(coins(p, min(4, p.area ** .5 * .12)), z + ep + 2.6 if m != mat else z + ep - 1, e + 3, min(2.6, e * .4)))
    if lisere:
        m, zone = lisere; R = F.buffer(-2, join_style=2).difference(F.buffer(-9, join_style=2)); R = R.intersection(zone) if zone is not None else R; [ajoute(geo, m, S.solide(q, z + ep - 1.5, 5., 1.4)) for q in _pieces(R)]
def fenetre(geo, S, t, p, z, ep, rg):
    x0, y0, x1, y1 = p.bounds; w, h = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if t in ('ouies', 'nid'): [ajoute(geo, 'alu_robot' if t == 'nid' else 'acier_robot', S.solide(q, z - 1, ep + 3.5, 1.6)) for q in _pieces(p.buffer(1.6, join_style=2).difference(p.buffer(-4.2, join_style=2)))]
    if t == 'ouies':
        vert = h >= w; L = h if vert else w; n = max(3, int(L / 15)); pas = L / n; i = p.buffer(-3, join_style=2)
        for k in range(n):
            a = (y0 if vert else x0) + pas * (k + .12); q = (rect(x0, a, x1, a + pas * .66, 0) if vert else rect(a, y0, a + pas * .66, y1, 0)).intersection(i)
            for q in _pieces(q) if q.area > 90 else []:
                v, f = extrude(q, 3.6, .8, bevb=.4); v = v.copy(); c = (v[:, 1] if vert else v[:, 0]) - a; v[:, 2] += z - 1 + c / pas * (ep + 1) * .95; ajoute(geo, 'alu_robot', S.enroule((v, f)))
    elif t == 'nid': [ajoute(geo, 'graphite', S.solide(q, z + 1.5, 5.2, .7)) for q in _pieces(hexa(p.buffer(-3, join_style=2)))]
    elif t == 'fente': ajoute(geo, 'laiton', S.solide(p.buffer(-3.2, join_style=1), z - 1, ep * .55, 1.4))
    elif t == 'trappe':
        q = coins(p.buffer(-1.2, join_style=2), 4); m = min(w, h); s = rect(cx - w * .16, cy - h * .07, cx + w * .16, cy + h * .07, m * .05); ajoute(geo, 'titane', S.solide(q.difference(s), z, ep - 2.5, 1.8)); ajoute(geo, 'graphite', S.solide(s.buffer(1), z, 3, .5)); ajoute(geo, 'chrome', S.enroule(cyl((cx - w * .15, cy, z + 5.5), (cx + w * .15, cy, z + 5.5), min(2.8, h * .03 + 1), seg=10)))
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            c = (cx + a * (w / 2 - 11), cy + b * (h / 2 - 11))
            if p.buffer(-7).contains(Point(c)): ajoute(geo, 'laiton', S.visse(*c, z + ep - 3.2, 4.2))
    elif t == 'meca':      # logement ouvert : fond sombre, tubes, bride, raccords, petit pignon
        [ajoute(geo, 'acier_robot', S.solide(q, z - 1, ep + 2.5, 1.6)) for q in _pieces(p.buffer(1.6, join_style=2).difference(p.buffer(-3.6, join_style=2)))]; vert = h >= w; L, l = (h, w) if vert else (w, h); n = max(2, int(l / 19)); mats = ['chrome', 'cuivre', 'laiton', 'acier_robot', 'durite']
        for k in range(n):
            e = -l / 2 + l * (k + .8) / (n + .6); r = min(5.6, l / n * .30); P = lambda s_, zz: (cx + e, cy + s_ * (L / 2 - 6), zz) if vert else (cx + s_ * (L / 2 - 6), cy + e, zz); ajoute(geo, mats[int(rg.integers(5))], S.enroule(cyl(P(-1, z + r), P(1, z + r), r, seg=12)))
            for s_ in (-.62, .62) if L > 60 else (0,): a, b = P(s_ - .10, z + r), P(s_ + .10, z + r); ajoute(geo, 'laiton' if k % 2 else 'alu_robot', S.enroule(cyl(a, b, r * 1.5, seg=6)))
        if L > 70: q = (rect(cx - l / 2 + 4, cy - 7, cx + l / 2 - 4, cy + 7, 2) if vert else rect(cx - 7, cy - l / 2 + 4, cx + 7, cy + l / 2 - 4, 2)); ajoute(geo, 'acier_robot', S.solide(q, z + 6, 6, 1.4)); ajoute(geo, 'boulon', *[S.visse(*(((cx + s_ * l * .33, cy) if vert else (cx, cy + s_ * l * .33))), z + 11.5, 4.) for s_ in (-1, 1)])
