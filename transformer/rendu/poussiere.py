"""Poussière du film « ras du sol » : bouffées soulevées par les roues et par chaque appui du robot, posées dans l'image à leur vraie profondeur.

Les sources viennent de ras.json (vitesse de la voiture, appuis). Chaque bouffée est un petit nuage face à la caméra : elle est freinée par l'air, dérive,
grossit et s'efface ; la passe de profondeur la fait passer derrière ou devant les pièces, sans arête franche. Éclairée par le même soleil que Cycles."""
import json, cv2, numpy as np
A = np.asarray; IPS = 24; VENT = A([.35, .30, .02]); b3 = lambda v: A([v[0], -v[2], v[1]], float)      # three.js -> Blender


def nuages(n=10, T=160):
    """Petits nuages : bruit fractal découpé par une boule, avec une carte de relief pour l'éclairage."""
    L = []; Y, X = np.mgrid[:T, :T] / (T - 1) * 2 - 1; r = np.hypot(X, Y)
    for k in range(n):
        g = np.random.default_rng(100 + k); s = np.zeros((T, T), np.float32); a = 1.
        for o in (4, 8, 16, 32, 64): s += a * cv2.resize(g.random((o + 3, o + 3), np.float32), (T, T), interpolation=cv2.INTER_CUBIC); a *= .56
        s = (s - s.min()) / (s.max() - s.min()); h = np.clip(1.25 * (1 - r ** 2) - .75 + s * .95, 0, 1); al = np.clip(h * 1.2, 0, 1) ** 1.5 * np.clip((1 - r) / .28, 0, 1); f = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 3); gx, gy = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3); q = max(np.abs(gx).max(), np.abs(gy).max(), 1e-6); L.append((al.astype(np.float32), -gx / q, gy / q))
    return L


class Poussiere:
    def __init__(s, film, soleil=(-.64, -.76, .11), E=(13.1, 7.7, 2.9), ciel=(.20, .29, .44)):
        s.J = json.load(open(film)); M = s.J[0]['_']; s.J = s.J[1:]; s.S = A(soleil, float) / np.linalg.norm(soleil); s.E, s.C = A(E), A(ciel); s.N = nuages(); g = np.random.default_rng(8); P = []
        def ajoute(t, p, v, r0, r1, vie, op, tau): P.append((t, *p, *v, r0, r1, vie, op, tau, g.integers(len(s.N)), g.uniform(0, 360), g.normal(0, 14)))
        # roues : une traînée continue derrière la voiture, bien plus dense quand elle freine
        for i in range(M['arret'] + 1):
            e = s.J[i]; v = e['v']; fr = np.clip((s.J[max(i - 1, 0)]['v'] - v) * IPS / 6., 0, 1); 
            if v < .15: continue
            for x, w in ((0., .35 + 1.0 * fr), (2.576, 1.7 + .5 * fr)):
                for y in (-.74, .74):
                    for _ in range(g.poisson(1.1 * w * min(1, v / 5) * 1.5)):
                        t = (i + g.random()) / IPS; u = g.random(); ajoute(t, (e['avance'] + x + .25 + g.normal(0, .12), y + g.normal(0, .10), .06 + .10 * u), (-v * g.uniform(.10, .34), np.sign(y) * abs(g.normal(.25, .45)), g.uniform(.15, .75)), g.uniform(.10, .20), g.uniform(.75, 1.7), g.uniform(2.2, 4.8), g.uniform(.09, .20) * w ** .6, .9)
        # appuis : une couronne au ras du sol, chassée par le choc
        for a in M['appuis']:
            f = dict(main=.8, pied=1.15, genou=.8)[a['bout'][:-2]] * min(1.5, .55 + .55 * abs(a['v'])); p = a['p']
            for _ in range(int(44 * f)): an = g.uniform(0, 2 * np.pi); q = g.uniform(.5, 2.4) * f; r = g.uniform(.15, .42); ajoute((a['i'] + g.uniform(0, 2.5)) / IPS, (p[0] + r * np.cos(an), p[1] + r * np.sin(an), g.uniform(.02, .10)), (q * np.cos(an), q * np.sin(an), abs(g.normal(.10, .28)) * f), g.uniform(.07, .16), g.uniform(.45, 1.15) * f, g.uniform(1.4, 3.6), g.uniform(.18, .38), g.uniform(.30, .55))
        s.P = A(P, float)
    def poser(s, x, z, i, force=1.):
        """x : image linéaire (h, l, 3), z : profondeur ; rend l'image avec la poussière de l'image i."""
        t = i / IPS; P = s.P[(s.P[:, 0] <= t) & (t < s.P[:, 0] + s.P[:, 9])]
        if not len(P): return x
        c = s.J[i]['cam']; o, v = b3(c['p']), b3(c['c']); d = (v - o) / np.linalg.norm(v - o); dr = np.cross(d, [0, 0, 1.]); dr /= np.linalg.norm(dr); h_ = np.cross(dr, d); a = np.radians(c['r']); dr, h_ = dr * np.cos(a) + h_ * np.sin(a), h_ * np.cos(a) - dr * np.sin(a)
        H, W = z.shape; k = 2; H2, W2 = H // k, W // k; f = H2 / 2 / np.tan(np.radians(c['f']) / 2); Z = cv2.resize(np.minimum(z, 500), (W2, H2), interpolation=cv2.INTER_NEAREST); C, T = np.zeros((H2, W2, 3), np.float32), np.ones((H2, W2), np.float32)
        u = t - P[:, 0]; tau = P[:, 11]; q = P[:, 1:4] + P[:, 4:7] * (tau * (1 - np.exp(-u / tau)))[:, None] + VENT * (u - tau * (1 - np.exp(-u / tau)))[:, None]; vie = u / P[:, 9]; R = P[:, 7] + (P[:, 8] - P[:, 7]) * (1 - np.exp(-2.6 * vie)); q[:, 2] = np.maximum(q[:, 2], R * .32); op = P[:, 10] * np.clip(u / .10, 0, 1) * (1 - vie) ** 1.3 * force; w = q - o; pz = w @ d; so = np.argsort(pz)      # de l'avant vers l'arrière
        ls = A([s.S @ dr, s.S @ h_, -(s.S @ d)]); av = max(0., float(d @ s.S)); phase = .55 + 1.1 * av ** 3
        for j in so:
            if pz[j] < .35 or op[j] < .002: continue
            r = f * R[j] / pz[j]; cx, cy = W2 / 2 + f * (w[j] @ dr) / pz[j], H2 / 2 - f * (w[j] @ h_) / pz[j]; x0, x1, y0, y1 = int(max(0, cx - r)), int(min(W2, cx + r + 1)), int(max(0, cy - r)), int(min(H2, cy + r + 1))
            if x1 - x0 < 2 or y1 - y0 < 2: continue
            al, nx, ny = s.N[int(P[j, 12])]; n = al.shape[0]; an = np.radians(P[j, 13] + P[j, 14] * u[j]); ca, sa = np.cos(an), np.sin(an); X, Y = np.meshgrid((np.arange(x0, x1) + .5 - cx) / r, (np.arange(y0, y1) + .5 - cy) / r); mx, my = ((ca * X + sa * Y + 1) * (n - 1) / 2).astype(np.float32), ((-sa * X + ca * Y + 1) * (n - 1) / 2).astype(np.float32); lit = lambda m: cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            a_ = lit(al); g_x, g_y = lit(nx), lit(ny); gx, gy = ca * g_x - sa * -g_y, sa * -g_x + ca * g_y; sol = np.clip((Z[y0:y1, x0:x1] - pz[j]) / (R[j] * .8) + .15, 0, 1); a_ = np.clip(a_ * op[j] * sol * np.clip((pz[j] - .35) / .7, 0, 1), 0, .95); lum = np.clip(.62 + .55 * (gx * ls[0] + gy * ls[1]) + .25 * ls[2], .12, 1.4); e = (s.E * phase * .30 * A([.50, .43, .33]) / np.pi).astype(np.float32); m = (s.C * A([.60, .44, .25])).astype(np.float32)
            q_ = a_ * T[y0:y1, x0:x1]; C[y0:y1, x0:x1] += q_[:, :, None] * (lum[:, :, None] * e + m); T[y0:y1, x0:x1] *= 1 - a_
        C, T = cv2.resize(C, (W, H), interpolation=cv2.INTER_LINEAR), cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR); return x * T[:, :, None] + C
