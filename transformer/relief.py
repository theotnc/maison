"""Relief des blindages : encoches du contour, découpes en plus, double marche, poches, nervures, platines vissées, oblongs, bouchons, tubes plaqués, repères peints. Appelé par peau.blinde ; u = échelle du détail (1 = panneau de membre)."""
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
A = np.asarray
TRAITS = {'0': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)]], '1': [[(.5, 2), (.5, 0)]], 'T': [[(0, 2), (1, 2)], [(.5, 2), (.5, 0)]], 'H': [[(0, 0), (0, 2)], [(1, 0), (1, 2)], [(0, 1), (1, 1)]], '2': [[(0, 2), (1, 2), (1, 1), (0, 1), (0, 0), (1, 0)]], '3': [[(0, 2), (1, 2), (1, 0), (0, 0)], [(.2, 1), (1, 1)]], '4': [[(0, 2), (0, 1), (1, 1)], [(1, 2), (1, 0)]], '5': [[(1, 2), (0, 2), (0, 1), (1, 1), (1, 0), (0, 0)]], '6': [[(1, 2), (0, 2), (0, 0), (1, 0), (1, 1), (0, 1)]], '7': [[(0, 2), (1, 2), (.4, 0)]], '8': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)], [(0, 1), (1, 1)]], '9': [[(1, 1), (0, 1), (0, 2), (1, 2), (1, 0), (0, 0)]],
          'A': [[(0, 0), (0, 1.5), (.5, 2), (1, 1.5), (1, 0)], [(0, .9), (1, .9)]], 'X': [[(0, 0), (1, 2)], [(0, 2), (1, 0)]], 'J': [[(1, 2), (1, 0), (0, 0), (0, .5)]], 'L': [[(0, 2), (0, 0), (1, 0)]], 'R': [[(0, 0), (0, 2), (1, 2), (1, 1), (0, 1)], [(.4, 1), (1, 0)]], 'V': [[(0, 2), (.5, 0), (1, 2)]], 'M': [[(0, 0), (0, 2), (.5, 1), (1, 2), (1, 0)]], '-': [[(.1, 1), (.9, 1)]], ' ': []}
def _pg(g, amin=60.): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > amin]
def texte(s, x, y, h, a=0.):
    """Texte au trait (pochoir), centré en (x, y), hauteur h, tourné de a degrés."""
    e = h / 2; L = []; pas = 1.55 * e; x0 = -pas * (len(s) - 1) / 2 - e / 2
    for i, c in enumerate(s): L += [LineString([(x0 + i * pas + p * e, (q - 1) * e) for p, q in t]) for t in TRAITS.get(c, [])]
    return shapely.affinity.translate(shapely.affinity.rotate(unary_union([l.buffer(h * .085, cap_style=2, join_style=2) for l in L]), a, origin=(0, 0)), x, y) if L else Polygon()
def biseau(w, h, c): c = min(c, w * .4, h * .4); return Polygon([(-w / 2 + c, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2 + c)])
def encocher(F, rg, u, garde):
    """Petites encoches trapézoïdales sur les grands bords du contour."""
    c = A(shapely.geometry.polygon.orient(F).exterior.coords)[:-1]; N = []
    for a, b in zip(c, np.roll(c, -1, 0)):
        d = b - a; L = np.hypot(*d)
        if L < 95 * u or rg.random() < .30: continue
        d = d / L; w = A([-d[1], d[0]]); l = rg.uniform(26, min(62, L / u * .36)) * u; p = rg.uniform(7, 12) * u; m = a + d * rg.uniform(.30, .70) * L; q = Polygon([m - d * (l / 2) - w * 3, m - d * (l / 2 - p * .6) + w * p, m + d * (l / 2 - p * .6) + w * p, m + d * (l / 2) - w * 3])
        if garde.is_empty or garde.distance(q) > 9 * u: N.append(q)
    r = F.difference(unary_union(N)) if N else F; return max(_pg(r), key=lambda q: q.area) if _pg(r) else F
def fendre(q, amax, rg, u, jour, garde, prof=3):
    """Partage une grande plaque par une découpe à décrochement, en travers de sa longueur."""
    if q.area < amax or prof == 0: return [q]
    r = A(q.minimum_rotated_rectangle.exterior.coords); e = [r[1] - r[0], r[2] - r[1]]; k = int(np.hypot(*e[1]) > np.hypot(*e[0])); d = e[k] / np.hypot(*e[k]); w = A([-d[1], d[0]]); L = np.hypot(*e[k]); c0 = A(q.centroid.coords[0])
    for _ in range(8):
        c = c0 + d * L * rg.uniform(-.14, .14); s = np.tan(np.radians(rg.uniform(-14, 14))); cran = rg.choice([-1, 1]) * rg.uniform(12, 24) * u; t = rg.uniform(-.12, .12) * np.hypot(*e[1 - k]); R = 3e3; f = lambda v, z: c + w * v + d * (v * s + z)
        l = LineString([f(-R, 0), f(t - abs(cran) / 2, 0), f(t + abs(cran) / 2, cran), f(R, cran)]).buffer(jour / 2, cap_style=2, join_style=2)
        if garde.is_empty or garde.distance(l) > 5 * u: P = _pg(q.difference(l), 900 * u * u); return [z for p in P for z in fendre(p, amax, rg, u, jour, garde, prof - 1)] if len(P) > 1 else [q]
    return [q]
def _vis(S, geo, ajoute, x, y, z, r, mat='boulon'): ajoute(geo, mat, S.visse(x, y, z, r))
def habiller(geo, S, q, z, mat, rg, u, garde, ajoute, extrude, turn, cyl, dens=1.):
    """Double marche et petits organes sur une plaque q dont le dessus est à la hauteur z."""
    P = q.buffer(-23 * u, join_style=2)
    if not garde.is_empty: P = P.difference(garde.buffer(8 * u, join_style=2))
    for P in _pg(P, 2600 * u * u):
        c = 9 * u; P = P.buffer(-c, join_style=2).buffer(c, join_style=3)
        for P in _pg(P, 2200 * u * u): _platine(geo, S, P, z, mat, rg, u, ajoute, extrude, turn, cyl, dens)
def _platine(geo, S, P, z, mat, rg, u, ajoute, extrude, turn, cyl, dens):
    libre = P.buffer(-7 * u, join_style=2); trous = []; suite = []; x0, y0, x1, y1 = P.bounds; h = 3.4 * max(u, .5); n = int(np.clip(P.area / (5400 * u * u), 1, 11) * dens + rg.random() * .8); types = ['poche', 'platine', 'stries', 'oblongs', 'platine', 'bouchon', 'tube', 'poche', 'texte', 'stries2']; k0 = int(rg.integers(10)); faits = 0
    vis = lambda x, y, zz, r, m='boulon': ajoute(geo, m, S.visse(x, y, zz, r))
    for essai in range(26 * n):
        if faits >= n: break
        t = types[(k0 + faits) % len(types)]; vert = (y1 - y0) > (x1 - x0) * rg.uniform(.6, 1.2); a, b = {'poche': (rg.uniform(44, 92), rg.uniform(24, 44)), 'platine': (rg.uniform(38, 78), rg.uniform(28, 44)), 'stries': (rg.uniform(46, 84), rg.uniform(26, 44)), 'stries2': (rg.uniform(46, 84), rg.uniform(26, 44)), 'oblongs': (rg.uniform(48, 80), 26), 'bouchon': (34, 34), 'tube': (rg.uniform(80, 190), 20), 'texte': (62, 24)}[t]
        if essai > 12 * n: a, b = a * .62, max(b * .62, 15)
        a, b = a * u, b * u; w, l = (b, a) if vert and t != 'texte' else (a, b); cx, cy = rg.uniform(x0 + w / 2, max(x0 + w / 2 + .1, x1 - w / 2)), rg.uniform(y0 + l / 2, max(y0 + l / 2 + .1, y1 - l / 2)); R = sbox(cx - w / 2, cy - l / 2, cx + w / 2, cy + l / 2)
        if not libre.contains(R): continue
        faits += 1; libre = libre.difference(R.buffer(8 * u, join_style=2)); B = lambda w_, l_, c_: shapely.affinity.translate(biseau(w_, l_, c_), cx, cy); m2 = ['blindage', 'titane', 'alu_robot', 'blindage', 'acier_robot', 'titane', 'graphite'][int(rg.integers(7))]
        if t == 'poche':
            g_ = B(w, l, 9 * u); trous.append(g_); i = g_.buffer(-4 * u, join_style=2)
            if rg.random() < .6:
                for v in np.arange(-.5, .51, .25): suite.append(('graphite' if mat != 'graphite' else 'acier_robot', (sbox(cx - w, cy + v * l * .8 - 2.4 * u, cx + w, cy + v * l * .8 + 2.4 * u) if vert else sbox(cx + v * w * .8 - 2.4 * u, cy - l, cx + v * w * .8 + 2.4 * u, cy + l)).intersection(i), z - .4, 2.6 * u + .4, .6))
            else: suite.append((m2, B(w * .62, l * .5, 5 * u), z - .4, 3. * u + .4, .9)); [vis(cx + s * w * .40, cy, z - .2, 2.6 * u) if not vert else vis(cx, cy + s * l * .40, z - .2, 2.6 * u) for s in (-1, 1)]
        elif t == 'platine':
            suite.append((m2, B(w, l, 8 * u), z + h - .5, 4.6 * u + .5, 1.3 * u)); r = 3.2 * u; [vis(cx + s * (w / 2 - 7.5 * u), cy + s2 * (l / 2 - 7.5 * u), z + h + 4.6 * u - .3, r, 'laiton' if s * s2 > 0 and rg.random() < .3 else 'boulon') for s in (-1, 1) for s2 in (-1, 1) if s * s2 < 0 or rg.random() < .5]
            if rg.random() < .5: suite.append(('graphite', B(w * .42, l * .30, 2 * u), z + h + 4.6 * u - .4, 2. * u + .4, .6))
        elif t in ('stries', 'stries2'):
            pas = 8.4 * u; d = (w if not vert else l); N = max(3, int(d / pas)); d0 = -(N - 1) / 2 * pas
            for i in range(N):
                e = d0 + i * pas; sh = 5 * u * (1 if t == 'stries' else 0); q = Polygon([(cx + e - 2.1 * u, cy - l / 2), (cx + e + 2.1 * u, cy - l / 2), (cx + e + 2.1 * u, cy + l / 2 - sh), (cx + e - 2.1 * u, cy + l / 2)]) if not vert else Polygon([(cx - w / 2, cy + e - 2.1 * u), (cx + w / 2 - sh, cy + e - 2.1 * u), (cx + w / 2, cy + e + 2.1 * u), (cx - w / 2, cy + e + 2.1 * u)]); suite.append((mat, q, z + h - .4, 3.2 * u + .4, 1. * u))
        elif t == 'oblongs':
            N = 4
            for i in range(N): e = (i - (N - 1) / 2) * a / N; trous.append((LineString([(cx + e, cy - l * .30), (cx + e, cy + l * .30)]) if not vert else LineString([(cx - w * .30, cy + e), (cx + w * .30, cy + e)])).buffer(5 * u, 5))
        elif t == 'bouchon':
            r = w * .46; f = lambda m: S.pose(m, cx, cy, z + h - .6); s_ = u; ajoute(geo, 'alu_robot' if mat != 'alu_robot' else 'graphite', f(turn([(0, 0), (r, 0), (r, 3 * s_), (r - 2 * s_, 5 * s_), (r * .74, 5 * s_), (r * .68, 3.4 * s_), (0, 3.4 * s_)], .8 * s_, 40))); ajoute(geo, 'graphite', f(cyl((0, 0, 3 * s_), (0, 0, 6.4 * s_), r * .42, seg=6))); [ajoute(geo, 'boulon', f(cyl((r * .86 * np.cos(q), r * .86 * np.sin(q), 4.4 * s_), (r * .86 * np.cos(q), r * .86 * np.sin(q), 6.2 * s_), 1.7 * s_, seg=8))) for q in np.arange(6) * np.pi / 3]
        elif t == 'tube':
            r = 4.2 * u; e = (l if vert else w) / 2 - 7 * u; f = lambda s, o=0.: (cx + o, cy + s) if vert else (cx + s, cy + o); zz = z + h + r + 1.6 * u; m = ['cuivre', 'chrome', 'durite', 'acier_robot'][int(rg.integers(4))]
            ajoute(geo, m, S.enroule(cyl((*f(-e), zz), (*f(e), zz), r, seg=16))); [ajoute(geo, 'laiton' if m != 'cuivre' else 'alu_robot', S.enroule(cyl((*f(s * e - 7 * u), zz), (*f(s * e + 7 * u), zz), r * 1.55, seg=6))) for s in (-1, 1)]
            for s in (-.42, .42): p = f(s * e); o = sbox(p[0] - (9 if vert else 4.5) * u, p[1] - (4.5 if vert else 9) * u, p[0] + (9 if vert else 4.5) * u, p[1] + (4.5 if vert else 9) * u); suite.append(('acier_robot', o, z + h - .5, 2 * r + 3.4 * u, 1.1 * u))
        else:
            s = rg.choice(['X', 'A', 'M', 'H', 'V', 'T']) + '-' + ''.join(rg.choice(list('018'), 2))      # signes symétriques : lisibles aussi sur la moitié gauche, qui est un miroir
            [suite.append(('marquage', q, z + h - .3, .75, .1)) for q in _pg(texte(s, cx, cy, 15 * u, 180.), 1.)]
    T = P.difference(unary_union(trous)) if trous else P
    for q in _pg(T, 200 * u * u): ajoute(geo, mat, S.solide(q, z - 1., h + 1., 1.5 * max(u, .5)))
    for m, q, zz, e, b in suite:
        for g in _pg(q, 3.): ajoute(geo, m, S.solide(g, zz, e, min(b, e * .45)))
