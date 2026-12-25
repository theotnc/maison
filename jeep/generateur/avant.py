"""Face avant et feux arrière haute définition : porte-calandre, calandre et cerclages, phares H4, clignotants, feux de position, monogrammes."""
from surf import *
from reg import *
import shapely, shapely.affinity
X = lambda *a: np.array(a, float)
P = lambda pts: Polygon(np.array(pts))
def dedans(pg):
    """Distance au bord, positive à l'intérieur."""
    def f(p): q = shapely.points(p); d = shapely.distance(pg.exterior, q); return np.where(shapely.contains(pg, q), d, -d)
    return f
def miroir2(g): return shapely.affinity.scale(g, -1, 1, origin=(0, 0))
def cousu(a, b):
    """Bande entre deux anneaux de même nombre de points."""
    n = len(a); F = []; from kit import _ring_strip
    _ring_strip(n, 0, n, F); return (np.vstack([a, b]), np.vstack(F))
def contour(pg, pas): return resample(shapely.geometry.polygon.orient(pg).exterior.coords, pas)
def xf(z): return -628 - (980 - np.minimum(z, 980)) * .175 + 30 * sig((z - 965) / 40)
def header(p, off=0):
    """Face avant : u = largeur déroulée (800 = angle, 1000 = flanc d'aile), z."""
    u, z = p[:, 0], p[:, 1]; a = np.abs(u); o = np.zeros((len(u), 2)); yc = Y(np.full(len(z), -600.), z) - 3; w_ = [np.exp(-(d / 30) ** 2) for d in np.linspace(-60, 60, 17)]
    for d, g in zip(np.linspace(-60, 60, 17), w_):
        t = np.abs(a + d * np.clip((1000 - a) / 60, 0, 1)); k = np.clip(t / 800, 0, 1); x = xf(z) + 40 * k ** 2.4; y = yc * k; w = np.clip((t - 800) / 200, 0, 1); x = x + (-558 - x) * w; y = y + (Y(np.full(len(z), -558.), z) - y) * w; o += np.c_[x, y] * g / sum(w_)
    return np.c_[o[:, 0] + off, np.sign(u) * o[:, 1], z]
def normal(p, off):
    """Face avant décalée de off suivant sa normale, vers l'intérieur."""
    n = surf_n(header, p, 1.); return header(p) + n * (np.sign(n[:, :1]) * np.reshape(off, (-1, 1)) if np.ndim(off) else np.sign(n[:, :1]) * off)
BAIE = rect(-797, 714, 797, 985, 24, 8); LAMPE = (676., 896.); FENTES = [148. * k for k in range(-3, 4)]
CREUX = rect(548, 807, 860, 1040, 18, 8); PH = rect(573, 822, 779, 972, 30, 8); CLI = rect(568, 734, 784, 798, 12, 6)
FENTE = lambda c: rect(c - 51, 740, c + 51, 954, 15, 6)
def relief_calandre(p):
    q = np.c_[np.abs(p[:, 0]), p[:, 1]]; d = 24 * sig(dedans(CREUX)(q) / 11); c = np.round(p[:, 0] / 148).clip(-3, 3) * 148.; f = -dedans(FENTE(0.))(np.c_[p[:, 0] - c, p[:, 1]])
    d = d + 5 * sig((f - 8) / 7) * sig((548 - q[:, 0]) / 10); return d      # jonc autour de chaque fente, logement des phares en retrait
def build(EXT='peinture'):
    import kit; fin, kit.REFLET[0] = kit.REFLET[0], 4.      # face avant : les lignes de forme suffisent
    try: _build(EXT)
    finally: kit.REFLET[0] = fin
def _build(EXT):
    m2 = miroir2; sm = P([(868, 740), (956, 740), (950, 958), (892, 958)]).buffer(-9).buffer(9)
    hp = rect(-1000, 694, 1000, 996, 3); hz = hp.difference(union(BAIE, sm, m2(sm)))
    lg = [([(s * u, 698), (s * u, 992)], 12) for u in range(700, 1000, 14) for s in (1, -1)]
    part('porte_calandre', 'Porte-calandre (face avant)', 'CAR', {EXT: panel(header, hz, 18, 5, 26, -1, lg, estep=9)}, (-520, 0, 60), fig='007-710', it=3, en='Panel, Grille Opening (GOP)')
    uu = np.linspace(-996, 996, 150); tb = [normal(np.c_[uu, np.full(150, 994.)], o_) + X(0, 0, dz) for o_, dz in ((0, 0), (1.5, 3), (5, 4.5), (20, 5.5), (45, 6), (80, 5))]; PARTS['porte_calandre']['geo'][EXT] = join(PARTS['porte_calandre']['geo'][EXT], haut(loft(np.stack(tb, 0), False, False)))
    bolts('porte_calandre', 6, 18, [(-606, y, 988) for y in (-560, -280, 0, 280, 560)], (0, 0, 1), kind='nut', t=4, n='GOP sur traverse supérieure', key=10); bolts('porte_calandre', 6, 18, [(-556, s * 812, z) for s in (1, -1) for z in (740, 930)], (1, 0, 0), kind='nut', t=4, n='GOP sur aile', key=10)
    # calandre et cerclages d'une seule pièce
    EC = 24 + 3
    fentes = union(*[FENTE(c) for c in FENTES]); gi = BAIE.buffer(-4).difference(union(fentes, PH, m2(PH), CLI, m2(CLI)))
    ex = [(FENTE(c).buffer(k).exterior.coords, 6, 1) for c in FENTES for k in (4, 6, 8, 10, 12, 14.5, 17.5, 21)] + [(g.buffer(-k).exterior.coords, 7, 1) for g in (CREUX, m2(CREUX)) for k in (-15, -11, -8, -5.5, -3, 0, 3, 5.5, 8, 11, 15)]
    ail = []
    for c in FENTES:
        for k in np.linspace(-36, 36, 6): x_ = 40 * (abs(c + k) / 800) ** 2.4; ail.append(extrude(P([(xf(738) + x_ + 26, 738), (xf(738) + x_ + 42, 738), (xf(956) + x_ + 42, 956), (xf(956) + x_ + 26, 956)]), 3, .8, 'y', (0, c + k - 1.5, 0)))
        for z in np.arange(756, 950, 27): x_ = 40 * (abs(c) / 800) ** 2.4; ail.append(box(xf(z) + x_ + 40, c - 52, z - 1.2, xf(z) + x_ + 54, c + 52, z + 1.2, .6))
    cadre = rect(-545, 728, 545, 966, 10).difference(union(*[rect(c - 48, 742, c + 48, 952, 10) for c in FENTES]))
    part('calandre', 'Calandre (7 fentes) et entourages de phares', 'CAR', {EXT: panel(lambda p: header(p, 3) + np.c_[relief_calandre(p), np.zeros((len(p), 2))], gi, 15, 3.5, 30, -1, ex, estep=8), 'plastique_noir': [panel(lambda p: header(p, 34), cadre, 30, 2, 8, -1)] + ail}, (-760, 0, 60), fig='007-710', it=1, en='Grille')
    bolts('calandre', 5, 20, [(-636, y, 973) for y in (-520, -222, 0, 222, 520)] + [(-672, y, 734) for y in (-370, 370)], (-1, 0, 0), kind='ph', t=2, n='Vis de calandre', key='PH2')
    # phare H4 rectangulaire 200 × 142
    yl, zl = LAMPE; gl = rect(yl - 95, zl - 68, yl + 95, zl + 68, 24, 8); dome = lambda p: ((1 - ((p[:, 0] - yl) / 104) ** 2) * (1 - ((p[:, 1] - zl) / 76) ** 2)).clip(0)
    verre = lambda p, o=0: header(p, 17 + o) - np.c_[9 * dome(p), np.zeros((len(p), 2))]
    def stries(p):
        q = verre(p, 3.5); u, v = p[:, 0] - yl, p[:, 1] - zl; s = np.where(np.abs(u) < 62, np.abs(np.sin(u * np.pi / 11)) * 2.4, np.abs(np.sin((u - np.sign(u) * v * .55) * np.pi / 15)) * 2.2) * sig((66 - np.abs(v)) / 6); h = .7 * np.abs(np.sin(v * np.pi / 34)); q[:, 0] += s + h; return q
    def bol(p): r = np.hypot(p[:, 0] - yl, p[:, 1] - zl); q = header(np.c_[np.full(len(p), yl), np.full(len(p), zl)], 24); return np.c_[q[:, 0] + 74 * (1 - (r / 122).clip(0, 1) ** 2) + 2, header(p)[:, 1], p[:, 1]]
    gb = gl.buffer(-2); c = contour(gb, 7); paroi = cousu(verre(c, 6), bol(c)); fx = float(verre(X(yl, zl)[None], 0)[0, 0]); yb = float(header(X(yl, zl)[None])[0, 1])
    o = X(fx, yb, zl); amp = [turn([(8.2, 0), (8.2, 32), (6.5, 37)], 2, 24, '-x', o + X(62, 0, 0))]
    verre2 = lambda p: header(p, 17) 
    pair('phare', 'Optique de phare {} (H4, 200 mm)', 'ECL', {'verre_optique': panel(verre, gl, 12, 3, 10, -1), 'verre_strie': grid2(stries, gb, 1.3), 'chrome': [panel(lambda p: header(p, 14), PH.buffer(-1.5).difference(gl.buffer(-1)), 8, 2.4, 14, -1, estep=5)], 'reflecteur': [panel(bol, gb.difference(circ(yl, zl, 15, 36)), 8, 0, 0, -1), paroi, cyl(o + X(40, 0, -7), o + X(58, 0, -7), 8, 8, 20)], 'ampoule': amp, 'plastique_noir': [cyl(o + X(76, 0, 0), o + X(112, 0, 0), 40, 32, 40), cyl(o + X(24, 0, 0), o + X(31, 0, 0), 6.5, 8.2, 20)]}, (-560, 70, 0), fig='008-1140', it=1, it2=1, en='Headlamp')
    bolts2('phare', 4, 12, [tuple(header(X(u, z)[None], 27)[0]) for u, z in ((566, 962), (566, 838), (787, 838), (700, 978))], (-1, 0, 0), kind='tx', t=2, n='Vis de cerclage de phare', key='T15')
    # clignotant : cabochon lisse, stries verticales intérieures
    ci = CLI.buffer(-2.5); cent = lambda p: (1 - (dedans(ci)(p) / 26).clip(0, 1)) ** 2.5
    cab = lambda p: header(p, 2) + np.c_[5 * cent(p), np.zeros((len(p), 2))]
    def str2(p): q = header(p, 10); q[:, 0] += 2.6 * np.abs(np.sin(p[:, 0] * np.pi / 9)) + 1.5 * np.abs(np.sin(p[:, 1] * np.pi / 16)); return q
    pair('clignotant_av', 'Clignotant avant {}', 'ECL', {'ambre': [panel(cab, ci, 10, 3, 16, -1, estep=6)], 'fond_ambre': grid2(str2, ci.buffer(-4), 1.6), 'plastique_noir': [flip(panel(lambda p: header(p, 44), ci.buffer(-1), 30, 0, 0, 1)), cousu(header(contour(ci.buffer(-1), 12), 14), header(contour(ci.buffer(-1), 12), 44))]}, (-520, 80, -40), fig='008-1140', it=10, en='Lamp, Park and Turn Signal'); bolts2('clignotant_av', 5, 20, [tuple(header(X(u, 766)[None], 1)[0]) for u in (580, 772)], (-1, 0, 0), kind='ph', t=2, n='Vis de clignotant', key='PH2')
    s2 = sm.buffer(-2.5); cs = lambda p: normal(p, -3 + 4 * (1 - (dedans(s2)(p) / 16).clip(0, 1)) ** 2)
    str3 = lambda p: normal(p, 6 + 2.2 * np.abs(np.sin(p[:, 1] * np.pi / 10)))
    pair('feu_lateral', 'Feu de position latéral {}', 'ECL', {'ambre': [panel(cs, s2, 8, 3, 14, -1, estep=6)], 'fond_ambre': grid2(str3, s2.buffer(-5), 1.8)}, (-300, 320, 0), fig='008-1140', it=4, en='Lamp, Side Marker'); bolts2('feu_lateral', 5, 16, [(-592, 822, 944), (-592, 822, 754)], (0, 1, 0), kind='ph', t=2, n='Vis de feu latéral', key='PH2')
def haut(m):
    p = m[0][m[1]]; return m if np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0)[2] > 0 else flip(m)
def grid2(f, pg, pas):
    """Grille fine d'une surface limitée à un polygone (verres striés)."""
    x0, y0, x1, y1 = pg.bounds; nx, ny = int((x1 - x0) / pas) + 2, int((y1 - y0) / (pas * 3)) + 2; m = grid(f, np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), -1); U, W = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); ok = shapely.contains_xy(pg, U.ravel(), W.ravel()); return (m[0], m[1][ok[m[1]].all(1)])
# ---------- lettrages au trait ----------
def trait(txt, h, larg=1.25, ep=.15, esp=.32, pench=0, r=.24):
    """Lettres bâton étirées (style des monogrammes Cherokee) : squelettes arrondis puis épaissis."""
    L = dict(C=[[(1, .82), (1, 1), (0, 1), (0, 0), (1, 0), (1, .18)]], H=[[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]], E=[[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, .5), (.92, .5)]], R=[[(0, 0), (0, 1), (1, 1), (1, .46), (0, .46)], [(.62, .46), (1, 0)]], O=[[(0, .5), (0, 1), (1, 1), (1, 0), (0, 0), (0, .5)]], K=[[(0, 0), (0, 1)], [(1, 1), (.18, .5), (1, 0)]], S=[[(1, .84), (1, 1), (0, 1), (0, .52), (1, .48), (1, 0), (0, 0), (0, .16)]], P=[[(0, 0), (0, 1), (1, 1), (1, .44), (0, .44)]], T=[[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]], D=[[(0, 0), (0, 1), (.7, 1), (1, .7), (1, .3), (.7, 0), (0, 0)]], X=[[(0, 0), (1, 1)], [(0, 1), (1, 0)]], N=[[(0, 0), (0, 1), (1, 0), (1, 1)]], B=[[(0, .5), (1, .5), (1, 0), (0, 0), (0, 1), (.92, 1), (.92, .5)]], U=[[(0, 1), (0, 0), (1, 0), (1, 1)]], L=[[(0, 1), (0, 0), (1, 0)]], A=[[(0, 0), (0, 1), (1, 1), (1, 0)], [(0, .42), (1, .42)]], M=[[(0, 0), (0, 1), (.5, .3), (1, 1), (1, 0)]], G=[[(1, .84), (1, 1), (0, 1), (0, 0), (1, 0), (1, .5), (.55, .5)]], W=[[(0, 1), (.25, 0), (.5, .7), (.75, 0), (1, 1)]], Y=[[(0, 1), (.5, .5), (1, 1)], [(.5, .5), (.5, 0)]], V=[[(0, 1), (.5, 0), (1, 1)]], F=[[(1, 1), (0, 1), (0, 0)], [(0, .5), (.9, .5)]], I=[[(.5, 0), (.5, 1)]])
    L |= {'0': L['O'], '1': [[(.3, .8), (.6, 1), (.6, 0)]], '2': [[(0, .8), (0, 1), (1, 1), (1, .55), (0, .3), (0, 0), (1, 0)]], '5': [[(1, 1), (0, 1), (0, .56), (1, .56), (1, 0), (0, 0), (0, .16)]], '7': [[(0, 1), (1, 1), (.4, 0)]], '4': [[(.75, 0), (.75, 1), (0, .3), (1, .3)]], '/': [[(0, -.1), (1, 1.1)]], '+': [[(.5, .15), (.5, .85)], [(.1, .5), (.9, .5)]], '.': [[(.25, 0), (.75, 0)]], '-': [[(.1, .5), (.9, .5)]], '3': [[(0, 1), (1, 1), (1, 0), (0, 0)], [(.25, .5), (1, .5)]], '6': [[(1, 1), (0, 1), (0, 0), (1, 0), (1, .54), (0, .54)]], '8': [[(0, .5), (0, 1), (1, 1), (1, 0), (0, 0), (0, .5), (1, .5)]], 'x': [[(0, 0), (1, .75)], [(0, .75), (1, 0)]]}
    L |= {'9': [[(0, 0), (1, 0), (1, 1), (0, 1), (0, .46), (1, .46)]], 'k': [[(0, 0), (0, 1)], [(.9, .7), (.1, .32), (1, 0)]], 'm': [[(0, 0), (0, .7), (.5, .7), (.5, 0)], [(.5, .7), (1, .7), (1, 0)]], 'h': [[(0, 0), (0, 1)], [(0, .66), (1, .66), (1, 0)]]}
    L.setdefault('Q', L['O'] + [[(.62, .3), (1, -.06)]]); L.setdefault('Z', [[(0, 1), (1, 1), (0, 0), (1, 0)]])
    L.setdefault(',', [[(.6, .1), (.35, -.18)]]); L.setdefault('J', [[(.9, 1), (.9, 0), (0, 0), (0, .3)]]); L.setdefault('x', [[(0, 0), (1, .72)], [(0, .72), (1, 0)]])
    x = 0; G = []; e = ep * h / 2
    for ch in txt:
        if ch == ' ': x += h * (larg * .6 + esp); continue
        w = h * larg * (.72 if ch in '1I.,/-' else .8 if ch == 'x' else 1)
        for s in L[ch]:
            q = np.array([(x + e + a * (w - 2 * e), e + b * (h - 2 * e)) for a, b in s]); f = len(s) > 2 and np.allclose(q[0], q[-1]); q = fillet(q, r * h if ch in 'CESOPRBDUGA023568J' else .04 * h, False, 6); G.append(LineString(q).buffer(e, cap_style=1 if f else 2, join_style=1))
        x += w + h * esp
    g = unary_union(G); a, b, c, d = g.bounds; g = shapely.affinity.translate(g, -(a + c) / 2, -(b + d) / 2); return shapely.affinity.skew(g, xs=pench, origin=(0, 0)) if pench else g
def jeep(h):
    """Monogramme de capot : J, e, e, p ronds et gras, chasse serrée."""
    R, e = .40, .25; f = lambda *q: unary_union(q)
    def e_(x): return f(Point(x, R).buffer(R, 24).difference(Point(x, R).buffer(R - e * .98, 24)).difference(P([(x, R - .03), (x + 1, R - .03), (x + 1, R - .19), (x, R - .16)])), P([(x - R * .8, R - .03), (x + R - .02, R - .03), (x + R - .01, R + .10), (x - R * .8, R + .10)]))
    j = f(LineString(fillet([(.30, 1.12), (.30, .125), (-.12, .125), (-.12, .34)], .22, False, 10)).buffer(e / 2, cap_style=2), P([(.0, 1.0), (.425, 1.0), (.425, 1.16), (.0, 1.16)])); p = f(Point(2.33, R).buffer(R, 24).difference(Point(2.33, R).buffer(R - e, 24)), P([(1.93, -.30), (2.18, -.30), (2.18, .78), (1.93, .78)]))
    g = f(j, e_(.86), e_(1.62), p); g = shapely.affinity.scale(g, h, h, origin=(0, 0)); a, b, c, d = g.bounds; return shapely.affinity.translate(g, -(a + c) / 2, -(b + d) / 2)
