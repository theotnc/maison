"""Tête : casque anguleux à crête en trois étages, la calandre à sept fentes au front, arcade en V, yeux enfoncés, masque à deux pans, jugulaires, ailettes en barres de toit ; cou articulé."""
from peau import *
from organes_robot import *
from peau import _pieces
O = v3(-40, 0, 4290)
def T(*p): return [O + v3(*q) for q in p]          # coordonnées locales : x vers l'arrière, z vers le haut
def sym(pts): return pts + [(x, -y, z) for x, y, z in pts]
def deux(geo, mat, *ms):
    for m in ms: ajoute(geo, mat, m, mirror(m))
def lame_(g, C, forme, r=5, coeur=(0, 0, 200), **k):
    """Lame posée sur une grille écrite en coordonnées de la tête."""
    S = Peau(A([T(*l) for l in C]), r, T(coeur)[0]); f = lambda q: S.forme(q); L, H = S.l, S.h; o = dict(ep=7., z=2.5, jour=3.2, rv=3.4, bord=3., deb=4., etages=(0, 0, 3)); o.update({x: y for x, y in k.items() if x not in ('coupes', 'fen', 'sur', 'grav')})
    c_ = lambda q: coupe((q[0][0] * L / 2, q[0][1] * H), (q[1][0] * L / 2, q[1][1] * H), *(q[2:] if len(q) > 2 else (0,)))
    blinde(g, S, f(forme), coupes=[c_(q) for q in k.get('coupes', ())], fen=[(t, f(q)) for t, q in k.get('fen', ())], sur=[(f(q), e, m) for q, e, m in k.get('sur', ())], grav=[S.ligne(q) for q in k.get('grav', ())], **o); return S
def _nor(P, i):
    """Normale sortante du profil (x, z) au point i."""
    a, b = A(P[max(i - 1, 0)], float), A(P[min(i + 1, len(P) - 1)], float); t = (b - a) / np.linalg.norm(b - a); return -t[1], t[0]
def coque(g, C, forme, mat='carrosse', ep=9., z=4., r=5., bev=2.4, lis=None, fond='acier_robot', coupes=(), creux=(), sur=(), vis_=(), jour=3.4, coeur=(0, 0, 200), deb=4., recul=9.):
    """Tôle nette, sans relief au hasard : semelle, panneaux séparés par de vrais jours, liseré, logements et surépaisseurs placés à la main."""
    S = Peau(A([T(*l) for l in C]), r, T(coeur)[0]); F = S.forme(forme); L, H = S.l / 2, S.h
    if fond: ajoute(g, fond, S.solide(F.buffer(deb, join_style=2, mitre_limit=2.5), z - recul, recul + 1., 1.8, 1.8))
    J = [coupe((a[0] * L, a[1] * H), (b[0] * L, b[1] * H), *k).buffer(jour / 2, cap_style=2, join_style=2) for a, b, *k in coupes]; K = [(t, S.forme(q)) for t, q in creux]; Q_ = F.difference(unary_union(J + [q.buffer(2.4, join_style=2) for _, q in K])) if J or K else F
    for q in _pieces(Q_): ajoute(g, mat, S.solide(coins(q, 2.), z, ep, bev))
    for t, q in K: fenetre(g, S, t, q, z, ep - 1.5, np.random.default_rng(3))
    for q, h, e, m in sur: ajoute(g, m, S.solide(coins(S.forme(q), 1.6), z + ep + h, e, min(2.2, e * .42)))
    if lis:
        m, l = lis; [ajoute(g, m, S.solide(q, z + ep - 1.6, 3.8, 1.2)) for q in _pieces(F.buffer(-1.6, join_style=2).difference(F.buffer(-1.6 - l, join_style=2)))]
    ajoute(g, 'boulon', *[S.visse(x * L, y * H, z + ep - .6, 2.5) for x, y in vis_]) if vis_ else None; return S
def dalle(pts, y, ep, bev=2.4, devers=0., z0=230., trous=()):
    """Plaque de profil (x, z), épaisse vers l'extérieur ; devers : écart vers l'extérieur par mm de hauteur."""
    P = Polygon(pts)
    for q in trous: P = P.difference(Polygon(q))
    v, f = extrude(P, ep, bev, bevb=bev * .6); return O + np.c_[v[:, 0], y + v[:, 2] + devers * (v[:, 1] - z0), v[:, 1]], f[:, ::-1]
MOB = {}      # pièces mobiles du visage, côté droit : nom -> {matière: maillage} ; elles restent dans la tête, visage.py les détache pour les gros plans
REP = {}      # centre et axe du globe, charnière des paupières
def construire():
    MOB.clear()
    # ---- crâne : noyau sombre, orbites profondes sous l'arcade
    g = {}; N = cv(T(*sym([(-170, 40, 30), (-150, 84, 60), (-196, 40, 150), (-176, 86, 150), (-196, 50, 262), (-150, 104, 272), (-70, 116, 330), (110, 110, 330), (176, 84, 236), (168, 88, 60), (60, 108, 26), (-80, 100, 10)])), 5)
    orb = [cv(T((-260, 20, 190), (-260, 20, 240), (-260, 126, 208), (-260, 128, 262), (-150, 28, 186), (-150, 28, 246), (-138, 122, 204), (-138, 124, 262)), 2)]; N = sous(N, *orb, *[mirror(o) for o in orb]); ajoute(g, 'graphite', N)
    d = {}      # moitié droite, doublée ensuite
    def mob(n, m, *x): ajoute(d, m, *x); ajoute(MOB.setdefault(n, {}), m, *x)
    # ---- casque : grandes tôles tendues, arêtes franches
    coque(d, [[(-238, 40, 262), (-216, 88, 272), (-174, 134, 290), (-104, 160, 304)], [(-222, 50, 318), (-200, 92, 324), (-156, 134, 334), (-84, 158, 342)], [(-184, 52, 370), (-164, 88, 372), (-122, 122, 374), (-56, 142, 370)], [(-118, 48, 412), (-104, 78, 408), (-70, 106, 400), (-14, 124, 386)]],
          [(-1, 0), (.30, .02), (.62, .16), (1, .20), (1, .74), (.72, 1), (-.55, 1), (-1, .84)], coupes=[((-1.1, .60), (.24, .44)), ((.24, .44), (1.1, .56)), ((.24, .44), (.40, 1.1))], sur=[([(-.92, .08), (.10, .10), (.02, .30), (-.92, .42)], -1.2, 4.5, 'carrosse'), ([(.44, .62), (.86, .66), (.80, .80), (.46, .84)], -1, 3, 'blindage'), ([(-.62, .62), (-.02, .56), (.10, .64), (.04, .90), (-.62, .92)], -1.4, 3.6, 'carrosse')], creux=[('ouies', [(.40, .20), (.80, .27), (.76, .40), (.42, .36)]), ('fente', [(-.80, .66), (-.70, .65), (-.70, .92), (-.80, .90)])], lis=('carrosse', 7), fond='graphite', vis_=((.92, .32), (.92, .48), (.34, .92), (-.90, .52), (-.40, .50), (-.10, .90)))
    coque(d, [[(-98, 48, 428), (-6, 46, 440), (84, 42, 430), (166, 36, 384)], [(-66, 98, 408), (6, 102, 416), (88, 98, 402), (170, 86, 352)], [(-34, 134, 376), (20, 144, 372), (90, 142, 356), (164, 128, 306)], [(-34, 156, 318), (18, 164, 312), (84, 162, 300), (150, 146, 262)]],
          [(-1, .06), (-.3, 0), (.7, .02), (1, .16), (1, .80), (.55, 1), (-.62, 1), (-1, .78)], coupes=[((-.16, -.1), (-.16, 1.1), 14, .46), ((-.16, .52), (1.1, .44))], creux=[('ouies', [(.10, .60), (.66, .56), (.62, .84), (.10, .86)])], sur=[([(-.02, .12), (.62, .14), (.58, .34), (-.02, .36)], -1, 3.4, 'blindage')], lis=('carrosse', 7), fond='graphite', vis_=((-.84, .20), (-.84, .70), (.88, .26), (.84, .72), (-.30, .10), (-.30, .90)))
    # tempe : logement technique entre les deux coques
    coque(d, [[(-112, 152, 300), (-40, 166, 306), (30, 170, 300)], [(-120, 152, 256), (-46, 168, 254), (34, 172, 250)], [(-122, 148, 222), (-50, 166, 214), (30, 170, 214)]], [(-1, .08), (.7, 0), (1, .22), (1, 1), (-.2, 1), (-1, .74)], mat='blindage', creux=[('ouies', [(-.66, .26), (.10, .22), (.10, .70), (-.62, .70)])], sur=[([(.34, .24), (.80, .28), (.78, .64), (.34, .62)], -1, 4, 'bronze')], vis_=((-.86, .16), (.90, .86)))
    # ---- crête frontale : trois étages, la calandre de la Jeep au front
    P = [(-250, 258), (-243, 300), (-226, 344), (-190, 386), (-128, 424), (-44, 446), (58, 444), (146, 408), (200, 340)]; W_ = [24, 38, 44, 43, 38, 33, 29, 25, 22]
    def crete(w, dz, rr): return Peau(A([T(*[(x + a * dz[i] * nx, y, z + a * dz[i] * nz) for y, a in ((-w[i] - 11, -1.), (-w[i], 0), (w[i], 0), (w[i] + 11, -1.))]) for i, (x, z) in enumerate(P) for nx, nz in [_nor(P, i)]]), rr, T((0, 0, 200))[0])
    S = crete(W_, (26, 26, 25, 19, 11, 9, 10, 15, 20), 4.); L, H = S.l / 2, S.h; ha = lambda q: S.forme(q); wl = lambda y: np.interp(y * H, np.r_[0, np.cumsum(np.linalg.norm(np.diff(A(P, float), axis=0), axis=1))], W_)
    cad = Polygon([(-wl(.055) * .80, .045 * H), (wl(.055) * .80, .045 * H), (wl(.24) * .92, .245 * H), (wl(.24) * .62, .285 * H), (-wl(.24) * .62, .285 * H), (-wl(.24) * .92, .245 * H)])
    ajoute(g, 'acier_robot', S.solide(ha([(-1, .0), (1, .0), (1, .985), (-1, .985)]).difference(cad), -8, 9, 1.6))
    for q in _pieces(ha([(-.99, .01), (.99, .01), (.99, .98), (-.99, .98)]).difference(unary_union([cad.buffer(2, join_style=2)] + [LineString([(-L * 1.1, y * H - 9), (0, y * H + 9), (L * 1.1, y * H - 9)]).buffer(1.8, cap_style=2, join_style=2) for y in (.42, .64, .84)]))): ajoute(g, 'carrosse', S.solide(coins(q, 2), 1, 8, 2.4))
    ajoute(g, 'graphite', S.solide(cad, -7, 4, .5)); ajoute(g, 'alu_poli', S.solide(cad.buffer(1, join_style=2).difference(cad.buffer(-4.6, join_style=2)), 2, 11, 2.0))
    ajoute(g, 'alu_robot', S.solide(cad.buffer(-3.2, join_style=2).difference(unary_union([LineString([((k - 3) * wl(.08) * .205, .07 * H), ((k - 3) * wl(.24) * .222, .262 * H)]).buffer(2.9, cap_style=2) for k in range(7)])), 1, 7, 1.5))
    # étage du dessus : lame de titane en chevrons, filet de bronze, arête vive
    for n_, (a, b, m) in enumerate(((.315, .43, 'titane'), (.405, .52, 'blindage'), (.495, .61, 'titane'), (.585, .70, 'blindage'), (.675, .79, 'titane'), (.765, .90, 'blindage'))):
        q = Polygon([(-wl(a) * .70, a * H + 3), (0, a * H - 11), (wl(a) * .70, a * H + 3), (wl(b) * .62, b * H), (0, b * H - 14), (-wl(b) * .62, b * H)]); z0 = 11.5 - .7 * n_; v, f = extrude(coins(q, 1.6), 6, 2.2, bevb=1.); v = v.copy(); v[:, 2] += z0 - (v[:, 1] - a * H) / ((b - a) * H) * 7.; ajoute(g, m, S.enroule((v, f)))
        i = Polygon([(-wl(a) * .20, a * H + 7), (0, a * H + 1), (wl(a) * .20, a * H + 7), (wl(a) * .17, a * H + 21), (0, a * H + 15), (-wl(a) * .17, a * H + 21)]); v, f = extrude(i, 7.6, 1.2); v = v.copy(); v[:, 2] += z0 - (v[:, 1] - a * H) / ((b - a) * H) * 7.; ajoute(g, 'dore', S.enroule((v, f)))
    ajoute(g, 'boulon', *[S.visse(s * wl(y) * .86, y * H, 8.4, 2.6) for s in (-1, 1) for y in (.36, .47, .58, .70, .80, .92)])
    # ---- arcade : V profond qui plonge vers le nez, lèvre de titane dessous, filet clair
    mob('arcade', 'carrosse', cv(T((-262, 5, 238), (-258, 5, 270), (-238, 30, 282), (-250, 40, 246), (-244, 60, 254), (-226, 64, 288), (-196, 12, 240), (-190, 14, 276), (-180, 64, 256), (-176, 64, 290)), 2.6), cv(T((-245, 58, 253), (-227, 62, 288), (-214, 116, 274), (-198, 120, 304), (-176, 150, 292), (-160, 152, 318), (-178, 60, 256), (-172, 62, 288), (-140, 112, 276), (-126, 148, 294), (-122, 148, 318)), 2.6))
    mob('arcade', 'blindage', cv(T((-259, 9, 262), (-251, 9, 275), (-243, 36, 270), (-235, 34, 281), (-215, 9, 262), (-215, 9, 276), (-215, 40, 270), (-215, 40, 282)), 1.6), cv(T((-233, 60, 276), (-226, 60, 290), (-207, 114, 291), (-199, 118, 305), (-180, 60, 276), (-180, 60, 292), (-160, 112, 291), (-160, 116, 306)), 1.6)); mob('arcade', 'boulon', *[vis(T(p)[0], (-.86, .3, .4), 2.8, creuse=True) for p in ((-245, 24, 278), (-221, 76, 293), (-205, 108, 302))])
    mob('arcade', 'dore', cv(T((-254, 7, 228), (-256, 7, 240), (-240, 52, 242), (-242, 54, 253), (-190, 10, 232), (-190, 10, 242), (-180, 58, 244), (-180, 60, 254)), 1.8), cv(T((-240, 51, 242), (-242, 53, 253), (-208, 114, 262), (-210, 116, 274), (-180, 54, 244), (-180, 56, 254), (-150, 110, 264), (-150, 112, 274)), 1.8), cv(T((-208, 113, 262), (-210, 115, 274), (-172, 146, 280), (-172, 148, 291), (-150, 110, 264), (-150, 112, 274), (-124, 142, 280), (-124, 144, 291)), 1.8))
    mob('arcade', 'alu_poli', *[cv(T((a[0] - 1.6, a[1], a[2] - 1.6), (a[0] - 1.6, a[1], a[2] + 1.8), (b[0] - 1.6, b[1], b[2] - 1.6), (b[0] - 1.6, b[1], b[2] + 1.8), (a[0] + 6, a[1], a[2]), (b[0] + 6, b[1], b[2])), .6) for a, b in (((-259, 10, 243), (-246, 57, 256)), ((-246, 59, 257), (-213, 116, 277)), ((-213, 117, 278), (-177, 149, 295)))])
    # ---- œil : petite lentille au fond d'une orbite noire, turbine de lames, paupières en lamelles qui pivotent au coin du nez
    S = Peau(A([T(*l) for l in ([(-206, 16, 250), (-196, 60, 256), (-176, 104, 268), (-142, 134, 280)], [(-206, 18, 214), (-196, 62, 218), (-174, 108, 230), (-138, 138, 240)], [(-206, 20, 176), (-194, 64, 180), (-172, 108, 192), (-134, 140, 202)])]), 5, T((0, 0, 200))[0]); F = S.forme([(-1, 0), (1, 0), (1, 1), (-1, 1)])
    H_ = [(-60, 46), (-46, 31), (-20, 18), (10, 11), (36, 10), (57, 17)]; B_ = [(-60, 46), (-44, 53), (-18, 54), (12, 46), (40, 33), (57, 17)]; oe = Polygon(H_ + B_[-2:0:-1])      # y vers le bas
    ajoute(d, 'graphite', *[S.solide(k, -6, 7, 1.) for k in _pieces(F.difference(oe.buffer(7, join_style=2, mitre_limit=2)))], S.solide(oe.buffer(10, join_style=2, mitre_limit=2).difference(oe.buffer(5, join_style=2, mitre_limit=2)), -42, 40, .6)); ajoute(d, 'doublure', S.solide(oe.buffer(8, join_style=2, mitre_limit=2), -45, 4, .5))
    def paupiere(L, s_, a, w, z, ep=2.4, bev=.9):
        P = A(L, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[t[:, 1], -t[:, 0]] * s_; m = np.minimum(1, .12 + 1.9 * np.linspace(0, 1, len(P)))[:, None]; return S.solide(coins(Polygon(np.r_[P + n * a * m, (P + n * (a + w) * m)[::-1]]).buffer(0), .8), z, ep, bev)
    for k, (m, w) in enumerate((('graphite', 5.6), ('titane', 5.8), ('carrosse', 6.2), ('acier_robot', 6.4))): mob(f'haut{k}', m, paupiere(H_, 1, -5.5 + 3.7 * k, w, -12 + 3.5 * k))
    for k, (m, w) in enumerate((('dore', 4.6), ('graphite', 5.6), ('titane', 6.))): mob(f'bas{k}', m, paupiere(B_, -1, -4.5 + 3.4 * k, w, -11 + 3.8 * k))
    ajoute(d, 'acier_robot', S.visse(-61, 46.5, 3.5, 3.6), S.visse(62, 14, 4., 2.6))
    # globe : il regarde devant lui, pas dans le sens de la tôle
    cx, cy, R_ = -5., 31., 22.; ax_ = unit(.72 * v3(-1, 0, -.05) + .28 * S.n(cx, cy)); o_ = S.p(cx, cy, -5.) - ax_ * R_; gl = lambda *ms: [place(m, o_, ax_) for m in ms]
    REP.update(centre=o_, axe=ax_, coin=S.p(-61, 46.5, -4.), normale=S.n(-61, 46.5), tempe=S.p(57, 17, -4.))
    rad = lambda m, t: (np.c_[m[0][:, 0] * np.cos(t) - m[0][:, 1] * np.sin(t), m[0][:, 0] * np.sin(t) + m[0][:, 1] * np.cos(t), m[0][:, 2]], m[1])
    pol = lambda r, a: (r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
    mob('globe', 'graphite', *gl(ring([pol(22, -25), pol(22, 0), pol(22, 22), pol(18, 22), pol(18, -25)], .5, 56), turn([(0, 2), (17.6, 2), (17.6, 4), (0, 4)], .4, 40)))
    mob('globe', 'acier_robot', *gl(ring([pol(22, 25), pol(22, 36), pol(22, 45), pol(18.4, 45), pol(18.4, 25)], .5, 56)))
    mob('globe', 'carrosse', *gl(*[rad(box(20.4, -1.5, 9.4, 22.9, 1.5, 13.6, .4), t) for t in np.arange(12) * np.pi / 6 + .26]))
    dents = Polygon([(r * np.cos(t), r * np.sin(t)) for k in range(36) for r, t in ((16.0, k * np.pi / 18), (16.0, (k + .5) * np.pi / 18), (14.6, (k + .5) * np.pi / 18), (14.6, (k + 1) * np.pi / 18))]).difference(Point(0, 0).buffer(13.2, 24)); mob('globe', 'acier_robot', *gl(extrude(dents, 3.0, .5, o=(0, 0, 13.6), bevb=.2)))
    def pale(a, b, l, h, dv, z):      # une pale inclinée comme celles d'une turbine
        v, f = box(a, -l / 2, -h / 2, b, l / 2, h / 2, .12); c_, s_ = np.cos(dv), np.sin(dv); return np.c_[v[:, 0], v[:, 1] * c_ - v[:, 2] * s_, v[:, 1] * s_ + v[:, 2] * c_ + z + (v[:, 0] - a) * .22], f
    mob('globe', 'graphite', *gl(*[rad(pale(7.6, 13.6, .55, 3.0, .62, 12.2), t) for t in np.arange(48) * np.pi / 24]))
    mob('globe', 'oeil', *gl(ring([(9.6, 8.6), (9.6, 9.6), (13.4, 9.6), (13.4, 8.6)], .2, 48), turn([(0, 9), (5.4, 9), (5.4, 13.2), (3.4, 14.3), (0, 14.8)], .5, 40)))
    mob('globe', 'pupille', *gl(ring([(5.6, 9), (5.6, 14.3), (6.3, 14.9), (7.1, 14.3), (7.1, 9)], .25, 48), ring([(7.0, 8.8), (7.0, 9.8), (9.6, 9.8), (9.6, 8.8)], .2, 48), *[rad(pale(6.9, 10.4 if k % 2 else 9.2, .62, .8, 0, 14.1), k * np.pi / 14) for k in range(28)]))
    mob('globe', 'graphite', *gl(*[rad((lambda p: (np.c_[p[0][:, :2], p[0][:, 2]], p[1]))(extrude(LineString([(1.5, 0), (2.7, .8), (3.9, 2.2), (4.6, 3.6)]).buffer(.17, cap_style=2), 1.0, .05, o=(0, 0, 14.05))), t) for t in np.arange(7) * 2 * np.pi / 7]))
    # nervures courbes derrière le globe et petits vérins d'orientation
    arc = lambda r, a, b: LineString([(cx + r * np.cos(t), cy + r * np.sin(t)) for t in np.radians(np.linspace(a, b, 7))])
    for r, a, b, z, m in ((27.5, -62, 58, -25, 'acier_robot'), (32.5, -58, 40, -21, 'carrosse'), (37.5, -52, 26, -17, 'titane'), (27.5, 128, 212, -25, 'acier_robot'), (32.5, 138, 200, -21, 'carrosse')):
        for q in _pieces(arc(r, a, b).buffer(1.5, cap_style=2, join_style=2).intersection(oe.buffer(6, join_style=2))): ajoute(d, m, S.solide(q, z, 4, .7))
    for (x0, y0, z0), (x1, y1, z1) in (((13, 24, -19), (50, 17, -13)), ((12, 38, -20), (40, 31, -14))): p, q = S.p(x0, y0, z0), S.p(x1, y1, z1); ajoute(d, 'alu_poli', cyl(p, q, 1.1, seg=14)); ajoute(d, 'graphite', cyl(p + (q - p) * .42, q, 2.0, seg=16, bev=.4)); ajoute(d, 'bronze', cyl(p + (q - p) * .40, p + (q - p) * .46, 2.4, seg=16, bev=.3))
    for q, z, m in (([(-1, .02), (-.2, .02), (.62, -.02), (.70, .04), (.02, .12), (-.72, .27), (-1, .42)], 3, 'blindage'), ([(-1, .78), (-.42, .86), (.16, .75), (.66, .54), (1, .40), (1, .66), (.30, .94), (-1, 1.02)], 2, 'titane'), ([(.90, .02), (1, .02), (1, .30), (.90, .33)], 3, 'blindage')): ajoute(d, m, S.solide(coins(S.forme(q), 1.6), z, 7, 2.))
    ajoute(d, 'boulon', *[S.visse(x * S.l / 2, y * S.h, 8.6, 2.2) for x, y in ((-.84, .92), (.20, .86), (.86, .56), (-.88, .16))])
    # ---- arête du nez : elle descend de la crête et fend le masque
    ajoute(g, 'titane', cv(T(*sym([(-264, 5, 246), (-250, 15, 252), (-262, 6, 204), (-244, 18, 200), (-200, 16, 250), (-200, 20, 200)])), 2.2), cv(T(*sym([(-262, 6, 206), (-244, 18, 202), (-268, 5, 168), (-246, 13, 164), (-210, 14, 200), (-210, 12, 164)])), 2.)); ajoute(g, 'dore', cv(T(*sym([(-267, 3, 240), (-258, 4.5, 242), (-265.5, 3.4, 204), (-258, 5, 206)])), 1.))
    # ---- masque à deux pans : arête centrale, deux étages de plaques, trois fentes de chaque côté
    C = [[(-168, 98, 188), (-226, 46, 176), (-258, 0, 200), (-226, -46, 176), (-168, -98, 188)], [(-170, 100, 128), (-232, 52, 124), (-266, 0, 136), (-232, -52, 124), (-170, -100, 128)], [(-176, 82, 70), (-226, 44, 68), (-262, 0, 74), (-226, -44, 68), (-176, -82, 70)], [(-182, 54, 26), (-214, 30, 24), (-244, 0, 22), (-214, -30, 24), (-182, -54, 26)]]
    S = Peau(A([T(*l[::-1]) for l in C]), 2.4, T((0, 0, 110))[0]); L, H = S.l / 2, S.h; ajoute(g, 'graphite', S.solide(S.forme([(-.94, .04), (.94, .04), (.82, .95), (-.82, .95)]), -7, 7, 1.))
    for s in (1, -1):
        f = lambda q: S.forme([(s * x, y) for x, y in q]); bas = f([(.055, .565), (.44, .47), (.955, .415), (.90, .72), (.52, .97), (.055, 1)]); ft = [LineString([(s * a * L, b * H), (s * c_ * L, e_ * H)]).buffer(2.5, cap_style=1) for a, b, c_, e_ in ((.56, .565, .84, .515), (.55, .645, .83, .595), (.53, .725, .78, .68))]
        for q, z, e, m in ((f([(.055, .03), (.30, .06), (.62, -.01), (1, .05), (.965, .36), (.44, .42), (.055, .515)]), 1, 10, 'titane'), (bas.difference(unary_union([k.buffer(2.4) for k in ft])), 0, 10, 'titane')): [ajoute(g, m, S.solide(coins(k, 1.6), z, e, 2.4)) for k in _pieces(q)]
        ajoute(g, 'alu_robot', *[S.solide(k.buffer(2.6).difference(k), 2, 7, 1.) for k in ft]); ajoute(g, 'blindage', S.solide(coins(f([(.14, .11), (.30, .13), (.60, .07), (.86, .11), (.84, .25), (.42, .31), (.14, .38)]), 1.6), 10, 3.4, 1.4)); ajoute(g, 'boulon', *[S.visse(s * x * L, y * H, 10, 2.6) for x, y in ((.92, .32), (.12, .62), (.12, .92), (.88, .47))])
        ajoute(g, 'acier_robot', S.solide(coins(f([(.10, .60), (.40, .53), (.36, .74), (.10, .82)]), 1.6), 9, 3.2, 1.4))
    ajoute(g, 'acier_robot', S.solide(S.forme([(-.042, .10), (.042, .10), (.042, .985), (-.042, .985)]), 2, 11, 2.)); ajoute(g, 'dore', S.solide(S.forme([(-.020, .56), (.020, .56), (.020, .92), (-.020, .92)]), 12, 3., 1.))
    # pommette : lame qui part du nez, passe sous l'œil et file vers l'oreille
    ajoute(d, 'carrosse', cv(T((-240, 22, 196), (-244, 26, 184), (-218, 66, 188), (-220, 66, 174), (-190, 20, 194), (-190, 24, 180), (-176, 66, 190), (-176, 66, 176)), 2.), cv(T((-218, 65, 188), (-220, 65, 174), (-176, 114, 204), (-176, 112, 188), (-176, 60, 190), (-176, 60, 176), (-140, 116, 206), (-140, 114, 190)), 2.), cv(T((-177, 113, 204), (-177, 111, 188), (-138, 142, 220), (-138, 140, 204), (-140, 112, 206), (-140, 110, 190), (-110, 140, 220), (-110, 138, 204)), 2.))
    # ---- jugulaire : grande joue du casque, en deux épaisseurs ; elle encadre le masque et finit en pointe au menton
    J_ = [[(76, 172, 246), (-24, 176, 254), (-106, 169, 260), (-150, 150, 266)], [(66, 174, 154), (-34, 176, 150), (-122, 162, 150), (-186, 132, 156)], [(16, 160, 78), (-60, 158, 64), (-142, 136, 58), (-206, 104, 66)], [(-46, 134, 28), (-96, 128, 10), (-156, 106, 0), (-210, 78, 8)]]
    coque(d, J_, [(-1, .06), (-.72, 0), (.62, .0), (.95, .05), (.99, .62), (.90, 1), (.56, .95), (-.18, .70), (-1, .46)], coupes=[((-1.1, .36), (.10, .43)), ((.10, .43), (.70, .36)), ((.10, .43), (.30, 1.1)), ((.70, -.1), (.70, .36)), ((.70, .36), (.60, 1.1))], creux=[('fente', [(.42, .54), (.54, .52), (.50, .80), (.40, .80)])], sur=[([(.14, .09), (.60, .09), (.60, .26), (.14, .32)], -1, 4, 'carrosse')], vis_=((.06, .16), (.04, .32), (.36, .86), (-.90, .30), (.62, .30)), coeur=(0, 0, 150), ep=9)
    S = Peau(A([T(*l) for l in J_]), 5, T((0, 0, 150))[0]); b_ = [(.70, .03), (.93, .07), (.97, .60), (.88, .97), (.64, .92), (.74, .40)]; ajoute(d, 'titane', S.solide(coins(S.forme(b_), 2), 11, 6, 3.)); q = LineString([(x * S.l / 2, y * S.h) for x, y in b_[:4]]).buffer(5.5, cap_style=2, join_style=2).intersection(S.forme(b_).buffer(1.5)); [ajoute(d, 'dore', S.solide(k, 13, 7, 2.4)) for k in _pieces(q)]
    for k in range(4): q = S.forme([(.775 - .012 * k, .14 + .085 * k), (.885, .125 + .085 * k), (.89, .165 + .085 * k), (.77 - .012 * k, .18 + .085 * k)]); ajoute(d, 'graphite', S.solide(q.buffer(-.6), 16.4, 1.4, .3))
    ajoute(d, 'boulon', *[S.visse(x * S.l / 2, y * S.h, 16.4, 3.) for x, y in ((.80, .54), (.80, .86), (.72, .88))])
    # joue interne à ouïes, bielles, dessous de mâchoire, bande technique entre les coques
    coque(d, [[(-158, 94, 214), (-140, 126, 218), (-112, 160, 222)], [(-154, 96, 140), (-136, 126, 136), (-112, 158, 138)], [(-148, 90, 62), (-132, 114, 56), (-112, 136, 52)]], [(-1, 0), (1, 0), (1, 1), (-1, 1)], mat='blindage', ep=6, creux=[('ouies', [(-.56, .12), (.36, .12), (.36, .44), (-.56, .44)]), ('ouies', [(-.56, .52), (.30, .52), (.20, .86), (-.56, .86)])], coeur=(40, 60, 140))
    ajoute(d, 'chrome', cyl(T((-172, 118, 186))[0], T((-178, 98, 62))[0], 4.6, seg=20)); ajoute(d, 'acier_robot', cyl(T((-174.4, 110, 136))[0], T((-178.6, 96, 48))[0], 7.6, seg=24), ring([(5, 0), (5, 6), (10, 6), (10, 0)], 1.4, 28, o=T((-174, 111, 132))[0])); ajoute(d, 'laiton', cyl(T((-166, 119, 190))[0], T((-178, 117, 190))[0], 7, seg=6))
    coque(d, [[(-96, 126, 100), (10, 134, 116), (96, 128, 104)], [(-108, 118, 58), (8, 128, 66), (102, 120, 52)], [(-88, 98, 14), (12, 108, 20), (96, 100, 12)]], [(-1, .06), (-.2, 0), (1, .04), (1, .8), (.7, 1), (-.7, 1), (-1, .6)], mat='blindage', ep=6, z=2, creux=[('meca', [(-.62, .20), (.18, .16), (.18, .62), (-.52, .66)])], sur=[([(.36, .18), (.86, .20), (.82, .56), (.36, .54)], -1, 3.4, 'acier_robot')], vis_=((-.86, .2), (.28, .8), (.86, .72)), coeur=(0, 0, 90))
    coque(d, [[(-132, 52, 400), (-62, 52, 424)], [(-92, 106, 378), (-32, 112, 398)], [(-66, 140, 344), (-10, 148, 356)], [(-62, 154, 296), (-6, 160, 306)]], [(-1, 0), (1, 0), (1, 1), (-1, 1)], mat='acier_robot', ep=4, z=-4, recul=4, fond='graphite', creux=[('ouies', [(-.8, .04), (.8, .04), (.8, .94), (-.8, .94)])], coeur=(20, 0, 260))
    # menton : trois pièces, et la mâchoire qui le relie à l'oreille
    ajoute(g, 'graphite', *[cv(T(*sym([(-247.5 + abs(y) * .55, abs(y) + 0, z), (-240, abs(y) + 0, z), (-247.5 + abs(y) * .55, abs(y) + 0, z - 3), (-240, abs(y), z - 3)])), .3) for y in (13,) for z in (12, 5, -2)])
    ajoute(g, 'carrosse', cv(T(*sym([(-246, 12, 14), (-240, 20, 20), (-248, 9, -8), (-226, 30, 18), (-226, 26, -20), (-180, 44, 16), (-176, 40, -18)])), 2.6)); ajoute(d, 'titane', cv(T((-226, 34, 18), (-222, 31, -10), (-186, 60, 26), (-182, 56, -6), (-150, 56, 24), (-150, 52, -8)), 2.4)); ajoute(g, 'bronze', cv(T(*sym([(-252, 6, 6), (-251, 5, -4), (-240, 6, 8), (-240, 5, -6)])), 1.2)); ajoute(d, 'boulon', vis(T((-206, 47, 8))[0], (-.62, .78, .06), 3.2, creuse=True))
    ajoute(d, 'acier_robot', cv(T((-170, 60, 10), (-170, 82, 40), (-60, 118, 20), (-60, 124, 60), (-60, 96, 0), (20, 122, 60), (20, 122, 100), (20, 100, 60)), 4)); ajoute(d, 'chrome', cyl(T((-150, 108, 34))[0], T((-40, 134, 74))[0], 5.5, seg=20), cyl(T((-140, 112, 66))[0], T((-30, 142, 116))[0], 4.5, seg=20)); ajoute(d, 'acier_robot', cyl(T((-92, 122, 55))[0], T((6, 146, 91))[0], 9, seg=24), cyl(T((-84, 128, 92))[0], T((10, 150, 134))[0], 7.5, seg=24)); ajoute(d, 'laiton', cyl(T((-150, 98, 34))[0], T((-150, 116, 34))[0], 6, seg=6), cyl(T((-140, 100, 66))[0], T((-140, 120, 66))[0], 5, seg=6))
    # ---- oreille : boîtier taillé, turbine en retrait, feu de gabarit orange
    ajoute(d, 'blindage', dalle([(-58, 196), (-44, 236), (0, 254), (70, 250), (100, 214), (96, 150), (60, 118), (-6, 120), (-50, 150)], 172, 16, 4., trous=[[(20 + 45 * np.cos(t), 186 + 45 * np.sin(t)) for t in np.arange(32) * np.pi / 16]])); ajoute(d, 'alu_robot', cyl(O + v3(20, 168, 186), O + v3(20, 176, 186), 45, seg=48)); e = O + v3(20, 182, 186); disque_ventile(d, e, (0, 1, 0), 40, 11); chapeau(d, e + v3(0, 7, 0), (0, 1, 0), 9); ajoute(d, 'alu_poli', place(ring([(41.5, 0), (41.5, 9), (48, 9), (50, 0)], 1.6, 56), O + v3(20, 185, 186), (0, 1, 0))); ajoute(d, 'acier_robot', cyl(e - v3(0, 60, 0), e - v3(0, 12, 0), 34, seg=40))
    ajoute(d, 'boulon', *[vis(O + v3(x, 188, z), (0, 1, 0), 3.4, creuse=True) for x, z in ((-42, 196), (-30, 232), (64, 240), (86, 206), (84, 156), (-34, 152))])
    # ailettes : deux lames qui filent vers l'arrière comme les barres de toit, tranchant de bronze, rail et marches
    for y, ep, dv, q, tr, m in ((174, 16, .09, [(-38, 226), (66, 220), (116, 298), (196, 458), (186, 476), (164, 470), (72, 350), (-14, 290)], [(32, 258), (64, 256), (96, 316), (72, 312)], 'carrosse'), (195, 13, .12, [(-52, 214), (20, 208), (60, 272), (112, 376), (104, 392), (86, 384), (16, 304), (-30, 264)], [(-10, 236), (18, 234), (42, 280), (18, 274)], 'titane')):
        L_ = lambda q, h, e, bv=1.6: dalle(q, y + h, e, bv, dv, 220); P_ = Polygon(q); tp = Polygon(tr); ajoute(d, m, dalle(q, y, ep, 3.4, dv, 220, [tr]))
        bord = LineString(q[1:5]).buffer(6.5, cap_style=2, join_style=2).intersection(P_.buffer(2, join_style=2)); [ajoute(d, 'dore', L_(list(k.exterior.coords)[:-1], -2, ep + 4, 2.4)) for k in _pieces(bord)]
        haut = P_.buffer(-9, join_style=2).difference(tp.buffer(8, join_style=2)).difference(bord.buffer(3)); cut = unary_union([LineString([(-90, z0), (240, z0 + 60)]).buffer(1.7) for z0 in np.arange(300, 460, 34)]); [ajoute(d, 'blindage' if i % 2 == 0 else m, L_(list(coins(k, 1.6).exterior.coords)[:-1], ep - 1, 4.4, 1.6)) for i, k in enumerate(sorted(_pieces(haut.difference(cut)), key=lambda k: k.centroid.y))]
        v, f = extrude(tp.buffer(1.4, join_style=2).difference(tp.buffer(-3, join_style=2)), ep + 5, 1.2); ajoute(d, 'alu_robot', (O + np.c_[v[:, 0], y - 2 + v[:, 2] + dv * (v[:, 1] - 220), v[:, 1]], f[:, ::-1])); [ajoute(d, 'graphite', L_([(x, z), (x + 26, z + 1), (x + 28, z + 5), (x + 2, z + 4)], 3, ep - 5, .8)) for x, z in ((tr[0][0] + 3 + 5 * k, tr[0][1] + 9 * k + 4) for k in range(5))]
    # berceau des ailettes : bride boulonnée et charnière
    ajoute(d, 'acier_robot', cv(T(*[(x, y, z) for x, z in ((-34, 214), (58, 212), (66, 238), (-26, 240)) for y in (166, 215)]), 3)); ajoute(d, 'alu_robot', cyl(O + v3(14, 160, 226), O + v3(14, 221, 226), 11, seg=36)); ajoute(d, 'boulon', *[vis(O + v3(x, 215, z), (0, 1, 0), 4.2, creuse=True) for x, z in ((-20, 226), (48, 224))], vis(O + v3(14, 221, 226), (0, 1, 0), 6.5))
    # ---- nuque : occiput, écailles, câbles
    coque(d, [[(192, 12, 344), (196, 58, 334), (176, 106, 308)], [(210, 12, 298), (208, 60, 292), (182, 116, 274)], [(200, 12, 246), (198, 60, 246), (168, 120, 248)]], [(-1, 0), (.5, .04), (1, .3), (.8, .9), (0, .82), (-1, 1)], coupes=[((-1.1, .46), (1.1, .54), 9, .5)], creux=[('ouies', [(-.60, .56), (.10, .58), (.10, .78), (-.60, .80)])], sur=[([(-.6, .12), (.4, .14), (.34, .32), (-.6, .32)], -1, 3.6, 'blindage')], lis=('carrosse', 6), fond='graphite', coeur=(0, 0, 260))
    for i, (z0, z1, x) in enumerate(((250, 190, 192), (196, 134, 190), (140, 78, 182))): coque(d, [[(x - 4, 10, z0), (x + 2, 60, z0 + 2), (x - 34, 114, z0 + 6)], [(x + 14, 10, z1), (x + 18, 58, z1 + 2), (x - 18, 112, z1 + 6)]], [(-1, 0), (.6, .06), (1, .3), (.7, 1), (-.3, .84), (-1, 1)], mat='carrosse' if i != 1 else 'blindage', creux=[('ouies', [(-.5, .22), (.3, .24), (.3, .66), (-.5, .66)])] if i == 1 else (), sur=[([(-.7, .2), (.2, .2), (.1, .56), (-.7, .6)], -1, 3, 'blindage')] if i != 1 else (), vis_=((.6, .3),), coeur=(0, 0, 160))
    coque(d, [[(96, 164, 262), (146, 144, 258), (178, 116, 252)], [(98, 162, 160), (150, 140, 160), (184, 112, 160)], [(70, 150, 92), (130, 130, 88), (166, 104, 84)]], [(-1, 0), (.5, .02), (1, .06), (1, .9), (.3, 1), (-1, .74)], mat='carrosse', coupes=[((-1.1, .5), (1.1, .56))], creux=[('ouies', [(-.62, .14), (.0, .14), (.0, .40), (-.62, .40)])], sur=[([(-.6, .62), (.1, .64), (.0, .84), (-.5, .78)], -1, 3, 'blindage')], vis_=((.4, .2), (.4, .8)), coeur=(0, 0, 160))
    faisceau(d, T((120, 104, 120), (160, 116, 70), (140, 104, 0), (96, 84, -60)), 5, 5, colliers=(.3, .6), graine=4); rigides(d, T((60, 134, 90), (100, 140, 60), (110, 130, 0), (80, 110, -46)), 3, 3.6, lat=(0, 0, 1), brides=(.5,))
    for m, l in d.items(): ajoute(g, m, *l, *[mirror(x) for x in l])
    # antenne de tête : le long de l'ailette
    a0 = T((112, 186, 236))[0]; dd = unit((.52, .10, .85)); ajoute(g, 'acier_robot', bx(O + v3(108, 172, 232), (34, 44, 20), 3)); ajoute(g, 'boulon', vis(O + v3(100, 194, 232), (0, 1, 0), 3.4, creuse=True)); ajoute(g, 'plastique_noir', cyl(a0, a0 + dd * 36, 8, 6)); ajoute(g, 'acier', cyl(a0 + dd * 34, a0 + dd * 190, 2.6, 1.6, 12), sphere(a0 + dd * 191, 3.6, 12))
    soufflet(g, O + v3(20, 0, -44), O + v3(20, 0, 26), 96, 5); ajoute(g, 'acier_robot', cyl(O + v3(20, 0, -46), O + v3(20, 0, 30), 70, 74, 40)); piece('tete', 'tete', g)
    # ---- cou : vertèbres, trois vérins, soufflet
    c = {}; b = v3(-4, 0, 4060)
    for k in range(5): z = 40 * k; r = 96 - 3 * k; ajoute(c, 'alu_robot' if k % 2 == 0 else 'acier_robot', ring([(r * .55, z), (r * .55, z + 26), (r - 6, z + 26), (r, z + 20), (r, z + 6), (r - 6, z)], 2, 56, o=b)); ajoute(c, 'caoutchouc', ring([(r * .5, z + 24), (r * .5, z + 42), (r * .82, z + 42), (r * .82, z + 24)], 2, 40, o=b))
    ajoute(c, 'boulon', *[couronne(b + v3(0, 0, 186), (0, 0, 1), 72, 10, 5)]); ajoute(c, 'acier_robot', membre([(b + v3(16, 0, -70), 150, 176), (b + v3(16, 0, 6), 138, 160)], 6)); ajoute(c, 'boulon', couronne(b + v3(16, 0, 6), (0, 0, 1), 118, 12, 7))
    for s in (1, -1): faisceau(c, [b + v3(110, 90 * s, -10), b + v3(136, 104 * s, 70), b + v3(120, 84 * s, 150), b + v3(96, 62 * s, 190)], 5, 6, colliers=(.45,), graine=s + 9)
    piece('cou', 'cou', c)
    verin('cou_av', 'cou*', (-92, 78, 4050), 'tete*', (-116, 62, 4300), 13, 'd', course=.55, prises=0); verin('cou_lat', 'cou*', (44, 120, 4040), 'tete*', (60, 104, 4320), 14, 'd', course=.55, prises=0)
    # minerve : lames en deux rangs autour du cou, sur l'embase
    g = {}
    for k, (z0, z1, r0, r1) in enumerate(((44, -40, 150, 190), (112, 30, 126, 160))):
        for q in ((-34, 34) if k == 0 else (0,)):
            C = A([[b + v3(10 - r * np.cos(np.radians(q + t)), r * 1.05 * np.sin(np.radians(q + t)), z) for t in (-27, -10, 10, 27)] for z, r in ((z0, r0), ((z0 + z1) / 2, (r0 + r1) / 2 + 6), (z1, r1))]); S = Peau(C, 6, b); L, H = S.l, S.h; blinde(g, S, S.forme([(-.8, 0), (.8, 0), (1, .5), (.5, 1), (0, .86), (-.5, 1), (-1, .5)]), coupes=[coupe((-L, H * .5), (L, H * .5))] if k == 0 else [], fen=[('ouies', S.forme([(-.4, .2), (.4, .2), (.4, .62), (-.4, .62)]))] if k else [], lisere=('alu_robot', None), ep=8, z=3, jour=3.6, rv=4, graine=30 + k)
    piece('minerve', 'cou', g)
    ECH, c0 = 1.25, v3(-30, 0, 4270)
    REP['agrandir'] = lambda q: (A(q, float) - c0) * ECH + c0 - v3(0, 0, 26)
    for i, p in G.items():
        if p['os'] == 'tete' and 'verin' not in p: p['geo'] = {m: ((A(x[0], float) - c0) * ECH + c0 - v3(0, 0, 26), x[1]) for m, x in p['geo'].items()}
