# apercu.py [travail] [largeur/hauteur] : matrices du plan « apercu », la transformation mécanique filmée en studio ; ensuite rendre.js … apercu
import sys, json, os, numpy as np; ICI = os.path.dirname(os.path.abspath(__file__)); D = (sys.argv[1] if len(sys.argv) > 1 else ICI + '/../travail') + '/'; sys.path[:0] = [ICI + '/..', ICI + '/../outils']
import animation as an, transfo as X; IPS, AVANT, APRES = 24, 20, 78; MOD = os.environ.get('MODELE', 'm'); ASP = float(sys.argv[2]) if len(sys.argv) > 2 else 16 / 9; R = an.ouvrir(D + MOD + '/robot.json'); L = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); nt = round(X.DUREE * IPS); n = AVANT + nt + APRES
T = json.load(open(D + MOD + '/robot.json')); BIN = np.memmap(D + MOD + '/robot.bin', np.uint8, 'r'); P = {}
for o in T['objets']:      # quelques points par pièce, pour cadrer
    if o['g'].startswith('~') or o['g'] == 'antenne': continue
    v = np.frombuffer(BIN[o['p']:o['p'] + o['n'] * 12].tobytes(), np.float32).reshape(-1, 3); P.setdefault(o['g'], []).append(np.concatenate([v[v[:, i].argsort()[[0, -1]]] for i in range(3)] + [v[::max(1, len(v) // 12)]]))
P = {k: np.concatenate(v) for k, v in P.items()}; IG = {g['nom']: i for i, g in enumerate(T['groupes'])}
def doux(v, s): k = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); return np.convolve(np.pad(v, 3 * s, mode='edge'), k / k.sum(), 'valid')
def cameras(B):
    """Travelling circulaire ; la visée et le champ suivent l'encombrement réel, image par image, puis sont lissés."""
    N = len(B); k = np.arange(N) - 1; clef = lambda K: doux(np.interp(k, *zip(*K)), 14); az = np.radians(clef([(0, -36), (AVANT + 20, -30), (AVANT + 75, 10), (AVANT + 150, 54), (AVANT + 265, 44), (AVANT + nt, 18), (n, -2)]))      # de face, de profil pendant l'effort, puis retour de face
    d = clef([(0, 10), (AVANT + nt, 11), (n, 11)]); h = clef([(0, 1.5), (AVANT + 60, 1.9), (AVANT + nt, 2.3), (n, 3.1)]); x0 = X.XF / 1000 + .35; p = np.c_[x0 - d * np.cos(az), h, -d * np.sin(az)]; C, F = np.zeros((N, 3)), np.zeros(N)
    for i in range(N):
        M = B[i][:, :12].reshape(-1, 3, 4); q = np.concatenate([v @ M[IG[g]][:, :3].T + M[IG[g]][:, 3] for g, v in P.items()]); c = (q.min(0) + q.max(0)) / 2
        for _ in range(4):
            z = c - p[i]; D_ = np.linalg.norm(z); z /= D_; x = np.cross(z, [0, 1., 0]); x /= np.linalg.norm(x); y = np.cross(x, z); r = q - p[i]; w = r @ z; u, v = r @ x / w, r @ y / w; c = c + (x * (u.min() + u.max()) + y * (v.min() + v.max())) / 2 * D_
        C[i] = c; F[i] = max((v.max() - v.min()) / 2 / .84, (u.max() - u.min()) / 2 / .86 / ASP)
    m = np.array([F[max(0, i - 9):i + 10].max() for i in range(N)]); F = doux(m, 9); C = np.stack([doux(C[:, i], 9) for i in range(3)], 1); fin = L((k - AVANT - nt - 14) / (APRES - 26)); F = F * (1 - .52 * fin); but = C + [0, 1.18, 0]; ax = np.array([(lambda M: M[:, :3] @ P['cou'].mean(0) + M[:, 3])(B[i][IG['cou'], :12].reshape(3, 4)) for i in range(N)]); but[:, 0], but[:, 2] = doux(ax[:, 0], 9), doux(ax[:, 2], 9); C = C + (but - C) * fin[:, None]; return [dict(p=p[i].tolist(), c=C[i].tolist(), f=float(np.degrees(2 * np.arctan(F[i]))), r=0.) for i in range(N)]
E = []; B = []
for k in range(-1, n):
    t = np.clip((k - AVANT) / nt, 0, None); W = X.corps(t) if t <= 1 else X.debout((t - 1) * X.DUREE); W = W[0] if isinstance(W, tuple) else W; B.append(R.evaluer(W, min(t, 1.))); y = float(L((t - .895) / .02)) * (1 if not .902 < t < .912 else .25)
    E.append(dict(foyer=6., ouv=0., yeux=y, phares=.45, plateau=None, fum=[], centre=[float(W['bassin'][0, 3] * 0 + X.XF) / 1000, 0.]))
for e, c in zip(E, cameras(B)): e['cam'] = c
os.makedirs(D + 'trames', exist_ok=True); np.stack(B).astype(np.float32).tofile(D + 'trames/apercu.bin'); json.dump(E, open(D + 'trames/apercu.json', 'w')); json.dump(dict(tour=0, dx=0, dz=0, toiles=[], ciel=0, bas=0, expo=1.3, studio=1, plans=dict(apercu=dict(vign=.12, eclat=.05, bouge=.32))), open(D + 'trames/reglages.json', 'w')); print(len(E) - 1, 'images')
