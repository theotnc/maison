"""Découpage du film : sept plans à 24 images par seconde. trames() rend les matrices, la caméra, la lumière et la fumée de chaque image."""
import numpy as np
import animation as an
from animation import cles, bruit, choc, IPS, lisse, rampe
A = np.asarray; TOUR = 1.5708; CIEL, BAS, EXPO = 1.25, 1.6, 1.7; REGL = {'tour': dict(expo=2.3)}
TOILES = [[140, 36, 80, 44, 5.6, '#fff1e0'], [226, 14, 40, 56, 5.0, '#dbe7ff'], [20, 50, 60, 30, 3.0, '#ffffff'], [182, 6, 50, 14, 4.0, '#fff6ea']]
def cam(p, c, f, mouv=.0, t=0., s=1., roulis=0.):
    """Caméra d'épaule : petit bruit de position et de visée."""
    p, c = A(p, float), A(c, float); n = lambda k: bruit(t, .55, k + s * 3.7) * mouv; return dict(p=[p[0] + n(1) * .02, p[1] + n(2) * .015, p[2] + n(3) * .02], c=[c[0] + n(4) * .03, c[1] + n(5) * .03, c[2] + n(6) * .03], f=float(f), r=float(roulis + n(7) * .25))
def secousse(c, t, chocs, k=1.):
    for t0, a, d in chocs: h = choc(t, t0 + .02, a, 5.5, .22) * k / max(d, 1.); c['p'][1] += h * .001; c['c'][1] += h * .0025; c['r'] += h * .012 * (1 if int(t0 * 10) % 2 else -1)
    return c
# ---- plans : fonction (t) -> dict(W, V, loc, tr, cam, + options)
def p_arrivee(t):
    V, loc, i = an.voiture(t); x, y = i['p'][0] / 1000, -i['p'][1] / 1000; r = lambda q: an.voiture(max(q, 0))[2]['p'] / 1000; q = r(t - .10); vise = [cles(t, [(0, q[0] + .3), (2.6, q[0] + .5), (3.2, .9), (5, .9)]) if t > 2.6 else q[0] + .4, .72, -q[1] * .9 + .05]
    W, _ = an.corps(0.); c = cam((-5.3 + .07 * t, .40, 2.9), vise, cles(t, [(0, 8.5), (1.2, 11.5), (2.0, 19), (3.0, 32), (4, 33)]), .5, t, 1); c = secousse(c, t, [(3.0, 9, 1.)]); return dict(W=W, V=V, loc=loc, tr=lambda g: 0., cam=c, foyer=float(np.hypot(x + 5.3, y - 2.9)), ouv=.006, phares=.55, fumee=('pneus', t))
def _transfo(tau):
    W, _ = an.corps(tau); V, loc, _ = an.voiture(9.); B = an.mat(None, (0, 0, cles(tau, [(0, 0.), (.22, -42.), (.42, 95.), (.8, 150.), (2, 160.)]))) @ an.autour(an.ry(cles(tau, [(0, 0.), (.22, .5), (.55, 5.5), (1., 8.), (2, 8.)])), (2576, 0, 354)); fr = 1.4 * np.sin(tau * 75) * np.exp(-((tau - .12) / .12) ** 2); loc = {k: (v if k != '*' else an.mat(None, (0, 0, fr * 3)) @ v) for k, v in loc.items()}; return W, V @ B if tau > 0 else V, loc
def p_verrous(t):
    tau = .70 * max(t / 1.55, 0) ** 1.7; W, V, loc = _transfo(tau); c = cam((-2.15 - .05 * t, .98 + .05 * t, 2.32), (-.32, .80 + .06 * t, .78), 27, .5, t, 2); return dict(W=W, V=V, loc=loc, tr=an.avance(max(tau, 0)), cam=c, foyer=2.35, ouv=.016, phares=.55 * float(1 - rampe(t, .72, .98)) * (.35 if .74 < t < .79 else 1.))
def p_transfo(t):
    tau = t * .87 + .55; W, V, loc = _transfo(tau); az = np.radians(cles(t, [(0, 141.), (4.4, 158.)])); R = cles(t, [(0, 6.3), (2.0, 6.3), (3.4, 6.9), (4.5, 7.1)]); p = (1.2 + R * np.cos(az), cles(t, [(0, .62), (4.5, .55)]), R * np.sin(az)); y = cles(t, [(0, 1.02), (1.5, 1.20), (2.2, 1.65), (3.0, 2.32), (3.7, 2.44), (4.5, 2.40)])
    c = cam(p, (cles(t, [(0, 1.0), (4.5, 1.2)]), y, 0.0), cles(t, [(0, 36), (1.6, 39), (2.9, 47), (4.5, 48)]), .8, t, 3); c = secousse(c, tau, [(a, b, 1.) for a, b, _ in an.CHOCS_T if a > .7]); return dict(W=W, V=V, loc=loc, tr=an.avance(tau), cam=c, foyer=R * .97, ouv=.002, fumee=('transfo', tau))
def p_main(t):
    W, P = an.debout(1300., 0., 0., (6., 14.)); from animation import doigts, bras_ik; import squelette as Q
    f = lambda i: cles(t - .045 * i, [(0, .72), (.30, .60), (.62, .0), (.86, -.05), (1.02, .0), (1.30, .95), (1.38, 1.02), (1.50, .98), (3, .98)]); doigts(P, '_d', [f(i) for i in range(4)], 1., cles(t, [(0, .6), (.55, -.1), (1.05, .0), (1.36, 1.05), (1.5, 1.), (3, 1.)])); tr = cles(t, [(0, 0.), (1.25, 14.), (1.45, 0.), (3, 0)])
    R = an.rz(-68) @ an.rx(8) @ an.ry(cles(t, [(0, 128.), (1.0, 140.), (3, 146.)])) ; bras_ik(W, P, '_d', A([120. + tr, 640., 3330. - tr + choc(t, 1.36, 9, 7., .2)]), R, (.75, .9, -.5)); c = cam((-1.62, 3.80, -.98 + .03 * t), (.02, 3.66, -.60), 34, .5, t, 4); return dict(W=W, V=np.eye(4), loc=None, tr=None, cam=c, foyer=1.62, ouv=.020, chocs=[1.36])
def p_tete(t):
    b = cles(t, [(0, -30.), (.45, -30.), (1.15, 5.), (1.45, 1.), (3, 1.)]); l = cles(t, [(0, 16.), (.5, 16.), (1.2, 2.), (1.65, -20.), (2.05, -24.), (3, -24.)]); e = cles(t, [(0, 0.), (3, 1.)]); W, _ = an.debout(1300., np.sin(t * 1.6), -3, (b, l)); y = 0. if t < .52 else min(1., .35 + .65 * lisse(rampe(t, .74, .95))) * (0. if .60 < t < .66 or .70 < t < .73 else 1.)
    c = cam((-1.02 - .02 * t, 4.02 + .02 * t, 1.34 - .05 * t), (1.12, 4.31 + .02 * e, .0), 19, .5, t, 5); return dict(W=W, V=np.eye(4), loc=None, tr=None, cam=c, foyer=2.42, ouv=.020, yeux=y)
MN, MT0 = 5, .25
def p_marche(t):
    W, _ = an.marche(t, 5200., 0., MN, MT0, -2.); x = W['bassin'][0, 3] / 1000; ch = [(MT0 + k * an.PAS_T, 42, max(1.2, 1.2 + abs(5.2 - (k - .5) * 1.56 + 7.2) * .22)) for k in range(1, MN + 1)]; c = cam((cles(t, [(0, -4.4), (6, -6.6)]), .38, 2.15), (cles(t, [(0, 3.2), (6, -1.4)]), cles(t, [(0, 2.05), (3, 2.15), (6, 2.55)]), cles(t, [(0, .2), (6, .0)])), cles(t, [(0, 30), (6, 47)]), 1., t, 6); c = secousse(c, t, ch); return dict(W=W, V=np.eye(4), loc=None, tr=None, cam=c, foyer=float(x + 4.6), ouv=.002, fumee=('marche', t))
def p_pose(t):
    r = cles(t, [(0, 0.), (1.2, 0.), (2.2, 1.), (5, 1.)]); W, P = an.debout(1300., np.sin(t * 1.5), 10 - 12 * r, (-3 - 13 * r, 22 - 30 * r), .4); a = np.radians(cles(t, [(0, 196.), (5, 170.)])); R = cles(t, [(0, 5.3), (5, 4.7)]); c = cam((1.2 + R * np.cos(a), .28 + .03 * t, R * np.sin(a)), (1.25, 2.28, 0.), 54, .6, t, 7); return dict(W=W, V=np.eye(4), loc=None, tr=None, cam=c, foyer=R, ouv=.002, phares=float(lisse(rampe(t, 1.5, 1.7))))
def p_tour(t):
    """Hors film : le robot sur un plateau tournant, lumière et caméra fixes en azimut, des pieds à la tête."""
    k = float(lisse(rampe(t, -.8, 11.2)) * .35 + rampe(t, 0, 11) * .65); W, _ = an.debout(1300., np.sin(t * 1.1), 2., (4 - 4 * k, 0), .3); B = an.mat(None, (0, 0, 62)) @ an.autour(an.rz(-22 + 360 * k), (1300, 0, 0)); W = {o: B @ M for o, M in W.items()}; a = np.radians(cles(t, [(0, 168.), (11, 180.)]))
    R = cles(t, [(0, 3.7), (3, 3.9), (6, 3.9), (8.3, 4.0), (11, 3.0)]); y = cles(t, [(0, .70), (2.6, 1.30), (5.6, 2.45), (8.4, 3.45), (11, 4.02)]); c = cam((1.3 + R * np.cos(a), y + .12 + .10 * k, R * np.sin(a)), (1.3, y, 0.), 38, .10, t, 8); return dict(W=W, V=np.eye(4), loc=None, tr=None, cam=c, foyer=R - .55, ouv=.006, plateau=float(-22 + 360 * k))
PLANS = [('arrivee', p_arrivee, 3.9), ('verrous', p_verrous, 1.55), ('transfo', p_transfo, 4.5), ('main', p_main, 1.75), ('tete', p_tete, 2.5), ('marche', p_marche, 5.3), ('pose', p_pose, 4.4)]
def images(): return [(n, f, k / IPS) for n, f, d in PLANS for k in range(int(round(d * IPS)))]
HORS = [('tour', p_tour, 11.)]
def plan(nom): return next(p for p in PLANS + HORS if p[0] == nom)
# ---- poussière et fumée : bouffées (x, y, z, rayon, densité, angle, graine, blancheur) dans le repère de l'écran, en mètres
def _bouffees(ev, t, vent=(.25, 0, -.12)):
    out = []
    for t0, x, z, n, force, r1, vie, dens, h0, up, blanc, g in ev:
        u = t - t0
        if not 0 < u < vie: continue
        R = np.random.default_rng(g); a = R.uniform(0, 2 * np.pi, n) if up >= 0 else R.normal(0, .3, n); v = force * R.uniform(.45, 1., n); k = 2.6; d = v * (1 - np.exp(-k * u)) / k; q = u / vie; r = r1 * R.uniform(.7, 1.2, n) * (.22 + .78 * (1 - np.exp(-3.2 * q)))
        hh = h0 + abs(up) * R.uniform(.4, 1., n) * (1 - np.exp(-1.6 * u)) / 1.6; al = dens * R.uniform(.6, 1., n) * min(1., u / .05) * (1 - q) ** 1.7
        out += [[x + np.cos(a[i]) * d[i] + vent[0] * u, max(hh[i], r[i] * .30), z + np.sin(a[i]) * d[i] + vent[2] * u, r[i], al[i], a[i] * 3 + u * R.uniform(-.4, .4), R.uniform(0, 100), blanc] for i in range(n)]
    return out
def _pneus():
    ev = []
    for i, t in enumerate(np.arange(an.TF + .05, an.TS - .05, 1 / 40)):
        V, _, d = an.voiture(t); k = min(1., d['v'] / 6000)
        for j, y in enumerate((739, -739)): p = V @ [2560, y, 0, 1]; ev.append((t, p[0] / 1000, -p[1] / 1000, 2, .9 * k, .95, 1.9, .20 * k + .03, .12, .45, 1., 900 + 2 * i + j))
    return ev
_EV = {}
def fumee(quoi, t):
    if quoi not in _EV:
        if quoi == 'pneus': e = _pneus()
        elif quoi == 'transfo': e = [(a, x, z, n, f, r, 1.7, d, .05, .22, 0., 40 + i) for i, (a, x, z, n, f, r, d) in enumerate(((.83, .24, -1.12, 34, 1.9, .55, .13), (.99, .33, 1.12, 32, 1.9, .52, .12), (1.10, 1.26, -.55, 60, 3.2, .85, .17), (1.42, 1.46, .55, 58, 3.1, .82, .16)))] + [(3.42, 1.95, z, 16, .5, .5, 1.1, .12, 3.7, .7, 1., 70 + int(z > 0)) for z in (-.6, .6)]
        else: e = [(MT0 + k * an.PAS_T + .02, 5.2 + .06 - ((k - .5) if k < MN else MN - 1) * 1.56, -(.43 if k % 2 else -.43), 64, 3.2, .85, 1.9, .16, .04, .26, 0., 100 + k) for k in range(1, MN + 1)]
        _EV[quoi] = e
    return _bouffees(_EV[quoi], t)
def trames(nom, avec_sec=True):
    """Toutes les images d'un plan, plus une image d'élan avant et après pour les ressorts et le flou."""
    _, f, d = plan(nom); n = int(round(d * IPS)); T = [(k - 1) / IPS for k in range(n + 1)]; E = [f(max(t, 0.) if nom != 'arrivee' else t) for t in T]; tr = lambda k, g: 1. if E[k]['tr'] is None else E[k]['tr'](g)
    S = an.secondaire([e['W'] for e in E], 1 / IPS, tr) if avec_sec and nom not in ('arrivee',) else [None] * len(E); return [dict(e, nom=nom, t=t, fum=fumee(*e['fumee']) if e.get('fumee') else [], a=an.R0.evaluer(e['W'], e['tr'], e['V'], e['loc'], s)) for e, t, s in zip(E, T, S)]
def ecrire(nom, dossier):
    """Écrit nom.bin (float32, image x groupes x 26, la première image sert au flou) et nom.json (caméras, lumière, fumée)."""
    import json; E = trames(nom); np.stack([e['a'] for e in E]).astype(np.float32).tofile(f'{dossier}/{nom}.bin'); ok = lambda v: [[round(float(x), 4) for x in l] for l in v]
    json.dump([dict(cam=e['cam'], foyer=e.get('foyer', 6.), ouv=e.get('ouv', 0.), yeux=e.get('yeux', 1. if e['tr'] is None else 0.), phares=e.get('phares', 0.), plateau=e.get('plateau'), fum=ok(e['fum']), centre=[float((e['W']['bassin'][0, 3] if e['tr'] is None else 1300.) / 1000), 0.] if nom != 'arrivee' else [float((e['V'] @ [1290, 0, 0, 1])[0] / 1000), float(-(e['V'] @ [1290, 0, 0, 1])[1] / 1000)]) for e in E], open(f'{dossier}/{nom}.json', 'w')); return len(E) - 1
