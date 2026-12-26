"""Vocabulaire mécanique du robot : visserie, moyeux, vérins, plaques blindées, durites. Tout est en millimètres, dans le repère de la pose de repos."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outils'))
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from kit import *
A = np.asarray
G = {}          # id -> dict(os, geo {matière: maillage}, …)
SOUPLES = []    # durites entre deux os
VERINS = []     # vérins entre deux os

def v3(*p): return A(p, float)
def unit(v): v = A(v, float); return v / np.linalg.norm(v)
def ajoute(geo, mat, *ms):
    geo.setdefault(mat, []).extend(ms)
ECH = {}      # os -> (centre du dessin, centre réel, échelle) : rempli par les modules des membres, vide ailleurs
def _pt(os_, p): e = ECH.get(os_); p = A(p, float); return p if e is None else e[1] + (p - e[0]) * e[2]
def _k(*o): return max([ECH[x][2] for x in o if x in ECH] or [1.])
def piece(id, os_, geo, cote='', **k):
    """Déclare une pièce ; cote='d' crée aussi la jumelle de gauche."""
    g = {m: join(*l) if isinstance(l, list) else l for m, l in geo.items() if l is not None and len(l)}
    if os_ in ECH: g = {m: (_pt(os_, x[0]), *x[1:]) for m, x in g.items()}
    q = (lambda c: os_[:-1] if os_.endswith('*') else os_ + c)
    if cote: G[id + '_d'] = dict(os=q('_d'), geo=g, **k); G[id + '_g'] = dict(os=q('_g'), geo={m: mirror(x) for m, x in g.items()}, **k)
    else: G[id] = dict(os=os_, geo=g, **k)

# ---------- visserie
def vis(p, d, r=9, h=None, creuse=False):
    """Vis posée sur une face : rondelle, tête hexagonale chanfreinée ou tête cylindrique à six pans creux."""
    h = r * .72 if h is None else h; n = 6
    if creuse:
        k = ring([(r * .52, h * .35), (r * .52, h), (r * .92, h), (r * .92, 0), (0.01, 0), (0.01, h * .35)], .5, 20); m = k
    else:
        t = np.radians(np.arange(6) * 60 + 11); s = lambda q, z: np.c_[q * np.cos(t), q * np.sin(t), np.full(6, z)]
        m = join(turn([(0, 0), (r * 1.28, 0), (r * 1.28, r * .16), (0, r * .16)], .3, 20), loft([s(r, r * .16), s(r, h * .82), s(r * .86, h)]))
    return place(m, p, d)
def couronne(c, a, R, n, r=9, a0=0, creuse=True):
    """Vis réparties sur un cercle autour de l'axe a."""
    a = unit(a); M = frame(a); out = []
    for x, y in bolt_circle(R, n, a0): out.append(vis(A(c, float) + M @ v3(x, y, 0), a, r, creuse=creuse))
    return join(*out)

# ---------- moyeux d'articulation
def moyeu(geo, c, a, r, L, dents=0, faces=(1, 1), clair='alu_robot', sombre='acier_robot', n=8):
    """Articulation : corps cannelé, joues usinées, couronne de vis, écrou central, joint d'étanchéité."""
    c = A(c, float); a = unit(a); h = L / 2; P = lambda m: place(m, c, a)
    corps = [(0, -h + 14), (r * .80, -h + 14), (r * .80, -h + 30), (r, -h + 34), (r, -h * .42), (r * .93, -h * .42 + 5), (r * .93, h * .42 - 5), (r, h * .42), (r, h - 34), (r * .80, h - 30), (r * .80, h - 14), (0, h - 14)]
    ajoute(geo, sombre, P(turn(corps, 2.2, 64)))
    if dents:
        t = [extrude(Polygon([(r * .90, -r * .055), (r * 1.0, -r * .04), (r * 1.0, r * .04), (r * .90, r * .055)]), h * .78, 2) for _ in range(1)]
        ajoute(geo, clair, P(join(*[rot(move(t[0], 0, 0, -h * .39), 'z', 360 * i / dents) for i in range(dents)])))
    for s, on in zip((1, -1), faces):
        if not on: continue
        Q = lambda m: place(m, c + a * s * (h - 14), a * s)
        ajoute(geo, clair, Q(ring([(r * .30, 0), (r * .30, 9), (r * .40, 14), (r * .68, 14), (r * .74, 8), (r * .74, 0)], 1.4, 64)))
        ajoute(geo, 'laiton', Q(turn([(0, 0), (r * .26, 0), (r * .26, 12), (r * .17, 18), (0, 18)], 1.5, 40)))
        ajoute(geo, 'boulon', couronne(c + a * s * (h - 1), a * s, r * .54, n, max(5, r * .062)))
        ajoute(geo, 'caoutchouc', Q(ring([(r * .75, -2), (r * .75, 4), (r * .795, 4), (r * .795, -2)], .8, 64)))

# ---------- vérins : le corps suit l'os a, la tige suit l'os b, chacun vise l'autre
def verin(id, os_a, pa, os_b, pb, r=34, cote='', ax_a=(0, 1, 0), corps='acier_robot', course=.52, prises=1):
    pa, pb = _pt(os_a, pa), _pt(os_b, pb); r = r * _k(os_a, os_b); L = np.linalg.norm(pb - pa); n = L * course; g, t = {}, {}
    # corps, origine en pa, axe +z
    ajoute(g, corps, turn([(0, r * .9), (r * .80, r * .9), (r, r * 1.2), (r, r * 1.75), (r * .93, r * 1.85), (r * .93, n - r * 1.3), (r * 1.06, n - r * 1.2), (r * 1.06, n - r * .55), (r * .8, n - r * .5), (0, n - r * .5)], 1.6, 40))
    ajoute(g, 'alu_robot', ring([(r * .5, n - r * .62), (r * .5, n), (r * .72, n), (r * .82, n - r * .14), (r * .82, n - r * .62)], 1., 36))
    for z in (.32, .62): ajoute(g, 'alu_robot', ring([(r * .92, n * z), (r * .92, n * z + 9), (r * 1.07, n * z + 7), (r * 1.07, n * z + 2)], .8, 40))
    ajoute(g, 'boulon', couronne((0, 0, n - r * .55), (0, 0, 1), r * .93, 6, r * .10, creuse=True))
    d = unit(pb - pa); M = frame(d); o = M.T @ unit(ax_a)
    chape = lambda s: join(place(ring([(r * .34, -r * .5), (r * .34, r * .5), (r * .82, r * .5), (r * .82, -r * .5)], 1.6, 40), (0, 0, 0), o))
    ajoute(g, 'acier_robot', chape(1), cyl((0, 0, r * .55), (0, 0, r * 1.05), r * .52, r * .70))
    ajoute(g, 'boulon', place(turn([(0, -r * .62), (r * .30, -r * .62), (r * .30, r * .62), (0, r * .62)], 1, 24), (0, 0, 0), o))
    if prises:
        q = unit(np.cross(o, [0, 0, 1]));
        for z in (r * 2.3, n - r * 2.): ajoute(g, 'laiton', cyl(q * r * .8 + v3(0, 0, z), q * r * 1.42 + v3(0, 0, z), r * .20, seg=6), cyl(q * r * 1.35 + v3(0, 0, z), q * r * 1.75 + v3(0, 0, z), r * .13))
        ajoute(g, 'durite', tube([q * r * 1.7 + v3(0, 0, r * 2.3), q * r * 2.0 + v3(0, 0, r * 2.6), q * r * 1.75 + v3(0, 0, n * .5), q * r * 2.0 + v3(0, 0, n - r * 2.3), q * r * 1.7 + v3(0, 0, n - r * 2.)], r * .115, smo=8))
    # tige, origine en pb, axe +z vers pa
    ajoute(t, 'chrome', cyl((0, 0, r * .6), (0, 0, L * .80), r * .46, seg=40))
    ajoute(t, 'acier_robot', place(ring([(r * .30, -r * .44), (r * .30, r * .44), (r * .74, r * .44), (r * .74, -r * .44)], 1.6, 40), (0, 0, 0), frame(-d).T @ unit(ax_a)), turn([(0, r * .5), (r * .62, r * .5), (r * .62, r * 1.05), (r * .46, r * 1.3), (0, r * 1.3)], 1.4, 36))
    ajoute(t, 'boulon', place(turn([(0, -r * .56), (r * .26, -r * .56), (r * .26, r * .56), (0, r * .56)], 1, 24), (0, 0, 0), frame(-d).T @ unit(ax_a)))
    g = {m: join(*l) for m, l in g.items()}; t = {m: join(*l) for m, l in t.items()}; My = np.diag([1., -1., 1.])
    for s in (('_d', '_g') if cote else ('',)):
        q = pa.copy(), pb.copy(), g, t
        if s == '_g':      # la jumelle est un vrai miroir : maillages retournés
            q = pa * [1, -1, 1], pb * [1, -1, 1], *[{m: _miroir_axe(x, frame(e), frame(e * [1, -1, 1])) for m, x in gg.items()} for gg, e in ((g, d), (t, -d))]
        a_, b_ = (o[:-1] if o.endswith('*') else o + s for o in (os_a, os_b))      # « os* » : os central, commun aux deux côtés
        G[id + '_corps' + s] = dict(os=a_, geo=q[2], verin=(id + s, 0)); G[id + '_tige' + s] = dict(os=b_, geo=q[3], verin=(id + s, 1))
        VERINS.append(dict(id=id + s, a=a_, b=b_, pa=q[0], pb=q[1]))
def colonne(id, os_a, pa, os_b, pb, r, n, l, cote='', ax_a=(0, 1, 0), pas=.13):
    """Vérin télescopique à n fourreaux de longueur l : le premier tient à os_a, le dernier à os_b, les autres se partagent la course."""
    pa, pb = A(pa, float), A(pb, float); d = unit(pb - pa); o = frame(d).T @ unit(ax_a); F = []
    for k in range(n):
        q = r * max(1 - pas * k, .34); g = {}; b = q * .82; ajoute(g, 'acier_robot' if k == 0 else 'chrome' if k % 2 or k == n - 1 else 'alu_robot', ring([(b * .8, 0), (b * .8, l - q * .3), (q * .94, l - q * .3), (q, l - q * .5), (q, q * .3), (q * .94, 0)], 1., 40)); ajoute(g, 'laiton' if k % 2 else 'alu_robot', ring([(q * .90, l - q * .75), (q * .90, l), (q * 1.02, l), (q * 1.12, l - q * .16), (q * 1.12, l - q * .75)], 1., 40))
        if k in (0, n - 1): z = 0. if k == 0 else l; ajoute(g, 'acier_robot', place(ring([(q * .34, -q * .5), (q * .34, q * .5), (q * .95, q * .5), (q * .95, -q * .5)], 1.4, 36), (0, 0, z), o)); ajoute(g, 'boulon', place(turn([(0, -q * .64), (q * .32, -q * .64), (q * .32, q * .64), (0, q * .64)], 1, 24), (0, 0, z), o))
        if k == 0 and r > 20: ajoute(g, 'boulon', couronne((0, 0, l), (0, 0, 1), q * 1.0, 8, q * .09)); ajoute(g, 'laiton', cyl((q * .9, 0, q * 2.2), (q * 1.5, 0, q * 2.2), q * .2, seg=6))
        F.append({m: join(*x) for m, x in g.items()})
    for s in (('_d', '_g') if cote else ('',)):
        a_, b_ = (x[:-1] if x.endswith('*') else x + s for x in (os_a, os_b)); f = A([1., -1., 1.]) if s == '_g' else 1.
        for k, g in enumerate(F): G[f'{id}_f{k}{s}'] = dict(os=a_, geo={m: _miroir_axe(x, frame(d), frame(d * f)) for m, x in g.items()} if s == '_g' else g, verin=(id + s, k))
        VERINS.append(dict(id=id + s, a=a_, b=b_, pa=pa * f, pb=pb * f, n=n, l=l))
def _miroir_axe(m, F, F2):
    """Miroir en y d'un maillage exprimé dans le repère F, réexprimé dans F2."""
    v = (m[0] @ F.T) * [1, -1, 1]; return (v @ F2, m[1][:, ::-1])

# ---------- plaques
def plaque(pg, ep, o, d, up=(0, 0, 1), bev=3.5, gorge=None, vis_=(), rv=7, relief=None):
    """Plaque blindée chanfreinée posée en o, normale d. gorge : (retrait, largeur, profondeur) d'une rainure périphérique ; relief : liste de (polygone, hauteur)."""
    m = [extrude(pg, ep, bev)]
    if gorge:
        a, l, p = gorge; q = pg.buffer(-a, join_style=2); r = q.buffer(-l, join_style=2)
        if not r.is_empty: m = [extrude(pg, ep - p, 0, bevb=bev), extrude(pg.difference(q), p, bev * .8, o=(0, 0, ep - p), bevb=0), extrude(r, p, min(bev * .8, p * .6), o=(0, 0, ep - p), bevb=0)]
    for g, h in relief or (): m.append(extrude(g, h, min(h * .45, 3), o=(0, 0, ep - .5), bevb=0))
    b = [vis((x, y, ep), (0, 0, 1), rv, creuse=True) for x, y in vis_]
    return place(join(*m), o, d, up), place(join(*b), o, d, up) if b else None
def pose(geo, mat, pl):
    ajoute(geo, mat, pl[0])
    if pl[1] is not None: ajoute(geo, 'boulon', pl[1])
def P2(*pts, r=0): return Polygon(fillet(pts, r, True, 5)) if (hasattr(r, '__len__') or r) else Polygon(pts)
def fentes(x0, x1, y0, y1, n, k=.55, r=None):
    """n fentes verticales arrondies réparties entre x0 et x1."""
    p = (x1 - x0) / n; w = p * k; return unary_union([rect(x0 + p * (i + .5) - w / 2, y0, x0 + p * (i + .5) + w / 2, y1, r if r is not None else w * .42) for i in range(n)])

# ---------- durites souples entre deux os (deux matrices mêlées le long du tube)
def souple(id, os_a, os_b, pts, r=11, mat='durite', cote='', embouts=True, w=None):
    r = r * _k(os_a, os_b); q = np.linspace(0, 1, len(pts)); p = smooth(A([_pt(os_a, x) * (1 - u) + _pt(os_b, x) * u for x, u in zip(pts, q)]), 10); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s /= s[-1]; m = tube(p, r, 14); v, f = m
    d = ((v[:, None] - p[None]) ** 2).sum(2).argmin(1); u = np.clip((s[d] - .18) / .64, 0, 1); poids = u * u * (3 - 2 * u); geo = {mat: (v, f, poids)}
    if embouts:
        e = [];
        for q, d_ in ((p[0], p[1] - p[0]), (p[-1], p[-2] - p[-1])):
            d_ = unit(d_); e.append((join(cyl(q - d_ * r * .6, q + d_ * r * 1.3, r * 1.42, seg=6), cyl(q + d_ * r * 1.2, q + d_ * r * 3.4, r * 1.24, seg=24)), 0 if q is p[0] else 1))
        k = join(*[x[0] for x in e]); geo['laiton'] = (*k, np.concatenate([np.full(len(x[0][0]), float(x[1])) for x in e]))
    for t in (('_d', '_g') if cote else ('',)):
        g = {a: ((x[0] * [1, -1, 1], x[1][:, ::-1], x[2]) if t == '_g' else x) for a, x in geo.items()}
        n = lambda o: o[:-1] if o.endswith('*') else o + t
        SOUPLES.append(dict(id=id + t, a=n(os_a), b=n(os_b), geo=g))

# ---------- solides convexes chanfreinés : la base du hard surface (arêtes doublées d'un petit plat qui accroche la lumière)
def _faces(P):
    """Facettes planes d'une enveloppe convexe : (normale, polygone ordonné)."""
    from scipy.spatial import ConvexHull
    h = ConvexHull(P); D = {}
    for s, e in zip(h.simplices, h.equations): D.setdefault(tuple(np.round(e, 3)), set()).update(s.tolist())
    out = []; pris = []
    for e, s in D.items():
        n = A(e[:3]); k = next((q for q in out if q[0] @ n > .99995 and abs(q[2] - e[3]) < .05), None)
        if k: k[1].update(s)
        else: out.append([n, set(s), e[3]])
    r = []
    for n, s, _ in out:
        p = P[list(s)]; c = p.mean(0); a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a); q = np.c_[(p - c) @ a, (p - c) @ b]; r.append((n, c, a, b, Polygon(q).convex_hull if len(q) > 3 else Polygon(q)))
    return r
def cv(pts, b=4., tours=2):
    """Enveloppe convexe des points, arêtes chanfreinées de b mm (deux passes : chanfrein puis adoucissement)."""
    P = A(pts, float).reshape(-1, 3)
    for k in range(tours):
        if b <= .05: break
        Q_ = []
        for n, c, a, d, pg in _faces(P):
            g = pg.buffer(-b * (1 if k == 0 else .42), join_style=2)
            if g.is_empty or g.geom_type != 'Polygon': g = Polygon([pg.representative_point().coords[0]] * 3) if g.is_empty else max(g.geoms, key=lambda x: x.area)
            x = A(g.exterior.coords)[:-1] if g.area > 1e-6 else A(pg.centroid.coords); Q_.append(c + x[:, :1] * a + x[:, 1:] * d)
        P = np.vstack(Q_)
    from scipy.spatial import ConvexHull
    h = ConvexHull(P); f = h.simplices.copy(); q = P[f]; m = np.einsum('ij,ij->i', np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), h.equations[:, :3]) < 0; f[m] = f[m][:, ::-1]; u, r = np.unique(f, return_inverse=True); return P[u], r.reshape(-1, 3)
def octo(c, hx, hy, ch=None, a='z'):
    """Section octogonale centrée en c, demi-cotes hx et hy, chanfrein ch, perpendiculaire à l'axe a."""
    ch = min(hx, hy) * .34 if ch is None else ch; q = A([(hx, hy - ch), (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch), (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch)]); i = {'x': (1, 2), 'y': (0, 2), 'z': (0, 1)}[a]; P = np.tile(A(c, float), (8, 1)); P[:, i[0]] += q[:, 0]; P[:, i[1]] += q[:, 1]; return P
def membre(secs, b=5., a='z'):
    """Tronçons convexes bout à bout : liste de (centre, hx, hy[, chanfrein]) ; chaque tronçon garde ses arêtes franches."""
    return join(*[cv(np.vstack([octo(*p[:3], p[3] if len(p) > 3 else None, a), octo(*q[:3], q[3] if len(q) > 3 else None, a)]), b) for p, q in zip(secs[:-1], secs[1:])])
def sous(m, *outils):
    """Différence booléenne en série."""
    for o in outils: m = boolean(m, o, '-')
    return m
def bx(c, d, b=3.): c, h = A(c, float), A(d, float) / 2; return cv([c + h * A(s) for s in np.ndindex(2, 2, 2) for s in [A(s) * 2 - 1]], b)
def bxr(c, d, R, b=3.): m = bx((0, 0, 0), d, b); return (m[0] @ A(R).T + A(c, float), m[1])
def lame(pts2, ep, o, n, up=(0, 0, 1), b=4., cran=()):
    """Lame de blindage : polygone convexe épais, posé en o, normale n ; crans = rainures (x0, y0, x1, y1) gravées sur la face."""
    P = A(pts2, float); m = cv(np.vstack([np.c_[P, np.zeros(len(P))], np.c_[A(Polygon(P).buffer(-ep * .35, join_style=2).exterior.coords)[:-1] if ep > 0 else P, np.full(len(P), ep)]]) if len(A(Polygon(P).buffer(-ep * .35, join_style=2).exterior.coords)) - 1 == len(P) else np.vstack([np.c_[P, np.zeros(len(P))], np.c_[P, np.full(len(P), ep)]]), b)
    for x0, y0, x1, y1 in cran:
        d = A([x1 - x0, y1 - y0, 0.]); L = np.linalg.norm(d); d /= L; w = A([-d[1], d[0], 0]) * 2.6; q = [A([x0, y0, 0.]) + s * w + t * d * L + A([0, 0, z]) for s in (-1, 1) for t in (0, 1) for z in (ep - 5, ep + 4)]; m = boolean(m, cv(q, 0), '-')
    return place(m, o, n, up)
def feuillete(geo, pts2, ep, o, n, up=(0, 0, 1), b=4., cran=(), mat='blindage', graine=None):
    """Blindage en couches : semelle d'acier, coque en retrait coupée par de vrais jours, sous-panneau vissé dans une fenêtre, rail rapporté sur un bord."""
    P = Polygon(pts2); P = P if P.is_valid else P.convex_hull; L = lambda m: place(m, o, n, up); x0, y0, x1, y1 = P.bounds; w, h = x1 - x0, y1 - y0; r = np.random.default_rng(int(abs(w * 7 + h * 13 + A(o, float).sum() * 3)) if graine is None else graine); h0 = ep * .42
    ajoute(geo, 'acier_robot', L(extrude(P, h0, 2.2))); Q = P.buffer(-7, join_style=2); G = []
    for a, c, d, e in cran: v = A([d - a, e - c], float); v /= np.linalg.norm(v); G.append(LineString([A([a, c]) - v * 12, A([d, e]) + v * 12]).buffer(2.3, cap_style=2))
    ys = sorted([y0] + [(c[1] + c[3]) / 2 for c in cran if abs(c[1] - c[3]) < h * .25] + [y1]); k = int(np.argmax(np.diff(ys))); ya, yb = ys[k], ys[k + 1]; m = min(26., (yb - ya) * .2); F = P.buffer(-min(w * .20, 34), join_style=2).intersection(rect(x0, ya + m, x1, ya + m + (yb - ya - 2 * m) * (.62 if yb - ya > 130 else 1.), 0)); F = F if F.geom_type == 'Polygon' and not F.is_empty and F.area > 1500 else None
    C = Q.difference(unary_union(G + ([F] if F is not None else [])) if G or F is not None else Polygon())
    for q in getattr(C, 'geoms', [C]):
        if q.area > 120: ajoute(geo, mat, L(extrude(q, ep - h0 + 1, min(b * .7, 3.2), o=(0, 0, h0 - 1), bevb=0)))
    if F is not None:
        f = F.buffer(-3.2, join_style=2); fx0, fy0, fx1, fy1 = f.bounds; fw, fh = fx1 - fx0, fy1 - fy0; t = ep - h0 - 5; s = f.buffer(-15, join_style=2); T = []
        if not s.is_empty and s.area > 700:
            sx0, sy0, sx1, sy1 = s.bounds; nb = max(2, int((sy1 - sy0) * .5 / 13)); T = [q for q in (rect(sx0, sy0 + 13 * i, sx0 + (sx1 - sx0) * .62, sy0 + 13 * i + 6, 2.6).intersection(s) for i in range(nb)) if q.geom_type == 'Polygon' and q.area > 60]
        ajoute(geo, 'titane', L(extrude(f.difference(unary_union(T)) if T else f, max(t, 4), 1.8, o=(0, 0, h0 - 1), bevb=0))); c = f.buffer(-8.5, join_style=2)
        if c.geom_type == 'Polygon' and not c.is_empty: ajoute(geo, 'boulon', *[L(vis((q[0], q[1], h0 + max(t, 4) - 1.5), (0, 0, 1), 3.6, creuse=True)) for q in list(c.exterior.coords)[:-1]])
        if fw > 70 and fh > 60: ajoute(geo, 'laiton' if r.random() < .5 else 'chrome', L(turn([(0, h0), (9, h0), (9, h0 + t + 3), (6.5, h0 + t + 5), (3, h0 + t + 5), (3, h0 + t + 1), (0, h0 + t + 1)], .8, 28) if False else (lambda z: (z[0] + A([fx1 - fw * .20, fy1 - fh * .22, 0.]), z[1]))(turn([(0, h0), (9, h0), (9, h0 + t + 3), (6.5, h0 + t + 5), (3, h0 + t + 5), (3, h0 + t + 1), (0, h0 + t + 1)], .8, 28))))
    R = Q.buffer(-5, join_style=2).difference(Q.buffer(-10.5, join_style=2)).intersection(rect(x0 if r.random() < .5 else x0 + w * .72, y0 + h * .12, x0 + w * .28 if r.random() < 2 and False else x1, y0 + h * .88, 0)).intersection(rect(x0, y0, x0 + w * .30, y1, 0) if r.random() < .5 else rect(x1 - w * .30, y0, x1, y1, 0))
    for q in getattr(R, 'geoms', [R]):
        if q.geom_type == 'Polygon' and q.area > 60: ajoute(geo, 'alu_robot', L(extrude(q.difference(unary_union(G)) if False else q, 3.2, 1., o=(0, 0, ep - .4), bevb=0)))
def ouies(geo, mat, o, n, up, w, h, k=5, ep=10, creux='graphite', cadre=None):
    """Ouïes inclinées dans un cadre en creux."""
    p = h / k; L = []
    for i in range(k): y = -h / 2 + p * (i + .5); L.append(cv([(-w / 2, y - p * .42, 0), (w / 2, y - p * .42, 0), (-w / 2, y + p * .30, ep), (w / 2, y + p * .30, ep), (-w / 2, y + p * .42, ep), (w / 2, y + p * .42, ep), (-w / 2, y - p * .2, -2), (w / 2, y - p * .2, -2)], 1.2))
    ajoute(geo, mat, place(join(*L), o, n, up)); ajoute(geo, creux, place(box(-w / 2 - 3, -h / 2 - 3, -5, w / 2 + 3, h / 2 + 3, 0, 1), o, n, up))
    if cadre: f = extrude(rect(-w / 2 - 14, -h / 2 - 14, w / 2 + 14, h / 2 + 14, 8).difference(rect(-w / 2, -h / 2, w / 2, h / 2, 4)), ep + 3, 2.5); ajoute(geo, cadre, place(f, o, n, up)); ajoute(geo, 'boulon', *[place(vis((x, y, ep + 3), (0, 0, 1), 4.2, creuse=True), o, n, up) for x in (-w / 2 - 7, w / 2 + 7) for y in (-h / 2 - 7, h / 2 + 7)])
def greffe(geo, o, n, up, w, h, graine=1, dens=1., ep=26):
    """Remplit un creux de petite mécanique : boîtiers, barreaux, raccords, câbles, vis. Déterministe."""
    r = np.random.default_rng(graine); P = lambda m: place(m, o, n, up); nx = max(1, int(round(w / 62 * dens))); ny = max(1, int(round(h / 62 * dens))); X = np.sort(r.uniform(-.5, .5, nx - 1)) if nx > 1 else []; cx, cy = w / nx, h / ny; libre = np.ones((nx, ny), bool)
    for i in range(nx):
        for j in range(ny):
            if not libre[i, j]: continue
            a, b = 1, 1
            if r.random() < .45 and i + 1 < nx and libre[i + 1, j]: a = 2
            elif r.random() < .5 and j + 1 < ny and libre[i, j + 1]: b = 2
            libre[i:i + a, j:j + b] = False; x, y = -w / 2 + cx * (i + a / 2), -h / 2 + cy * (j + b / 2); W, H = cx * a - 5, cy * b - 5; k = r.integers(0, 7); e = ep * r.uniform(.45, 1.)
            if k <= 1:
                m = cv([(x + sx * (W / 2 - t), y + sy * (H / 2 - t), z) for sx in (-1, 1) for sy in (-1, 1) for z, t in ((0, 0), (e * .7, 0), (e, min(W, H) * .14))], 1.6); ajoute(geo, r.choice(['acier_robot', 'graphite', 'alu_robot']), P(m)); ajoute(geo, 'boulon', *[P(vis((x + sx * W * .34, y + sy * H * .34, e), (0, 0, 1), 3.4, creuse=True)) for sx, sy in ((-1, -1), (1, 1))])
            elif k == 2:
                q = min(W, H) * .42; ajoute(geo, 'alu_robot', P(turn([(0, 0), (q, 0), (q, e * .5), (q * .78, e * .62), (q * .78, e * .9), (0, e * .9)], 1.2, 28, o=(x, y, 0)))); ajoute(geo, 'laiton', P(turn([(0, e * .9), (q * .4, e * .9), (q * .4, e * 1.15), (0, e * 1.15)], 1, 6, o=(x, y, 0))))
            elif k == 3:
                t = max(3, int(max(W, H) / 13)); vert = H > W
                for u in range(t): s = -.5 + (u + .5) / t; ajoute(geo, 'alu_robot', P(cbox((x, y + s * H, e * .4), (W, H / t * .5, e * .8), 1.2) if vert else cbox((x + s * W, y, e * .4), (W / t * .5, H, e * .8), 1.2)))
            elif k == 4:
                rr = min(W, H) * .17; vert = H > W; 
                for s in (-.28, .28): p0, p1 = ((x + s * W, y - H / 2, rr * 1.5), (x + s * W, y + H / 2, rr * 1.5)) if vert else ((x - W / 2, y + s * H, rr * 1.5), (x + W / 2, y + s * H, rr * 1.5)); ajoute(geo, r.choice(['acier_robot', 'cuivre', 'durite']), P(cyl(p0, p1, rr, seg=16))); q0, q1 = A(p0, float), A(p1, float); ajoute(geo, 'alu_robot', *[P(cyl(q0 + (q1 - q0) * z, q0 + (q1 - q0) * (z + .1), rr * 1.35, seg=16)) for z in (.08, .82)])
            elif k == 5: ajoute(geo, 'graphite', P(cbox((x, y, e * .25), (W, H, e * .5), 2))); ajoute(geo, 'acier_robot', *[P(vis((x + sx * W * .3, y + sy * H * .3, e * .5), (0, 0, 1), min(W, H) * .10)) for sx in (-1, 1) for sy in (-1, 1)])
            else:
                pts = [(x - W / 2, y - H * .3, 4), (x - W * .2, y - H * .1, e), (x + W * .2, y + H * .2, e), (x + W / 2, y + H * .3, 4)]
                for d in (-6, 2, 10): ajoute(geo, 'durite', P(tube([(a_, b_ + d, c_ + 3) for a_, b_, c_ in pts], 3.4, 10, smo=5)))
def faisceau(geo, pts, n=5, r=6, mat='durite', ecart=2.1, colliers=(.2, .5, .8), graine=0):
    """Toron de câbles parallèles, tenu par des colliers."""
    p = smooth(A(pts, float), 10); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; up = A([0, 0, 1.]) if abs(T[0][2]) < .8 else A([1., 0, 0]); N = [np.cross(T[0], up)]; N[0] = N[0] / np.linalg.norm(N[0])
    for t in T[1:]: v = N[-1] - t * (N[-1] @ t); N.append(v / np.linalg.norm(v))
    N = A(N); B = np.cross(T, N); rg = np.random.default_rng(graine); R0 = r * ecart * (.62 if n <= 4 else .9)
    for k in range(n): a = 2 * np.pi * k / n; s = np.linspace(0, 1, len(p)); f = a + .5 * np.sin(s * 5 + k); ajoute(geo, mat if k % 3 else 'gaine', tube(p + N * (R0 * np.cos(f))[:, None] + B * (R0 * np.sin(f))[:, None], r, 10))
    for u in colliers: i = int(u * (len(p) - 1)); ajoute(geo, 'alu_robot', place(ring([(R0 + r * .9, -7), (R0 + r * .9, 7), (R0 + r * 1.5, 7), (R0 + r * 1.5, -7)], 1.2, 28), p[i], T[i])); ajoute(geo, 'boulon', vis(p[i] + N[i] * (R0 + r * 1.45), N[i], 4.5))
