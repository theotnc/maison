# extrait (lecture seule) les pièces finies de la voiture du projet jeep/ : id -> [(matière, V, N, F)] en mm, pièces jumelles comprises. Rien n'est écrit dans jeep/.
import sys, os, pickle, time; ICI = os.path.dirname(os.path.abspath(__file__)); D = ICI + '/../travail/'; sys.path[:0] = [ICI + '/..', ICI + '/../../jeep/generateur']
import numpy as np, genere, reg, asseoir
if __name__ == '__main__':
    os.makedirs(D, exist_ok=True); t = time.time(); P, B = {}, []
    for m in genere.MODULES:
        ps, bs, dt = genere.un(m); print(m, round(dt, 1), len(ps), flush=True); P.update({p['id']: p for p in ps}); B += bs
    genere.assembler(genere.MODULES, P); genere.suivre(P, B); asseoir.asseoir(P, B); O = {}
    for i, p in P.items():
        r = p.get('ref'); q = P[r[0]] if r else p
        if not q.get('fini'): continue
        S = np.array([1, r[1], 1.]) if r else np.ones(3); T = np.array(r[2], float) if r else np.zeros(3)
        O[i] = [(m, (v * S + T).astype(np.float32), (reg._deoct(n) * S).astype(np.float32), f[:, ::-1].astype(np.int32) if r and r[1] < 0 else f.astype(np.int32)) for m, v, n, f in q['fini']]
    pickle.dump((O, B), open(D + 'voiture.pkl', 'wb')); print(len(O), sum(len(f) for x in O.values() for *_, f in x), round(time.time() - t))
