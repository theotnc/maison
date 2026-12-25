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
    yb = 560; pg = P([(-376, -yb + 40), (-341, -yb), (380, -yb - 26), (412, -yb + 20), (412, yb - 20), (380, yb + 26), (-341, yb), (-376, yb - 40)]).buffer(-14).buffer(14); clips = [(x, y) for x in (-346, -165, 195, 388) for y in (-470, 0, 470)]
    from avant import dedans
    dd = dedans(pg); vg = [([(-165, -yb + 30), (-165, yb - 30)], 26), ([(195, -yb + 30), (195, yb - 30)], 26), ([(-341, 0), (380, 0)], 26)]
    def fz(p):
        q = hood(p); d = dd(p); bord = s_(d / 20); cr = sum(g_((p[:, 0] - x) / 13) for x in (-165, 195)) + g_(p[:, 1] / 13); cp = sum(np.exp(-((p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2) / 620.) for x, y in clips)
        q[:, 2] -= 22 + 19 * bord * (1 - .75 * np.clip(cr, 0, 1)) * (1 - np.clip(cp, 0, 1)); return q
    iso = panel(fz, pg, 14, 1.5, 4, -1, vg, thick=1.6); zc = [(x, y, float(fz(np.array([[x, y]], float))[0, 2])) for x, y in clips]
    part('isolant_capot', 'Isolant phonique de capot', 'OUV', {'feutre': iso}, (-200, 0, 760), fig='IXJ-320', it=1, en='Insulation, Hood')
    bolts('isolant_capot', 8, 18, zc, (0, 0, -1), kind='clip', n="Agrafe d'isolant", key='pince à agrafes')
    # ================= serrures, gâches, crochet de sécurité, tringle
    for s, e in ((1, 'd'), (-1, 'g')):
        y = s * 700; x = -486.; z = 1004.
        zh = hz(x, y) - 20; part('gache_capot_' + e, 'Gâche de capot ' + ('droite' if s > 0 else 'gauche'), 'OUV', {'zinc': [extrude(rect(-24, -13, 24, 13, 6), 2.5, .6, 'z', (x, y, zh - 2.5)), tube([(x - 12, y, zh - 2), (x - 12, y, z - 3), (x + 12, y, z - 3), (x + 12, y, zh - 2)], 3.6, 12, 5)]}, (-200, s * 30, 700), fig='SXJ-510', it=16, en='Striker, Hood Latch')
        bolt('gache_capot_' + e, 8, 14, (x + 1 * s, y + 8, zh - 2.5), (0, 0, -1), t=11, n='Vis de gâche de capot', key=13)
    xr = -512; part('tringle_capot', 'Tringle, renvoi et ressort de serrures', 'OUV', {'zinc': [tube([(-444, 672, 968), (-452, 640, 962), (xr + 6, 560, 972), (xr, 300, 976), (xr, -300, 976), (xr + 6, -560, 972), (-452, -640, 962), (-444, -672, 968)], 2.6, 10, 18), extrude(P([(-14, -10), (14, -10), (18, 6), (0, 26), (-18, 6)]).buffer(-2).buffer(2), 2.5, .5, 'z', (xr - 6, 300, 979)), spring((xr, 250, 976), (xr, 296, 976), 5, .9, 10)], 'plastique_noir': [box(xr - 6, y - 7, 970, xr + 6, y + 7, 984, 2) for y in (-250, -90, 90, 220)]}, (-240, 0, 520), fig='SXJ-510', it=26, en='Rod, Hood Latch')
    part('cable_capot', "Câble d'ouverture de capot (RHD)", 'OUV', {'fil': [tube([(-430, 670, 960), (-404, 662, 966), (-370, 676, 984), (-300, 700, 992), (0, 706, 1012), (380, 712, 1030), (470, 700, 1000), (500, 680, 960)], 3.6, 12, 60)], 'plastique_noir': [box(x - 6, y - 7, z - 6, x + 6, y + 7, z + 6, 2) for x, y, z in ((-280, 701, 993), (-60, 705, 1009), (220, 709, 1023))]}, (-60, 260, 480), fig='SXJ-510', it=22, en='Cable, Hood Release')
    # ================= butées réglables
    but = lambda x, y, z, h: at(turn([(9, 0), (9, 3), (5, 4), (5, h - 9), (11, h - 8), (11.5, h - 3), (8, h)], .8, 24), (x, y, z), (0, 0, 1)); part('butees_capot', 'Butées de capot réglables', 'OUV', {'caoutchouc': [but(xt(620) - 6, s * 600, 1000, hz(xt(620) - 6, 600) - 20 - 1000) for s in (1, -1)] + [at(ring([(2.5, 0), (9, 0), (8, 6), (2.5, 7)], .8, 20), (x, s * (float(seam_y(x)) - 24), float(shld_z(x)) - 11), (0, 0, 1)) for x in (-130, 400) for s in (1, -1)]}, (-240, 0, 560), fig='SXJ-510', it=11, en='Bumper, Hood')
    # ================= étiquettes

    # ================= faisceau du moteur
    K = lambda *p: tuple(loc(*p)); HK, CX = V.HK, V.CX; tr = [K(V.XR + 40, -170, HK + 110), K(CX[3] + 30, -128, HK + 104), K(CX[2], -126, HK + 104), K(CX[1], -126, HK + 104), K(CX[0] - 10, -128, HK + 104)]
    T = lambda *p, r=3.: tube(list(p), r, 10, 16); fl = [onduleux([(484, -330, 960), (452, -318, 990), *tr], 8, 26, 6, 1.1)]; pl = [box(q[0] - 7, q[1] - 11, q[2] - 11, q[0] + 7, q[1] + 11, q[2] + 11, 3) for q in map(lambda i: np.array(tr[i]), (1, 2, 3))]; gr = []
    def br(a, b, d, m=None, r=3.):
        """Dérivation : du faisceau à la fiche b (sortie de câble d)."""
        a, b, d = X(*a), X(*b), X(*d) / np.linalg.norm(d); fl.append(T(a, *( [X(*m)] if m is not None else []), b + d * 60, b + d * 26, r=r)); gr.extend(fiche(b, d))
    br(tr[4], K(CX[0] + V.IX - 30, -118, HK + 70), (0, -.5, 1)); br(tr[4], K(V.XF - 40, -110, HK + 104), (-.2, .3, 1)); br(tr[3], K(CX[1] + 34, -112, HK + 56), (0, -.6, 1)); br(tr[2], K(V.XF + 120, V.INJ[1], V.INJ[2] + 104), (0, .2, 1), K(CX[1] + 40, -170, HK + 90))
    part('faisceau_moteur25', 'Faisceau du moteur 2.5 TD et connecteurs', 'ELE', {'fil': fl, 'plastique_noir': pl, 'plastique_gris': gr}, (0, -200, 560), fig='008W', en='Wiring, Engine (diesel)', cfg='ETD')
