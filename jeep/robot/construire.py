"""Assemble l'armure (pièces de la Jeep) et la mécanique modélisée, calcule l'occlusion, écrit robot.bin + robot.json.
    python construire.py voiture.pkl dossier [--vite]"""
import sys, os, json, pickle, importlib, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import squelette as Q, meca, armure
MODULES = ['tronc', 'bras', 'jambes', 'tete']
A = np.asarray; TR = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])     # (x, y, z) mm -> (x, z, -y)
def principal(voiture, out, vite=False, fins=()):
    from kit import finish
    t0 = time.time(); car, _ = pickle.load(open(voiture, 'rb')); OBJ = []; manque = set()
    for g in armure.GR:
        for p, pl in g['pieces']:
            if p not in car: manque.add(p); continue
            for m, V, N, F in (armure.couper(car[p], pl) if pl else car[p]): OBJ.append([g['nom'], m, V, N, F, None])
    print('armure', len(armure.GR), 'groupes', sum(len(o[4]) for o in OBJ), 'triangles', 'absents :', sorted(manque), round(time.time() - t0, 1)); GN = [dict(nom=g['nom'], os=g['os'], K=[round(float(x), 5) for x in g['K'].ravel()], **{k: list(g[k]) if isinstance(g[k], tuple) else g[k] for k in ('sort', 'arc', 't', 'cache', 'ech') if k in g}) for g in armure.GR]
    meca.G.clear()
    for m in MODULES:
        if os.path.exists(f'{os.path.dirname(os.path.abspath(__file__))}/{m}.py'): importlib.import_module(m).construire()
    from concurrent.futures import ProcessPoolExecutor
    T = [(i, m, x) for i, p in meca.G.items() for m, x in p['geo'].items()] + [('~' + s['id'], m, x) for s in meca.SOUPLES for m, x in s['geo'].items()]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(_fini, T, chunksize=8))
    for (i, m, _), (V, N, F, w) in zip(T, R): OBJ.append([i, m, V, N, F, w])
    for i, p in meca.G.items(): GN.append(dict(nom=i, os=p['os'], neuf=1, **{k: p[k] for k in ('verin', 't', 'ech') if k in p}))
    for s in meca.SOUPLES: GN.append(dict(nom='~' + s['id'], os=s['a'], os2=s['b'], neuf=1))
    print('mécanique', len(meca.G), 'pièces', sum(len(o[4]) for o in OBJ if o[5] is not None or o[0] in meca.G), 'triangles', round(time.time() - t0, 1))
    K = {g['nom']: A(g['K']).reshape(4, 4) for g in GN if 'K' in g}; vv = {v['id']: v for v in meca.VERINS}; AO = {}
    def monde(o):      # sommets en pose de repos
        n = o[0]; V, N = o[2], o[3]
        if n in K: M = K[n]
        elif n in meca.G and 'verin' in meca.G[n]:
            v, c = vv[meca.G[n]['verin'][0]], meca.G[n]['verin'][1]; d = v['pb'] - v['pa']; o_ = v['pb'] if c else v['pa']; from kit import frame; M = np.eye(4); M[:3, :3] = frame(-d if c else d); M[:3, 3] = o_
        else: return V.astype(float), N.astype(float)
        return V @ M[:3, :3].T + M[:3, 3], N @ M[:3, :3].T
    if not vite:
        import occlusion as oc; hid = {g['nom'] for g in GN if g.get('cache')}; L = [(k, *monde(o), o[4], 'verre' in o[1], 'verre' not in o[1] and o[0] not in hid) for k, o in enumerate(OBJ)]
        AO, _ = oc.cuire(L, 48, (-3000, -3000, 3000, 3000), 50)
    B = bytearray(); tete = []
    def bloc(a): 
        while len(B) % 4: B.append(0)
        o = len(B); B.extend(a.tobytes()); return o
    for k, (n, m, V, N, F, w) in enumerate(OBJ):
        P = np.c_[V[:, 0], V[:, 2], -V[:, 1]].astype(np.float32) / 1000; q = np.c_[N[:, 0], N[:, 2], -N[:, 1], np.zeros(len(N))]; ao = np.stack(AO[k], 1).astype(int) * 255 // 63 if AO else np.full((len(V), 2), 230)
        e = dict(g=n, m=m, n=len(V), i=F.size, p=bloc(P), q=bloc(np.round(q * 32767).astype(np.int16)), a=bloc(ao.astype(np.uint8)), f=bloc(F.astype(np.uint32).ravel()), c=[round(float(x), 1) for x in V.mean(0)])
        if w is not None: e['w'] = bloc(w.astype(np.float32))
        tete.append(e)
    V_ = [dict(id=v['id'], a=v['a'], b=v['b'], pa=[float(x) for x in v['pa']], pb=[float(x) for x in v['pb']]) for v in meca.VERINS]
    open(f'{out}/robot.bin', 'wb').write(B); json.dump(dict(objets=tete, groupes=GN, verins=V_, os={k: [p, [float(x) for x in o]] for k, (p, o) in Q.OS.items()}), open(f'{out}/robot.json', 'w')); print(len(OBJ), 'maillages', sum(len(o[4]) for o in OBJ), 'triangles', round(len(B) / 1e6), 'Mo', round(time.time() - t0, 1))
def _fini(a):
    from kit import finish
    i, m, x = a
    if len(x) == 3 and np.ndim(x[2]) == 1:      # durite : le poids suit le sommet le plus proche
        V, N, F = finish((x[0], x[1])); from scipy.spatial import cKDTree; return V.astype(np.float32), N.astype(np.float32), F.astype(np.int32), x[2][cKDTree(x[0]).query(V)[1]]
    V, N, F = finish(x, 32); return V.astype(np.float32), N.astype(np.float32), F.astype(np.int32), None
if __name__ == '__main__': principal(sys.argv[1], sys.argv[2], '--vite' in sys.argv)
