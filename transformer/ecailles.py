"""Écailles : une fois le robot debout, chaque tôle de la Jeep s'ouvre en plaques. Les unes se soulèvent, d'autres s'enfoncent, les trappes pivotent et montrent leur envers mécanique ; dessous apparaît une ossature nervurée. Voiture fermée, tout est jointif.
Dessin dans le repère de la voiture, côté droit ; la gauche est le miroir."""
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import polygonize, unary_union
A = np.asarray
def ligne(*pts, cran=0., ou=.5):
    if not cran: return LineString(pts)
    a, b = A(pts[0], float), A(pts[-1], float); d = b - a; L = np.hypot(*d); d /= L; w = A([-d[1], d[0]]); m = a + d * L * ou; e = abs(cran) / 2; return LineString([a, m - d * e, m + d * e + w * cran, b + w * cran])
def pan(cx, cy, w, h, c=14., a=0.):
    """Trappe aux coins cassés."""
    c = min(c, w * .35, h * .35); p = Polygon([(-w / 2 + c, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2 + c)]); return shapely.affinity.translate(shapely.affinity.rotate(p, a, origin=(0, 0)), cx, cy)
def diviser(prims, plan, polys):
    """Coupe les triangles le long du bord de chaque polygone, puis range chaque triangle dans la plaque qui contient son centre."""
    i, j = plan[:2]; seg = []
    for p in polys:
        for r in [p.exterior, *p.interiors]: c = A(r.coords); seg += [(tuple(np.round(a, 3)), tuple(np.round(b, 3))) for a, b in zip(c[:-1], c[1:]) if np.hypot(*(b - a)) > .5]
    seg = list({tuple(sorted(s)) for s in seg}); out = [[] for _ in polys]
    for m, V, N, F in prims:
        V, N, F = V.astype(np.float64), N.astype(np.float64), F.astype(np.int64)
        for a, b in seg:
            a, b = A(a), A(b); d = b - a; L = np.hypot(*d); d = d / L; n = A([-d[1], d[0]]); q = V[:, [i, j]] - a; s = q @ n; t = q @ d; s = np.where(np.abs(s) < 1e-4, 0., s); u, w = s[F], t[F]; x = (u.min(1) < 0) & (u.max(1) > 0) & (w.max(1) > 0) & (w.min(1) < L)
            if not x.any(): continue
            g, u = F[x], u[x]; G = [F[~x]]; nv = len(V); z = (u == 0).any(1); PV, PN = [], []
            def tour(g, u, r): k = np.arange(len(g)); return [g[k, (r + e) % 3] for e in range(3)], [u[k, (r + e) % 3] for e in range(3)]
            def pt(p, q_, dp, dq): h = (dp / (dp - dq))[:, None]; PV.append(V[p] + (V[q_] - V[p]) * h); e = N[p] + (N[q_] - N[p]) * h; PN.append(e / np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None])
            if z.any(): (p, q_, r_), (dp, dq, dr) = tour(g[z], u[z], (u[z] == 0).argmax(1)); e = nv + np.arange(len(p)); pt(q_, r_, dq, dr); nv += len(p); G += [np.c_[p, q_, e], np.c_[p, e, r_]]
            if (~z).any(): h, k = g[~z], u[~z]; o = k > 0; r = np.where(o.sum(1) == 1, o.argmax(1), (~o).argmax(1)); (p, q_, r_), (dp, dq, dr) = tour(h, k, r); e1 = nv + np.arange(len(p)); e2 = e1 + len(p); pt(p, q_, dp, dq); pt(p, r_, dp, dr); G += [np.c_[p, e1, e2], np.c_[e1, q_, r_], np.c_[e1, r_, e2]]
            V = np.vstack([V, *PV]); N = np.vstack([N, *PN]); F = np.vstack(G)
        c = V[F].mean(1)[:, [i, j]]; D = np.full(len(F), -1)
        for k, p in enumerate(polys): D[(D < 0) & shapely.contains_xy(p.buffer(.01), c[:, 0], c[:, 1])] = k
        r = np.flatnonzero(D < 0)
        if len(r): D[r] = np.argmin(np.stack([shapely.distance(p, shapely.points(c[r])) for p in polys]), 0)
        for k in range(len(polys)):
            f = F[D == k]
            if len(f): u, e = np.unique(f, return_inverse=True); out[k].append((m, V[u].astype(np.float32), N[u].astype(np.float32), e.reshape(-1, 3).astype(np.int32)))
    return out
D_ = []      # (groupe, plan, sens, paire, tuiles [(polygone, trappe ou None, hauteur)], contour de l'ossature)
def ecaille(nom, plan, sens, boite, traits, trappes=(), zero=(), paire=True, contour=None, sym=False, tourne=()):
    """plan : axes (u, v) du dessin et axe de la normale ; sens : côté extérieur ; trappes : (cx, cy, l, h, envers) ; zero : points dont la plaque reste à fleur (elle porte un logo ou une poignée) ; tourne : points dont la plaque entière se retourne sur sa face blindée."""
    if sym: tourne = list(tourne) + [((-t[0], *t[1:]) if plan[0] == 1 else (t[0], -t[1], *t[2:])) for t in tourne]; mi = lambda l: shapely.affinity.scale(l, -1. if plan[0] == 1 else 1., -1. if plan[1] == 1 else 1., origin=(0, 0)); traits = list(traits) + [mi(l) for l in traits]; trappes = list(trappes) + [((-t[0], *t[1:]) if plan[0] == 1 else (t[0], -t[1], *t[2:])) for t in trappes]
    TR_ = [pan(*t[:4]) for t in trappes]; B = sbox(*boite); P = [p for p in polygonize(unary_union([B.exterior, *traits])) if p.area > 400]; P.sort(key=lambda p: (round(p.centroid.x / 40), p.centroid.y)); H = [0., 7., 12., 4., 9.]; T = unary_union(TR_) if TR_ else Polygon(); L = []
    rang = {}
    for p in P: c = p.centroid; a = (round((abs(c.x) if sym and plan[0] == 1 else c.x) / 12), round((abs(c.y) if sym and plan[1] == 1 else c.y) / 12)); q = rang.setdefault(a, len(rang)); h = 0. if any(p.contains(shapely.geometry.Point(z)) for z in zero) else H[(q * 2 + len(nom)) % 5]; r = next((z for z in tourne if p.contains(shapely.geometry.Point(z[:2]))), None); L.append((p, ('plaque', *r[2:]), 14.) if r else (p.difference(T), None, h))
    D_.append((nom, plan, sens, paire, L + [(p, t, 0.) for p, t in zip(TR_, trappes)], contour or B, traits))
XY, XZ, YZ = (0, 1, 2), (0, 2, 1), (1, 2, 0); l = ligne
ecaille('capot_nez', XY, 1, (-640, -240, -290, 240), [l((-650, 122), (-280, 108), cran=-16)], [(-392, 174, 120, 62, 'ouies')], zero=[(-560, 0)], paire=False, sym=True)
ecaille('nez', XY, 1, (-640, 215, -290, 800), [l((-650, 392), (-280, 420), cran=22), l((-650, 610), (-280, 588), cran=-20, ou=.6), l((-470, 405), (-452, 604), cran=0)], [(-385, 505, 104, 92, 'nid'), (-440, 690, 150, 74, 'meca'), (-430, 312, 130, 80, 'ouies')])
ecaille('capot_flanc', XY, 1, (-310, 255, 560, 790), [l((-320, 422), (570, 470), cran=26, ou=.38), l((-320, 628), (570, 604), cran=-22, ou=.62), l((-70, 250), (-24, 800), cran=20, ou=.3), l((248, 250), (206, 800), cran=-24, ou=.66)], [(100, 350, 150, 84, 'ouies'), (-190, 528, 130, 92, 'meca'), (376, 694, 150, 66, 'ouies'), (372, 372, 120, 84, 'meca'), (-190, 706, 120, 60, 'ouies')], tourne=[(100, 536, 1), (-190, 340, 2)])
ecaille('petale', XY, 1, (-310, -5, 160, 270), [l((-320, 128), (170, 142), cran=20, ou=.45), l((-90, -10), (-66, 280), cran=16)], [(46, 206, 120, 62, 'ouies'), (-196, 66, 120, 66, 'nid')], tourne=[(60, 60, 3)])
ecaille('dosseret', XY, 1, (140, -270, 560, 270), [l((130, 112), (570, 124), cran=16), l((318, 104), (330, 280))], [(418, 196, 110, 84, 'ouies')], paire=False, sym=True, tourne=[(236, 200, 4)])
ecaille('aile', XZ, 1, (-560, 380, 392, 1130), [l((-570, 890), (400, 962), cran=24, ou=.40), l((-344, 640), (-300, 1140), cran=22, ou=.6), l((-36, 780), (-10, 1140), cran=-20), l((236, 700), (262, 1140), cran=18), l((-570, 742), (-320, 728), cran=0)], [(-176, 984, 170, 62, 'ouies'), (-446, 826, 112, 74, 'nid'), (324, 901, 104, 72, 'ouies')], tourne=[(118, 1020, 5)])
ecaille('aile_queue', XZ, 1, (380, 380, 640, 1140), [l((370, 912), (650, 936), cran=18), l((370, 640), (650, 618), cran=-18)], [(478, 522, 96, 84, 'nid')], tourne=[(466, 776, 6)])
ecaille('porte_av1', XZ, 1, (540, 640, 1030, 920), [l((742, 630), (786, 930), cran=20)], [(886, 776, 120, 92, 'meca')], zero=[(660, 850), (660, 700)])
ecaille('porte_av2', XZ, 1, (880, 640, 1350, 920), [l((870, 742), (1360, 762), cran=18)], [(1110, 836, 170, 84, 'ouies')], tourne=[(1110, 700, 7)])
ecaille('porte_av3', XZ, 1, (1200, 640, 1600, 920), [l((1424, 630), (1384, 930), cran=-20)], [(1490, 778, 90, 140, 'ouies')])
ecaille('porte_ar1', XZ, 1, (1540, 640, 1900, 920), [l((1690, 630), (1726, 930), cran=18)], [], tourne=[(1626, 782, 9)])
ecaille('porte_ar2', XZ, 1, (1770, 640, 2150, 920), [l((1760, 748), (2160, 762), cran=-18)], [(1964, 832, 118, 72, 'meca')])
ecaille('porte_av_epaule', XZ, 1, (540, 895, 1600, 1290), [l((846, 880), (870, 1300), cran=0), l((1130, 880), (1160, 1020), cran=0), l((1390, 880), (1370, 1020), cran=0)], [(1012, 953, 150, 50, 'ouies')], zero=[(1500, 950), (620, 1100)])
ecaille('porte_ar_epaule', XZ, 1, (1540, 895, 2420, 1010), [l((1760, 880), (1790, 1020)), l((2060, 880), (2030, 1020))], [(1910, 953, 150, 50, 'nid')], zero=[(2200, 950), (1650, 950)])
ecaille('porte_av_bavette', XZ, 1, (540, 400, 1600, 660), [l((820, 380), (860, 670), cran=18), l((1210, 380), (1180, 670), cran=-18)], [(1390, 540, 180, 80, 'ouies')], tourne=[(1020, 540, 8, 484.)])
ecaille('porte_ar_bavette', XZ, 1, (1550, 400, 2260, 850), [l((1860, 380), (1900, 860), cran=18)], [], tourne=[(1730, 548, 10, 484.)])
ecaille('custode', XZ, 1, (2240, 480, 3320, 1005), [l((2500, 700), (2530, 1010), cran=16), l((2800, 700), (2770, 1010), cran=-16), l((3040, 480), (3060, 1010), cran=18), l((3050, 780), (3330, 766))], [(2916, 908, 130, 76, 'meca')], tourne=[(2650, 960, 11, 898.)])
ecaille('hayon', YZ, 1, (-660, 1050, 660, 1700), [l((210, 1040), (226, 1160), cran=0), l((452, 1040), (440, 1160), cran=0), l((260, 1500), (250, 1700)), l((540, 1330), (670, 1350))], [], zero=[(0, 1100)], paire=False, sym=True)
for n_, x0, x1 in (('toit1', 980, 1704), ('toit2', 1704, 2410), ('toit3', 2410, 3130)): ecaille(n_, XY, 1, (x0 - 10, -760, x1 + 10, 760), [l((x0 - 20, 236), (x1 + 20, 220), cran=22), l((x0 - 20, 482), (x1 + 20, 500), cran=-22, ou=.6), l(((x0 + x1) / 2 - 30, 228), ((x0 + x1) / 2 + 20, 770), cran=20)], [(x0 + 180, 352, 200, 110, 'ouies'), ((x0 + x1) / 2, 110, 260, 90, 'ouies')], paire=False, sym=True, tourne=[((x0 + x1) / 2 - 130, 590, 12), ((x0 + x1) / 2 + 160, 360, 13)])
def _miroir(p, plan): return shapely.affinity.scale(p, -1. if plan[0] == 1 else 1., -1. if plan[1] == 1 else 1., origin=(0, 0))
def monter(GR, M):
    """Ajoute à la liste des groupes d'armure une plaque par tuile ; le groupe d'origine garde tout ce qui n'est pas peint."""
    for nom, plan, sens, paire, L, _, _ in D_:
        for c in ('_d', '_g') if paire else ('',):
            g = next(x for x in GR if x['nom'] == nom + c); g['sans'] = 'peinture'; P = [p if c != '_g' else _miroir(p, plan) for p, _, _ in L]
            for q in range(len(L)): mod = f'{nom}_e{q}{c}'; GR.append(dict(nom=mod, os=mod, pieces=g['pieces'], tuile=(nom + c, plan, P, q), K=M.pose_tole(mod)))
# ---------------- relief réel des tôles : à refaire si le dessin change (python ecailles.py voiture.pkl)
def points(prims, plan, sens):
    """Sommets de la face extérieure peinte : (u, v, profondeur) et normales."""
    V = []; N = []
    for m, v, n, f in prims:
        if m != 'peinture': continue
        t = v[f]; w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ok = w[:, plan[2]] * sens > .35 * np.linalg.norm(w, axis=1); i = np.unique(f[ok]); V.append(v[i]); N.append(n[i])
    return np.vstack(V).astype(float), np.vstack(N).astype(float)
def contour(prims, plan, sens, pas=5.):
    """Contour projeté de la tôle, relevé sur une trame."""
    from PIL import Image, ImageDraw
    T = [v[f][:, :, list(plan[:2])] for m, v, n, f in prims if m == 'peinture']; T = np.concatenate(T); lo, hi = T.reshape(-1, 2).min(0) - pas, T.reshape(-1, 2).max(0) + pas; w, h = np.ceil((hi - lo) / pas).astype(int); I = Image.new('1', (int(w), int(h))); d = ImageDraw.Draw(I); Q_ = (T - lo) / pas
    for t in Q_: d.polygon([tuple(p) for p in t], fill=1, outline=1)
    X_ = np.pad(np.asarray(I).astype(np.int8), ((0, 0), (1, 1))); B = []
    for j, r in enumerate(np.diff(X_, axis=1)): a, b = np.flatnonzero(r > 0), np.flatnonzero(r < 0); B += [sbox(lo[0] + x * pas, lo[1] + j * pas, lo[0] + y * pas, lo[1] + (j + 1.02) * pas) for x, y in zip(a, b)]
    return unary_union(B).buffer(-1.5 * pas, join_style=2).simplify(3.)
class Tole:
    """Hauteur et normale de la tôle au point (u, v) du dessin."""
    def __init__(s, prims, plan, sens):
        from scipy.spatial import cKDTree
        s.V, s.N = points(prims, plan, sens); s.plan, s.sens = plan, sens; s.T = cKDTree(s.V[:, list(plan[:2])])
    def __call__(s, u, v, k=14):
        d, i = s.T.query([u, v], k=k); p = s.V[i]; w = 1 / (d + 3.); n = (s.N[i] * w[:, None]).sum(0); n /= np.linalg.norm(n); a, b, c = s.plan; ok = s.N[i] @ n > .9; p, w = p[ok], w[ok]; z = ((p[:, c] + (n[a] * (p[:, a] - u) + n[b] * (p[:, b] - v)) / n[c]) * w).sum() / w.sum(); q = np.zeros(3); q[a], q[b], q[c] = u, v, z; return q, n
def modules(car, couper, GR):
    """Écrit ecailles.json : pour chaque plaque, son module parent, sa course et, pour les trappes, son axe de pivot."""
    R = []
    for nom, plan, sens, paire, L, _, _ in D_:
        g = next(x for x in GR if x['nom'] == nom + ('_d' if paire else '')); prims = [x for p, pl in g['pieces'] if p in car for x in (couper(car[p], pl) if pl else car[p])]; T = Tole(prims, plan, sens); contour_ = contour(prims, plan, sens); base = g['os'][:-2] if paire and g['os'].endswith('_d') else g['os']; C0 = T.V[:, list(plan[:2])].mean(0)
        for q, (p, t, h) in enumerate(L):
            pl = t is not None and t[0] == 'plaque'; bo = p.intersection(contour_).bounds if t is None or pl else None; c = A(p.representative_point().coords[0]) if t is None else A([(bo[0] + bo[2]) / 2, (bo[1] + bo[3]) / 2]) if pl else A(t[:2], float); s, n = T(*c); e = np.zeros(3); e[plan[0]], e[plan[1]] = (c - C0) * (.028 if t is None else .018); r = dict(nom=f'{nom}_e{q}', base=base, paire=paire, q=q)
            if t is None: r['v'] = np.round(e + n * h, 2).tolist()
            else: k = plan[0] if ((bo[2] - bo[0] >= bo[3] - bo[1]) if pl else t[2] >= t[3]) else plan[1]; x = np.zeros(3); x[k] = 1.; x -= n * (x @ n); x /= np.linalg.norm(x); r['v'] = np.round(e + n * (h if pl else -7.), 2).tolist(); r['axe'] = np.round(x, 5).tolist(); r['p'] = np.round(s - n * 4.5, 2).tolist(); r['n'] = np.round(n, 5).tolist(); r['l'] = round(float(min(bo[2] - bo[0], bo[3] - bo[1]) if pl else min(t[2], t[3])) / 2, 1)
            R.append(r)
    return R
if __name__ == '__main__':
    import sys, os, json, pickle; d = os.path.dirname(os.path.abspath(__file__)); f = os.path.join(d, 'ecailles.json'); json.dump([], open(f, 'w')); import armure
    car, _ = pickle.load(open(sys.argv[1], 'rb')); R = modules(car, armure.couper, armure.GR); open(f, 'w').write('[\n' + ',\n'.join(json.dumps(r) for r in R) + ']\n'); print(len(R), 'plaques')
