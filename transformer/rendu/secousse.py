"""La caméra tremble : tenue à l'épaule, vibration de la voiture-caméra, sol qui gronde au passage, chocs du robot.

L'image est calculée plus large que le cadre : la secousse se pose au tirage, avant l'objectif, sans rien recalculer. Les gouttes posées sur la lentille ne bougent pas avec la scène.
Force : variable SECOUSSE (1 par défaut, 0 : aucune). Chaque plan a son propre tirage au sort : aucun ne tremble comme un autre. Amplitudes en millièmes de la hauteur du cadre."""
import os, cv2, numpy as np
A = np.asarray; FORCE = float(os.environ.get('SECOUSSE', 1)); MARGE = .035      # MARGE : léger resserrement qui cache les bords quand l'image se décale
# tenue à l'épaule, vibration de la route, grondement au passage de la voiture, chocs des appuis du robot
REGLAGES = dict(phare=(5., 4.5, 0, 0), roue=(5., 6., 0, 0), parebrise=(4.5, 4., 0, 0), vitres=(5.5, 4.5, 0, 0), calandre=(5.5, 5.5, 0, 0), feu=(5.5, 5., 0, 0), retro=(4., 3., 0, 0), passage=(5., 0, 15., 0), freinage=(4.5, 0, 24., 0), arme=(4.2, 0, 0, 0))
ROBOT = [(4., 0, 5., 0), (4.5, 0, 11., 14.), (5.5, 0, 0, 16.), (6., 0, 0, 16.), (4.5, 0, 0, 12.), (6., 0, 0, 18.), (4.5, 0, 0, 10.)]      # les sept plans du film, dans l'ordre


class Secousse:
    def __init__(s, J, tete, ips=24):
        p = tete.get('prise', {}); s.nom = p.get('nom', '') or tete.get('secousse', ''); s.J = J; s.ips = ips; s.co = [0, *tete['coupes']]; s.de = p.get('de'); s.ap = [(a['i'], abs(a['v']), dict(main=.8, pied=1., genou=.7).get(a['bout'][:-2], .7)) for a in tete.get('appuis', ())]; s.cache = {}
    def plan(s, i): return s.nom if s.nom in REGLAGES else max(k for k, c in enumerate(s.co) if c <= i)
    def _tirage(s, pl):
        if pl not in s.cache:
            g = np.random.default_rng(4100 + (sum(map(ord, pl)) if isinstance(pl, str) else 7 * pl)); bande = lambda f, n: (g.uniform(*f, (3, n)), g.uniform(0, 2 * np.pi, (3, n))); f1, p1 = bande((.7, 1.6), 3); f2, p2 = bande((1.9, 4.2), 3); f3, p3 = bande((5.5, 10.5), 7); fe, pe = bande((.5, 1.7), 3); s.cache[pl] = (f1, p1, f2, p2, f3, p3, fe, pe, g.uniform(.6, 1.4, 64))
        return s.cache[pl]
    def en(s, u):
        """Décalage (droite, haut, en millièmes de la hauteur) et roulis (degrés) à l'instant u, en images."""
        i = int(np.clip(round(u), 0, len(s.J) - 1)); pl = s.plan(i); main, route, gronde, choc = REGLAGES[pl] if isinstance(pl, str) else ROBOT[pl]; main = main * s.J[i].get('tenue', 1.); f1, p1, f2, p2, f3, p3, fe, pe, al = s._tirage(pl); t = u / s.ips; w = lambda f, p: np.sin(2 * np.pi * f * t + p)
        lent = .62 * w(f1, p1).sum(1) + .40 * w(f2, p2).sum(1); vite = w(f3, p3).sum(1) / 1.9; bosses = np.clip(.45 + .40 * w(fe, pe).sum(1)[0], .10, 1.6)      # la route n'est pas régulière : des séries de bosses, puis du calme
        d = main * lent * [1., .8, .055] + route * bosses * vite * [.45, 1., .05]; e = s.J[i]; v = e['v']
        if gronde: q = A(e['cam']['p']); r = np.hypot(e['avance'] + 1.25 - q[0], .5 * q[2]); d = d + gronde * np.exp(-max(0, r - 2.) / 6.) * min(1.2, v / 18.) * vite * [.7, 1., .06]
        for k, (j, va, m) in enumerate(s.ap if choc else ()):
            q = (u - j) / s.ips
            if 0 <= q < 1.4: d = d + choc * m * min(1.5, .55 + .55 * va) * np.exp(-q * 5.5) * A([.6 * np.sin(2 * np.pi * 5.1 * q * al[k] + k), np.cos(2 * np.pi * 6.7 * q * al[k + 20]), .05 * np.sin(2 * np.pi * 4.3 * q + 2 * k)])
        return d * FORCE
    def poser(s, x, i, sur):
        """x : image linéaire plus large que le cadre. Cinq instants pendant que l'obturateur est ouvert : une secousse vive file, elle ne saute pas."""
        if FORCE <= 0: return x
        H, W = x.shape[:2]; h = H / sur; bx, by = .92 * MARGE * W / 2, .92 * MARGE * H / 2; out = np.zeros_like(x); T = np.linspace(-.25, .25, 5); D = A([s.en(i + a) for a in T]); n = 5 if np.ptp(D[:, :2], axis=0).max() * h / 1000 > .7 else 1
        for d in (D if n > 1 else D[2:3]):
            dx, dy = bx * np.tanh(d[0] * h / 1000 / bx), by * np.tanh(d[1] * h / 1000 / by); M = cv2.getRotationMatrix2D((W / 2, H / 2), float(np.clip(d[2], -.8, .8)), 1 + MARGE); M[:, 2] += [dx, dy]; out += cv2.warpAffine(x, M, (W, H), flags=cv2.INTER_LINEAR if n > 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        return np.maximum(out / n, 0)
