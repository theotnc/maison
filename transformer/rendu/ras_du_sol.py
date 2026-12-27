"""Film « ras du sol » : la voiture arrive sur la route, freine devant la caméra posée par terre, se transforme, et le robot la domine.

    python rendu/ras_du_sol.py [travail/mv] [travail/trames/ras.json] [--camera]        puis exporter_robot_blend.py … --film=travail/trames/ras.json

Tout est en mètres dans le repère de la voiture (X vers l'arrière, Y à droite, Z en haut). Chaque image donne : t (0 à 1 et plus, voir transfo.corps),
racine (mouvement de toute la voiture), avance et roue (déplacement et angle des roues), tete (inclinaison du regard), cam (position, visée, champ, roulis) et poussière."""
import json, os, pickle, sys, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI + '/..', ICI + '/../outils']
import animation as an, transfo as X, mecanisme as M_, squelette as Q
A = np.asarray; IPS = 24; P3 = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]]); L = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); RP = an.RP
V0, FREIN, S_FREIN, SOUFFLE, FIN = 15.5, 6.6, 1.15, .55, 4.2      # vitesse (m/s), freinage (m/s²), début du freinage, attente à l'arrêt, temps une fois debout (s)


def arrivee():
    """Position, assiette et angle des roues pendant l'arrivée : freinage progressif, la caisse plonge puis se rassied sur ses ressorts."""
    dt = 1 / 960; s = v = 0.; v = V0; th = w = 0.; h = []; x = 0.; w0 = 2 * np.pi * 1.35; z = 2 * .26 * w0; t = 0.; arret = None
    while True:
        a = -FREIN * L((t - S_FREIN) / .32) if v > 0 else 0.; a = a * (1 - .35 * L(1 - v / 2.2)) if v > 0 else 0.      # on relâche un peu la pédale avant l'arrêt
        v = max(v + a * dt, 0.); x += v * dt; w += (-z * w - w0 ** 2 * (th - 2.1 * -a / FREIN)) * dt; th += w * dt; h.append((t, x, v, th)); t += dt
        if v <= 0 and arret is None: arret = t
        if arret is not None and t > arret + 4: break
    return A(h), arret


def doux(v, s): k = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); return np.convolve(np.pad(v, 3 * s, mode='edge'), k / k.sum(), 'valid')


def principal(mod, sortie, camera=False):
    """camera=True : garde les mouvements déjà calculés et ne refait que la prise de vue."""
    H, S_A = arrivee(); D0 = H[-1, 1]; nt = round(X.DUREE * IPS); n0 = round((S_A + SOUFFLE) * IPS); n = n0 + nt + round(FIN * IPS); cache = sortie.replace('.json', '.pkl')
    if camera: P, os_, E, N = pickle.load(open(cache, 'rb')); return filmer(P, os_, E, N, n0, nt, n, S_A, sortie)
    R = an.ouvrir(f'{mod}/robot.json'); T = json.load(open(f'{mod}/robot.json')); BIN = np.memmap(f'{mod}/robot.bin', np.uint8, 'r'); IG = {g['nom']: i for i, g in enumerate(T['groupes'])}; P = {}
    for o in T['objets']:
        if o['g'].startswith('~') or o['g'] == 'antenne': continue
        v = np.frombuffer(BIN[o['p']:o['p'] + o['n'] * 12].tobytes(), np.float32).reshape(-1, 3); P.setdefault(o['g'], []).append(np.concatenate([v[v[:, i].argsort()[[0, -1]]] for i in range(3)] + [v[::max(1, len(v) // 14)]]))
    P = {k: np.concatenate(v) for k, v in P.items()}; os_ = {g['nom']: g['os'] for g in T['groupes']}; E, N = [], []
    pv = A([1288., 0, 420.]); cou = Q.pivot('tete')
    for k in range(-1, n + 1):      # une image de plus à chaque bout, pour les vitesses
        s = k / IPS; t = max(0., (k - n0) / nt); x, v, th = (np.interp(max(s, 0), H[:, 0], H[:, j]) for j in (1, 2, 3)); av = D0 - x
        if s < 0: av -= V0 * s
        cahot = L(v / 6.) * A([.25 * np.sin(9.1 * s) + .15 * np.sin(17.3 * s + 1), .30 * np.sin(7.3 * s + .5), 3. * np.sin(11. * s) + 2. * np.sin(19. * s + 2)])      # tangage, roulis (°), pompage (mm)
        ra = Q.mat(None, [av * 1000, 0, cahot[2]]) @ Q.autour(Q.ry(-(th + cahot[0])) @ Q.rx(cahot[1]), pv); W = X.corps(t); W['tete'] = W['tete'].copy()
        f = (k - n0 - nt) / IPS; q = L((f - .35) / 1.9); te = Q.autour(Q.rz(-9. * q) @ Q.ry(-19. * q), (W['tete'] @ np.r_[cou, 1])[:3])      # une fois debout, il baisse les yeux vers la caméra
        W['tete'] = te @ W['tete']; r = R.evaluer(W, min(t, 1.))[:, :12].reshape(-1, 3, 4); B = P3.T @ r[:, :, :3] @ P3, r[:, :, 3] @ P3; pt = {g: p @ P3 @ B[0][IG[g]].T + B[1][IG[g]] for g, p in P.items()}
        if abs(av) > 1e-6 or abs(th) > 1e-4: rm = ra.copy(); rm[:3, 3] /= 1000; pt = {g: (p + [av, 0, 0]) if g.startswith(('roue_', 'essieu_', 'fusee_')) or os_[g].startswith('roue_') else p @ rm[:3, :3].T + rm[:3, 3] for g, p in pt.items()}
        N.append(pt); E.append(dict(s=s, t=float(t), avance=float(av), roue=float(np.degrees(av * 1000 / RP)), v=float(v), racine=ra.ravel().tolist(), tete=te.ravel().tolist(), debout=float(f)))
    pickle.dump((P, os_, E, N), open(cache, 'wb')); return filmer(P, os_, E, N, n0, nt, n, S_A, sortie)


def filmer(P, os_, E, N, n0, nt, n, S_A, sortie):
    # ---- appuis : quand une main, un pied ou un genou touche le sol, tout tremble et la poussière se lève
    appuis = []; bouts = dict(main_d=('main_d', 'doigt', 'pouce'), main_g=('main_g', 'doigt', 'pouce'), pied_d=('pied_d', 'orteil'), pied_g=('pied_g', 'orteil'), genou_d=('tibia_d',), genou_g=('tibia_g',))
    for b, pre in bouts.items():
        G = [g for g in P if any(os_[g].startswith(q) for q in pre) and os_[g].endswith(b[-1]) or os_[g] in pre]
        if not G: continue
        C = np.stack([np.concatenate([p[g] for g in G]) for p in N]); z = C[:, :, 2].min(1); bas = z < (.055 if b[:5] == 'genou' else .03)
        for i in range(2, len(z)):
            if bas[i] and not bas[i - 1] and z[max(0, i - 7):i].max() > .09 and N and E[i]['t'] > 0:
                q = C[i][C[i][:, 2] < z[i] + .06]; vz = float(-(z[i] - z[max(0, i - 3)]) * IPS / 3); appuis.append(dict(i=i - 1, bout=b, p=q.mean(0).round(3).tolist(), v=round(vz, 2)))
    appuis.sort(key=lambda a: a['i']); print(*(f"{a['bout']} image {a['i']} ({a['i'] / IPS:.2f} s) vitesse {a['v']} m/s en {a['p']}" for a in appuis), sep='\n')
    # ---- caméra posée sur la route : elle recule en glissant quand il se lève, puis il la domine
    K = np.arange(-1, n + 1); clef = lambda C, s=16: doux(np.interp(K, *zip(*C)), s); F = n0 + nt
    az = np.radians(clef([(0, -9), (n0, -7), (n0 + 70, 4), (n0 + 130, 24), (n0 + 200, 36), (n0 + 270, 30), (F, 14), (n, 5)], 20)); d = clef([(0, 3.95), (n0, 3.95), (n0 + 45, 4.5), (n0 + 95, 5.1), (n0 + 200, 5.1), (n0 + 250, 4.7), (F - 45, 4.0), (F + 15, 3.4), (n, 2.7)], 18); h = clef([(0, .14), (n0 + 60, .15), (n0 + 200, .17), (F, .16), (n, .13)], 18)
    cx = clef([(0, .30), (n0 + 60, .30), (n0 + 200, .30), (n, .30)], 10); c = np.stack([cx, np.zeros_like(cx), np.zeros_like(cx)], 1); p = c + np.stack([-np.cos(az) * d, np.sin(az) * d, h], 1); haut, ga = [], []
    for i in range(len(K)):
        q = np.concatenate(list(N[i].values())) - p[i]; f = A([np.cos(az[i]), -np.sin(az[i]), 0]); g = A([f[1], -f[0], 0]); u = q @ f; b = u > .4; q, u = q[b], u[b]; haut.append(np.degrees(np.arctan2(q[:, 2], u)).max()); y = np.degrees(np.arctan2(q @ g, u)); ga.append((y.min() + y.max()) / 2)
    haut, ga = doux(A(haut), 12), doux(A(ga), 16); vf = np.clip(haut * 1.08 + 10, 40, 70); el = np.maximum(vf * .27, haut * 1.08 - vf / 2); vf, el = doux(vf, 8), doux(el, 8)
    pres = [min(((g, float(np.linalg.norm(N[i][g] - p[i], axis=1).min())) for g in P), key=lambda x: x[1]) for i in range(len(K))]; i = int(np.argmin([x[1] for x in pres])); print('au plus près de la caméra :', pres[i], 'image', i - 1, '; hauteur du robot', round(max(q[:, 2].max() for q in N[-1].values()), 2), 'm')
    # tremblement : souffle de la caméra, plus une secousse amortie à chaque appui, d'autant plus forte qu'il est lourd et proche
    sec = np.zeros((len(K), 3)); masse = dict(main=.55, pied=1., genou=.8)
    for a in appuis:
        u = (K - a['i']) / IPS; m = masse[a['bout'][:-2]] * min(1.6, .5 + abs(a['v'])); e = np.where(u >= 0, np.exp(-u * 6.5) * m, 0); sec += np.stack([e * np.sin(2 * np.pi * 8.3 * u) * .011, e * np.sin(2 * np.pi * 6.1 * u + .8) * .30, e * np.sin(2 * np.pi * 7.2 * u + 2.) * .22], 1)
    s = K / IPS; pr = np.exp(-A([e['avance'] for e in E]) / 9.) * L(A([e['v'] for e in E]) / 5.); sec[:, 1] += pr * .07 * np.sin(2 * np.pi * 10.5 * s); sec[:, 2] += pr * .05 * np.sin(2 * np.pi * 8.9 * s + 1)      # la voiture fait vibrer le sol en arrivant
    main = np.stack([.10 * np.sin(1.9 * s) + .06 * np.sin(3.3 * s + 1), .13 * np.sin(1.3 * s + 2) + .05 * np.sin(4.1 * s)], 1)
    for i, e in enumerate(E):
        el_, az_ = np.radians(el[i] + sec[i, 1] + main[i, 0]), az[i] - np.radians(ga[i] * .85 + main[i, 1]); q = p[i] + [0, 0, sec[i, 0]]; vis = q + 5 * A([np.cos(az_) * np.cos(el_), -np.sin(az_) * np.cos(el_), np.sin(el_)])
        e['cam'] = dict(p=(P3 @ q).tolist(), c=(P3 @ vis).tolist(), f=float(vf[i]), r=float(sec[i, 2] + .25 * np.sin(.9 * s[i]))); f = e['debout']; e['yeux'] = float(L((e['t'] - .895) / .02)) * (1 if not .902 < e['t'] < .912 else .25); e['phares'] = 4.5 if e['t'] <= 0 else .5 + 4. * float(np.exp(-(i - 1 - n0) / 14))
    E[0]['_'] = dict(n0=n0, nt=nt, n=n, appuis=appuis, arret=round(S_A * IPS)); json.dump(E[:-1], open(sortie, 'w')); print(n, 'images,', round(n / IPS, 1), 's ; arrivée', n0, '; champ vertical', vf.min().round(), 'à', vf.max().round(), '° ; élévation', el.min().round(), 'à', el.max().round(), '°'); return N, E, p


if __name__ == '__main__': a = [x for x in sys.argv[1:] if x[:2] != '--']; a += [ICI + '/../travail/mv', ICI + '/../travail/trames/ras.json'][len(a):]; principal(a[0], a[1], '--camera' in sys.argv)
