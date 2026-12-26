"""Assemble l'armure (pièces de la Jeep) et la mécanique modélisée, calcule l'occlusion, écrit robot.bin + robot.json.
    python construire.py voiture.pkl dossier [--vite] [--leger=pas en mm]"""
import sys, os, json, pickle, importlib, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import squelette as Q, meca, armure
MODULES = ['tronc', 'bras', 'jambes', 'pieds', 'carapace_jambes', 'carapace_bras', 'volets', 'carapace_tronc', 'tete', 'doublures', 'ossature', 'liaisons']
A = np.asarray; TR = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])     # (x, y, z) mm -> (x, z, -y)
def alleger(o, pas=16.):
    """Aperçu : sommets regroupés par cases ; seule l'animation est jugée avec ce modèle."""
    n, m, V, N, F, w, us = o; c = np.floor(V / pas).astype(np.int64); q = (np.abs(N).argmax(1) * 2 + (N[np.arange(len(N)), np.abs(N).argmax(1)] > 0)); k = ((c[:, 0] + 4096) * 8192 + c[:, 1] + 4096) * 8192 + c[:, 2] + 4096; k = k * 8 + q; _, i, r = np.unique(k, return_index=True, return_inverse=True); r = r.reshape(-1); f = r[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    f = f[np.unique(np.sort(f, 1), axis=0, return_index=True)[1]] if len(f) else f; return [n, m, V[i], N[i], f.astype(np.int32), None if w is None else w[i], None if us is None else us[i]]
def principal(voiture, out, vite=False, mods=None, nu=False, leger=0.):
    from kit import finish
    t0 = time.time(); car, _ = pickle.load(open(voiture, 'rb')); OBJ = []; manque = set()
    import ecailles; ecailles.VOITURE = car; TU = {}
    for g in ([] if nu else armure.GR):
        if 'tuile' in g:      # plaque d'une tôle écaillée : la tôle n'est découpée qu'une fois
            n, plan, P, q = g['tuile']
            if n not in TU: TU[n] = ecailles.diviser([x for p, pl in g['pieces'] if p in car for x in (armure.couper(car[p], pl) if pl else car[p]) if x[0] == 'peinture'], plan, P)
            for m, V, N, F in TU[n][q]: OBJ += [[g['nom'], m, V, N, F, None, None], [g['nom'], 'doublure', *doubler(V, N, F, 9.)]]
            continue
        for p, pl in g['pieces']:
            if p not in car: manque.add(p); continue
            for m, V, N, F in (armure.couper(car[p], pl) if pl else armure.lisible(p, car[p])):
                if m == g.get('sans'): continue
                if m.startswith('verre') and (p.startswith('vitre') or p in ('pare_brise', 'lunette')): m = 'vitre_noire'      # le robot remplit l'habitacle : vitres occultées
                OBJ.append([g['nom'], m, V, N, F, None, None])
                if m == 'peinture': OBJ.append([g['nom'], 'doublure', *doubler(V, N, F)])
    print('armure', len(armure.GR), 'groupes', sum(len(o[4]) for o in OBJ), 'triangles', 'absents :', sorted(manque), round(time.time() - t0, 1)); GN = [dict(nom=g['nom'], os=g['os'], K=[round(float(x), 5) for x in g['K'].ravel()], **{k: list(g[k]) if isinstance(g[k], tuple) else g[k] for k in ('sort', 'arc', 't', 'cache', 'ech') if k in g}) for g in armure.GR]
    meca.G.clear()
    for m in mods or MODULES:
        if os.path.exists(f'{os.path.dirname(os.path.abspath(__file__))}/{m}.py'): importlib.import_module(m).construire()
    from concurrent.futures import ProcessPoolExecutor
    fin = lambda o: 3.2 if o.startswith(('tete', 'cou', 'main', 'doigt', 'pouce')) else 7.5; T = [(i, m, x, fin(p['os'])) for i, p in meca.G.items() for m, x in p['geo'].items()] + [('~' + s['id'], m, x, 7.5) for s in meca.SOUPLES for m, x in s['geo'].items()]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(_fini, T, chunksize=8))
    for (i, m, *_), (V, N, F, w, us) in zip(T, R): OBJ.append([i, m, V, N, F, w, us])
    for i, p in meca.G.items(): GN.append(dict(nom=i, os=p['os'], neuf=1, **{k: p[k] for k in ('verin', 't', 'ech') if k in p}))
    for s in meca.SOUPLES: GN.append(dict(nom='~' + s['id'], os=s['a'], os2=s['b'], neuf=1))
    print('mécanique', len(meca.G), 'pièces', sum(len(o[4]) for o in OBJ if o[5] is not None or o[0] in meca.G), 'triangles', round(time.time() - t0, 1))
    K = {g['nom']: A(g['K']).reshape(4, 4) for g in GN if 'K' in g}; vv = {v['id']: v for v in meca.VERINS}; AO = {}
    def monde(o):      # sommets en pose de repos
        n = o[0]; V, N = o[2], o[3]
        if n in K: M = K[n]
        elif n in meca.G and 'verin' in meca.G[n]:
            v, c = vv[meca.G[n]['verin'][0]], meca.G[n]['verin'][1]; d = v['pb'] - v['pa']; o_ = v['pb'] if c else v['pa'];
            if 'n' in v: L_ = np.linalg.norm(d); o_ = v['pa'] + d * c * max(L_ - v['l'], 0.) / ((v['n'] - 1) * L_); c = 0
            from kit import frame; M = np.eye(4); M[:3, :3] = frame(-d if c else d); M[:3, 3] = o_
        else: return V.astype(float), N.astype(float)
        return V @ M[:3, :3].T + M[:3, 3], N @ M[:3, :3].T
    if leger: net = leger <= 6; OBJ = [o for o in (o if net and o[0] in ('tete', 'minerve', 'cou') else alleger(o, leger) for o in OBJ) if len(o[4])]      # la tête, vue de près à la fin, garde tout son détail
    if not vite:
        import occlusion as oc; hid = {g['nom'] for g in GN if g.get('cache')}; L = [(k, *monde(o), o[4], 'verre' in o[1], 'verre' not in o[1] and o[0] not in hid) for k, o in enumerate(OBJ)]
        AO, _ = oc.cuire(L, 48, (-3000, -3000, 3000, 3000), 50); OBJ = [list(o) for o in OBJ]; oc.affiner(OBJ, AO, monde, 48)
    B = bytearray(); tete = []
    def bloc(a): 
        while len(B) % 4: B.append(0)
        o = len(B); B.extend(a.tobytes()); return o
    for k, (n, m, V, N, F, w, us) in enumerate(OBJ):
        P = np.c_[V[:, 0], V[:, 2], -V[:, 1]].astype(np.float32) / 1000; q = np.c_[N[:, 0], N[:, 2], -N[:, 1], np.zeros(len(N))]; ao = np.stack(AO[k], 1).astype(int) * 255 // 63 if AO else np.full((len(V), 2), 230)
        e = dict(g=n, m=m, n=len(V), i=F.size, p=bloc(P), q=bloc(np.round(q * 32767).astype(np.int16)), a=bloc(ao.astype(np.uint8)), f=bloc(F.astype(np.uint32).ravel()), c=[round(float(x), 1) for x in V.mean(0)])
        if w is not None: e['w'] = bloc(w.astype(np.float32))
        if us is not None: e['u'] = bloc(us)
        tete.append(e)
    V_ = [dict(id=v['id'], a=v['a'], b=v['b'], pa=[float(x) for x in v['pa']], pb=[float(x) for x in v['pb']], **({'n': v['n'], 'l': v['l']} if 'n' in v else {})) for v in meca.VERINS]
    open(f'{out}/robot.bin', 'wb').write(B); json.dump(dict(objets=tete, groupes=GN, verins=V_, os={k: [p, [float(x) for x in o]] for k, (p, o) in Q.OS.items()}), open(f'{out}/robot.json', 'w')); print(len(OBJ), 'maillages', sum(len(o[4]) for o in OBJ), 'triangles', round(len(B) / 1e6), 'Mo', round(time.time() - t0, 1))
def doubler(V, N, F, ep=7.):
    """Tôle épaisse : face intérieure décalée et tranche sur tous les bords libres ; la tranche porte l'usure."""
    k = np.unique(np.round(V * 20).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); n = np.zeros((k.max() + 1, 3)); np.add.at(n, k, N); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; f = k[F]; nb = k.max() + 1
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); h = e.min(1) * nb + e.max(1); u, i, c = np.unique(h, return_index=True, return_counts=True); b = e[i[c == 1]]; P0 = np.zeros((nb, 3)); P0[k] = V; I = P0 - n * ep
    a0, a1 = P0[b[:, 0]], P0[b[:, 1]]; b0, b1 = I[b[:, 0]], I[b[:, 1]]; w = np.cross(a1 - a0, b0 - a0); w /= np.maximum(np.linalg.norm(w, axis=1), 1e-9)[:, None]; m = len(b); q = np.arange(m)
    T = np.vstack([a0, a1, b1, b0]); O = nb; Vf = np.vstack([I, T]).astype(np.float32); Nf = np.vstack([-n, -w, -w, -w, -w]).astype(np.float32); Fb = np.vstack([np.c_[O + q, O + 2 * m + q, O + m + q], np.c_[O + q, O + 3 * m + q, O + 2 * m + q]])
    us = np.r_[np.zeros(nb), np.full(2 * m, 255), np.full(2 * m, 40)].astype(np.uint8); return Vf, Nf, np.vstack([f[:, ::-1], Fb]).astype(np.int32), None, us
CACHE = os.environ.get('ROBOT_CACHE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'travail', 'cache')
def usure(V, N, F, large=7.5):
    """Repère les facettes étroites d'arêtes convexes (chanfreins) et dédouble leurs sommets : ils portent us = 1."""
    from scipy.spatial import cKDTree
    k = np.unique(np.round(V * 50).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); f = k[F]; p = V[F].astype(float); n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.linalg.norm(n, axis=1); L = np.stack([np.linalg.norm(p[:, (i + 1) % 3] - p[:, i], axis=1) for i in range(3)], 1); ha = a / np.maximum(L.max(1), 1e-9); n = n / np.maximum(a, 1e-12)[:, None]; c = p.mean(1); nf = len(F)
    e = np.vstack([np.c_[f[:, i], f[:, (i + 1) % 3]] for i in range(3)]); t = np.tile(np.arange(nf), 3); l = L.T.ravel(); h = e.min(1) * (k.max() + 1) + e.max(1); o = np.argsort(h, kind='stable'); h, t, l = h[o], t[o], l[o]; q = np.flatnonzero(h[1:] == h[:-1]); A_, B_ = t[q], t[q + 1]
    ang = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', n[A_], n[B_]), -1, 1))); cx = np.einsum('ij,ij->i', n[A_], c[B_] - c[A_]) < 0; g = (ang > 11) & cx & (l[q] > 5); s = np.zeros(nf); hl = lambda t_: a[t_] / l[q]; ga, gb = g & (hl(A_) < large), g & (hl(B_) < large); np.maximum.at(s, A_[ga], ang[ga]); np.maximum.at(s, B_[gb], ang[gb]); m = (ha < large) & (s > 11); us = np.zeros(len(V), np.uint8)
    if not m.any(): return V, N, F, us
    d = np.unique(F[m]); r = np.arange(len(V)); r[d] = len(V) + np.arange(len(d)); F = F.copy(); F[m] = r[F[m]]; V, N = np.vstack([V, V[d]]), np.vstack([N, N[d]]); us = np.r_[us, np.full(len(d), 255, np.uint8)]; u, i = np.unique(F, return_inverse=True); return V[u], N[u], i.reshape(-1, 3), us[u]
USE = ('carrosse', 'blindage', 'graphite', 'titane', 'acier_robot', 'bronze', 'dore', 'alu_robot')
def _fini(a):
    import hashlib
    i, m, x, lg = a; h = hashlib.md5(A(x[0], np.float32).tobytes() + A(x[1], np.int32).tobytes() + (A(x[2], np.float32).tobytes() if len(x) == 3 and np.ndim(x[2]) == 1 else b'') + ((b'u2' if lg == 7.5 else b'u3') if m in USE else b'')).hexdigest(); c = f'{CACHE}/{h[:2]}/{h}.pkl'
    if os.path.exists(c): return pickle.load(open(c, 'rb'))
    r = _finir(a); os.makedirs(os.path.dirname(c), exist_ok=True); t = f'{c}.{os.getpid()}'; pickle.dump(r, open(t, 'wb')); os.replace(t, c); return r
def _finir(a):
    from kit import finish
    i, m, x, lg = a
    if len(x) == 3 and np.ndim(x[2]) == 1:      # durite : le poids suit le sommet le plus proche
        V, N, F = finish((x[0], x[1])); from scipy.spatial import cKDTree; return V.astype(np.float32), N.astype(np.float32), F.astype(np.int32), x[2][cKDTree(x[0]).query(V)[1]], None
    V, N, F = finish(x, 32); us = None
    if m in USE: V, N, F, us = usure(V, N, F, lg)
    return V.astype(np.float32), N.astype(np.float32), F.astype(np.int32), None, us
if __name__ == '__main__': principal(sys.argv[1], sys.argv[2], '--vite' in sys.argv, next((a[7:].split(',') for a in sys.argv if a.startswith('--mods=')), None), '--nu' in sys.argv, next((float(a[8:]) if '=' in a else 16. for a in sys.argv if a.startswith('--leger')), 0))
