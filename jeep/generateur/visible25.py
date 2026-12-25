"""Dessus et flancs du moteur VM 2.5 TD, d'après les vues éclatées du catalogue : couvre-culasse à logements, collecteur quadrillé, coude, écran thermique, collecteur d'eau, alternateur, tubes d'injection…
Tout est dans le repère du moteur. Chaque fonction rend un dictionnaire matière -> maillages."""
from organes import *
from durites import *
from avant import trait
import shapely.affinity as sa
def lettres(t, h, o, d, haut, e=1.6, larg=.72, ep=.2, esp=.3, bev=.35): return place(extrude(trait(t, h, larg, ep, esp), e, bev), X(*o), X(*d), haut)
def six(o, d, af, h, bev=.8): return at(extrude(P([(af / 1.732 * np.cos(q), af / 1.732 * np.sin(q)) for q in np.radians(range(0, 360, 60))]), h, bev), X(*o), X(*d))
# ------------------------------------------------------------------ couvre-culasse
def couvre_culasse(XF, XR, HH, CX):
    """Caisson coulé à flancs dépouillés, quatre logements de vis par côté, semelle festonnée, rails et lettrage en relief."""
    x0, x1, y0, y1, z1 = XF + 29, XR - 23, -72, 77, HH + 73; tr = lambda e: [(y0 + e, HH - 12), (y1 - e, HH - 12), (y1 - e, HH + 10), (y1 - 3 - e, z1 - 12 - e), (y1 - 12 - e, z1 - e), (y0 + 24 + e, z1 - e), (y0 + 9 + e, z1 - 12 - e), (y0 + e, HH + 10)]
    ext = sext(tr(0), 'x', x0, x1, 7); som = lambda x, y: scy((x, y, z1 - 7), (x, y, z1 + 30), 13.5, 15.5, 2)
    pd = [scap((c + 5, y1 + 9, HH - 30), (c + 5, y1 + 1, z1 + 25), 19, 15) for c in CX]; pg = [scap((c + 11, y0 - 11, HH - 30), (c + 11, y0 + 4, z1 + 25), 19, 15) for c in CX]
    pan = [sb2(CX[i] + 30, y1 - 2.6, HH + 17, CX[i + 1] - 20, y1 + 20, z1 - 21, 3) for i in range(3)] + [sb2(CX[i] + 36, y0 - 20, HH + 17, CX[i + 1] - 14, y0 + 2.6, z1 - 19, 3) for i in range(3)]
    ox = CX[0] + 109; vis = [(CX[0] + 26, 21), (CX[1] + 43, 21), (CX[2] + 43, 21), (CX[3] + 38, 21)]; puits = [(CX[0] + 92, 0), (CX[1] + 104, 0), (CX[2] + 100, -4)]
    c = scut(9, ext, sext([(x0 - 60, HH + 20), (x0 + 1, HH + 20), (x0 + 25, z1 + 8), (x0 - 60, z1 + 8)], 'y', y0 - 30, y1 + 30, 2)); c = scut(4, c, *pd, *pg); c = scut(1.6, c, *[som(*v) for v in vis], *pan, *[scap((x, y - 7, z1 - 9), (x, y + 7, z1 - 9), 10.5) for x, y in puits], *[scap((x, y - 7, z1), (x, y + 7, z1), 10.5) for x, y in puits])
    # semelle : bord épais qui contourne chaque logement
    lob = union(rect(x0 - 5, y0 - 6, x1 + 5, y1 + 6, 12)).difference(union(*[circ(k + 5, y1 + 16, 17, 40) for k in CX], *[circ(k + 11, y0 - 18, 18, 40) for k in CX])).buffer(-5).buffer(10).buffer(-5).union(P([(x0 + 14, -38), (x0 - 16, -38), (x0 - 23, -14), (x0 - 21, 8), (x0 - 25, 34), (x0 - 12, 43), (x0 + 14, 40)]).buffer(-4).buffer(4)).buffer(6).buffer(-6); sem = np.array(lob.simplify(.35).exterior.coords)[:-1]
    c = su(5, c, sext(sem, 'z', HH, HH + 9, 2)); rails = [sb2(a, y, z1 - 3, b, y + 2.8, z1 + 2, 1) for a, b in ((x0 + 28, x0 + 121), (x0 + 141, x0 + 250)) for y in (y1 - 32, y1 - 26, y1 - 20, y1 - 14)]
    c = su(2.5, c, *rails, scy((ox, -30, z1 - 22), (ox, -30, z1 + 11), 30, 29, 2), scy((x0 - 5, -3, HH + 4), (x0 - 5, -3, HH + 20), 14, 13, 2), scy((x0 - 8, 26, HH + 4), (x0 - 8, 26, HH + 16), 9, 8, 2))
    c = scut(2, c, sext([(y0 + 8, HH - 20), (y1 - 8, HH - 20), (y1 - 14, z1 - 20), (y1 - 24, z1 - 8), (y0 + 32, z1 - 8), (y0 + 19, z1 - 20)], 'x', x0 + 34, x1 - 8, 5), scy((ox, -30, z1 - 40), (ox, -30, z1 + 40), 22, None, 1), *[scy((x, y, HH), (x, y, z1 + 10), 4.6, None, 0) for x, y in vis])
    ron = [at(ring([(5, 0), (12.6, 0), (12.6, 2.2), (5, 2.2)], .5, 28), (x, y, z1 - 7), (0, 0, 1)) for x, y in vis]
    return {'alu_brut': cast(c, 2.9, 15000), 'zinc': [six((x0 - 5, -3, HH + 20), (0, 0, 1), 13, 8), at(ring([(5, 0), (11.5, 0), (11.5, 2), (5, 2)], .5, 28), (x0 - 5, -3, HH + 19.6), (0, 0, 1))], 'caoutchouc': ron + [at(extrude(slot(-7, 0, 7, 0, 9.6), 1.4, .5), (x, y, z1 - 17), (0, 0, 1), (0, 1, 0)) for x, y in puits]}, [(x, y, z1 - 4.8) for x, y in vis], (ox, -30, z1 + 11)
def bouchon_huile(o):
    """Bouchon à huit lobes, jupe filetée et joint."""
    n = 160; q = np.linspace(0, 2 * np.pi, n, endpoint=False); pr = lambda r, a: P(np.c_[(r + a * np.clip(np.cos(8 * q) * 2.2, -1, 1)) * np.cos(q), (r + a * np.clip(np.cos(8 * q) * 2.2, -1, 1)) * np.sin(q)]); o = X(*o)
    burette = [box(o[0] - 9, o[1] - 3, o[2] + 19, o[0] + 6, o[1] + 3, o[2] + 20.2, .5), box(o[0] + 5, o[1] - 1.2, o[2] + 19, o[0] + 14, o[1] + 1.2, o[2] + 20.2, .4)]
    return {'jaune': [at(extrude(pr(33, 3.4), 15, 2.4), o + X(0, 0, 4), (0, 0, 1)), at(ring([(19, 0), (21.5, 0), (21.5, 1.6), (19, 1.6)], .5, 48), o + X(0, 0, 18.6), (0, 0, 1)), *[at(ring([(24.6, 0), (25.4, 0), (25.4, 1.), (24.6, 1.)], .2, 48), o + X(0, 0, 18.6), (0, 0, 1))]], 'plastique_noir': [cyl(o - X(0, 0, 16), o + X(0, 0, 5), 20.5), *burette], 'caoutchouc': at(ring([(21, 0), (31, 0), (31, 4), (21, 4)], 1, 40), o, (0, 0, 1))}
# ------------------------------------------------------------------ admission
def collecteur_admission(CX, za):
    """Tube coulé le long du couvre-culasse (relevé sur photo), quatre conduits plongeants vers la culasse, nervures, bossages, capteur sur le dessus."""
    xa, xb, zc = CX[0] - 72, CX[2] + 58, za + 60; yc = lambda x: 192 + (x - xa) * 20 / (xb - xa); f = X(CX[2] + 30, 272, zc + 2)
    pl = su(12, scap((xa + 34, yc(xa), zc), (xb - 38, yc(xb), zc), 34, 40), scap((xa + 60, yc(xa) + 2, zc - 12), (xb - 40, yc(xb) + 2, zc - 10), 31, 37), scap((xa + 40, yc(xa) - 8, zc + 3), (xb - 44, yc(xb) - 8, zc + 5), 30, 35))
    con = [su(16, *[scap(p, q, r0, r1) for p, q, r0, r1 in zip(ch, ch[1:], (17, 18, 20, 23), (18, 20, 23, 25))]) for ch in ([(c - 22, 92, za), (c - 22, 120, za + 2), (c - 20 - .06 * (c - CX[1]), 146, za + 7), (c - 18 - .12 * (c - CX[1]), 170, za + 22), (min(c - 16, xb - 44), 190, za + 44)] for c in CX)]
    im = su(12, pl, *con, scap((f[0] - 6, 222, zc), tuple(f - X(0, 6, 0)), 36, 32)); nx = [CX[0] - 6, CX[0] + 62, CX[1] + 24, CX[1] + 84, CX[2] + 14]
    R_ = lambda x: 34 + (x - xa) * 6 / (xb - xa); ner = [scut(0, scy((x - 2.2, yc(x) - 2, zc), (x + 2.2, yc(x) - 2, zc), R_(x) + 4.4, None, 1.4), sb2(x - 9, yc(x) - 60, zc - 60, x + 9, yc(x) + 60, zc - 8, 1)) for x in nx] + [scap((xa + 30, yc(xa) + d, zc + h), (xb - 34, yc(xb) + d * 1.1, zc + h + 6), 2.4) for d, h in ((-2, 33), (-22, 27))]
    br = [sbx((c - 22, 96, za), (54, 11, 68), 4) for c in CX] + [scy((c + dx, 90, za + dz), (c + dx, 104, za + dz), 11.5, None, 2) for c in CX for dx, dz in ((-42, -26), (-2, 26))]
    bos = [scy((x, y, zc + 20), (x, y, zc + h), 10.5, 9.5, 1.5) for x, y, h in ((xa + 46, 210, 32), (CX[1] - 30, yc(CX[1]) + 22, 33), (CX[2] - 34, yc(CX[2]) - 30, 36), (CX[2] + 40, yc(CX[2]) - 26, 39))]; cp = X(CX[1] + 48, 198, zc + 41)
    im = su(3.5, im, *ner, *br, *bos, sb2(cp[0] - 22, cp[1] - 24, zc + 20, cp[0] + 22, cp[1] + 24, cp[2], 3), scy((xa - 10, yc(xa) + 4, zc - 4), (xa + 34, yc(xa) + 4, zc - 4), 17, 18, 2)); im = su(3, im, sbx(tuple(f), (82, 13, 82), 9)); im = scut(1, im, scy(tuple(f - X(0, 26, 0)), tuple(f + X(0, 12, 0)), 27.5, None, 2), *[scy(tuple(f + X(a, -14, b)), tuple(f + X(a, 14, b)), 4.4, None, 0) for a in (-31, 31) for b in (-31, 31)])
    capteur = [box(*(cp + X(-19, -21, 0)), *(cp + X(19, 21, 15)), 3), box(*(cp + X(-13, -14, 14)), *(cp + X(13, 10, 24)), 3), box(*(cp + X(16, -9, 3)), *(cp + X(40, 9, 19)), 2.5), box(*(cp + X(38, -11, 1)), *(cp + X(58, 11, 21)), 3), gaine([cp + X(56, 0, 11), cp + X(84, -6, 16), cp + X(128, -12, 18), cp + X(170, -40, 8)], 5.5)[0]]
    return {'alu_corrode': cast(im, 2.9, 19000), 'plastique_noir': capteur[:4], 'gaine': capteur[4:], 'bichromate': [six((x, y, zc + h), (0, 0, 1), 13, 7) for x, y, h in ((CX[1] - 30, yc(CX[1]) + 22, 33), (CX[2] - 34, yc(CX[2]) - 30, 36))]}, f, cp
def coude_admission(f, vers):
    """Coude : bride carrée à quatre colonnes de vis, sortie ronde, semelle ovale de la vanne EGR en dessous."""
    v = X(*vers) / np.linalg.norm(vers); a, c = f + X(0, 12, 0), f + X(0, 44, 0); s = su(10, scap(a, c, 33, 34), scap(c, c + v * 34, 34, 31), sbx(tuple(f + X(0, 13.4, 0)), (82, 13, 82), 8), scap(c - X(0, 0, 6), c - X(0, 0, 40), 22, 20)); K = [(p, q) for p in (-31, 31) for q in (-31, 31)]
    s = su(3, s, *[scap(f + X(p, 12, q), f + X(p, 50, q), 9.5) for p, q in K], scy(c + v * 30, c + v * 76, 28, 27.5, 1), scy(c + v * 68, c + v * 74, 29.4, None, 1.4), sbx(tuple(c - X(0, 0, 50)), (74, 42, 12), 5), scy(c + X(6, 0, 28), c + X(6, 0, 41), 9, None, 1.5))
    s = scut(1, s, scap(f, c, 26), scap(c, c + v * 30, 26, 24.5), scy(c, c + v * 90, 24.5, None, 1), *[scy(f + X(p, 46, q), f + X(p, 80, q), 6.8, None, 1) for p, q in K]); h = c + X(6, 0, 41)
    return {'alu_corrode': cast(s, 2.7, 9000), 'laiton': [cyl(h, h + X(0, 0, 9), 6, None, 6), cyl(h + X(0, 0, 8), h + X(0, 0, 20), 4)], 'joint': extrude(rect(-41, -41, 41, 41, 8).difference(circ(0, 0, 28, 40)), 1.4, 0, 'y', f + X(0, 5.6, 0))}, c, v, [tuple(f + X(p, 47, q)) for p, q in K]
def vanne_egr(p, ech):
    """Vanne EGR sous le coude : semelle deux vis, capsule à dépression, tube annelé vers le collecteur d'échappement. p : centre de la semelle."""
    b = X(p[0] + 80, p[1] - 16, p[2] - 34); c = cast(su(7, sbx(tuple(p - X(0, 0, 6)), (74, 42, 11), 5), scap(p - X(0, 0, 10), p + X(10, -2, -17), 17, 16), scap(p + X(10, -2, -17), b + X(-8, 0, 12), 15, 17), scy(b, b + X(0, 0, 34), 20, 18, 3)), 2.6, 3500); o = b + X(0, 0, 36); ch = chemin([b + X(0, 0, 4), b + X(4, -4, -18), b + X(24, -34, -28), X(ech[0] + 10, ech[1] + 40, ech[2] + 6), X(*ech)], 3.)
    on = np.arange(len(ch)); k = len(ch); R = 10. + 1.8 * (abs(on / k - .42) < .2) * np.sin(on * 1.9); return {'fonte': c, 'zinc': [at(turn([(12, 0), (27, 3), (31, 6), (31.8, 8), (31.8, 10.5), (29, 12), (27, 19), (15, 23), (6, 24)], 1.2, 40), o, (0, 0, 1)), cyl(o + X(-10, 0, 21), o + X(-10, 0, 32), 3), six(b - X(0, 0, 6), (0, 0, 1), 32, 11), at(turn([(10, 0), (24, 0), (24, 8), (10, 8)], 1, 28), X(*ech), (ch[-2] - ch[-1]))], 'acier_brut': boyau(ch, R, 16)}, o + X(-10, 0, 32), [tuple(p + X(k_, 0, -11.5)) for k_ in (-28, 28)]
# ------------------------------------------------------------------ écran thermique
def ecran_turbo(tb, zt, x0, x1, yt=203.):
    """Tôle aluminiée emboutie : tablette sous le collecteur, retombée galbée autour du turbo, deux empreintes de vis, bords roulés et découpes."""
    Lt, rc = 34., 18.; q = rc * np.pi / 2; S_ = 178.; st = Lt + q + (zt - rc - tb[2]); sg = lambda t: 1 / (1 + np.exp(-t)); vis = [(x0 + 44, 17), (x1 - 40, 17)]
    def f(p):
        x, s = p[:, 0], p[:, 1]; a = np.clip((s - Lt) / rc, 0, np.pi / 2); b = np.maximum(s - Lt - q, 0); y = yt + np.minimum(s, Lt) + rc * np.sin(a); z = zt - rc * (1 - np.cos(a)) - b; ny, nz = np.sin(a), np.cos(a)
        g = 19 * np.exp(-(((x - tb[0]) / 58) ** 2 + ((s - st) / 52) ** 2) ** 1.6); g = g + 7 * np.exp(-((x - (x0 + 38)) / 30) ** 2) * sg((s - Lt - 20) / 8) - 3.2 * sum(np.exp(-(((x - u) ** 2 + (s - v) ** 2) / 190.) ** 3) for u, v in vis) + 2.2 * np.exp(-((s - Lt - q - 104) / 5) ** 2) * sg((abs(x - tb[0]) - 74) / 6)
        g = g + .9 * np.sin(x * .061 + s * .023) * np.sin(s * .047 + 1.3) + 1.5 * np.exp(-(((x - x1 + 62) / 15) ** 2 + ((s - 112) / 20) ** 2)); return np.c_[x, y + g * ny, z + g * nz]
    pg = P([(x0, 8), (x0 + 16, 0), (x0 + 74, 0), (x0 + 80, 15), (x0 + 104, 15), (x0 + 110, 0), (x1 - 82, 0), (x1 - 76, 13), (x1 - 66, 0), (x1 - 12, 0), (x1, 12), (x1, S_ - 46), (x1 - 34, S_ - 8), (tb[0] + 46, S_ - 8), (tb[0] + 30, S_ - 30), (tb[0] - 26, S_ - 30), (tb[0] - 44, S_), (x0 + 26, S_), (x0, S_ - 30)]).buffer(-7).buffer(14).buffer(-7); pg = pg.difference(union(*[sa.scale(circ(u, v, 5, 24), 1.5, 1) for u, v in vis])); m = panel(f, pg, 9, 2.2, 4, 1, None, 1)
    c = f(np.array(vis, float)); return {'tole_alu': m, 'zinc': [at(ring([(4.4, 0), (11, 0), (11, 1.8), (4.4, 1.8)], .4, 28), v, (0, 0, 1)) for v in c]}, [tuple(v + X(0, 0, 1.8)) for v in c]
# ------------------------------------------------------------------ eau
def collecteur_eau(CX, XR, HH, th):
    """Barre d'eau posée sur la culasse entre couvre-culasse et admission (relevé sur photo) : boîtes creuses, colonnes de vis festonnées, tête de thermostat à l'avant."""
    x0, x1, y0, y1, z0, z1 = CX[0] - 40, XR + 14, 90, 137, HH + 3, HH + 37; col_ = [(c + d, y) for c in CX for d, y in ((-30, 80), (22, 134))]; cc = [c - 4 for c in CX]
    w = su(9, *[sb2(c - 47, y0 + 2, z0 + 4, c + 47, y1 - 4, z1, 9) for c in cc], sb2(x0, y0 + 8, z0 + 6, x1 - 6, y1 - 8, z1 - 5, 7)); w = scut(2, w, *[sb2(c - 30, y0 + 12, z1 - 3.4, c + 24, y1 - 14, z1 + 9, 3) for c in cc])
    w = su(5, w, *[scy((x, y, HH), (x, y, z1 + 3), 11.5, 10.5, 2) for x, y in col_], *[scap((x, y, z0 + 8), (x, 108, z0 + 8), 9) for x, y in col_], *[sb2(c - 32, 66, HH, c + 26, 112, HH + 9, 3) for c in CX], scy((x1 - 14, 108, HH + 21), (x1 + 6, 108, HH + 21), 15, 14, 2)); a = X(x0 + 6, 108, HH + 21)
    w = su(12, w, scap(a, th + X(16, -26, -16), 22, 24)); b = X(CX[2] - 34, 106, z1 - 2); e = X(CX[0] + 60, 128, z1 - 6)
    return {'alu_corrode': cast(w, 2.6, 15000), 'laiton': [at(turn([(12.4, 0), (12.4, 3), (9, 4)], .8, 28), (x1 + 5, 108, HH + 21), (1, 0, 0)), six(b, (0, 0, 1), 22, 8), cyl(b + X(0, 0, 8), b + X(0, 0, 13), 8.6), six(e, (0, .2, 1), 17, 7), cyl(e + X(0, 1, 6), e + X(0, 5, 22), 4.6)], 'plastique_noir': [cyl(b + X(0, 0, 12), b + X(0, 0, 34), 9.4, 8.6), box(b[0] - 9, b[1] - 7, b[2] + 32, b[0] + 9, b[1] + 7, b[2] + 48, 2.5)], 'fil_rouge': [fil([e + X(0, 5, 20), e + X(6, 8, 34), e + X(40, 14, 34), e + X(74, 6, 22)], 3.4)]}, [(x, y, z1 + 3) for x, y in col_], b + X(0, 0, 48)
def thermostat(th):
    """Tête de thermostat coulée : dôme rond à trois pattes, sortie coudée vers la gauche, piquage vers la durite de chauffage. th : centre du dôme."""
    d = th; s = su(6, scy(d - X(0, 0, 44), d - X(0, 0, 20), 37, 40, 4), scy(d - X(0, 0, 22), d - X(0, 0, 4), 43, 41, 5), ssph(d - X(0, 0, 10), 36, (1, 1, .52))); q_ = np.radians((62, 182, 302)); pa = [d + X(48 * np.cos(q), 48 * np.sin(q), -14) for q in q_]
    s = su(5, s, *[scy(a - X(0, 0, 14), a + X(0, 0, 8), 11.5, 10.5, 2) for a in pa], *[scap(a, d - X(0, 0, 14), 9) for a in pa], scap(d + X(0, 0, -20), d + X(14, -26, -18), 26, 25), scap(d + X(0, -20, -16), d + X(-10, -62, -12), 25, 22.5))
    o = d + X(-10, -56, -12); v = X(-.08, -1, .04); v /= np.linalg.norm(v); s = su(1.5, s, scy(o, o + v * 44, 21.2, None, 1), scy(o + v * 36, o + v * 41, 22.6, None, 1.6), sbx(tuple(d + X(2, -10, 9)), (44, 5, 6), 2), sbx(tuple(d + X(-4, 0, 9)), (5, 40, 6), 2)); p = d + X(26, 60, -6); s = su(6, s, scap(d + X(16, 22, -14), p + X(6, 0, 0), 17, 15)); w = X(-.98, .12, .1); w /= np.linalg.norm(w)
    s = su(1, s, scy(p, p + w * 34, 9.6, None, 1), scy(p + w * 27, p + w * 31, 10.8, None, 1.2)); s = scut(.5, s, scap(d - X(0, 30, 15), o, 19), scy(o, o + v * 60, 17.4, None, 1), scy(p, p + w * 60, 7, None, 1))
    return {'alu_corrode': cast(s, 2.5, 12000)}, [tuple(a + X(0, 0, 8)) for a in pa], o + v * 44, v, p + w * 34, w
def support_alternateur(A, B, C, D_, trou, pieds):
    """Bras coulé triangulaire vu de dessus : A-B côté moteur, C-D côté alternateur, trou oblong, bords relevés, pattes vers la culasse."""
    A, B, C, D_, t = X(*A), X(*B), X(*C), X(*D_), X(*trou); n = np.cross(B - A, C - A); n = n / np.linalg.norm(n) * np.sign(n[2]); ar = [(A, C), (B, D_)]
    pl = su(6, *[scap(a, b, 5.5) for a, b in ((A, B), (A, C), (B, D_), (C, D_))], *[scap(A * (1 - k) + C * k, B * (1 - k) + D_ * k, 4.2) for k in np.linspace(.03, .97, 40)]); pl = su(5, pl, *[scap(a + n * 4, b + n * 2, 5) for a, b in ar], *[scap(p0, p1, 10, 11) for p0, p1 in pieds], *[scy(p1 + X(7, 0, 0), p1 - X(9, 0, 0), 13, None, 2) for _, p1 in pieds])
    u = (B - A) / np.linalg.norm(B - A); b = (C + D_) / 2; pl = su(5, pl, scy(b - X(20, 0, 8), b + X(20, 0, -8), 15, None, 2)); pl = scut(1.5, pl, scap(t - u * 7 - n * 40, t - u * 7 + n * 40, 9.5), scap(t + u * 7 - n * 40, t + u * 7 + n * 40, 9.5), scap(t - n * 40, t + n * 40, 9.5), scy(b - X(40, 0, 8), b + X(40, 0, -8), 5.2, None, 0))
    return {'fonte_peinte': cast(pl, 2.6, 9000)}, b
# ------------------------------------------------------------------ alternateur
def alternateur(a, r=64.):
    """Alternateur ventilé : deux flasques ajourés, tôles du stator, oreilles nervurées, capot arrière, borne B+ sous capuchon."""
    c = lambda x, y=0, z=0: tuple(a + X(x, y, z)); rn = lambda q, d: (d * np.cos(np.radians(q)), d * np.sin(np.radians(q)))
    f = su(7, scy(c(37), c(80), r - 2, r, 9), scy(c(26), c(40), 27, 33, 4)); f = su(6, f, *[scap(c(56, 0, s_ * (r - 14)), c(56, 0, s_ * (r + 14)), 17, 14) for s_ in (1, -1)], *[scy(c(40, 0, s_ * (r + 14)), c(74, 0, s_ * (r + 14)), 14.5, None, 2) for s_ in (1, -1)]); f = su(3, f, *[scap(c(34, *rn(q, 26)), c(41, *rn(q, r - 5)), 3.4, 2.6) for q in range(0, 360, 45)], *[sb2(a[0] + 44, a[1] - 3 + k, a[2] + s_ * (r + 2) - 14, a[0] + 72, a[1] + 3 + k, a[2] + s_ * (r + 2) + 14, 2) for s_ in (1, -1) for k in (-12, 12)])
    br = [rn(q, r - .5) for q in (22, 112, 202, 292)]; f = su(4, f, *[scy(c(44, *p), c(82, *p), 7.6, None, 1.5) for p in br]); fen = [scap(c(57, *rn(q, r + 4)), c(72, *rn(q, r + 4)), 3.3) for q in np.arange(5.6, 360, 11.25)]; fen = [scap(c(55, *rn(q, r - 3)), c(71, *rn(q, r - 3)), 3.1) for q in np.arange(5.6, 360, 11.25) if min(abs((q - w + 180) % 360 - 180) for w in (22, 90, 112, 202, 270, 292)) > 9.5]
    av = [scap(c(30, *rn(q, 40)), c(46, *rn(q, 51)), 5.2) for q in range(23, 383, 45)]; f = scut(1.2, f, *fen, *av, scy(c(20), c(60), 20, None, 0), *[scy(c(30, 0, s_ * (r + 14)), c(80, 0, s_ * (r + 14)), 6, None, .5) for s_ in (1, -1)], scy(c(52), c(120), r - 9, None, 1))
    b = su(7, scy(c(102), c(140), r, r - 4, 7)); b = su(4, b, *[scy(c(100, *p), c(136, *p), 7.6, None, 1.5) for p in br], *[scap(c(138, *rn(q, 20)), c(138, *rn(q, r - 10)), 2.6) for q in range(0, 360, 40)]); fb = [scap(c(110, *rn(q, r - 3)), c(127, *rn(q, r - 3)), 3.1) for q in np.arange(5.6, 360, 11.25) if min(abs((q - w + 180) % 360 - 180) for w in (22, 112, 202, 292)) > 9.5]; b = scut(1.2, b, *fb, scy(c(90), c(131), r - 9, None, 1))
    lam = ring([(r - 10, 0)] + [(r + (1.7 if j % 2 else .6), 1.25 * j) for j in range(19)] + [(r - 10, 23.4)], 0, 72, 'x'); cap = scut(1, su(5, scy(c(141), c(163), r - 9, r - 14, 7), sb2(a[0] + 142, a[1] - 24, a[2] + 8, a[0] + 171, a[1] + 26, a[2] + 40, 5)), *[scap(c(166, *rn(q, 24)), c(166, *rn(q, 44)), 2.4) for q in range(180, 361, 18)])
    bp = X(*c(164, 34, 26)); cu = [at(torus((0, 0, 0), r - 17, 8, 'z', 64, 10), c(x), (1, 0, 0)) for x in (64, 118)]
    return {'alu_brut': [cast(f, 2.5, 15000), cast(b, 2.5, 9000)], 'acier_brut': [move(lam, *c(79.4))], 'cuivre': cu, 'plastique_noir': [cast(cap, 2.6, 5000), cyl(bp, bp + X(18, 0, 0), 9), *[cyl(c(26, 0, 0), c(30, 0, 0), 24)]], 'zinc': [cyl(c(20), c(30), 12), *[six(c(82, *p), (1, 0, 0), 9, 4) for p in br], *[cyl(c(66, *p), c(114, *p), 2.6) for p in br]], 'fil_rouge': [at(turn([(12, 0), (12.6, 8), (11, 20), (7, 24)], 1.4, 24), bp + X(6, 0, 0), (1, 0, 0))]}
# ------------------------------------------------------------------ injection
def tubes_injection(pi, i0, iv, CX, HK):
    """Faisceau de quatre tubes : montée groupée derrière la pompe, brides plastique, boucle au-dessus de chaque injecteur."""
    T_, E_ = [], []; xb = pi[0] + 232
    for i, q in enumerate(np.radians((135, 45, 315, 225))):
        a = pi + X(186, 24 * np.cos(q), 24 * np.sin(q)); e = i0(CX[i]) + iv * 124; u = [-1.5, -.5, .5, 1.5][i] * 8.4; av = i < 2; s_ = -1 if av else 1; zh = HK + 66 + (13 if i in (0, 3) else 0)
        p = [a, a + X(16, 0, 0), X(xb - 14 + u * .4, -188 - (8 if i % 2 else 0), a[2] + 14), X(xb + u, -205, a[2] + 62), X(xb + u, -208, zh - 34), X(xb + u + s_ * 24, -210, zh), X((xb + e[0]) / 2 + s_ * 14, -210, zh + 5), X(e[0] - s_ * 34, -206, zh + 12), X(e[0] - s_ * 6, e[1] - 41, e[2] + 41), e + iv * 27 + X(0, -4, 3), e + iv * 12, e]
        P_ = chemin(p, 5.); T_.append(boyau(P_, np.full(len(P_), 3.1), 10)); E_ += [six(e - iv * 3, iv, 17, 15, 1.2), cyl(e + iv * 11, e + iv * 17, 5.4, 4.2), six(a - X(3, 0, 0), (1, 0, 0), 17, 15, 1.2), cyl(a + X(11, 0, 0), a + X(17, 0, 0), 5.4, 4.2)]
    br = [box(xb - 20, -214, pi[2] + 74, xb + 20, -199, pi[2] + 88, 3), box(xb - 20, -216, HK + 26, xb + 20, -201, HK + 40, 3), box(CX[1] - 30, -217, HK + 62, CX[1] - 18, -203, HK + 92, 3), box(CX[2] + 40, -217, HK + 62, CX[2] + 52, -203, HK + 92, 3)]
    return {'bronze_tube': T_, 'zinc': E_ + [six((xb, -217, pi[2] + 81), (0, -1, 0), 10, 5), six((xb, -219, HK + 33), (0, -1, 0), 10, 5)], 'plastique_noir': br}
def injecteurs(i0, iv, CX, IX):
    g = []; n = []
    for c in CX: o = i0(c); g += [cyl(o, o + iv * 60, 7), at(turn([(12, 0), (12.6, 3), (12.6, 24), (11, 27)], 1, 28), o + iv * 56, iv), at(turn([(12.4, 0), (12.4, 6), (8.6, 14), (7, 26), (7, 30)], .8, 28), o + iv * 96, iv)]; n += [six(o + iv * 83, iv, 27, 14, 1.8), *[cyl(o + iv * 104, o + iv * 104 + X(s * 15, 0, 1.5), 2.6, None, 10) for s in (1, -1)], *[cyl(o + iv * 104 + X(s * 12.6, 0, 1.2), o + iv * 104 + X(s * 14.4, 0, 1.4), 3.4, None, 12, .4) for s in (1, -1)]]
    return {'acier_brut': g, 'zinc': n}
def retours(i0, iv, CX):
    o = lambda c, s: i0(c) + iv * 104 + X(s * 9, 0, 1); g = []
    for i in range(3): a, b = o(CX[i], 1), o(CX[i + 1], -1); g.append(boyau(chemin([a, a + X(12, 0, 2), a * .72 + b * .28 + X(0, -9, 26 + 3 * i), a * .28 + b * .72 + X(0, -6, 27), b - X(12, 0, -2), b], 4.), np.full(len(chemin([a, a + X(12, 0, 2), a * .72 + b * .28 + X(0, -9, 26 + 3 * i), a * .28 + b * .72 + X(0, -6, 27), b - X(12, 0, -2), b], 4.)), 4.1), 12, None, None, 1.8))
    b = o(CX[3], 1); g.append(cyl(b - X(2, 0, 0), b + X(12, 0, 2), 4.2, None, 12)); return {'tresse': g}
def prechauffage(CX, HK):
    """Bougies, capuchons coudés et leur petit faisceau annelé."""
    ac, cap, g = [], [], []; bus = []
    for i, c in enumerate(CX):
        p = X(c + 34, -100, HK + 48); d = X(0, -.915, .403); ac += [cyl((c + 34, -50, HK + 26), tuple(p), 5), six((c + 34, -90, HK + 43.5), d, 13, 9), cyl(p - d * 2, p + d * 10, 2.6)]
        cap += [cyl(p + d * 2, p + d * 17, 7.4, 7), at(turn([(6.4, 0), (6.4, 12), (5.4, 13), (5.4, 15), (6, 16), (6, 19), (4.6, 22)], .8, 20), p + d * 12 + X(0, 0, -2), (.93, -.1, -.34)), sphere(p + d * 13, 7.4, 16)]; e = p + d * 12 + X(18, -2, -9); bus.append(e); g.append(gaine([e, e + X(14, -3, -7), (c + 74, -121, HK + 45)], 4.2, 4., .6, 10, i)[0])
    g.append(gaine([(CX[0] + 74, -121, HK + 45), (CX[1] + 10, -123, HK + 43), (CX[1] + 74, -121, HK + 46), (CX[2] + 74, -122, HK + 44), (CX[3] + 40, -122, HK + 46), (CX[3] + 74, -128, HK + 56)], 6, 4.6, .8, 12, 7)[0]); return {'acier': ac, 'caoutchouc': cap, 'gaine': g}
# ------------------------------------------------------------------ reniflard
def separateur(sp, piq):
    """Séparateur d'huile : cuve à gradins, couvercle bombé, colliers ressorts et durites."""
    m = move(turn([(9, -74), (10.5, -72), (9.4, -66), (9.4, -48), (18, -40), (34, -31), (35.5, -28), (35.5, -20), (32.5, -18), (32, 22), (35, 24), (36, 26), (36, 38), (33, 41), (22, 49), (8, 52)], 1.6, 44), *sp); rb = [rot(box(28, -1.2, -16, 34, 1.2, 21, .6), 'z', q) for q in range(20, 380, 45)]; rb = [move(x, *sp) for x in rb]; pq = sp + X(-30, -4, 12); m2 = [cyl(sp + X(-26, -4, 12), sp + X(-52, -8, 13), 9.2), at(ring([(6, 0), (10.6, 0), (9.4, 4), (6, 4)], .5, 20), sp + X(-49, -7.6, 13), (-1, -.15, 0))]
    h1, p1, _ = durite([sp + X(-36, -5, 12), sp + X(-62, -9, 15), (piq[0] - 6, piq[1] + 30, piq[2] + 6), (piq[0], piq[1] + 14, piq[2] + 1), (piq[0], piq[1] - 6, piq[2])], 12.6, 3, (18, 18), (9, 9), graine=3); h2, p2, _ = durite([sp + X(0, 0, -52), sp + X(0, 0, -84), sp + X(10, -14, -170), sp + X(4, -20, -250), sp + X(12, -28, -320)], 12, 3, (18, 0), (9, 0), graine=4)
    return {'plastique_noir': [m, *rb, *m2], 'durite': [h1, h2], 'zinc': [collier_ressort(*p, 9, 60) for p in p1 + p2]}
