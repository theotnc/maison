# apercu.py [travail] : matrices du plan « apercu », la transformation mécanique filmée en studio ; ensuite rendre.js … apercu
import sys, json, os, numpy as np; ICI = os.path.dirname(os.path.abspath(__file__)); D = (sys.argv[1] if len(sys.argv) > 1 else ICI + '/../travail') + '/'; sys.path[:0] = [ICI + '/..', ICI + '/../outils']
import animation as an, transfo as X; IPS, AVANT, APRES = 24, 20, 78; R = an.ouvrir(D + 'm/robot.json'); L = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); nt = round(X.DUREE * IPS); n = AVANT + nt + APRES
def cles(k, K): T = [a for a, _ in K]; return np.array([np.interp(k, T, [v[i] for _, v in K]) for i in range(len(K[0][1]))])
def camera(k):
    """Travelling circulaire : azimut, distance, hauteur de l'œil, hauteur visée, champ ; clés adoucies par moyenne glissante."""
    K = [(0, (-40, 9.6, 1.35, .85, 31)), (AVANT + 20, (-36, 9.6, 1.5, 1.05, 31)), (AVANT + 75, (-8, 10.6, 2.0, 1.75, 34)), (AVANT + 120, (22, 11.2, 2.3, 2.35, 36)), (AVANT + nt, (40, 11.0, 2.1, 2.5, 33)), (n, (52, 6.6, 3.0, 3.35, 33))]
    a, d, h, v, f = np.mean([cles(k + j, K) for j in np.linspace(-26, 26, 27)], 0); a = np.radians(a); x = X.XF / 1000 + .35 * float(1 - L((k - AVANT) / nt)); return dict(p=[x - d * np.cos(a), h, -d * np.sin(a)], c=[x, v, 0.], f=float(f), r=0.)
E = []; B = []
for k in range(-1, n):
    t = np.clip((k - AVANT) / nt, 0, None); W = X.corps(t) if t <= 1 else X.debout((t - 1) * X.DUREE); W = W[0] if isinstance(W, tuple) else W; B.append(R.evaluer(W, min(t, 1.))); y = float(L((t - .70) / .06)) * (1 if not .745 < t < .755 else .3)
    E.append(dict(cam=camera(max(k, 0)), foyer=6., ouv=0., yeux=y, phares=0., plateau=None, fum=[], centre=[float(W['bassin'][0, 3] * 0 + X.XF) / 1000, 0.]))
os.makedirs(D + 'trames', exist_ok=True); np.stack(B).astype(np.float32).tofile(D + 'trames/apercu.bin'); json.dump(E, open(D + 'trames/apercu.json', 'w')); json.dump(dict(tour=0, dx=0, dz=0, toiles=[], ciel=0, bas=0, expo=1.3, studio=1, plans=dict(apercu=dict(vign=.12, eclat=.05))), open(D + 'trames/reglages.json', 'w')); print(len(E) - 1, 'images')
