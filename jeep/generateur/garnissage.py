"""Garnissages d'habitacle : contre-portes, ceintures, pare-soleil, console de pavillon, poignées."""
from interieur import *
import interieur
from sellerie import doux_ligne, fil
def dl(L, p): return shapely.distance(LineString(L), shapely.points(p))
def contre_porte(nm, gp, arm, hp, x0, x1, hx):
    """Contre-porte moulée : panneau haut rembourré, poignée diagonale (avant), accoudoir en relief, bac et haut-parleur."""
    av = nm == 'av'; a0, a1 = (1150, 1508) if av else (1772, 2130); cup = rect(hx - 62, 976, hx + 62, 1036, 20, 10); gp = gp.difference(rect(hx - 52, 984, hx + 52, 1028, 13, 8))
    zb = 946; haut = poly([(x0 - 60, 1200), (x0 - 60, zb), (x1 + 80, zb), (x1 + 80, 1200)] if not av else [(912, 1200), (912, 1060), (956, 985), (1012, 938), (1080, zb - 6), (x1 + 80, zb), (x1 + 80, 1200)], [2, 14, 14, 2] if not av else [2, 60, 70, 60, 120, 4, 2], 12); ac = poly([(a0, 866), (a0 + 6, 934), (a1, 934), (a1, 862)], [30, 26, 34, 34], 10)
    br = doux_ligne([(900, 1066), (926, 1012), (974, 944), (1040, 905), (1120, 896), (a0 + 40, 896)]) if av else doux_ligne([(a0 - 150, 912), (a0 - 60, 902), (a0 + 40, 898)]); poc = poly([(x0 + 250, 544), (x0 + 236, 690), (x1 - 80, 712), (x1 - 80, 544)], [36, 30, 50, 36], 10) if av else poly([(x0 + 90, 640), (x0 + 84, 716), (x1 - 330, 726), (x1 - 350, 640)], [30, 30, 40, 30], 8)
    Dh, Dc, Da, Dg = dedans(haut), dedans(cup), dedans(ac), dedans(poc); br_ = shapely.linestrings(br); sil = np.sqrt; m_ = 19. if av else 15.
    def b_(p):
        x, z = p[:, 0], p[:, 1]; dh, dc, da, dg = Dh(p), Dc(p), Da(p), Dg(p); e = shapely.distance(br_, shapely.points(p)); b = 17 * sil(1 - np.clip(1 - dh / 15, 0, 1) ** 2) * (dh > 0) + 5 * s_(dh / 80) - 7 * s_((z - 1062) / 40)
        la = m_; rb = (39 * (.12 + .88 * s_(shapely.line_locate_point(br_, shapely.points(p)) / 95)) if av else 24) * sil(np.clip(1 - (e / la) ** 2, 0, 1)); b = np.maximum(b, rb); b = np.maximum(b, 60 * sil(1 - np.clip(1 - da / 20, 0, 1) ** 2) * (da > 0) - 7 * s_((x - a1 + 90) / 90) + 3 * s_(da / 30))
        b = b - 15 * s_((dc + 4) / 9); b = b + 15 * s_(dg / 16) + 5 * g_((dg - 7) / 5)
        if hp: r = np.hypot(x - hp[0], z - hp[1]); b = b + 11 * s_((r - 62) / 7) * s_((100 - r) / 12)
        return b
    def gf(p, o=0): return np.c_[p[:, 0], Y(p[:, 0], p[:, 1]) - 70 - b_(p) - o, p[:, 1]]
    lig = anneaux(cup, (-4, -2, 0, 2, 4, 5.8), 6) + anneaux(ac, (-1.5, 0, .8, 2, 4, 7, 11, 16, 21), 9) + [([tuple(q) for q in np.array(haut.buffer(-k).exterior.coords)], 9) for k in (0, .8, 2, 4, 7, 11, 15.5)] + anneaux(poc, (0, 3, 6, 9, 12, 16), 10)
    lig += anneaux(LineString(br).buffer(m_, 12), (-1.5, 0, .7, 2, 4.2, 8, 12.5), 6) + [(br, 6, 0, True)]
    m = panel(gf, gp, 13, 3.5, 10, 1, lig, thick=2.2, estep=7); eb = lambda c: shapely.distance(br_, shapely.points(c[:, [0, 2]])) - m_ - .2; h_, b2 = trier(m, lambda c: np.minimum(np.minimum(Dh(c[:, [0, 2]]) - .6, eb(c)), 200 - Dc(c[:, [0, 2]]))); ar_, bas = trier(b2, lambda c: Da(c[:, [0, 2]]) - .4); gg = {'planche': h_, 'garniture_noire': [ar_], 'garniture': bas}
    if hp: gg['grille_hp'] = [panel(lambda p: np.c_[p[:, 0], Y(hp[0], p[:, 1]) - 78 - 8 * (1 - (np.hypot(p[:, 0] - hp[0], p[:, 1] - hp[1]) / 74) ** 2).clip(0), p[:, 1]], circ(*hp, 73, 64), 9, 1.5, 6, 1)]
    return gg, gf, br, (a0, a1)
def nyz(gf, x, z): P_ = np.array([[x, z]], float); return X(*gf(P_)[0]), surf_n(gf, P_)[0] * np.sign(-surf_n(gf, P_)[0][1])
def poignee(hx, gf, gp=None):
    """Palette noire dans sa cuvette, avec le loquet de verrouillage."""
    y = float(gf(np.array([[hx, 1050.]]))[0, 1]) + 13; cu = scut(4, sbx((hx, y + 12, 1006), (116, 34, 56), 14), sbx((hx, y - 9, 1006), (104, 52, 44), 12)); pal = su(5, sbx((hx + 10, y - 2, 1007), (66, 7, 27), 3.2), sbx((hx - 21, y - 5, 1007), (12, 13, 28), 4), scy((hx + 41, y + 2, 992), (hx + 41, y + 2, 1022), 5, None, 1.5)); ver = su(1.5, sbx((hx - 39, y, 1006), (17, 9, 27), 3), sbx((hx - 39, y - 4, 1010), (13, 5, 9), 1.8))
    return {'plastique_mat': cast(cu, 1.6, 12000), 'plastique_noir': cast(pal, 1.1, 7000), 'bouton': cast(ver, 1., 2200), 'fil_rouge': extrude(rect(hx - 43, 997, hx - 35, 1000, .8), .4, 0, 'y', (0, y - 5, 0))}
def vitres(nm, gf, br, a0):
    """Contacteurs de vitres : basculeurs creusés, posés dans l'axe de la poignée."""
    if nm == 'av': d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(br, axis=0), axis=1))]; S_ = [40 + 31 * i for i in range(4)]; Pt = [(np.interp(s, d, br[:, 0]), np.interp(s, d, br[:, 1]), np.interp(s + 3, d, br[:, 0]) - np.interp(s - 3, d, br[:, 0]), np.interp(s + 3, d, br[:, 1]) - np.interp(s - 3, d, br[:, 1])) for s in S_]
    else: Pt = [(a0 - 74, 903, 1, -.05)]
    B, P_, W = [], [], []
    for x, z, tx, tz in Pt:
        o, n = nyz(gf, x, z); t = X(tx, 0, tz); t = t - n * (t @ n); t /= np.linalg.norm(t); o = o - n * 3.4
        P_.append(at(cast(scut(1, sbx((0, 0, 0), (25, 30.4, 9), 3.4), sbx((0, 0, 4.2), (18.6, 25, 8), 2.4)), 1., 2200), tuple(o), tuple(n), tuple(t))); B.append(at(cast(scut(1.5, sbx((0, 0, 2.2), (17.6, 24, 8.4), 2.2), scy((-12, 0, 26.6), (12, 0, 26.6), 21.6, None, 0)), .9, 2400), tuple(o), tuple(n), tuple(t))); W.append(at(extrude(rect(-4, -.45, 4, .45).union(rect(-.45, -3, .45, 3)) if nm != 'av' else rect(-4, -.45, 4, .45), .3, 0), tuple(o + n * 5.05), tuple(n), tuple(t)))
    return {'plastique_mat': P_, 'bouton': B, 'blanc_cadran': W}
# ================================================================== ceintures
def sangle(L, w=23.5, e=1.3, n0=None, pas=14):
    """Sangle : ruban d'épaisseur e suivant une ligne lissée ; n0 = normale de référence."""
    C = np.array(smooth(L, 12)); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; k = np.arange(0, d[-1] + 1, pas); C = np.stack([np.interp(k, d, C[:, i]) for i in range(3)], 1); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; N_ = np.interp(np.linspace(0, 1, len(C))[:, None].repeat(3, 1).reshape(-1), np.linspace(0, 1, len(n0)), np.arange(len(n0))) if False else None
    q = np.linspace(0, 1, len(n0)); N_ = np.stack([np.interp(np.linspace(0, 1, len(C)), q, np.array(n0, float)[:, i]) for i in range(3)], 1); N_ -= T_ * (N_ * T_).sum(1)[:, None]; N_ /= np.linalg.norm(N_, axis=1)[:, None]; B_ = np.cross(T_, N_); s = [(-w, 0), (-w + .8, e / 2), (-w * .5, e / 2 + .15), (0, e / 2), (w * .5, e / 2 + .15), (w - .8, e / 2), (w, 0), (w - .8, -e / 2), (0, -e / 2), (-w + .8, -e / 2)]
    return outward(loft([[tuple(c + b * u + n * v) for u, v in s] for c, n, b in zip(C, N_, B_)]))
def boucle(o, t, n):
    """Boucle de ceinture sur tige gainée, bouton rouge PRESS."""
    o, t, n = X(*o), X(*t) / np.linalg.norm(t), X(*n); g = cast(scut(1.5, su(4, sbx((0, 0, 0), (27, 47, 68), 6), sbx((0, 0, -34), (20, 34, 24), 6)), sbx((0, 4, 34), (14, 34, 20), 2)), 1.6, 5000); r = cast(sbx((0, 4, 28), (13, 32, 10), 2.4), 1.1, 1200); return at(g, tuple(o), tuple(t), tuple(n)), at(r, tuple(o), tuple(t), tuple(n)), at(move(extrude(trait('PRESS', 5, .8, .16, .2), .3, 0), 0, 0, 0), tuple(o + t * 33.2), tuple(t), tuple(n))
def renvoi(o, n, t):
    """Renvoi de sangle sur montant : platine, passant et capuchon de vis."""
    pl = scut(2, su(10, sbx((0, 0, 0), (74, 44, 14), 6), scy((0, 22, -7), (0, 22, 9), 21, None, 3)), sbx((0, -10, 0), (54, 7, 40), 3)); return at(cast(pl, 1.5, 9000), o, n, t)
def languette(o, n, t): return at(cast(scut(1, sbx((0, 0, 0), (62, 34, 10), 4), sbx((0, 6, 0), (51, 5, 30), 1.5)), 1.4, 4000), o, n, t), at(extrude(rect(-23, -46, 23, -12, 4, 6).difference(rect(-11, -40, 11, -27, 2)), 2.4, .5, 'z', (0, 0, -1.2)), o, n, t)
def ceintures():
    n = X(0, -1, 0); hb = X(1594, 688, 1322); G = {'fil': [sangle([(1594, 687, 1314), (1597, 694, 1100), (1600, 706, 860), (1602, 712, 636)], n0=[(0, -1, 0), (0, -1, 0)]), sangle([(1590, 683, 1316), (1582, 672, 1120), (1573, 664, 900), (1564, 668, 700), (1566, 690, 600)], n0=[(.15, -1, 0), (.1, -1, 0)])], 'plastique_noir': [renvoi(tuple(hb), (0, -1, 0), (0, 0, 1)), cast(su(6, sbx((1601, 728, 600), (84, 44, 92), 8), sbx((1601, 712, 646), (62, 18, 26), 5)), 2.4, 4000)], 'acier': [], 'rouge': [], 'blanc': []}
    lg, pl = languette((1575.5, 663, 960), (0, -1, 0), (.03, 0, 1)); G['plastique_noir'].append(lg); G['acier'].append(pl); bo, ro, tx = boucle((1572, 121, 776), (-.16, 0, 1), (0, -1, 0)); G['plastique_noir'] += [bo, cast(sbx((1590, 122, 690), (18, 26, 130), 6), 2, 1800)]; G['rouge'] += [ro]; G['blanc'].append(tx); G['acier'].append(box(1584, 118, 560, 1610, 124, 650, 3))
    pair('ceinture_av', 'Ceinture avant {}, enrouleur et boucle', 'HAB', G, (0, 120, 300), fig='IXJ-720', it=1, en='Belt, Front Outer', acc=('conducteur', 'passager')); bolts2('ceinture_av', 11, 30, [(1594, 682, 1343), (1601, 706, 566), (1597, 118, 580)], (0, -1, 0), kind='tx', t=43, n='Ancrage de ceinture', key='T50')
    G = {'fil': [sangle([(2420, 652, 1462), (2470, 664, 1300), (2520, 684, 1120), (2562, 700, 930)], n0=[(-.1, -1, .1), (0, -1, 0)]), sangle([(2414, 650, 1460), (2388, 632, 1200), (2356, 612, 940), (2340, 600, 730)], n0=[(-.3, -1, 0), (-.5, -.9, 0)])], 'plastique_noir': [renvoi((2420, 654, 1470), (0, -1, 0), (0, 0, 1)), cast(sbx((2565, 706, 890), (84, 50, 92), 9), 2.4, 3000)], 'acier': [], 'rouge': [], 'blanc': []}
    lg, pl = languette((2362, 612, 980), (-.35, -.93, 0), (.12, .04, 1)); G['plastique_noir'].append(lg); G['acier'].append(pl); bo, ro, tx = boucle((2352, 170, 800), (-.5, 0, .87), (0, -1, 0)); G['plastique_noir'].append(bo); G['rouge'].append(ro); G['blanc'].append(tx)
    pair('ceinture_ar', 'Ceinture arrière {}, enrouleur et boucle', 'HAB', G, (60, 120, 300), fig='IXJ-730', it=1, en='Belt, Rear', acc=('droite', 'gauche')); bolts2('ceinture_ar', 11, 30, [(2420, 648, 1492), (2565, 681, 880), (2336, 600, 716)], (0, -1, 0), kind='tx', t=43, n='Ancrage de ceinture', key='T50')
# ================================================================== pavillon
def pare_soleil(rz):
    """Pare-soleil gainé : bord soudé, encoche du support, miroir sous volet et étiquette, axe coudé."""
    pg = poly([(-78, -226), (-78, 214), (62, 214), (80, 160), (80, -170), (60, -226)], [22, 24, 30, 40, 50, 26], 10); Dp = dedans(pg); t = np.radians(9); A_, B_ = X(np.cos(t), 0, np.sin(t)), X(0, 1, 0); N_ = np.cross(A_, B_); o = X(1118, 366, rz(1110, 300) - 19); R = np.stack([A_, B_, N_], 1)
    def f_(p): q = (p - np.float32(o)) @ np.float32(R); d = Dp(q[:, :2]); h = 9.5 - 3.6 * (1 - s_(d / 26)) + 1.1 * bruit_(q[:, 0], q[:, 1]); return arr2(np.c_[-d + 5, np.abs(q[:, 2]) - h + 5], 5) + 1.3 * g_((d - 7.5) / 1.7)
    c = [o + A_ * a + B_ * b for a in (-84, 86) for b in (-232, 220)]; S_ = champ(f_, np.min(c, 0) - 14, np.max(c, 0) + 14); w = lambda a, b, h: tuple(o + A_ * a + B_ * b + N_ * h); dn = tuple(N_) if N_[2] < 0 else tuple(-N_); sg = 1 if N_[2] < 0 else -1; ax_ = X(1118 - 74 * np.cos(t), 366, float(o[2]) - 74 * np.sin(t))
    mir = cast(scut(1, sbx((0, 0, 0), (150, 74, 5), 2.2), sbx((0, -31, 3), (30, 5, 5), 1.4)), 1.2, 5000); G = {'ciel': cast(S_, 2.6, 22000), 'plastique_clair': [at(mir, w(6, -10, sg * 10.4), dn, tuple(A_))], 'papier': [at(extrude(rect(-46, -22, 46, 22, 3), .3, 0), w(4, 138, sg * 9.3), dn, tuple(A_))], 'jaune': [at(extrude(rect(-44, 9, 44, 20, 2), .3, 0), w(4, 138, sg * 9.6), dn, tuple(A_))], 'cadran': [at(extrude(union(trait('AIRBAG', 7, .7, .15, .22), *[rect(-40, 3 - 4.4 * i, 40 - 9 * (i % 3), 4.4 - 4.4 * i) for i in range(5)]) if False else union(shapely.affinity.translate(trait('AIRBAG', 7, .7, .15, .22), 0, 14.5), *[rect(-40, 3 - 4.4 * i, 40 - 9 * (i % 3), 4.2 - 4.4 * i) for i in range(5)]), .2, 0), w(4, 138, sg * 9.95), dn, tuple(A_))], 'plastique_noir': [tube([(1044, 606, rz(1066, 560) - 5), (1044, 606, float(ax_[2]) - 2), (1044.5, 596, float(ax_[2]) - 1), (float(ax_[0]), 560, float(ax_[2])), (float(ax_[0]), 150, float(ax_[2]))], 5, 18, 60, 10), at(cast(su(5, sbx((0, 0, 0), (52, 34, 9), 4), scy((0, 0, 0), (0, 0, 14), 10, 8, 2)), 1.6, 2500), (1046, 606, rz(1066, 560) - 6), (0, 0, -1)), cast(scut(1.5, sbx((1046, 128, rz(1066, 128) - 14), (24, 20, 26), 4), scy((1046, 100, float(ax_[2])), (1046, 156, float(ax_[2])), 6.2, None, .5)), 1.5, 2500)]}
    pair('pare_soleil', 'Pare-soleil {}', 'HAB', G, (-60, 0, -200), fig='IXJ-120', it=1, en='Visor, Sun', acc=('conducteur', 'passager'), mv=dict(t='rot', o=[float(ax_[0]), 372, float(ax_[2])], a=[0, 1, 0], d=70, n='Baisser le pare-soleil')); bolts2('pare_soleil', 5, 20, [(1034, 606, rz(1056, 560) - 12), (1058, 606, rz(1076, 560) - 12)], (0, 0, -1), kind='ph', t=2, n='Vis de pare-soleil', key='PH2')
def bruit_(a, b): return .5 * np.sin(a / 31 + 1.3 * np.sin(b / 47)) + .5 * np.sin(b / 39 + a / 60)
def console_pavillon(rz):
    """Console de pavillon : afficheur boussole-température, vide-poches à volet, liseuses et leurs poussoirs."""
    pg = poly([(1062, -66), (1062, 66), (1180, 82), (1470, 74), (1500, 40), (1500, -40), (1470, -74), (1180, -82)], [26, 26, 80, 60, 30, 30, 60, 80], 12); Dp = dedans(pg); h = lambda x: 40 - 17 * s_((x - 1290) / 170); trap = rect(1300, -52, 1452, 52, 14, 8); Dt = dedans(trap); L_ = [rect(1212, s * 40 - 27, 1268, s * 40 + 27, 9, 8) for s in (1, -1)]; Dl = [dedans(l) for l in L_]; ec = rect(1096, -52, 1142, 52, 6, 8); De = dedans(ec)
    zb = lambda x, y: np.array([rz(a, 0) for a in x]) if False else np.interp(x, XS, ZS); XS = np.linspace(1040, 1520, 40); ZS = np.array([rz(a, 0) for a in XS])
    def f_(p): x, y, z = p[:, 0], p[:, 1], p[:, 2]; q = np.c_[x, y]; d = Dp(q); dep = zb(x, y) - z; H = h(x) - .0011 * y * y; e = arr2(np.c_[-d + 15, dep - H + 15], 15); e = e + 2 * g_(Dt(q) / 2.6) * (dep > 0) + 5 * s_((De(q) + 3) / 5) + np.max([3 * s_((D(q) + 2) / 4) for D in Dl], 0) + 4 * s_((9 - np.hypot(x - 1440, y)) / 5) * 0; return np.maximum(e, -dep - 6)
    S_ = champ(f_, (1050, -90, ZS.min() - 52), (1512, 90, ZS.max() + 8)); zs = lambda x, y: float(poser(S_, [[x, y, ZS.min() - 90]], (0, 0, 1))[0][0, 2]); G = {'plastique_clair': [cast(S_, 1.6, 46000), cast(sbx((1438, 0, zs(1438, 0) - .5), (12, 36, 5), 2), 1.1, 900)], 'ecran': [extrude(ec.buffer(-4), 1.2, .4, 'z', (0, 0, zs(1119, 0) - 1))], 'afficheur': [place(extrude(shapely.affinity.scale(trait(t, 13, .62, .15, .24), 1, 1), .3, 0), (1119, y, zs(1119, 0) - 1.4), (0, 0, -1), (1, 0, 0)) for t, y in (('NE', 26), ('12C', -22))], 'plastique_translucide': [extrude(l.buffer(-4), 3, 1.2, 'z', (0, 0, zs(1240, s * 40) - 1.6)) for l, s in zip(L_, (1, -1))], 'bouton': [cast(sbx((x, y, zs(x, y) - .6), (11, 17, 5), 2), 1., 700) for x, y in ((1190, 40), (1190, -40), (1160, 14), (1160, -14))]}
    part('console_pavillon', 'Console de pavillon (ordinateur, boussole, spots)', 'HAB', G, (0, 0, -220), fig='08A-450', it=10, en='Console, Overhead'); bolts('console_pavillon', 5, 20, [(1080, 0, zs(1080, 0)), (1482, 0, zs(1482, 0))], (0, 0, -1), kind='ph', t=2, n='Vis de console de pavillon', key='PH2')
def poignees(rz):
    G = []
    for x0 in (1240, 1960):
        z = rz(x0 + 100, 600); a, b = X(x0, 632, z - 14), X(x0 + 200, 632, z - 14); m1, m2 = X(x0 + 26, 612, z - 46), X(x0 + 174, 612, z - 46); S_ = su(9, scap(tuple(a), tuple(m1), 10, 9.5), scap(tuple(m1), tuple(m2), 9.5, 9.5), scap(tuple(m2), tuple(b), 9.5, 10), *[sbx((x, 636, z - 10), (42, 26, 16), 6) for x in (x0 - 2, x0 + 202)]); G.append(cast(S_, 2., 6000))
    pair('poignee_maintien', 'Poignée de maintien {}', 'HAB', {'plastique_clair': G}, (0, 0, -170), fig='IXJ-110', it=19, en='Handle, Assist', acc=('droite', 'gauche'))
def rebord(nm, gf, verre):
    """Rebord haut de contre-porte jusqu'à la vitre, avec son lèche-vitre."""
    a, b = (690, 1520) if nm == 'av' else (1640, 2316); S_, L_ = [], []
    for x in np.linspace(a, b, 60):
        zl = 1121. if nm == 'av' else float(np.interp(x, (1648, 2305), (1124, 1136))); yt = float(gf(np.array([[x, 1092.]]))[0, 1]) - .8; yg = float(verre(np.array([[x, zl]]))[0, 1]) - 7
        S_.append([(x, y, z) for y, z in fillet([(yt + .8, 1086), (yt, zl - 9), (yt + 3, zl - 1), (yt + 16, zl + 1), (yg - 5, zl + 1), (yg - 4, zl - 14), (yt + 12, zl - 14), (yt + 6, 1084)], [1, 30, 7, 10, 2, 2, 4, 1], True, 6, 7)]); L_.append((x, yg - 1, zl + .5))
    return outward(loft(S_)), tube(L_, 4.2, 10, 70)
def montant_a(gx):
    """Garniture de montant : de la vitre du pare-brise au bord de l'ouverture de porte. gx(z) : ligne de gouttière."""
    S_ = []; W_ = []
    for z in np.linspace(1140, 1532, 43):
        yg = float(np.interp(z, (1166, 1540), (753, 620))) - 14 * s_((1190 - z) / 18); F_ = ws(np.array([[yg - 2, z]]), 9 + 30 * s_((1180 - z) / 16))[0]; x = float(gx(z)) + 60 * .72; zr = z - 42; R_ = X(x, float(Y(x, z)) - 98 + 4 * s_((z - 1440) / 80), zr); ax_ = X(.68, -.24, .69); c = R_ - F_; n = np.cross(ax_, c); n /= np.linalg.norm(n); n = n if n[1] < 0 else -n; t = np.linspace(0, 1, 15); q = F_ + np.outer(t, c) + np.outer(17 * np.sin(np.pi * t) ** .8, n); u = c / np.linalg.norm(c)
        S_.append([tuple(p) for p in np.vstack([[F_ - u * 3 - n * 12, F_ - u * 1.5 - n * 3], q, [R_ + u * 2 - n * 3, R_ + u * 2.5 - n * 14]])]); W_.append(q[7])
    m = loft(S_, False, False); p = m[0][m[1]]; k = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0); return (m if k[1] < 0 else flip(m)), W_
def brancard(front, rear_d):
    """Retour du ciel de toit sur les brancards, au-dessus des portes."""
    u = front.union(rear_d.buffer(6)).buffer(4); an = u.difference(union(front.buffer(-61), rear_d.buffer(-61))).intersection(poly([(1046, 1700), (1046, 1478), (1100, 1440), (2420, 1440), (2420, 1700)])); an = max(getattr(an, 'geoms', [an]), key=lambda g: g.area).buffer(-6).buffer(6); D = dedans(an)
    return panel(lambda p: np.c_[p[:, 0], Y(p[:, 0], np.minimum(p[:, 1], 1600)) - 95 - 3 * s_(D(p) / 10), p[:, 1]], an, 20, 3, 8, 1, estep=12)
