"""Planche de bord 1997-2001 à conduite à droite : casquette d'un seul tenant, bloc central en saillie, volet d'airbag bombé,
boîte à gants, genouillère et aérateurs d'extrémité pris dans l'arrondi des bouts."""
from interieur import *
import interieur
from caisse import zfloor
BC = rect(-140, 742, 140, 1136, 44, 12); DBC = dedans(BC)            # contour du bloc central
YB = 700.
def bout(y): return s_((np.abs(y) - 588) / 112) ** 1.35                     # arrondi des extrémités, vu de dessus
def Fc(y, z): return 952 + .115 * (z - 940) - 9 * np.clip(np.abs(y) / 128, 0, 1.15) ** 4      # face du bloc central, légèrement inclinée
def Fp(y, z): return 926 + 10 * sig((z - 940) / 26) - 26 * s_((900 - z) / 200) - 62 * bout(y) - 10 * s_((770 - z) / 50)       # peau courante
def F(y, z):
    y, z = np.asarray(y, float), np.asarray(z, float); p = Fp(y, z) + 10 * s_((y - 150) / 30) * s_((960 - z) / 40) * s_((640 - y) / 60); return p + (Fc(y, z) - 6 - p) * s_((DBC(np.c_[y, z]) + 11) / 17)
def f(o=0): return lambda p: np.c_[F(p[:, 0], p[:, 1]) + o, p[:, 0], p[:, 1]]
def cote(y): return s_((y + 176) / 44)                                    # 0 côté passager, 1 bloc central et conducteur
def sect(y):
    """Section de la casquette à l'abscisse y : dessus, nez arrondi, retour sous la lèvre."""
    k, b = float(cote(y)), float(bout(np.array([y]))[0]); x0 = float(ws_c(1150)) + 50 * (abs(y) / 760) ** 2.3 + 14; cen = float(s_((np.array([150.]) - abs(y)) / 22)[0]); con = float(s_(np.array([(y - 146) / 24]))[0]) * (1 - .75 * b)
    zt = 1121 + 21 * k - 30 * b; xr = 948 + 24 * k + 16 * con - 58 * b; zr = zt - 6 - 5 * (1 - k); zb = 1076 + 48 * cen * k + 42 * con - 6 * b; xi = xr - 9 - 34 * con
    q = [(x0, 1149 - 8 * b), (x0 + 44, 1147 - 12 * b), (770, 1131 + 10 * k - 20 * b), (xr, zt + 1 - 3 * (1 - k)), (xr - 1, zb), (xi, zb - 3 - 9 * con), (xi - 30, zb + 6), (x0 + 90, 1090), (x0 + 6, 1134)]
    return fillet(q, [5, 60, 200, 34 - 16 * con - 8 * cen * k, 6, 6, 8, 20, 3], True, 9, 6)
def casquette():
    ys = np.unique(np.round(np.r_[np.linspace(-YB, YB, 101), np.linspace(-180, -124, 22), np.linspace(120, 176, 20), np.linspace(590, YB, 22), np.linspace(-YB, -590, 22)], 2)); L_ = [np.array(sect(y)) for y in ys]; n = 150; R_ = []
    for y, c in zip(ys, L_):
        c = np.vstack([c, c[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; i = int(np.argmax(c[:, 0])); t = np.r_[np.linspace(0, d[i], 90, endpoint=False), np.linspace(d[i], d[-1], n - 90, endpoint=False)]; R_.append(np.c_[np.interp(t, d, c[:, 0]), np.full(n, y), np.interp(t, d, c[:, 1])])
    G = np.array(R_); return outward(loft([[tuple(q) for q in r] for r in G]))
def lames(y0, y1, z0, z1, n, x, prof=26, inc=-16, ep=2.5):
    """Lames profilées d'une grille d'aération, suivant la face x(y, z)."""
    G = []; ys = np.linspace(y0, y1, 9); a = np.linspace(0, 2 * np.pi, 18, endpoint=False); t = np.radians(inc)
    for z in np.linspace(z0, z1, n): sec = [(prof / 2 * np.cos(q), ep / 2 * np.sin(q) * (1 + .3 * np.cos(q))) for q in a]; G.append(outward(loft([[(float(x(y, z)) - prof / 2 + u * np.cos(t) - v * np.sin(t), y, z + u * np.sin(t) + v * np.cos(t)) for u, v in sec] for y in ys])))
    return G
def buse(y0, y1, z0, z1, x, n=5, cadre=3.2):
    """Aérateur orientable : cadre arrondi, lames, ailettes verticales derrière, molette et curseur."""
    c = rect(y0, z0, y1, z1, 7, 8); fx = lambda o: (lambda p: np.c_[x(p[:, 0], p[:, 1]) + o, p[:, 0], p[:, 1]]); G = [panel(fx(1.5), c.difference(c.buffer(-cadre)), 8, 1.2, 24, 1, estep=5)] + lames(y0 + cadre, y1 - cadre, z0 + cadre + (z1 - z0) / n / 2 - 1, z1 - cadre - (z1 - z0) / n / 2 + 1, n, lambda y, z: x(np.array([y]), np.array([z]))[0] - 1.5)
    xm = float(x(np.array([(y0 + y1) / 2]), np.array([(z0 + z1) / 2]))[0]); ny = max(4, int((y1 - y0) / 9)); G += [box(xm - 40, y, z0 + 2, xm - 30, y + 1.5, z1 - 2, .4) for y in np.linspace(y0 + 7, y1 - 8, ny)] + [box(xm - 46, y0 + 1, z0 + 1, xm - 44, y1 - 1, z1 - 1, .5)]
    ym, zm = (y0 + y1) / 2, (z0 + z1) / 2; G.append(cast(su(1.5, sbx((xm - 1, ym, zm), (9, 15, 6.5), 2.2), sbx((xm + 2.5, ym, zm), (3, 9, 9), 1.4)), .8, 900)); return G
VOL, CEN = poly([(158, 966), (158, 1107), (604, 1107), (634, 1066), (634, 990), (600, 958), (166, 958)], [16, 20, 44, 40, 40, 30, 12], 10), rect(-125, 760, 125, 1121, 34, 12)
ABG = poly([(-624, 962), (-624, 1068), (-153, 1068), (-153, 962)], [12, 12, 5, 5], 6); BG = poly([(-590, 752), (-606, 946), (-153, 946), (-153, 742), (-560, 742)], [26, 12, 5, 8, 20], 8); GEN = poly([(150, 712), (150, 944), (604, 944), (590, 740), (560, 706)], [16, 8, 14, 30, 20], 8)
def VENT(s): return rect(646, 972, 690, 1070, 9, 8) if s > 0 else rect(-690, 972, -646, 1070, 9, 8)
def rang(pg, ks=(-1, 0, 1.2, 2.6, 4.4, 6.6, 9.5, 13), pas=9): return anneaux(pg, ks, pas)
def planche():
    mem = {}
    def dg(x, y):
        k = round(float(y) / 4) * 4
        if k not in mem: c = np.array(sect(float(k))); c = c[:int(np.argmax(c[:, 0])) + 1]; mem[k] = c[np.argsort(c[:, 0])]
        return float(np.interp(x, mem[k][:, 0], mem[k][:, 1]))
    gr = [panel(lambda p: np.c_[p[:, 0], p[:, 1], [dg(a, b) + 1.4 for a, b in p]], rect(664, a, 716, b, 6).difference(union(*[rect(669 + 7.4 * i, y, 672.6 + 7.4 * i, min(y + 62, b - 5), 1.6) for i in range(6) for y in np.arange(a + 5, b - 20, 68)])), 26, 1, 4, 1, estep=12) for a, b in ((-560, -190), (-184, 184), (190, 560))]
    part('tdb_dessus', 'Dessus de planche de bord (casquette)', 'HAB', {'planche': casquette(), 'plastique_mat': gr + [panel(lambda p: np.c_[p[:, 0], p[:, 1], [dg(a, b) + .5 for a, b in p]], rect(663, a - 1, 717, b + 1), 26, 0, 0, 1) for a, b in ((-560, -190), (-184, 184), (190, 560))]}, (0, 0, 420), fig='08A-122', it=1, en='Pad, Instrument Panel (RHD)'); bolts('tdb_dessus', 5, 16, [(930 + 30 * float(cote(y)), y, 1072 + 44 * float(cote(y))) for y in (-560, -300, -190, 220, 400, 560)], (0, 0, -1), kind='ph', t=2, n='Vis de dessus de planche', key='PH2')
    ext = poly([(-698, 800), (-698, 1084), (698, 1084), (698, 800), (610, 700), (150, 700), (140, 736), (-140, 736), (-150, 736), (-610, 736)], [50, 8, 8, 50, 40, 8, 6, 6, 8, 40], 10); ext = ext.union(BC.buffer(1)).union(rect(141, 1060, 640, 1110, 6)); trous = [VOL, CEN, ABG, BG, GEN, VENT(1), VENT(-1)]; bc = rang(BC.buffer(12), (-1.5, 0, 1.5, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21.5), 10)
    part('tdb_ossature', 'Ossature de planche de bord', 'HAB', {'planche': panel(f(), ext.difference(union(*[t.buffer(1.1) for t in trous], circ(YD, 968, 74, 72))), 18, 2, 22, 1, bc + [([(s * 588 + s * k, 745), (s * 588 + s * k, 1082)], 12) for s in (1, -1) for k in (0, 14, 28, 42, 56, 70, 84, 98)], thick=2.4, estep=8), 'plastique_noir': [panel(f(-10.5), t.buffer(4).difference(t.buffer(-9)).difference(circ(YD, 968, 76, 72)), 16, 0, 0, 1, estep=10) for t in (ABG, BG, GEN, VOL, CEN)], 'peinture_noire': [cyl((840, -690, 960), (840, 690, 960), 21, None, 32)] + [box(836, y - 16, 800, 844, y + 16, 962, 2) for y in (-660, -180, 180, 660)]}, (160, 0, 60), fig='08A-122', it=2, en='Panel, Instrument (structure, RHD)'); bolts('tdb_ossature', 8, 25, [(850, s * 690, z) for s in (1, -1) for z in (820, 940)], (0, 1, 0), t=12, n='Fixations latérales de planche de bord', key=13)
    interieur.combine(); encadrement(); facade_()
    # côté passager : volet d'airbag, boîte à gants
    pog = rect(-450, 890, -330, 930, 15, 8); Dg, Dp = dedans(BG), dedans(pog); fg = lambda p: np.c_[F(p[:, 0], p[:, 1]) + 3 + 6 * s_(Dg(p) / 60) - 19 * s_((Dp(p) + 1) / 12), p[:, 0], p[:, 1]]; xp = float(fg(np.array([[-390., 910.]]))[0, 0])
    pal = cast(su(5, sbx((xp + 8, -390, 921), (11, 104, 15), 4.5), sbx((xp + 12, -390, 914), (4, 96, 10), 1.8)), 1.2, 4000)
    part('boite_gants', 'Boîte à gants (portillon)', 'HAB', {'garniture': panel(fg, BG, 15, 2.2, 12, 1, rang(pog.buffer(1), (-1, 0, 1.5, 3, 5, 7, 9, 11, 13), 6) + rang(BG, (6, 10, 16, 24), 12), thick=2.4, estep=7), 'plastique_mat': pal, 'zinc': at(turn([(8, 0), (8, 2.6), (6.5, 4)], .8, 40), (float(fg(np.array([[-300., 910.]]))[0, 0]) - .5, -300, 910), (1, 0, 0)), 'plastique_noir': box(float(fg(np.array([[-300., 910.]]))[0, 0]) + 2, -300.8, 906, float(fg(np.array([[-300., 910.]]))[0, 0]) + 3.7, -299.2, 914, .3)}, (420, 0, -60), fig='08A-122', it=19, en='Door, Glove Box (RHD)', mv=dict(t='rot', o=[905, -380, 748], a=[0, 1, 0], d=62, n='Ouvrir la boîte à gants', kids=1))
    part('bac_boite_gants', 'Bac de boîte à gants', 'HAB', {'plastique_noir': scoop(-580, -170, 752, 896, 760, 925)}, (300, 0, -60), fig='08A-122', it=19, en='Bin, Glove Box'); bolts('boite_gants', 5, 14, [(906, y, 748) for y in (-540, -370, -200)], (0, 0, -1), kind='tx', t=2, n='Vis de charnière de boîte à gants', key='T20')
    Da = dedans(ABG); fa = lambda p: np.c_[F(p[:, 0], p[:, 1]) + 15 * np.sqrt(np.clip(1 - ((p[:, 1] - 1015) / 62) ** 2, 0, 1)) * s_(Da(p) / 34), p[:, 0], p[:, 1]]; lo = np.array([[-300., 978.]]); xl = float(fa(lo)[0, 0]); nl = surf_n(fa, lo)[0]
    part('airbag_passager', 'Airbag passager (module et volet)', 'HAB', {'planche': [panel(fa, ABG, 15, 2.2, 11, 1, rang(ABG, (6, 11, 17, 24, 32), 10), thick=2, estep=7), place(extrude(trait('SRS', 7.5, .9, .15, .26), .7, 0), X(xl, -210, 984) - nl * .1, nl), place(extrude(trait('AIRBAG', 7.5, .9, .15, .26), .7, 0), X(xl, -210, 973) - nl * .1, nl)], 'zinc': box(770, -560, 966, 908, -270, 1056, 12), 'jaune': box(840, -300, 1000, 870, -264, 1020, 3)}, (430, 0, 90), fig='08A-122', it=9, en='Air Bag, Passenger Side'); bolts('airbag_passager', 6, 20, [(846, y, z) for z in (966, 1056) for y in (-540, -290)], (0, 0, 1), kind='nut', t=13, n="Écrou d'airbag passager : DÉBRANCHER la batterie et attendre 2 min", key=10)
    # genouillère : creux autour de la colonne
    gx = GEN.difference(circ(YD, 968, 76, 72)); Dk = dedans(GEN); fk = lambda p: np.c_[F(p[:, 0], p[:, 1]) + 3 + 9 * s_(Dk(p) / 60) - 14 * g_(np.hypot(p[:, 0] - YD, (p[:, 1] - 968)) / 108), p[:, 0], p[:, 1]]; xv = lambda y, z: float(fk(np.array([[y, z]], float))[0, 0])
    part('genouillere', 'Panneau de genoux conducteur', 'HAB', {'garniture': panel(fk, gx, 15, 2.2, 12, 1, rang(GEN, (6, 11, 17, 24, 32), 10), thick=2.4, estep=7), 'zinc': panel(f(-22), gx.buffer(-24), 60, 2, 8, 1, thick=1.6)}, (420, 0, -80), fig='08A-122', it=4, en='Cover, Steering Column Opening (RHD)'); bolts('genouillere', 5, 16, [(xv(y, z) - 1.5, y, z) for y in (176, 566) for z in (730, 926)], (1, 0, 0), kind='ph', t=2, n='Vis de panneau de genoux', key='PH2')
    for s, k in ((1, 'd'), (-1, 'g')): part(f'embout_tdb_{k}', f'Embout latéral de planche de bord {"droit" if s > 0 else "gauche"}', 'HAB', {'planche': embout_(s)}, (160, s * 160, 40), fig='08A-122', it=21, en=f'Cover, Instrument Panel End {"RH" if s > 0 else "LH"}')
def embout_(s):
    pg = poly([(690, 1078), (862, 1082), (884, 1040), (880, 900), (848, 790), (770, 762), (690, 900)], [16, 16, 30, 40, 40, 30, 40], 8); Dq = dedans(pg); return panel(lambda p: np.c_[p[:, 0], s * (701 + 5 * s_(Dq(p) / 40)), p[:, 1]], pg, 16, 5, 12, s, rang(pg, (6, 12, 20, 30), 12), thick=2, estep=8)
def scoop(*a): return interieur.scoop(*a)
def encadrement():
    """Encadrement du combiné : entonnoir lisse de la lèvre jusqu'à la vitre, pavé d'interrupteurs."""
    tr = poly([(190, 968), (190, 1079), (556, 1079), (556, 968)], [24, 30, 30, 24], 10); fd = rect(570, 1008, 606, 1052, 8, 6); Dt, Dv = dedans(tr), dedans(VOL); xf = lambda y, z: F(y, z) + 2 - 5 * s_((1098 - z) / 90)
    fz = lambda p: np.c_[xf(p[:, 0], p[:, 1]) - 14 * s_((Dt(p) + 24) / 24) ** 1.3 + 3 * s_(Dv(p) / 12), p[:, 0], p[:, 1]]; part('enjoliveur_combine', "Encadrement de combiné d'instruments", 'HAB', {'plastique_mat': panel(fz, VOL.difference(union(tr, fd, circ(YD, 968, 76, 72))), 9, 2.5, 18, 1, rang(VOL, (2, 5, 8, 11), 8) + anneaux(tr.buffer(26), (0, 3, 6, 9, 12, 15, 18, 21, 23.5), 8), thick=2, estep=6)}, (330, 0, 120), fig='08A-122', it=3, en='Bezel, Instrument Cluster (RHD)')
    q = lambda y, z: float(fz(np.array([[y, z]], float))[0, 0]); bolts('enjoliveur_combine', 4, 14, [(q(y, z) - 1.5, y, z) for y, z in ((170, 968), (170, 1094), (600, 972), (584, 1093))], (1, 0, 0), kind='ph', t=2, n="Vis d'encadrement de combiné", key='PH2')
def facade_():
    """Bloc central : aérateurs, autoradio, chauffage, cendrier, chacun en retrait dans son cadre."""
    J = lambda y0, z0, y1, z1, r: rect(y0, z0, y1, z1, r, 8); tr = [J(-107, 1034, -3, 1096, 8), J(3, 1034, 107, 1096, 8), J(-94, 952, 94, 1010, 5), J(-94, 868, 94, 932, 6), J(-94, 780, 94, 840, 9)]; D_ = [dedans(t) for t in tr]; Dq = dedans(CEN); fc = lambda p: np.c_[Fc(p[:, 0], p[:, 1]) + 3.5 * s_(Dq(p) / 9) - 2.6 * s_((np.max([d(p) for d in D_], 0) + 6) / 6), p[:, 0], p[:, 1]]
    ex = rang(CEN, (1.5, 3.5, 6, 9, 12.5), 9) + [a for t in tr for a in anneaux(t.buffer(6.2), (0, 1.5, 3, 4.5, 5.9), 9)]; part('enjoliveur_central', 'Façade centrale', 'HAB', {'plastique_mat': panel(fc, CEN.difference(union(*tr)), 12, 2.5, 26, 1, ex, thick=2, estep=6)}, (330, 0, 60), fig='08A-122', it=6, en='Bezel, Center (RHD)')
    q = lambda y, z: float(fc(np.array([[y, z]], float))[0, 0]); bolts('enjoliveur_central', 4, 14, [(q(y, z) - 1.5, y, z) for y in (-111, 111) for z in (1022, 772)], (1, 0, 0), kind='ph', t=2, n='Vis de façade centrale', key='PH2')
    xa = lambda y, z: Fc(y, z) - 5; xe_ = lambda y, z: F(y, z) + .5; part('aerateurs', 'Aérateurs centraux et latéraux', 'HAB', {'plastique_mat': buse(-106, -4, 1035, 1095, xa) + buse(4, 106, 1035, 1095, xa) + buse(647, 689, 973, 1069, xe_, 8, 2.6) + buse(-689, -647, 973, 1069, xe_, 8, 2.6)}, (400, 0, 90), fig='08A-122', it=7, en='Louver, Air Outlet')
    interieur.commandes_centrales(lambda z: float(Fc(np.array([0.]), np.array([z]))[0]) - 1.5)
def build(): planche(); console_()
def console_(): interieur.console(lambda x: float(zfloor(np.array([x]), np.array([0.]))[0]))
