"""Sous les écailles : tôle de fond, longerons d'acier le long de chaque découpe, traverses, vis ; envers mécanique des trappes qui pivotent. Tout suit le relief réel de la carrosserie."""
from peau import *
from peau import _pieces
from organes_robot import *
from carapace_bras import vers_repos
import armure, ecailles as E, mecanisme as M_
class Drap:
    """Surface d'une tôle : un dessin (u, v, hauteur) dans le plan de projection est posé dessus."""
    def __init__(s, T, bornes, pas=45.):
        u0, v0, u1, v1 = bornes; s.u, s.v = np.linspace(u0, u1, max(2, int((u1 - u0) / pas) + 2)), np.linspace(v0, v1, max(2, int((v1 - v0) / pas) + 2)); G = [[T(u, v) for u in s.u] for v in s.v]; s.C, s.N = A([[g[0] for g in r] for r in G]), A([[g[1] for g in r] for r in G]); a, b, c = T.plan; s.droit = (1 if (a, b) in ((0, 1), (1, 2)) else -1) * T.sens > 0
    def _f(s, T, u, v):
        u, v = np.clip(u, s.u[0], s.u[-1]), np.clip(v, s.v[0], s.v[-1]); i = np.clip(np.searchsorted(s.u, u) - 1, 0, len(s.u) - 2); j = np.clip(np.searchsorted(s.v, v) - 1, 0, len(s.v) - 2); x, y = ((u - s.u[i]) / (s.u[i + 1] - s.u[i]))[:, None], ((v - s.v[j]) / (s.v[j + 1] - s.v[j]))[:, None]; return (T[j, i] * (1 - x) + T[j, i + 1] * x) * (1 - y) + (T[j + 1, i] * (1 - x) + T[j + 1, i + 1] * x) * y
    def enroule(s, m):
        a, b = m[0].min(0), m[0].max(0)
        for k, L in ((0, s.u), (1, s.v)):
            for c in L:
                if a[k] + .05 < c < b[k] - .05: m = trancher(m, k, c)
        v, f = m; return s._f(s.C, v[:, 0], v[:, 1]) + s._f(s.N, v[:, 0], v[:, 1]) * v[:, 2:3], f if s.droit else f[:, ::-1]
    def solide(s, pg, z, ep, bev=1.6): return s.enroule(extrude(pg, ep, bev, o=(0, 0, z), bevb=.4))
    def p(s, u, v, z=0.): u, v = A([float(u)]), A([float(v)]); return (s._f(s.C, u, v) + s._f(s.N, u, v) * z)[0]
    def n(s, u, v): return unit(s._f(s.N, A([float(u)]), A([float(v)]))[0])
def construire():
    for nom, plan, sens, paire, L, _, traits in E.D_:
        cote = 'd' if paire else ''; g_ = next(x for x in armure.GR if x['nom'] == nom + ('_d' if paire else '')); prims = [x for p, pl in g_['pieces'] if p in E.VOITURE for x in (armure.couper(E.VOITURE[p], pl) if pl else E.VOITURE[p])]
        T = E.Tole(prims, plan, sens); F = E.contour(prims, plan, sens); F = max(_pieces(F), key=lambda q: q.area) if len(_pieces(F)) else None
        if F is None: continue
        if nom.endswith('bavette'): F = F.intersection(sbox(-9e3, 478., 9e3, 9e3)); F = max(_pieces(F), key=lambda q: q.area)      # le retour du bas de caisse reste libre
        rg = np.random.default_rng(len(nom) * 7 + 1); S = Drap(T, F.bounds); g = {}; trappes = [p for p, t, _ in L if t is not None and t[0] != 'plaque']; libre = F.buffer(-10, join_style=2); trous = unary_union([p.buffer(-9, join_style=2) for p in trappes]) if trappes else Polygon()
        for q in _pieces(libre.difference(trous)): ajoute(g, 'graphite', S.solide(q, -25, 5))
        B = unary_union([t.buffer(15, cap_style=2, join_style=2) for t in traits]).intersection(libre.buffer(-4)).difference(trous.buffer(6))      # longerons : visibles au fond de chaque joint ouvert
        for q in _pieces(B): ajoute(g, 'acier_robot', S.solide(q, -21, 8, 2.))
        B2 = unary_union([p.exterior.buffer(9, join_style=2) for p in trappes]).intersection(libre).difference(B.buffer(1)) if trappes else Polygon()
        for q in _pieces(B2): ajoute(g, 'alu_robot', S.solide(q, -21, 7.5, 1.6))
        u0, v0, u1, v1 = F.bounds; N = [sbox(u, v0, u + 12, v1) for u in np.arange(u0 + 60, u1, 118)] + [sbox(u0, v, u1, v + 12) for v in np.arange(v0 + 52, v1, 104)]; N = unary_union(N).intersection(libre.buffer(-6)).difference(unary_union([B.buffer(3), trous.buffer(12)]))
        for q in _pieces(N): ajoute(g, 'graphite', S.solide(q, -21, 6, 1.4), S.solide(q, -33, 9, 1.4))
        for t in traits:
            for d in np.arange(34, t.length, 62):
                p = t.interpolate(d)
                if B.buffer(-9).contains(p): ajoute(g, 'boulon' if rg.random() < .7 else 'laiton', vis(S.p(p.x, p.y, -13.4), S.n(p.x, p.y), 5.4, creuse=rg.random() < .5))
        base = g_['os'][:-2] if paire and g_['os'].endswith('_d') else g_['os']; ref = g_['os'] if g_['os'] in M_.MOD else None
        piece(f'ossature_{nom}', base + ('*' if paire and not g_['os'].endswith('_d') else ''), vers_repos(g_['os'], g), cote)
        # envers des trappes : c'est lui que l'on voit quand le robot est debout
        for q, (p, t, _) in enumerate(L):
            if t is None: continue
            mod = f'{nom}_e{q}'
            if t[0] == 'plaque':      # face cachée d'une plaque entière : blindage complet, dessiné vers l'intérieur
                P = p.buffer(-4, join_style=2).intersection(F.buffer(-20, join_style=2)); P = P.intersection(sbox(-9e3, t[2], 9e3, 9e3)) if len(t) > 2 else P; P = max(_pieces(P), key=lambda z: z.area); u0, v0, u1, v1 = P.bounds; mu, mv, a, b = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2
                serre = lambda u, v: A([u, v]) + (A(shapely.ops.nearest_points(P, shapely.geometry.Point(u, v))[0].coords[0]) - [u, v]) * .8; C = A([[(lambda r: r[0] - r[1] * 13.)(T(*serre(mu + x * a, mv + y * b))) for x in np.linspace(-1, 1, 7)] for y in np.linspace(-1, 1, 6)]); H = Peau(C, 3, T(mu, mv)[0] + T(mu, mv)[1] * 400); g = {}; vers = lambda z: shapely.affinity.affine_transform(z, [H.l / 2 / a, 0, 0, H.h / 2 / b, -mu * H.l / 2 / a, (b - mv) * H.h / 2 / b]); Fp = vers(P); rp = np.random.default_rng(t[1]); f = H.forme; s_ = ['ouies', 'meca', 'nid'][t[1] % 3]
                w_ = [(-.62, .20), (-.10, .20), (.02, .30), (.02, .56), (-.52, .56), (-.62, .46)]; w_ = [(-x, y) for x, y in w_] if rp.random() < .5 else w_; w_ = [(x, 1 - y) for x, y in w_] if rp.random() < .5 else w_; fen = [(s_, z) for z in [f(w_)] if Fp.buffer(-14).contains(z)]
                blinde(g, H, Fp, fen=fen, mat=['carrosse', 'blindage'][t[1] % 2], dessous='graphite', ep=9, z=1.5, relief=.86, amax=26000., lisere=('alu_robot', None), graine=200 + t[1], deb=0.); piece(f'envers_{nom}_{q}', mod, vers_repos(mod + ('_d' if paire else ''), g), cote); continue
            cx, cy, w, h, sorte = t; g = {}; s, n = T(cx, cy); a, b = w / 2 - 5, h / 2 - 5
            C = A([[(lambda r: r[0] - r[1] * 11.5)(T(cx + x * a, cy + y * b)) for x in (-1, -.4, .4, 1)] for y in (-1, 0, 1)]); H = Peau(C, 3, s + n * 200); f = H.forme; k = .5 if min(w, h) < 74 else .6
            blinde(g, H, f([(-1, .10), (-.92, 0), (.92, 0), (1, .10), (1, .90), (.92, 1), (-.92, 1), (-1, .90)]), fen=[(sorte, f([(-.70, .24), (.62, .20), (.74, .30), (.70, .78), (-.62, .80), (-.74, .70)]))], mat='blindage' if q % 2 else 'titane', dessous='graphite', ep=8, z=1., rv=4., relief=k, lisere=('alu_robot', None), graine=q + len(nom), deb=0.)
            mod = f'{nom}_e{q}'; piece(f'envers_{nom}_{q}', mod, vers_repos(mod + ('_d' if paire else ''), g), cote)
    interieurs()
def interieurs():
    """Faces intérieures devenues visibles : panneau dorsal sous le bas du hayon, envers des portes avant."""
    g = {}; X = lambda y, z: 3338. - max(abs(y) - 300, 0) * .035 - max(z - 940, 0) * .10; ys = (-590, -420, -210, 0, 210, 420, 590); C = A([[v3(X(y, z), y, z) for y in ys] for z in (724, 830, 940, 1046)]); S = Peau(C, 6, v3(4200, 0, 880)); L, H = S.l, S.h; f = S.forme; sg = 1 if S.p(L * .3, H * .5)[1] > 0 else -1; bas = S.p(0, H * .1)[2] < S.p(0, H * .9)[2]; q = lambda p: f([(sg * x, y if bas else 1 - y) for x, y in p]); mir = lambda p: [(-x, y) for x, y in p][::-1]
    F = q([(-.96, 0), (-.40, 0), (-.30, .06), (.30, .06), (.40, 0), (.96, 0), (1, .10), (1, .62), (.90, .90), (.62, 1), (.22, .92), (-.22, .92), (-.62, 1), (-.90, .90), (-1, .62), (-1, .10)]); fan = [q([(s * .52 + .17 * np.cos(t), .50 + .30 * np.sin(t)) for t in np.arange(24) * np.pi / 12]) for s in (-1, 1)]; ail = [(.08, .56), (.26, .56), (.30, .64), (.28, .84), (.08, .84)]; nid = [(.78, .16), (.94, .16), (.94, .58), (.86, .78), (.78, .70)]
    trou = unary_union(fan); blinde(g, S, F.difference(trou.buffer(3)), coupes=[coupe((-L, H * .5), (L, H * .5)), *[coupe((s * L * .165, -9), (s * L * .150, H * 1.1), s * 16, .5) for s in (-1, 1)]], fen=[('ouies', q(ail)), ('ouies', q(mir(ail))), ('nid', q(nid)), ('nid', q(mir(nid)))], sur=[(q([(-.05, .14), (.05, .14), (.07, .30), (.035, .46), (-.035, .46), (-.07, .30)]), 9, 'bronze')], ep=11, z=4, lisere=('alu_robot', None), graine=301, rv=6)
    for k in (0, 1):      # deux turbines carénées
        c = fan[k].centroid; o, n = S.p(c.x, c.y, 0), S.n(c.x, c.y); R = 98.; put = lambda m: place(m, o, n, (0, 0, 1)); ajoute(g, 'graphite', put(turn([(0, -34), (R + 6, -34), (R + 6, -26), (0, -26)], 1, 72)), put(ring([(R - 4, -30), (R - 4, 12), (R + 1, 17), (R + 9, 17), (R + 14, 10), (R + 14, -30)], 2, 96))); ajoute(g, 'alu_robot', put(ring([(R - 16, 6), (R - 16, 14), (R - 6, 18), (R - 4, 14), (R - 4, 6)], 1.4, 96)), put(turn([(0, -28), (30, -28), (30, -8), (22, 4), (0, 8)], 2.2, 56)))
        for i in range(17):
            t = 2 * np.pi * i / 17; e, w = v3(np.cos(t), np.sin(t), 0), v3(-np.sin(t), np.cos(t), 0); ajoute(g, 'titane', put(cv([e * r + w * (d + s * .9 * b) + v3(0, 0, z + s * 1.6) for r, b in ((26, 5), (R - 7, 15)) for d, z in ((-b, -20), (b, -6)) for s in (-1, 1)], .6)))
        ajoute(g, 'acier_robot', *[put(cv([v3(np.cos(t), np.sin(t), 0) * r + v3(-np.sin(t), np.cos(t), 0) * s * 3.4 + v3(0, 0, z) for r in (18, R - 8) for s in (-1, 1) for z in (5, 12)], 1.2)) for t in np.radians((90, 210, 330))]); ajoute(g, 'boulon', put(vis((0, 0, 8), (0, 0, 1), 9)), couronne(o + n * 16, n, R + 5, 12, 5.))
    for s in (-1, 1):      # conduites jumelles et sorties
        rigides(g, [S.p(sg * s * L * .075, H * (.30 if bas else .70), 26), S.p(sg * s * L * .10, H * (.62 if bas else .38), 34), S.p(sg * s * L * .10, H * (.88 if bas else .12), 26)], 3, 5, lat=(0, 1, 0), brides=(.3, .7)); annele(g, [S.p(sg * s * L * .33, H * .12, 20), S.p(sg * s * L * .42, H * .06, 42), S.p(sg * s * L * .47, H * .20, 30)], 13)
    piece('hayon_envers', 'hayon_bas', vers_repos('hayon_bas', g))
    # envers des portes avant : tôle de renfort blindée, lève-vitre, moteur, faisceau
    for k, (n, y0) in enumerate((('porte_av1', 786), ('porte_av2', 786), ('porte_av3', 786), ('porte_av_epaule', 779), ('porte_av_bavette', 780))):
        gr = next(x for x in armure.GR if x['nom'] == n + '_d'); prims = [x for p, pl in gr['pieces'] if p == 'porte_av_d' for x in (armure.couper(E.VOITURE[p], pl) if pl else E.VOITURE[p])]; F = E.contour(prims, E.XZ, 1).buffer(-14, join_style=2); F = max(_pieces(F), key=lambda q: q.area); x0, z0, x1, z1 = F.bounds; a = lambda z: y0 - 1. if n != 'porte_av_bavette' else y0 - 1. - max(560 - z, 0) * .13
        C = A([[v3(x, a(z), z) for x in np.linspace(x0, x1, 4)] for z in np.linspace(z1, z0, 4)]); S = Peau(C, 5, v3((x0 + x1) / 2, 3000, (z0 + z1) / 2)); sg = 1 if S.p(S.l * .3, S.h * .5)[0] > (x0 + x1) / 2 else -1; vers = lambda z: shapely.affinity.affine_transform(z, [sg * S.l / (x1 - x0), 0, 0, -S.h / (z1 - z0), -sg * (x0 + x1) / 2 * S.l / (x1 - x0), z1 * S.h / (z1 - z0)]); Fp = vers(F); g = {}; cx, cy = Fp.representative_point().coords[0]; w = min(S.l * .30, 150); h = S.h * .40; fe = biseau_(cx, cy, w, h)
        blinde(g, S, Fp, fen=[(('ouies', 'meca', 'nid', 'ouies', 'meca')[k], fe)] if Fp.buffer(-12).contains(fe) else [], mat='blindage' if k in (1, 3) else 'graphite', dessous=None, ep=9, z=0, relief=.95, amax=24000., lisere=('alu_robot', None), graine=320 + k); piece(f'envers_{n}', n, vers_repos(n + '_d', g), 'd')
def biseau_(cx, cy, w, h, c=12.): return Polygon([(cx - w / 2 + c, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2 - c), (cx + w / 2 - c, cy + h / 2), (cx - w / 2, cy + h / 2), (cx - w / 2, cy - h / 2 + c)])
