"""Découpage du film « après l'orage » : sept plans montés, caméra portée au ras de la route mouillée.

    python rendu/plans.py [travail/trames/ras.pkl] [travail/trames/ras.json] [travail/trames/orage.json]

Reprend les mouvements calculés par ras_du_sol.py et n'écrit que la prise de vue : place, visée, champ, mise au point, coupes, gouttes qui tombent de la carrosserie.
Repère de Blender en mètres : la voiture regarde vers -X, sa droite est vers +Y ; soleil à -17 degrés de l'axe +X, derrière le sujet."""
import json, os, pickle, sys, numpy as np
from scipy.interpolate import PchipInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from soleil import teinte_soleil
NIVEAU = float(os.environ.get('NIVEAU', .17))      # lumière du ciel par rapport à la photo : l'averse assombrit tout, les phares, les lampadaires et les yeux ressortent
AZ = float(os.environ.get('AZ', -82.))      # soleil : -6 = presque dans l'axe du pont, derrière le sujet ; -82 = hors champ à droite, le sujet est éclairé de côté devant l'orage
HAUT, CLE = float(os.environ.get('HAUT', 5)), 62.      # hauteur (degrés) et force de la lumière principale, tournée de 32 degrés vers la caméra par rapport au soleil de la photo
SURCADRE = float(os.environ.get('SURCADRE', 1.46))      # l'image est calculée plus large que le résultat : la courbure de l'objectif (etalonnage.optique) va chercher ses bords là
A = np.asarray; IPS = 24; P3 = A([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # Blender -> three.js
# plan : première image, part de l'avance de la voiture suivie par la visée, tremblé de la main, clefs (instant 0..1, œil, visée, champ vertical, mise au point, ouverture)
PLANS = [
    (0, 1., .5, [(0, (-10., .62, .20), (.2, -.02, 1.12), 8.2, 0, 2.8), (1, (-10., .60, .20), (.2, -.02, 1.0), 8.2, 0, 2.8)]),      # téléobjectif : les phares sortent de la brume
    (48, 1., 1., [(0, (-2.75, -1.75, .13), (.6, .05, .75), 38, 6., 4), (.45, (-2.6, -1.62, .13), (.15, .05, .80), 44, 1.9, 4), (1, (-2.35, -1.45, .14), (.35, .05, .95), 47, 1.8, 4)]),      # freinage devant l'objectif
    (126, 0., 1., [(0, (-1.75, 2.75, .13), (.75, .55, 1.0), 46, 2.6, 4), (.55, (-1.62, 2.55, .12), (.45, .75, .80), 47, 2.2, 4), (.72, (-1.55, 2.45, .11), (.35, .85, .70), 47, 1.35, 3.5), (1, (-1.50, 2.38, .11), (.40, .80, .85), 48, 1.35, 3.5)]),      # la main frappe la route
    (207, 0., 1., [(0, (5.35, -2.75, .22), (.95, .0, 1.30), 40, 4.6, 4), (.5, (5.25, -2.6, .20), (.85, .02, 2.05), 50, 4.3, 4), (1, (5.0, -2.45, .20), (.75, .03, 2.50), 55, 4.1, 4)]),      # vu de derrière, au ras du sol : il s'arrache de la route face au ciel ; à l'opposé du plan d'avant
    (288, 0., .45, [(0, (-15.0, 3.3, .34), (.1, .0, 2.05), 21.5, 14.9, 2.8), (.5, (-14.6, 3.2, .34), (.08, .0, 2.35), 22.6, 14.5, 2.8), (1, (-14.2, 3.1, .34), (.05, .0, 2.62), 24.2, 14.1, 2.8)]),      # longue focale : la ville s'écrase derrière lui, tout le corps se redresse à contre-jour
    (352, 0., 1.2, [(0, (-2.30, -2.20, .10), (.25, -.35, 1.70), 66, 2.8, 4), (.50, (-1.70, -1.95, .10), (.10, -.80, .72), 58, 1.9, 4), (.64, (-1.68, -1.92, .10), (.10, -.78, .80), 58, 1.8, 4), (1, (-1.85, -1.75, .11), (.10, -.35, 2.30), 70, 2.5, 4)]),      # l'autre pied s'abat à côté de l'objectif, puis on lève les yeux
    (424, 0., .6, [(0, (-10.6, 1.05, .20), (0, -.04, 2.62), 38.5, 10.3, 2.8), (.55, (-9.4, .98, .19), (0, -.04, 2.70), 41, 9.2, 2.8), (1, (-7.3, .82, .18), (0, -.04, 2.92), 48, 7.1, 2.8)])]      # de la tête aux pieds dans l'axe de l'avenue, le soleil entre les jambes


def principal(pkl, js, sortie):
    P, os_, E, N = pickle.load(open(pkl, 'rb')); J = json.load(open(js)); T = J[0]['_']; J = J[1:]; n = len(J); g = np.random.default_rng(5); av = A([e['avance'] for e in J]); masse = dict(main=.55, pied=1., genou=.5); t = np.arange(n) / IPS; debut = [p[0] for p in PLANS] + [n]
    bruit = lambda k, f: sum(a * np.sin(2 * np.pi * f * m * t + p) for a, m, p in zip((.55, .3, .15), (1., 2.3, 5.1), np.random.default_rng(k).uniform(0, 6.28, 3)))
    B = [bruit(k, .42) for k in range(5)]
    for k, (i0, suivi, main, C) in enumerate(PLANS):
        i1 = debut[k + 1]; u = np.linspace(0, 1, i1 - i0); f = lambda j: PchipInterpolator([c[0] for c in C], [c[j] for c in C], axis=0)(u * u * (3 - 2 * u) * .5 + u * .5); o, v, ch, mp, ou = f(1), f(2), f(3), f(4), f(5)
        for q, i in enumerate(range(i0, i1)):
            e = J[i]; vis = v[q] + [av[i] * suivi, 0, 0]; oe = o[q].copy(); a = ch[q] * .0075 * main; s = np.zeros(3)
            for ap in T['appuis']:
                w = (i - ap['i']) / IPS
                if 0 <= w < 1.2: m = masse[ap['bout'][:-2]] * min(1.6, .5 + abs(ap['v'])) * min(1.5, 2.4 / max(1., np.linalg.norm(A(ap['p']) - oe))) * np.exp(-w * 7); s += m * A([np.sin(2 * np.pi * 8.3 * w) * .009, np.sin(2 * np.pi * 6.3 * w + .7) * .42, np.sin(2 * np.pi * 7.1 * w + 2.) * .35])
            if k < 2: r = np.exp(-max(av[i] + 1., 0) / 7.) * min(1, e['v'] / 5.) * (k == 1); s += r * A([0, .10 * np.sin(2 * np.pi * 9.7 * t[i]), .08 * np.sin(2 * np.pi * 8.1 * t[i])])      # la voiture fait vibrer le sol en arrivant
            oe += [B[0][i] * .006 * main, B[1][i] * .006 * main, B[2][i] * .004 * main + s[0]]; d = vis - oe; L = np.linalg.norm(d); d /= L; dr = np.cross(d, [0, 0, 1.]); dr /= np.linalg.norm(dr); h = np.cross(dr, d); vis = oe + L * (d + np.tan(np.radians(B[3][i] * a + s[1])) * h + np.tan(np.radians(B[4][i] * a)) * dr)
            e['cam'] = dict(p=(P3 @ oe).tolist(), c=(P3 @ vis).tolist(), f=float(np.degrees(2 * np.arctan(SURCADRE * np.tan(np.radians(ch[q]) / 2)))), r=float(B[2][i] * .35 * main + s[2])); e['optique'] = float(np.clip(ch[q] / 44, .5, 1.)); e['mise'] = float(mp[q] if mp[q] > 0 else np.linalg.norm(A([av[i] - .7, 0, .9]) - oe)); e['ouv'] = float(ou[q]); e['plan'] = k; al_ = np.clip((e['t'] - .895) / .03, 0, 1); e['phares'] = float(max(e['phares'], 2.4 * al_ * (1 if not .902 < e['t'] < .912 else .2))); e['brume'] = .30 if k == 0 else .46; e['expo'] = float(np.interp(i, (0, 47), (.98, .62))) if k == 0 else float(np.interp(i, (48, 80), (1.32, 1.))) if k == 1 else (0, 0, 1.05, .82, 1.33, 1.1, 1.55)[k]; e['sat'] = .85 if k == 0 else 1.; e['froid'] = (.8, 0., 0., 0., .45, 0., .3)[k]      # même luminosité d'un plan à l'autre (moyenne 55 à 70 sur 255) ; les plans noyés dans la brume sont ramenés au bleu des autres
    # ---- eau de pluie qui dégouline des tôles quand elles bougent : gouttes lâchées par les points bas des pièces
    G = []; noms = [x for x in P if not os_[x].startswith(('ph', 'main', 'roue'))]
    for i in range(T['n0'], min(n - 1, T['n0'] + T['nt'] + 20)):
        for _ in range(g.poisson(5.)):
            x = noms[int(g.integers(len(noms)))]; a, b = N[i + 1][x], N[i + 2][x]; j = int(np.argmin(a[:, 2] + g.normal(0, .05, len(a)))) if g.random() < .7 else int(g.integers(len(a))); w = (b[j] - a[j]) * IPS
            if a[j, 2] > .5: G.append([round(i / IPS + g.random() / IPS, 4), *a[j].round(3).tolist(), *(w * .8 + g.normal(0, .12, 3)).round(3).tolist()])
    json.dump([dict(_=dict(T, coupes=debut[1:-1], gouttes=G, niveau=NIVEAU, az=AZ, surcadre=SURCADRE, cle=dict(az=AZ + float(np.copysign(32, AZ)), haut=HAUT, energie=CLE * NIVEAU * 1.5, couleur=teinte_soleil(HAUT))))] + J, open(sortie, 'w')); print(n, 'images,', len(PLANS), 'plans, coupes', debut[1:-1], ',', len(G), 'gouttes')


if __name__ == '__main__': D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'travail', 'trames'); a = sys.argv[1:]; a += [D + '/ras.pkl', D + '/ras.json', D + '/orage.json'][len(a):]; principal(*a[:3])
