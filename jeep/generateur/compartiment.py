"""Équipement du compartiment moteur diesel : verrouillage, béquille et isolant de capot, étiquettes, faisceau du moteur."""
from organes import *
from reg import *
from surf import *
import moteur40 as M, moteur25 as V
from interieur import txt, g_, s_
from peripheriques import loc, onduleux, coude
def fiche(p, d, l=24, w=17, h=13, up=(0, 0, 1)):
    """Connecteur étanche : corps, languette, soufflet. p : face d'accouplement, d : direction de sortie du câble."""
    f = lambda m: place(m, p, d, up); return [f(box(-w / 2, -h / 2, 0, w / 2, h / 2, l, 2)), f(box(-w * .22, h / 2 - .5, 3, w * .22, h / 2 + 3, l * .8, 1)), f(box(-w / 2 - 1.2, -h / 2 - 1.2, l * .32, w / 2 + 1.2, h / 2 + 1.2, l * .46, 1)), f(ring([(3.4, l - 1), (h * .42, l - 1), (h * .42, l + 6), (3.4, l + 9)], .8, 16))]
def dessus(o, l, w, titre, lignes, fond='jaune_plaque', haut=(1, 0, 0), nor=(0, 0, 1)):
    """Étiquette collée : bandeau de titre et lignes de texte simplifiées (rédaction propre au modèle)."""
    from avant import trait
    pl = lambda g, e, dz: place(extrude(g, e, 0), X(*o) + X(*nor) * dz, nor, haut); r = rect(-l / 2, -w / 2, l / 2, w / 2, 3); ht = w * .27; dy = w / 2 - ht * .5 - 1.5
    import shapely.affinity as sa
    mis = lambda t, h, y, ep=.16: sa.translate(trait(t, h, .62, ep, .24), 0, y - (0 if trait(t, h, .62, ep, .24).bounds[1] < -h * .2 else h / 2))
    b = rect(-l / 2 + 1.5, w / 2 - ht - 1.5, l / 2 - 1.5, w / 2 - 1.5, 2); tx = mis(titre, ht * .6, dy); G = {fond: pl(r, .3, 0), 'plastique_noir': [pl(b.difference(tx), .25, .28)]}
    q = (w - ht - 5) / max(len(lignes), 1)
    for i, s in enumerate(lignes): G['plastique_noir'].append(pl(mis(s, q * .5, w / 2 - ht - 3.5 - q * (i + .5)), .25, .28))
    return G
def fusion(*G):
    o = {}
    for g in G:
        for k, v in g.items(): o.setdefault(k, []).extend(v if isinstance(v, list) else [v])
    return o
def build():
    repere(); xt = lambda y: -560 + 26 * (abs(y) / 700) ** 2; hz = lambda x, y: float(hood(np.array([[x, y]], float))[0, 2])
    # ================= isolant de capot : feutre bouclé, bords écrasés, pastilles de fixation
    yb = 560; pg = P([(-505, -yb + 40), (-470, -yb), (380, -yb - 26), (412, -yb + 20), (412, yb - 20), (380, yb + 26), (-470, yb), (-505, yb - 40)]).buffer(-14).buffer(14); clips = [(x, y) for x in (-480, -165, 195, 388) for y in (-470, 0, 470)]
    from avant import dedans
    dd = dedans(pg); vg = [([(-165, -yb + 30), (-165, yb - 30)], 26), ([(195, -yb + 30), (195, yb - 30)], 26), ([(-470, 0), (380, 0)], 26)]
    def fz(p):
        q = hood(p); d = dd(p); bord = s_(d / 20); cr = sum(g_((p[:, 0] - x) / 13) for x in (-165, 195)) + g_(p[:, 1] / 13); cp = sum(np.exp(-((p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2) / 620.) for x, y in clips)
        q[:, 2] -= 28 + 19 * bord * (1 - .75 * np.clip(cr, 0, 1)) * (1 - np.clip(cp, 0, 1)); return q
    iso = panel(fz, pg, 14, 1.5, 4, -1, vg, thick=1.6); zc = [(x, y, float(fz(np.array([[x, y]], float))[0, 2])) for x, y in clips]
    part('isolant_capot', 'Isolant phonique de capot', 'OUV', {'feutre': iso}, (-200, 0, 760), fig='IXJ-320', it=1, en='Insulation, Hood')
    bolts('isolant_capot', 8, 18, zc, (0, 0, -1), kind='clip', t=0, n="Agrafe d'isolant", key='pince à agrafes')
    # ================= serrures, gâches, crochet de sécurité, tringle
    for s, e in ((1, 'd'), (-1, 'g')):
        y = s * 418; x = xt(y) - 2; z = 1000.; fente = rect(-17, -5.5, 17, 5.5, 5); pl = rect(-34, -26, 34, 26, 7)
        part('serrure_capot_' + e, 'Serrure de capot ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'zinc': [extrude(pl.difference(fente.buffer(1.5)), 2.2, .5, 'z', (x, y, z)), box(x - 30, y - 22, z - 46, x - 27, y + 22, z - 2, 1), box(x + 27, y - 22, z - 46, x + 30, y + 22, z - 2, 1)], 'plastique_noir': [extrude(fente, 1.2, 0, 'z', (x, y, z))], 'acier': [cyl((x - 24, y - 12, z - 18), (x + 24, y - 12, z - 18), 5), box(x - 16, y - 16, z - 40, x + 16, y - 12, z - 14, 2), spring((x - 26, y + 13, z - 20), (x + 26, y + 13, z - 20), 5.5, 1.1, 9)]}, (-260, s * 40, 470), fig='SXJ-510', it=14, en='Latch, Hood')
        bolts('serrure_capot_' + e, 6, 16, [(x - 25, y + 17 * s, z + 2.2), (x + 25, y - 17 * s, z + 2.2)], (0, 0, 1), t=11, n='Serrure sur traverse', key='Torx T30')
        zh = hz(x, y) - 25; part('gache_capot_' + e, 'Gâche de capot ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'zinc': [extrude(rect(-24, -13, 24, 13, 6), 2.5, .6, 'z', (x, y, zh - 2.5)), tube([(x - 12, y, zh - 2), (x - 12, y, z - 3), (x + 12, y, z - 3), (x + 12, y, zh - 2)], 3.6, 12, 5)]}, (-200, s * 30, 700), fig='SXJ-510', it=16, en='Striker, Hood Latch')
        bolt('gache_capot_' + e, 8, 40, (x + 1 * s, y + 8, zh - 2.5), (0, 0, -1), t=11, n='Vis de gâche de capot', key=13)
    zs = hz(-556, 0) - 25; part('crochet_securite', 'Crochet de sécurité et gâche', 'OUV', {'zinc': [extrude(P([(-16, 0), (16, 0), (16, -8), (7, -14), (7, -46), (18, -50), (20, -58), (-2, -60), (-7, -50), (-7, -14), (-16, -8)]).buffer(-1.5).buffer(1.5), 3, .6, 'y', (-562, 22, zs)), extrude(rect(-26, -16, 26, 16, 6), 2.4, .6, 'z', (-562, 22, zs - 2.4)), extrude(rect(-22, -30, 22, 30, 6), 2.4, .6, 'z', (-562, 22, 1000))], 'plastique_noir': [box(-590, 16, zs - 50, -560, 30, zs - 45, 1.5)]}, (-220, 0, 720), fig='SXJ-510', it=18, en='Hook, Hood Safety Catch')
    bolts('crochet_securite', 6, 16, [(-582, 22, zs - 2.4), (-544, 22, zs - 2.4)], (0, 0, -1), t=11, n='Crochet sur capot', key=10)
    xr = -512; part('tringle_capot', 'Tringle, renvoi et ressort de serrures', 'OUV', {'zinc': [tube([(xt(400) + 6, 400, 980), (xr + 2, 372, 975), (xr, 300, 976), (xr, -300, 976), (xr + 2, -372, 975), (xt(400) + 6, -400, 980)], 2.6, 10, 18), extrude(P([(-14, -10), (14, -10), (18, 6), (0, 26), (-18, 6)]).buffer(-2).buffer(2), 2.5, .5, 'z', (xr - 6, 300, 979)), spring((xr, 250, 976), (xr, 296, 976), 5, .9, 10)], 'plastique_noir': [box(xr - 6, y - 7, 970, xr + 6, y + 7, 984, 2) for y in (-250, -90, 90, 220)]}, (-240, 0, 520), fig='SXJ-510', it=26, en='Rod, Hood Latch')
    part('cable_capot', "Câble d'ouverture de capot (RHD)", 'OUV', {'fil': [tube([(xr - 4, 318, 984), (-506, 400, 1002), (-470, 640, 1004), (-380, 662, 996), (0, 690, 1012), (380, 716, 1040), (470, 700, 1000), (500, 680, 960)], 3.6, 12, 60)], 'plastique_noir': [box(x - 6, y - 7, z - 6, x + 6, y + 7, z + 6, 2) for x, y, z in ((-400, 659, 997), (-120, 680, 1007), (200, 704, 1027))]}, (-60, 260, 480), fig='SXJ-510', it=22, en='Cable, Hood Release')
    # ================= béquille : couchée sur la traverse, tenue par son clip
    bx = lambda y: xt(y) + 20; zb = 1005.5; part('bequille_capot', 'Béquille de capot et clip', 'OUV', {'zinc': [tube([(bx(-560), -560, zb - 2), (bx(-548), -548, zb), *[(bx(y), y, zb) for y in range(-520, 201, 60)], (bx(212), 212, zb + 1), (bx(222), 222, zb + 14)], 4.2, 14, 7)], 'plastique_noir': [box(bx(150) - 8, 142, 1000, bx(150) + 8, 158, 1011, 3), ring([(4.4, 0), (10, 0), (10, 9), (4.4, 9)], 1, 20, 'z', (bx(-560), -560, 1000))]}, (-300, 0, 600), fig='SXJ-510', it=10, en='Rod, Hood Prop')
    # ================= butées réglables
    but = lambda x, y, z, h: at(turn([(9, 0), (9, 3), (5, 4), (5, h - 9), (11, h - 8), (11.5, h - 3), (8, h)], .8, 24), (x, y, z), (0, 0, 1)); part('butees_capot', 'Butées de capot réglables', 'OUV', {'caoutchouc': [but(xt(620) - 6, s * 600, 1000, hz(xt(620) - 6, 600) - 25 - 1000) for s in (1, -1)] + [at(ring([(2.5, 0), (9, 0), (8, 6), (2.5, 7)], .8, 20), (x, s * (float(seam_y(x)) - 24), float(shld_z(x)) - 11), (0, 0, 1)) for x in (-130, 400) for s in (1, -1)]}, (-240, 0, 560), fig='SXJ-510', it=11, en='Bumper, Hood')
    # ================= étiquettes
    E = [dessus((xt(300) - 20, 300, 1000.1), 120, 34, 'ATTENTION', ['VENTILATEUR EN ROTATION', 'NE PAS APPROCHER LES MAINS']), dessus((xt(300) - 20, -290, 1000.1), 116, 34, 'DIESEL', ['2.5 L TURBO', 'GAZOLE UNIQUEMENT'], 'etiquette'), dessus((-448, 588, 976.2), 88, 42, '12 V', ['ACIDE  RISQUE DE BRULURE', 'ETEINDRE LE MOTEUR', 'AVANT DEBRANCHEMENT'], 'etiquette', (0, -1, 0))]
    part('etiquettes_moteur', 'Étiquettes du compartiment moteur', 'CAR', fusion(*E), (-240, 0, 680), fig='007-130', it=26, en='Label, Fan Caution')
    # ================= faisceau du moteur
    K = lambda *p: tuple(loc(*p)); HK, CX = V.HK, V.CX; tr = [K(V.XR + 40, -170, HK + 110), K(CX[3] + 30, -128, HK + 104), K(CX[2], -126, HK + 104), K(CX[1], -126, HK + 104), K(CX[0] - 10, -128, HK + 104)]
    T = lambda *p, r=3.: tube(list(p), r, 10, 16); fl = [onduleux([(484, -330, 960), (452, -318, 990), *tr], 8, 26, 6, 1.1)]; pl = [box(q[0] - 7, q[1] - 11, q[2] - 11, q[0] + 7, q[1] + 11, q[2] + 11, 3) for q in map(lambda i: np.array(tr[i]), (1, 2, 3))]; gr = []
    def br(a, b, d, m=None, r=3.):
        """Dérivation : du faisceau à la fiche b (sortie de câble d)."""
        a, b, d = X(*a), X(*b), X(*d) / np.linalg.norm(d); fl.append(T(a, *( [X(*m)] if m is not None else []), b + d * 60, b + d * 26, r=r)); gr.extend(fiche(b, d))
    br(tr[4], K(CX[0] + V.IX - 30, -118, HK + 70), (0, -.5, 1)); br(tr[4], K(V.XF - 40, -110, HK + 104), (-.2, .3, 1)); br(tr[3], K(CX[1] + 34, -112, HK + 56), (0, -.6, 1)); br(tr[2], K(V.XF + 120, V.INJ[1], V.INJ[2] + 104), (0, .2, 1), K(CX[1] + 40, -170, HK + 90))
    part('faisceau_moteur25', 'Faisceau du moteur 2.5 TD et connecteurs', 'ELE', {'fil': fl, 'plastique_noir': pl, 'plastique_gris': gr}, (0, -200, 560), fig='008W', en='Wiring, Engine (diesel)', cfg='ETD')
