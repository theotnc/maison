"""Organes mécaniques du robot : ressorts, pignons, biellettes à rotule, tubes rigides, distributeurs, équerres ajourées, disques, soufflets, moteurs. En mm, repère de repos."""
from meca import *
def axes(d, ref=(0, 0, 1)):
    d = unit(d); ref = A(ref, float); u = ref - d * (ref @ d); u = u if np.linalg.norm(u) > .05 else np.cross(d, [1., 0, 0]); u = unit(u); return d, u, np.cross(d, u)
def ressort(geo, p0, p1, R, r=None, n=7, mat='acier_robot', tige=True):
    """Combiné : ressort hélicoïdal entre deux coupelles, tige chromée, écrous."""
    p0, p1 = A(p0, float), A(p1, float); d = unit(p1 - p0); L = np.linalg.norm(p1 - p0); r = R * .17 if r is None else r; e = R * .20; ajoute(geo, mat, spring(p0 + d * e, p1 - d * e, R - r, r, n, 10, 26))
    for p, s in ((p0, 1), (p1, -1)): ajoute(geo, 'alu_robot', place(turn([(0, 0), (R * 1.12, 0), (R * 1.12, e * .75), (R * .98, e * 1.05), (R * .62, e * 1.05), (R * .56, e * 1.9), (0, e * 1.9)], 1.2, 40), p, d * s)); ajoute(geo, 'laiton', place(turn([(0, -e * .9), (R * .42, -e * .9), (R * .42, 0), (0, 0)], 1., 6), p, d * s))
    if tige: ajoute(geo, 'chrome', cyl(p0, p1, R * .34, seg=28))
def pignon(geo, c, a, R, ep, dents=28, mat='acier_robot', trous=6, moyeu_='laiton'):
    """Pignon droit : denture, toile évidée, moyeu claveté, vis."""
    h = 2.2 * R / dents * 1.02; g = gear2d(R, dents, h * 1.05); P = lambda m: place(m, c, a); ajoute(geo, mat, P(extrude(g.difference(circ(0, 0, R * .80 - h, 48)), ep, 1.4, o=(0, 0, -ep / 2)))); t = circ(0, 0, R * .81 - h, 48)
    if trous: t = t.difference(unary_union([Point(R * .52 * np.cos(q), R * .52 * np.sin(q)).buffer(R * .135, 8) for q in np.arange(trous) * 2 * np.pi / trous]))
    ajoute(geo, mat, P(extrude(t, ep * .5, 1.2, o=(0, 0, -ep * .25)))); ajoute(geo, moyeu_, P(turn([(0, -ep * .7), (R * .25, -ep * .7), (R * .27, -ep * .55), (R * .27, ep * .55), (R * .25, ep * .7), (0, ep * .7)], 1., 32)))
    for s in (1, -1): ajoute(geo, 'boulon', vis(A(c, float) + unit(a) * s * ep * .7, unit(a) * s, R * .13))
def rotule(geo, p, axe, r, d):
    """Œil de biellette : anneau, bague laiton, axe boulonné ; d : direction de la tige."""
    ajoute(geo, 'acier_robot', place(ring([(r * .62, -r * .42), (r * .62, r * .42), (r * .94, r * .42), (r, r * .30), (r, -r * .30), (r * .94, -r * .42)], 1., 36), p, axe)); ajoute(geo, 'laiton', place(ring([(r * .36, -r * .52), (r * .36, r * .52), (r * .50, r * .52), (r * .62, r * .22), (r * .62, -r * .22), (r * .50, -r * .52)], .8, 32), p, axe)); a = unit(axe); p = A(p, float)
    ajoute(geo, 'boulon', cyl(p - a * r * .95, p + a * r * .95, r * .34, seg=18), vis(p + a * r * .85, a, r * .52), vis(p - a * r * .85, -a, r * .52)); ajoute(geo, 'acier_robot', cyl(p + unit(d) * r * .8, p + unit(d) * r * 1.9, r * .46, r * .40, 20))
def biellette(geo, p0, p1, r=16, axe0=(0, 1, 0), axe1=None, corps='alu_robot'):
    """Barre réglable : deux rotules, contre-écrous en laiton, corps à méplats."""
    p0, p1 = A(p0, float), A(p1, float); d = unit(p1 - p0); L = np.linalg.norm(p1 - p0); rotule(geo, p0, axe0, r, d); rotule(geo, p1, axe1 if axe1 is not None else axe0, r, -d); a, b = p0 + d * r * 1.7, p1 - d * r * 1.7
    ajoute(geo, 'chrome', cyl(a, b, r * .34, seg=20)); q = min(L * .16, r * 2.2); ajoute(geo, 'laiton', *[cyl(x + s * d * r * .25, x + s * d * r * .95, r * .60, seg=6) for x, s in ((a, 1), (b, -1))])
    if L > r * 9: ajoute(geo, corps, cyl(a + d * q, b - d * q, r * .56, seg=28)); ajoute(geo, corps, cyl(a + d * q, a + d * (q + r * 1.3), r * .68, seg=6), cyl(b - d * (q + r * 1.3), b - d * q, r * .68, seg=6))
def rigides(geo, pts, n=3, r=4.2, pas=2.9, lat=(0, 1, 0), brides=(.25, .7), mats=('chrome', 'acier_robot', 'cuivre'), bouts=True):
    """Nappe de tubes rigides coudés, parallèles, tenus par des brides vissées, raccords en laiton aux bouts."""
    P = A(pts, float); lat = unit(lat); c = tube(P, r, 10, bend=r * 5)
    for k in range(n):
        o = lat * (k - (n - 1) / 2) * r * pas; ajoute(geo, mats[k % len(mats)], tube(P + o, r, 10, bend=r * 5))
        if bouts:
            for p, q in ((P[0], P[1]), (P[-1], P[-2])): d = unit(q - p); ajoute(geo, 'laiton', cyl(p + o - d * r, p + o + d * r * 1.7, r * 1.95, seg=6), cyl(p + o + d * r * 1.6, p + o + d * r * 3.4, r * 1.5, seg=14))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for u in brides:
        x = u * s[-1]; i = min(max(np.searchsorted(s, x) - 1, 0), len(P) - 2); d = unit(P[i + 1] - P[i]); c = P[i] + d * (x - s[i]); w = n * r * pas / 2 + r * 1.8; m = np.cross(d, lat); ajoute(geo, 'graphite', bxr(c, (r * 5, w * 2, r * 3.6), np.c_[d, lat, m], 1.6)); ajoute(geo, 'boulon', *[vis(c + lat * s_ * (w - r * 1.1) + m * r * 1.7, m, r * .95, creuse=True) for s_ in (-1, 1)])
def distributeur(geo, o, n, up, w=120, h=70, ep=40, ports=5, sort=70, graine=0, mat='alu_robot'):
    """Bloc hydraulique : corps usiné, rangée de raccords en laiton, durites qui partent en gerbe, bouchons, plaque gravée."""
    rg = np.random.default_rng(graine); P = lambda m: place(m, o, n, up); ajoute(geo, mat, P(extrude(coins_(w, h, 7), ep, 2.4))); ajoute(geo, 'graphite', P(extrude(coins_(w * .55, h * .28, 3), 2.6, .8, o=(-w * .14, -h * .24, ep - .6))))
    for k in range(ports):
        x = -w / 2 + w * (k + .5) / ports; q = min(w / ports * .36, 11); ajoute(geo, 'laiton', P(cyl((x, h * .20, ep - 1), (x, h * .20, ep + q * 1.0), q, seg=6)), P(cyl((x, h * .20, ep + q * .9), (x, h * .20, ep + q * 2.0), q * .78, seg=20))); e = rg.uniform(-.5, .5) * 26; ajoute(geo, 'durite', P(tube([(x, h * .20, ep + q * 1.8), (x + e * .2, h * .24, ep + q * 1.8 + sort * .42), (x + e * .7, h * .20 + sort * .36, ep + sort * .60), (x + e, h * .20 + sort * 1.15, ep + sort * .42)], q * .60, 10, smo=6)))
    ajoute(geo, 'boulon', *[P(vis((sx * (w / 2 - 10), -h / 2 + 10, ep), (0, 0, 1), 5.5, creuse=True)) for sx in (-1, 1)], P(vis((w * .30, -h * .22, ep), (0, 0, 1), 8)))
def coins_(w, h, c): return Polygon([(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)])
def equerre(geo, pts, ep, o, n, up=(0, 0, 1), mat='alu_robot', bord=13, nerv=True, axes_=(), rb=None):
    """Flasque ajouré : contour arrondi, évidements triangulaires entre nervures, rebord en relief, bossages boulonnés aux sommets (axes_)."""
    P0 = Polygon(fillet(pts, bord * .9, True, 5)); P = lambda m: place(m, o, n, up); I = P0.buffer(-bord, join_style=2); c = I.centroid; rb = bord * .95 if rb is None else rb; T = [I]
    if nerv and not I.is_empty and I.geom_type == 'Polygon':
        x0, y0, x1, y1 = I.bounds; L = max(x1 - x0, y1 - y0); vert = y1 - y0 >= x1 - x0; k = max(1, int(L / (min(x1 - x0, y1 - y0) * 1.05 + 1))); N = []
        for i in range(k + 1):
            a = (y0 if vert else x0) + L * i / k; b = a + L / k; s = i % 2; q = ((x0 - 9, a), (x1 + 9, b)) if (vert and s) else ((x1 + 9, a), (x0 - 9, b)) if vert else ((a, y0 - 9), (b, y1 + 9)) if s else ((a, y1 + 9), (b, y0 - 9)); N.append(LineString(q).buffer(bord * .36, cap_style=2))
        T = _pg(I.difference(unary_union(N)))
    B = unary_union([Point(*a).buffer(rb, 10) for a in axes_]) if axes_ else None; J = unary_union([q.buffer(-4, join_style=2).buffer(4, quad_segs=3) for q in T]); J = J.difference(B.buffer(3)) if B is not None else J; Q = P0.union(B) if B is not None else P0
    for q in _pg(Q.difference(J)): ajoute(geo, mat, P(extrude(q, ep, 1.8, o=(0, 0, -ep / 2))))
    for q in _pg(P0.difference(P0.buffer(-bord * .34, join_style=2)).difference(B.buffer(1) if B is not None else Polygon())): ajoute(geo, mat, P(extrude(q, ep * 1.7, 1.6, o=(0, 0, -ep * .85))))
    for a in axes_: ajoute(geo, mat, P(turn([(0, -ep), (rb * .92, -ep), (rb * .92, ep), (0, ep)], 1.4, 32, o=(*a, 0)))); ajoute(geo, 'boulon', *[P(vis((*a, s * ep), (0, 0, s), rb * .55)) for s in (1, -1)])
def _pg(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > 60]
def disque_ventile(geo, c, a, R, ep=22, etrier=None):
    """Disque ventilé percé, bol central, étrier rouge laiton en option (angle)."""
    P = lambda m: place(m, c, a); T = unary_union([Point(q * np.cos(t), q * np.sin(t)).buffer(R * .026, 5) for i in range(18) for q, t in ((R * .74, i * np.pi / 9), (R * .86, i * np.pi / 9 + .13))]); f = circ(0, 0, R, 72).difference(circ(0, 0, R * .60, 60)).difference(T)
    for z in (-ep / 2, ep / 2 - ep * .30): ajoute(geo, 'fonte_robot', P(extrude(f, ep * .30, 1., o=(0, 0, z))))
    ajoute(geo, 'acier_robot', P(join(*[rot(cbox((R * .79, 0, 0), (R * .36, R * .022, ep * .44), .6), 'z', 12 * i) for i in range(30)])), P(turn([(0, -ep * .7), (R * .62, -ep * .7), (R * .64, -ep * .5), (R * .64, ep * .5), (R * .56, ep * .8), (0, ep * .8)], 1.6, 60))); ajoute(geo, 'boulon', P(couronne((0, 0, ep * .8), (0, 0, 1), R * .42, 6, R * .055)))
    if etrier is not None:
        M = lambda m: P(rot(m, 'z', etrier)); q = [np.radians(t) for t in (-30, -18, 0, 18, 30)]; e = ep * 1.25; ajoute(geo, 'laiton', M(cv([(r * np.cos(t), r * np.sin(t), z) for t in q for r in (R * .66, R * 1.10) for z in (ep * .62, e)], 4)), M(cv([(r * np.cos(t), r * np.sin(t), z) for t in q for r in (R * 1.03, R * 1.14) for z in (-e, e)], 4)), M(cv([(r * np.cos(t), r * np.sin(t), z) for t in q for r in (R * .66, R * 1.10) for z in (-ep * .62, -e)], 4))); ajoute(geo, 'boulon', *[M(vis((R * .88 * np.cos(t), R * .88 * np.sin(t), e), (0, 0, 1), R * .06)) for t in (-.33, .33)])
def soufflet(geo, p0, p1, r, n=9, mat='caoutchouc'):
    """Soufflet de protection serré par deux colliers."""
    p0, p1 = A(p0, float), A(p1, float); L = np.linalg.norm(p1 - p0); d = unit(p1 - p0); pr = [(r * .5, 0)]; 
    for i in range(n): z = L * (i + .5) / n; pr += [(r * .78, L * (i + .08) / n), (r, z), (r * .78, L * (i + .92) / n)]
    ajoute(geo, mat, place(ring(pr + [(r * .5, L)], .8, 44), p0, d)); ajoute(geo, 'alu_robot', *[place(ring([(r * .74, -5), (r * .74, 5), (r * .88, 5), (r * .88, -5)], 1., 40), p, d) for p in (p0 + d * 3, p1 - d * 3)])
def annele(geo, pts, r=14, mat='gaine', emb='laiton'):
    """Gaine annelée le long d'une courbe, raccords aux deux bouts."""
    p = smooth(A(pts, float), 14); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(4, int(s[-1] / (r * .62))); u = np.linspace(0, s[-1], n * 4 + 1); q = np.c_[[np.interp(u, s, p[:, k]) for k in range(3)]].T; k = np.tile([.84, .97, 1., .97], n + 1)[:len(q)]; ajoute(geo, mat, tube(q, r, 18, scales=k))
    for a, b in ((q[0], q[3]), (q[-1], q[-4])): d = unit(b - a); ajoute(geo, emb, cyl(a - d * r * .7, a + d * r * .5, r * 1.18, seg=6)); ajoute(geo, 'alu_robot', cyl(a + d * r * .45, a + d * r * 1.7, r * 1.10, seg=28))
def moteur(geo, c, a, r, L, mat='graphite', cap='alu_robot', fil=None):
    """Servomoteur : carcasse à ailettes, flasques vissés, arbre, boîtier de raccordement."""
    c = A(c, float); a = unit(a); P = lambda m: place(m, c, a); n = max(4, int(L * .55 / 9)); z = np.linspace(-L * .30, L * .30, n); pr = [(0, -L * .34), (r * .86, -L * .34)]
    for q in z: pr += [(r * .86, q - 2.8), (r, q - 2.2), (r, q + 2.2), (r * .86, q + 2.8)]
    ajoute(geo, mat, P(turn(pr + [(r * .86, L * .34), (0, L * .34)], .5, 48)))
    for s in (1, -1): Q = lambda m: place(m, c + a * s * L * .33, a * s); ajoute(geo, cap, Q(turn([(0, 0), (r * 1.04, 0), (r * 1.04, L * .09), (r * .92, L * .14), (r * .42, L * .17), (0, L * .17)], 1.8, 48))); ajoute(geo, 'boulon', couronne(c + a * s * L * .455, a * s, r * .82, 6, max(3.5, r * .10)))
    d, u, w = axes(a, (0, 0, 1) if abs(a[2]) < .9 else (1, 0, 0)); ajoute(geo, 'graphite', bxr(c + u * r * 1.06, (L * .34, r * .8, r * .34), np.c_[a, w, u], 2.)); ajoute(geo, 'laiton', cyl(c + u * r * 1.2 + a * L * .1, c + u * r * 1.5 + a * L * .1, r * .15, seg=6))
def chapeau(geo, p, a, r, mat='alu_robot'):
    """Gros écrou borgne sur embase usinée."""
    ajoute(geo, mat, place(turn([(0, 0), (r * 1.5, 0), (r * 1.5, r * .22), (r * 1.2, r * .42), (0, r * .42)], 1.2, 40), p, a)); ajoute(geo, 'boulon', place(turn([(0, r * .4), (r, r * .4), (r, r * 1.05), (0, r * 1.05)], 1.4, 6), p, a), place(turn([(0, r), (r * .72, r), (r * .60, r * 1.35), (r * .3, r * 1.55), (0, r * 1.6)], 1., 28), p, a))
