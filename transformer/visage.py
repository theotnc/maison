"""Le jeu du visage dans le dernier plan : regard, paupières en lamelles, arcades, poids de la tête sur le cou.

    python visage.py courbes.png        # courbes du jeu, pour les relire avant de calculer des images

Ordre des mouvements, comme sur un acteur : l'œil part d'abord (quelques centièmes de seconde), les paupières et l'arcade réagissent, la tête suit avec son poids, le cou et le buste traînent derrière.
Pendant que la tête bouge, l'œil reste accroché à ce qu'il regarde : il tourne en sens inverse dans son orbite.
Tout est calculé une fois à 240 pas par seconde, par des ressorts amortis : une masse de plusieurs centaines de kilos ne démarre ni ne s'arrête d'un coup.
Angles en degrés, longueurs en millimètres. Repère de la tête : avant vers -X, droite vers +Y, haut vers +Z."""
import os, sys, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, ICI + '/outils']
A = np.asarray; HZ = 240; T0, T1 = -2., 18.
COTES = ('_d', '_g'); MIR = np.diag([1., -1, 1, 1])
HAUT = A([17.2, 14.4, 11.8, 9.4]); BAS = A([11.6, 8.8, 6.4])      # rotation des lamelles, œil fermé : elles s'ouvrent en éventail autour du coin du nez
BATT = .085, .035, .19      # un battement de paupières : fermer, tenir, rouvrir (s)


# ---- le jeu. Chaque piste : valeur de départ, puis (début, durée, valeur)
def temps(V):
    """Les trois moments du gros plan : la radio joue (il se redresse, vif) ; il écoute (la tête penche, lente) ; il regarde son arme (il renonce). Un temps d'arrêt entre chaque."""
    return V + .55, V + 1.60, V + 3.02
def partition(V, T_ARME, T_VISE, T_ALLUME, T_BAISSE):
    r, e, k = temps(V)
    return dict(
        # tête, par rapport à la direction de l'autoradio : plus haut, plus à droite, penchée à droite
        el=(7., [(.8, 1.1, 5.), (T_VISE - .5, 1.1, 8.5), (r - .02, .20, 6.6), (r + .11, .56, 18.), (e + .1, 1.2, 14.), (k + .10, .95, 9.), (T_BAISSE + .55, 1.3, 9.)]),
        az=(0., [(T_VISE - .4, 1.0, -3.), (r + .10, .55, -1.), (e + .06, 1.15, -7.), (k + .12, 1.0, 3.), (T_BAISSE + .35, 1.4, 1.)]),
        inc=(0., [(T_VISE - .45, 1.1, 5.), (r + .10, .55, 1.5), (e, 1.15, -13.), (k + .10, 1.05, -6.), (T_BAISSE + .5, 1.3, -5.)]),
        # cou : il recule la tête quand la radio s'allume, puis il la laisse retomber
        recul=(0., [(T_VISE - .5, 1.1, -5.), (r + .05, .50, 11.), (e + .2, 1.2, 6.), (k + .2, 1.0, 0.), (T_BAISSE + .6, 1.4, 1.)]),
        # buste : il se redresse, puis il souffle ; les épaules tombent
        buste=(0., [(r + .02, .6, 2.8), (k - .15, 1.1, -.8), (T_BAISSE + .9, 1.2, 0.)]),
        epaules=(0., [(r + .02, .5, 1.6), (k - .20, 1.0, -2.4), (T_BAISSE + .6, 1.4, -1.2)]),
        # paupières : 0 = au repos, 1 = fermées, négatif = grand ouvertes ; arcades : hauteur côté nez et côté tempe
        haut=(.10, [(1.0, .25, .0), (T_ARME, .5, .22), (T_VISE, .5, .44), (V + .22, .14, .52), (r - .06, .11, -.26), (r + .55, .6, -.08), (e + .5, .8, .06), (k + .05, .6, .22), (T_BAISSE, .8, .14)]),
        bas=(.0, [(T_VISE, .5, .42), (V + .22, .14, .50), (r - .04, .12, -.12), (e + .1, .9, .20), (k + .1, .7, .06)]),
        nez=(0., [(T_VISE, .5, -5.), (V + .22, .16, -6.), (r - .05, .14, 5.), (e + .1, .9, 7.5), (k + .1, .8, 4.)]),
        tempe=(0., [(T_VISE, .5, 1.), (r - .05, .14, 6.), (e + .1, .9, 0.), (k + .1, .8, -2.)]))
def regards(V, T_VISE, T_BAISSE):
    """Points regardés : ('radio', décalage en mm) ou ('canon', …) ; l'œil saute de l'un à l'autre en 45 ms."""
    r, e, k = temps(V); return [(-9., 'radio', (0, 0, 0)), (.72, 'radio', (0, 0, 0)), (V + .20, 'radio', (0, 90, 20)), (r - .10, 'radio', (0, -90, 60)), (r + .46, 'radio', (0, 70, 40)), (r + .78, 'radio', (0, -60, 40)), (e + .52, 'radio', (0, 90, 30)), (e + .95, 'radio', (0, -20, 60)), (k, 'canon', (0, 0, 0)), (k + .58, 'canon', (140, -80, 80)), (T_BAISSE + .30, 'radio', (0, 0, 40)), (T_BAISSE + 1.6, 'radio', (0, 70, 0))]
def battements(V, T_BAISSE): r, e, k = temps(V); return [.70, 3.1, 4.6, e - .12, k - .04, T_BAISSE + .28, T_BAISSE + 2.0]


def _quint(u): u = np.clip(u, 0, 1); return u * u * u * (u * (6 * u - 15) + 10)
def _piste(t, p):
    v, L = p; y = np.full(len(t), float(v))
    for a, d, w in L: y += (w - v) * _quint((t - a) / d); v = w
    return y
def ressort(y, f, z):
    """Suit y avec une masse sur ressort amorti (f en Hz, z = amortissement)."""
    w = 2 * np.pi * f; h = 1 / HZ; x, v = float(y[0]), 0.; R = np.empty(len(y))
    for i, c in enumerate(y): v += h * (w * w * (c - x) - 2 * z * w * v); x += h * v; R[i] = x
    return R
def _bruit(t, graine, L): g = np.random.default_rng(graine); return sum(a * np.sin(2 * np.pi * f * g.uniform(.9, 1.1) * t + g.uniform(0, 6.28)) for f, a in L)
REGL = dict(el=(1.9, .62), az=(1.8, .62), inc=(1.5, .60), recul=(1.7, .66), buste=(1.2, .7), epaules=(1.4, .55), haut=(9., .8), bas=(8., .8), nez=(6., .6), tempe=(5.5, .6))


class Jeu:
    def __init__(s, V, T_ARME, T_VISE, T_ALLUME, T_BAISSE):
        t = s.t = np.arange(T0, T1, 1 / HZ); s.p = {k: ressort(_piste(t, p), *REGL[k]) for k, p in partition(V, T_ARME, T_VISE, T_ALLUME, T_BAISSE).items()}
        # la tête n'est jamais tout à fait immobile : l'équilibre d'une grosse masse portée par des vérins
        s.p['el'] += _bruit(t, 1, ((.23, .5), (.61, .22), (1.7, .05))); s.p['az'] += _bruit(t, 2, ((.19, .6), (.53, .25), (1.5, .05))); s.p['inc'] += _bruit(t, 3, ((.17, .45), (.47, .2))); s.p['recul'] += _bruit(t, 4, ((.22, .4),))
        b = np.zeros(len(t)); f, k, o = BATT
        for a in battements(V, T_BAISSE): u = t - a; b = np.maximum(b, np.where(u < 0, 0, np.where(u < f, _quint(u / f), np.where(u < f + k, 1, 1 - _quint((u - f - k) / o)))))
        s.p['battement'] = b; s.R = regards(V, T_VISE, T_BAISSE); g = np.random.default_rng(8); s.ph = g.uniform(0, 6.28, 6)
    def __call__(s, k, t): return float(np.interp(t, s.t, s.p[k]))
    def cible(s, t, points):
        """Point regardé à l'instant t."""
        i = max(j for j, x in enumerate(s.R) if x[0] <= t); q = lambda x: A(points[x[1]], float) + x[2]; c = q(s.R[i])
        return c if i == 0 else q(s.R[i - 1]) + (c - q(s.R[i - 1])) * float(_quint((t - s.R[i][0]) / .045))
    def yeux(s, t, tete, points, rep):
        """État du visage : (lacet, hauteur) de chaque œil dans la tête, paupières, arcades. tete : pose de l'os (mm)."""
        c = s.cible(t, points); E = {}; R = tete[:3, :3]
        for j, k in enumerate(COTES):
            o = A(rep['centre'], float) * [1, 1 - 2 * j, 1]; w = R.T @ (c - (tete @ np.r_[o, 1])[:3]); w /= np.linalg.norm(w); az, el = np.degrees(np.arctan2(w[1], -w[0])), np.degrees(np.arcsin(w[2]))
            az += .18 * np.sin(2 * np.pi * 1.9 * t + s.ph[0]) + .10 * np.sin(2 * np.pi * 4.3 * t + s.ph[1]); el += .14 * np.sin(2 * np.pi * 2.3 * t + s.ph[2]); E[k] = (doux(az, 21.), doux(el, 17.))
        b = s('battement', t); bas = np.mean([e[1] for e in E.values()]); h = s('haut', t) - .011 * bas; i = s('bas', t) + .004 * bas; return dict(oeil=E, haut=h + (1 - h) * b, bas=i + (1 - i) * b * .92, nez=s('nez', t) - 1.6 * b, tempe=s('tempe', t) - .8 * b, eclat=1 - .45 * b)
def doux(x, m): return float(m * np.tanh(x / m)) if abs(x) > .6 * m else float(x) if abs(x) <= .5 * m else float(np.interp(abs(x), [.5 * m, .6 * m], [.5 * m, m * np.tanh(.6)]) * np.sign(x))


# ---- mécanique : pièce -> déplacement dans la pose de repos (mm)
def reperes():
    """Points d'articulation dans le modèle fini, côté droit, et géométrie de chaque pièce mobile."""
    import meca, tete; g, n = dict(meca.G), {}
    if not tete.MOB: tete.construire(); [meca.G.pop(k, None) for k in ('tete', 'cou', 'minerve') if k not in g]
    f = tete.REP['agrandir']; r = {k: f(v) if k in ('centre', 'coin', 'tempe') else A(v, float) for k, v in tete.REP.items() if k != 'agrandir'}      # la tête est dessinée petite puis agrandie d'un bloc
    return r, {k: np.vstack([f(y[0]) for x in d.values() for y in x]) for k, d in tete.MOB.items()}
def _rot(axe, deg, c):
    a = A(axe, float) / np.linalg.norm(axe); w = np.radians(deg); K = A([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); M = np.eye(4); M[:3, :3] += np.sin(w) * K + (1 - np.cos(w)) * K @ K; M[:3, 3] = c - M[:3, :3] @ c; return M
def pose(rep, e):
    """{pièce_côté: matrice} pour un état du visage."""
    c, n, o = rep['coin'], rep['normale'], rep['centre']; s = -np.sign((_rot(n, 5., c) @ np.r_[rep['tempe'], 1])[2] - rep['tempe'][2]); D = {}
    for k in COTES:
        az, el = e['oeil'][k]; az = az if k == '_d' else -az; q = {'globe': _rot((0, 0, 1), -az, o) @ _rot((0, 1, 0), el, o)}
        for i, x in enumerate(HAUT): q[f'haut{i}'] = _rot(n, s * x * e['haut'], c)
        for i, x in enumerate(BAS): q[f'bas{i}'] = _rot(n, -s * x * e['bas'], c)
        l = 150.; p = rep['coin'] + [0, 0, 34.]; M = _rot((-1, 0, 0), np.degrees(np.arctan((e['tempe'] - e['nez']) / l)), p); M[2, 3] += e['nez']; q['arcade'] = M
        for a, M in q.items(): D[a + k] = M if k == '_d' else MIR @ M @ MIR
    return D


# ---- Blender : détache les pièces mobiles du maillage de la tête et les anime
def detacher(bpy, tete, rep, pts):
    """Sépare globes, paupières et arcades. Rend {pièce_côté: objet} ; origine des objets : celle de la tête."""
    import bmesh; from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    me = tete.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = (v.reshape(-1, 3) + A(tete.matrix_basis.translation)) * 1000; e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    u, r = np.unique(np.round(v * 100).astype(np.int64), axis=0, return_inverse=True); r = r.ravel(); m, c = connected_components(coo_matrix((np.ones(len(e)), (r[e[:, 0]], r[e[:, 1]])), shape=(len(u), len(u))), directed=False); c = c[r]; tot = np.bincount(c, minlength=m); part = np.full(m, -1); best = np.full(m, .55); noms = []
    for nom, p in pts.items():
        for j, k in enumerate(COTES):
            d, _ = cKDTree(p * [1, 1 - 2 * j, 1]).query(v, distance_upper_bound=.35); f = np.bincount(c, d < .35, m) / tot; g = f > best; part[g] = len(noms); best[g] = f[g]; noms.append(nom + k)
    q = part[c]; R = {}
    def garder(ob, ok):
        b = bmesh.new(); b.from_mesh(ob.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[x for x, y in zip(b.verts, ok) if not y], context='VERTS'); b.to_mesh(ob.data); b.free(); ob.data.update()
    mob = tete.copy(); mob.data = me.copy(); garder(mob, q >= 0); garder(tete, q < 0); q = q[q >= 0]
    for i, nom in enumerate(noms):
        if not (q == i).any(): print('pièce introuvable :', nom); continue
        o = mob.copy(); o.data = mob.data.copy(); o.name = nom; garder(o, q == i); R[nom] = o
        for col in bpy.data.collections:
            if tete.name in col.objects: col.objects.link(o)
    bpy.data.objects.remove(mob); print('visage :', {k: len(o.data.vertices) for k, o in R.items()}); return R


def tracer(sortie, t, blocs, bande, L=1300, H=300):
    """Planche de courbes : blocs = [(titre, {nom: valeurs})] ; bande grise = le gros plan."""
    import cv2; C = [(60, 60, 220), (60, 160, 40), (200, 90, 30), (180, 60, 180), (30, 150, 200), (90, 90, 90)]; I = np.full((H * len(blocs), L, 3), 255, np.uint8); X = lambda u: 60 + (u - t[0]) / (t[-1] - t[0]) * (L - 80)
    for k, (titre, d) in enumerate(blocs):
        v = np.concatenate([A(x, float) for x in d.values()]); lo, hi = v.min(), v.max(); hi = hi if hi > lo else lo + 1; Y = lambda u: H * k + H - 22 - (u - lo) / (hi - lo) * (H - 50); cv2.rectangle(I, (int(X(bande[0])), H * k + 4), (int(X(bande[1])), H * k + H - 18), (235, 235, 235), -1)
        for s_ in range(int(np.ceil(t[0])), int(t[-1]) + 1): cv2.line(I, (int(X(s_)), H * k + 4), (int(X(s_)), H * k + H - 18), (215, 215, 215), 1); cv2.putText(I, f'{s_}s', (int(X(s_)) - 8, H * k + H - 5), 0, .4, (90, 90, 90), 1, 16)
        for y in np.linspace(lo, hi, 5): cv2.line(I, (60, int(Y(y))), (L - 20, int(Y(y))), (225, 225, 225), 1); cv2.putText(I, f'{y:.1f}', (4, int(Y(y)) + 4), 0, .4, (90, 90, 90), 1, 16)
        for j, (n, y) in enumerate(d.items()): cv2.polylines(I, [np.stack([X(t), Y(A(y, float))], 1).round().astype(np.int32)], False, C[j % 6], 2, 16); cv2.putText(I, n, (70 + 200 * j, H * k + 16), 0, .45, C[j % 6], 1, 16)
        cv2.putText(I, titre, (L - 230, H * k + 16), 0, .45, (0, 0, 0), 1, 16)
    cv2.imwrite(sortie, I)
def angles(W): return np.stack([np.degrees(np.arcsin(-W[:, 2, 0])), np.degrees(np.arctan2(-W[:, 1, 0], W[:, 0, 0])), np.degrees(np.arcsin(W[:, 2, 1]))], 1)      # hauteur, lacet, inclinaison


if __name__ == '__main__':
    import visee as V
    a, b = V.T_VISAGE; t = np.arange(a - 2.2, b + 2.6, 1 / 24); X_ = [V.corps(x) for x in t]; P = {o: np.stack([x[0][o] for x in X_]) for o in ('tete', 'cou', 'torse')}; h, c, bu = (angles(P[o]) for o in ('tete', 'cou', 'torse')); vi = [x[2]['visage'] for x in X_]; N = ('hauteur', 'lacet', 'inclinaison'); import squelette as Q; p = (P['tete'] @ np.r_[Q.pivot('tete'), 1])[:, :3]
    tracer(sys.argv[1], t, [('tete (deg)', dict(zip(N, h.T))), ('vitesse tete (deg/s)', dict(zip(N, np.gradient(h, axis=0).T * 24))), ('cou et buste (deg)', {'cou hauteur': c[:, 0], 'cou inclin.': c[:, 2], 'buste hauteur': bu[:, 0]}), ('place de la tete (mm)', {'avant': -(p[:, 0] - p[0, 0]), 'cote': p[:, 1] - p[0, 1], 'haut': p[:, 2] - p[0, 2]}),
        ('yeux dans la tete (deg)', {'d lacet': [x['oeil']['_d'][0] for x in vi], 'd hauteur': [x['oeil']['_d'][1] for x in vi], 'g lacet': [x['oeil']['_g'][0] for x in vi]}), ('paupieres 0-1, arcades cm', {'haute': [x['haut'] for x in vi], 'basse': [x['bas'] for x in vi], 'arcade nez': [x['nez'] / 10 for x in vi], 'arcade tempe': [x['tempe'] / 10 for x in vi]})], (a, b))
