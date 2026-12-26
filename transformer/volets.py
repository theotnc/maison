"""Volets de carrure : grandes coques noires portées par des bras télescopiques, rentrées dans la voiture, déployées autour des mollets et des avant-bras. La mécanique reste visible dans l'intervalle."""
from peau import *
from organes_robot import *
import squelette as Q
def _coque(id, os_, C, c, F, coupes, fen, sur, grav, graine, lis=.55, ep=13., etages=(0, 6, 3)):
    S = Peau(C, 10, c); L, H = S.l, S.h; g = {}; f = lambda P: S.forme(P); q = lambda a, b, *k: coupe((a[0] * L / 2, a[1] * H), (b[0] * L / 2, b[1] * H), *k)
    blinde(g, S, f(F), coupes=[q(*k) for k in coupes], fen=[(t, f(P)) for t, P in fen], sur=[(f(P), e, m) for P, e, m in sur], grav=[S.ligne(P) for P in grav], lisere=('alu_robot', rect(-L, H * lis, L, H * 2)), ep=ep, etages=etages, graine=graine)
    return S, g, L, H
def nervures(g, S, L, H, us, w=.62, prof=46):
    """Raidisseurs en tôle sous la coque, avec allégements."""
    for v in us:
        for a, b in ((-w, -.04), (.04, w)): P = [S.p(L / 2 * (a + (b - a) * t), v * H, z) for t in np.linspace(0, 1, 5) for z in (-12, -12 - prof * (1 - .35 * abs(2 * t - 1)))]; ajoute(g, 'acier_robot', *[cv([P[2 * i + j] + d * S.long(0, v * H) for i in (k, k + 1) for j in (0, 1) for d in (-6, 6)], 2.5) for k in range(4)])
def construire():
    ECH.update(Q.ECHELLE); k, a, e, w = (Q.DESSIN[x] for x in ('tibia', 'pied', 'avbras', 'main'))
    ax = lambda u: k + (a - k) * u; f = lambda u: e + (w - e) * u
    # ================= mollets : coque extérieure et coque intérieure, pointe basse, corne haute contre le genou
    SEC = [(-.075, [(-46, 222), (4, 238), (56, 242), (106, 234), (150, 214)]), (.09, [(-150, 218), (-74, 288), (28, 312), (130, 286), (204, 216)]), (.25, [(-196, 226), (-96, 330), (30, 362), (156, 324), (246, 226)]), (.40, [(-190, 214), (-94, 314), (24, 344), (140, 308), (226, 212)]), (.56, [(-152, 186), (-80, 256), (12, 280), (104, 252), (176, 180)]), (.72, [(-116, 168), (-66, 208), (4, 222), (72, 208), (122, 164)])]
    for id, s, r in (('mollet_e', 1, 1.), ('mollet_i', -1, .90)):
        C = grille(k, a, [(u, [(x, s * y * (r if y > 240 else (1 + r) / 2)) for x, y in P]) for u, P in SEC])
        S, g, L, H = _coque(id, 'volet_' + id, C, k * .72 + a * .28,
            [(-.30, .05), (.30, .0), (.78, .03), (.96, .16), (1, .36), (.90, .55), (.58, .66), (.44, .80), (.10, 1), (-.16, .86), (-.42, .82), (-.80, .62), (-1, .44), (-.98, .24), (-.66, .14)],
            [((-1.1, .30), (-.10, .22)), ((-.10, .22), (1.1, .34)), ((-.14, .24), (-.06, 1.1), 26, .4), ((-1.1, .60), (-.12, .52)), ((-.02, .56), (1.1, .50))],
            [('ouies', [(-.80, .24), (-.34, .19), (-.32, .225), (-.80, .28)]), ('meca', [(.18, .33), (.58, .37), (.56, .49), (.18, .52)]), ('nid', [(-.80, .34), (-.36, .29), (-.34, .44), (-.80, .51)]), ('ouies', [(.14, .06), (.60, .07), (.66, .20), (.14, .17)]), ('fente', [(.68, .22), (.80, .235), (.80, .30), (.68, .29)]), ('trappe', [(-.02, .66), (.30, .62), (.24, .76), (.0, .80)])],
            [([(-.12, .27), (.06, .27), (.09, .44), (-.02, .50), (-.12, .44)], 9, 'blindage'), ([(-.08, .31), (.03, .31), (.04, .41), (-.08, .41)], 14, 'bronze')], [[(-.56, .60), (-.36, .76)], [(.44, .56), (.34, .72)]], 200 + s)
        nervures(g, S, L, H, (.20, .40, .58))
        for u in (.17, .43): p = ax(u) + v3(14, s * 262 * r, 0); ajoute(g, 'alu_robot', cv([p + v3(x, s * y, z) for x in (-46, 46) for y, z in ((-14, 40), (-14, -40), (34, 58), (34, -58))], 6)); ajoute(g, 'boulon', *[vis(p + v3(x, -s * 14, z), (0, -s, 0), 7) for x in (-30, 30) for z in (-24, 24)])
        piece(id, 'volet_' + id, g, 'd')
        for u, n in ((.17, 'h'), (.43, 'b')): verin(f'pousse_{id}_{n}', 'tibia', ax(u) + v3(14, s * 96, 0), 'volet_' + id, ax(u) + v3(14, s * 262 * r, 0), 25, 'd', ax_a=(1, 0, 0), course=.55, prises=0)
        # dans l'intervalle, côté tibia : gaine annelée, combiné ressort, tubes, réducteur
        g = {}; q = lambda u, x, y: ax(u) + v3(x, s * y, 0)
        annele(g, [q(.055, -40, 176), q(.12, -118, 214), q(.24, -150, 236), q(.36, -132, 226), q(.48, -84, 190), q(.55, -40, 140)], 27); annele(g, [q(.07, 20, 184), q(.14, -52, 226), q(.25, -84, 252), q(.35, -66, 240), q(.45, -30, 196)], 17, 'durite')
        ressort(g, q(.10, 96, 216), q(.36, 110, 222), 36, n=9); ressort(g, q(.38, 80, 206), q(.545, 66, 162), 28, n=7); pignon(g, q(.085, 70, 212), (0, s, 0), 74, 20, 30); chapeau(g, q(.085, 70, 226), (0, s, 0), 18); moteur(g, q(.30, 168, 196), (0, 0, 1), 38, 210); rigides(g, [q(.12, 30, 200), q(.20, 24, 238), q(.38, 24, 238), q(.50, 16, 180)], 4, 6, lat=(1, 0, 0), brides=(.3, .7)); piece('remplissage_' + id, 'tibia', g, 'd')
    # ================= avant-bras : manche en deux coques, corne au-delà du coude
    SEC = [(-.17, [(6, 176), (50, 192), (94, 196), (136, 188), (172, 166)]), (.04, [(-112, 172), (-34, 222), (58, 238), (142, 214), (200, 154)]), (.24, [(-176, 176), (-76, 260), (40, 284), (146, 250), (222, 166)]), (.48, [(-170, 160), (-74, 238), (30, 260), (128, 228), (196, 150)]), (.74, [(-132, 132), (-58, 188), (24, 204), (100, 180), (150, 120)]), (.93, [(-90, 122), (-40, 148), (14, 154), (64, 144), (102, 114)])]
    for id, s, r in (('manche_e', 1, 1.), ('manche_i', -1, .86)):
        C = grille(e, w, [(u if s > 0 else max(u, .03 if u < 0 else .10) if u < .1 else u, [(x, s * y * r) for x, y in P]) for u, P in SEC])
        FM = [(-.10, .03), (.42, .0), (.84, .06), (1, .20), (1, .46), (.84, .62), (.80, .86), (.50, .97), (.14, .90), (-.10, 1), (-.46, .93), (-.82, .80), (-.92, .60), (-1, .44), (-.96, .26), (-.62, .17)] if s > 0 else [(-.70, .06), (.40, .0), (.88, .10), (1, .30), (.86, .60), (.60, .90), (.10, .98), (-.40, .92), (-.86, .70), (-1, .34)]
        S, g, L, H = _coque(id, 'volet_' + id, C, e * .6 + w * .4, FM,
            [((-1.1, .36), (-.06, .28)), ((-.06, .28), (1.1, .40)), ((-.10, .30), (-.02, 1.1), 22, .45), ((-1.1, .66), (-.08, .59)), ((-.02, .62), (1.1, .70))],
            [('ouies', [(-.78, .23), (-.30, .205), (-.28, .27), (-.78, .32)] if s > 0 else [(-.70, .16), (-.24, .13), (-.24, .24), (-.72, .28)]), ('meca', [(.20, .42), (.66, .46), (.64, .60), (.20, .57)]), ('nid', [(-.78, .42), (-.34, .37), (-.32, .54), (-.78, .60)]), ('ouies', [(.16, .10), (.62, .12), (.70, .28), (.16, .23)]), ('trappe', [(-.60, .70), (-.24, .67), (-.24, .84), (-.56, .82)]), ('fente', [(.50, .74), (.62, .75), (.58, .87), (.47, .86)])],
            [([(-.07, .33), (.10, .33), (.12, .50), (.03, .56), (-.06, .50)], 9, 'blindage'), ([(-.03, .37), (.07, .37), (.08, .47), (-.03, .47)], 14, 'bronze')], [[(.30, .70), (.26, .86)]], 210 + s, etages=(0, 6, 0, 3))
        nervures(g, S, L, H, (.32, .62), prof=34)
        # bague de guidage : la manche tourne autour de l'avant-bras puis se verrouille
        for u in (.20, .56): p = f(u) + v3(10, s * 206 * r, 0); ajoute(g, 'alu_robot', cv([p + v3(x, s * y, z) for x in (-40, 40) for y, z in ((-12, 32), (-12, -32), (30, 46), (30, -46))], 5)); ajoute(g, 'boulon', *[vis(p + v3(x, -s * 12, z), (0, -s, 0), 6) for x in (-26, 26) for z in (-18, 18)])
        piece(id, 'volet_' + id, g, 'd')
        for u, n in ((.20, 'h'), (.56, 'b')): verin(f'pousse_{id}_{n}', 'avbras', f(u) + v3(10, s * 70, 0), 'volet_' + id, f(u) + v3(10, s * 206 * r, 0), 20, 'd', ax_a=(1, 0, 0), course=.55, prises=0)
        g = {}; q = lambda u, x, y: f(u) + v3(x, s * y * r, 0)
        annele(g, [q(.07, -70, 132), q(.14, -124, 160), q(.28, -140, 186), q(.44, -128, 180), q(.60, -92, 146), q(.70, -50, 104)], 21); ressort(g, q(.12, 120, 150), q(.40, 128, 158), 28, n=9); ressort(g, q(.44, 104, 150), q(.72, 84, 122), 22, n=8); rigides(g, [q(.10, 10, 146), q(.20, 0, 186), q(.52, 0, 182), q(.70, 0, 130)], 4, 5, lat=(1, 0, 0), brides=(.3, .7)); pignon(g, q(.05, 70, 160), (0, s, 0), 58, 16, 26); piece('remplissage_' + id, 'volet_' + id, g, 'd')
    for u in (.145, .60): g = {}; ajoute(g, 'alu_robot', place(ring([(118, -10), (118, 10), (142, 10), (148, 5), (148, -5), (142, -10)], 2, 72), f(u), (0, 0, 1))); ajoute(g, 'laiton', *[place(cyl((133, 0, 9), (133, 0, 15), 5, seg=6), f(u), (0, 0, 1)) if j == 0 else rot(place(cyl((133, 0, 9), (133, 0, 15), 5, seg=6), f(u), (0, 0, 1)), 'z', 15 * j, f(u)) for j in range(24)]); piece(f'rail_manche{int(u * 100)}', 'avbras', g, 'd')
    ECH.clear()
