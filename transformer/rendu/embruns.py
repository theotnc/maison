"""Eau en l'air du film « après l'orage » : brume d'eau arrachée par les roues, couronnes de gouttes à chaque appui, eau qui dégouline des tôles. Posée dans l'image à sa vraie profondeur.

À contre-jour une goutte ou une bruine renvoie surtout la lumière qui vient de derrière elle : leur couleur est celle de la brume (étalonnage.Atmosphere) dans la même direction, plus le soleil."""
import json, cv2, numpy as np
from poussiere import nuages
from etalonnage import repere
A = np.asarray; IPS = 24; VENT = A([.25, -.15, .0]); GR = A([0, 0, -9.81])


def eau(c, k):
    """L'eau blanchit la lumière qu'elle renvoie : couleur ramenée vers le gris de même luminance, à peine bleuté."""
    c = A(c); y = (c @ A([.2126, .7152, .0722]))[..., None]; return c * (1 - k) + y * A([.98, 1., 1.04]) * k


class Embruns:
    def __init__(s, film, atmo, az=-17., elev=8.5, soleil=(6.2, 3.4, 1.5)):
        J = json.load(open(film)); M = J[0]['_']; s.J = J[1:]; s.at = atmo; a, e = np.radians(az), np.radians(elev); s.S = A([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); s.E = A(soleil) * M.get('niveau', 1.); s.N = nuages(); g = np.random.default_rng(8 + sum(map(ord, M.get('prise', {}).get('nom', '')))); P, D = [], []
        def nue(t, p, v, r0, r1, vie, op, tau): P.append((t, *p, *v, r0, r1, vie, op, tau, g.integers(len(s.N)), g.uniform(0, 360), g.normal(0, 14)))
        def goutte(t, p, v, d): D.append((t, *p, *v, d))
        gp = s.gp = 'prise' in M      # gros plan : l'eau que les pneus chassent sur les côtés se voit
        for i in range(M['prise']['a'] + 2 if gp else M['arret'] + 1):
            q = s.J[i]; v = q['v']
            if v < .3: continue
            k = min(1, v / 9); c_ = 24. / IPS
            for x, w in ((0., .7 * c_), (2.576, 1.25 * c_)):
                for y in (-.74, .74):
                    for _ in range(g.poisson(2.6 * w * k)):
                        t = (i + g.random()) / IPS; nue(t, (q['avance'] + x + .3 + g.normal(0, .12), y + g.normal(0, .10), .08 + .16 * g.random()), (-v * g.uniform(.25, .60), np.sign(y) * abs(g.normal(.2, .5)), g.uniform(.2, 1.0) * k), g.uniform(.10, .20), g.uniform(.6, 1.4), g.uniform(1.0, 2.4), g.uniform(.05, .12) * w / c_ * k, .7)
                    for _ in range(g.poisson(16 * w * k)):
                        a = g.uniform(.15, 1.25); u = v * g.uniform(.15, .75); goutte((i + g.random()) / IPS, (q['avance'] + x + .32, y + g.normal(0, .07), .05 + .1 * g.random()), (-v + u * np.cos(a) + v * .55, g.normal(0, .9) * k, u * np.sin(a) * .75), g.uniform(.0012, .0038))
                    for _ in range(g.poisson(110 * w * k) if gp else 0): goutte((i + g.random()) / IPS, (q['avance'] + x + g.normal(.02, .10), y + np.sign(y) * .11, .012), (-v * g.uniform(.30, .92), np.sign(y) * g.gamma(2., .95), g.gamma(2., .62)), g.uniform(.0009, .0030))
                    for _ in range(g.poisson(7 * w * k) if gp else 0): nue((i + g.random()) / IPS, (q['avance'] + x + g.normal(.12, .12), y + np.sign(y) * .10, .05 + .10 * g.random()), (-v * g.uniform(.45, .85), np.sign(y) * abs(g.normal(1.3, .6)), g.uniform(.3, 1.3)), g.uniform(.05, .10), g.uniform(.35, .75), g.uniform(.35, .8), g.uniform(.09, .20), .5)
        for a in M['appuis'] if not gp else ():
            f = dict(main=.85, pied=1.2, genou=.6)[a['bout'][:-2]] * min(1.5, .55 + .55 * abs(a['v'])); p = a['p']; la = dict(main=1., pied=1.75, genou=1.)[a['bout'][:-2]]      # l'eau gicle du bord de ce qui se pose
            for _ in range(int(11 * f)): an = g.uniform(0, 6.28); q = g.uniform(.4, 1.8) * f; r = g.uniform(.15, .40) * la; nue((a['i'] + g.uniform(0, 2.)) / IPS, (p[0] + r * np.cos(an), p[1] + r * np.sin(an), g.uniform(.03, .12)), (q * np.cos(an), q * np.sin(an), abs(g.normal(.2, .35)) * f), g.uniform(.06, .12), g.uniform(.25, .55) * f, g.uniform(.6, 1.5), g.uniform(.025, .07), g.uniform(.25, .5))
            for _ in range(int(520 * f * la)): an = g.uniform(0, 6.28); el = np.radians(g.uniform(8, 58)); q = g.gamma(2.6, .62) * f; r = g.uniform(.12, .34) * la; goutte((a['i'] + g.uniform(-.2, 1.6)) / IPS, (p[0] + r * np.cos(an), p[1] + r * np.sin(an), .02), (q * np.cos(an) * np.cos(el), q * np.sin(an) * np.cos(el), q * np.sin(el)), g.gamma(2., .0006) + .0005)
        for q in M.get('gouttes', []): goutte(q[0], q[1:4], q[4:7], g.uniform(.0016, .0036))
        s.P, s.D = (A(v, float) if len(v) else np.zeros((0, 10)) for v in (P, D))      # voiture arrêtée : aucune éclaboussure de pneu
    def poser(s, x, z, i, force=1.):
        t = i / IPS; o, d, r_, h_, k = repere(s.J[i]['cam']); H, W = z.shape; f = H / 2 / k; phase = lambda n: .5 + 9. * np.clip(n @ s.S, 0, 1) ** 24      # vers le soleil, l'eau s'allume
        P = s.P[(s.P[:, 0] <= t) & (t < s.P[:, 0] + s.P[:, 9])]
        if len(P):
            H2, W2, f2 = H // 2, W // 2, f / 2; Z = cv2.resize(np.minimum(z, 500), (W2, H2), interpolation=cv2.INTER_NEAREST); C, T = np.zeros((H2, W2, 3), np.float32), np.ones((H2, W2), np.float32); u = t - P[:, 0]; tau = P[:, 11]; e = 1 - np.exp(-u / tau); q = P[:, 1:4] + P[:, 4:7] * (tau * e)[:, None] + VENT * (u - tau * e)[:, None]; vie = u / P[:, 9]; R = P[:, 7] + (P[:, 8] - P[:, 7]) * (1 - np.exp(-2.6 * vie)); q[:, 2] = np.maximum(q[:, 2], R * .32); op = P[:, 10] * np.clip(u / .08, 0, 1) * (1 - vie) ** 1.5 * force; w = q - o; pz = w @ d; op = op * np.exp(-np.maximum(pz - 6., 0) / 22.) if s.gp else op;      # gros plans : le brouillard passe devant l'eau lointaine
            L = s.at.lumiere((w / np.linalg.norm(w, axis=1)[:, None])[None])[0] * 1.05 + s.E * (phase(w / np.linalg.norm(w, axis=1)[:, None]) * .012)[:, None]; L = eau(L, .30).astype(np.float32)
            for j in np.argsort(pz):
                if pz[j] < .3 or op[j] < .002: continue
                r = f2 * R[j] / pz[j]; cx, cy = W2 / 2 + f2 * (w[j] @ r_) / pz[j], H2 / 2 - f2 * (w[j] @ h_) / pz[j]; x0, x1, y0, y1 = int(max(0, cx - r)), int(min(W2, cx + r + 1)), int(max(0, cy - r)), int(min(H2, cy + r + 1))
                if x1 - x0 < 2 or y1 - y0 < 2: continue
                al = s.N[int(P[j, 12])][0]; n = al.shape[0]; an = np.radians(P[j, 13] + P[j, 14] * u[j]); ca, sa = np.cos(an), np.sin(an); X, Y = np.meshgrid((np.arange(x0, x1) + .5 - cx) / r, (np.arange(y0, y1) + .5 - cy) / r); a_ = cv2.remap(al, ((ca * X + sa * Y + 1) * (n - 1) / 2).astype(np.float32), ((-sa * X + ca * Y + 1) * (n - 1) / 2).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                a_ = np.clip(a_ * op[j] * np.clip((Z[y0:y1, x0:x1] - pz[j]) / (R[j] * .8) + .15, 0, 1) * np.clip((pz[j] - .3) / .7, 0, 1), 0, .95); q_ = a_ * T[y0:y1, x0:x1]; C[y0:y1, x0:x1] += q_[:, :, None] * L[j]; T[y0:y1, x0:x1] *= 1 - a_
            x = x * cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] + cv2.resize(C, (W, H), interpolation=cv2.INTER_LINEAR)
        D = s.D[(s.D[:, 0] <= t) & (t < s.D[:, 0] + 1.6)]
        if len(D):
            tau = .35 + 120. * D[:, 7]; pos = lambda t_: (lambda u: D[:, 1:4] + (D[:, 4:7] - GR * tau[:, None]) * (tau * (1 - np.exp(-u / tau)))[:, None] + GR * (tau * u)[:, None])(np.maximum(t_ - D[:, 0], 0)); vc = A(s.J[i].get('vcam', (0, 0, 0)), float) * .16 / IPS; a, b = pos(t - .16 / IPS) + vc, pos(t + .16 / IPS) - vc; M = np.zeros((H, W), np.float32); proj = lambda q: (lambda w: (W / 2 + f * (w @ r_) / np.maximum(w @ d, .05), H / 2 - f * (w @ h_) / np.maximum(w @ d, .05), w @ d))(q - o); xa, ya, za = proj(a); xb, yb, zb = proj(b); vu = (a[:, 2] > .004) & (za > .25) & (zb > .25) & (np.minimum(xa, xb) < W) & (np.maximum(xa, xb) > 0) & (np.minimum(ya, yb) < H) & (np.maximum(ya, yb) > 0)
            for j in np.flatnonzero(vu):
                l = f * D[j, 7] / za[j]; n = float(np.hypot(xb[j] - xa[j], yb[j] - ya[j])); mx, my = int(np.clip((xa[j] + xb[j]) / 2, 0, W - 1)), int(np.clip((ya[j] + yb[j]) / 2, 0, H - 1))
                if z[my, mx] < za[j] - .03 or n > H * (1.4 if vc.any() else .5): continue
                m = 3 + int(np.ceil(l)); x0, y0 = int(min(xa[j], xb[j])) - m, int(min(ya[j], yb[j])) - m; x1, y1 = int(max(xa[j], xb[j])) + m + 1, int(max(ya[j], yb[j])) + m + 1; p = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.line(p, (int((xa[j] - x0) * 16), int((ya[j] - y0) * 16)), (int((xb[j] - x0) * 16), int((yb[j] - y0) * 16)), 255, max(1, int(round(l))), cv2.LINE_AA, 4); u0, v0, u1, v1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
                if u1 > u0 and v1 > v0: q = p[v0 - y0:v1 - y0, u0 - x0:u1 - x0] / 255. * min(1., l) * min(1., (l + 1.) / (n + 1.) * 3. + .10) * .62 * float(np.clip((za[j] - .4) / 1.6, .12, 1)); M[v0:v1, u0:u1] = np.maximum(M[v0:v1, u0:u1], q)
            M = (M * force)[..., None]; X, Y = np.meshgrid((np.arange(W) + .5 - W / 2) / f, (H / 2 - np.arange(H) - .5) / f); D_ = d + X[..., None] * r_ + Y[..., None] * h_; D_ /= np.linalg.norm(D_, axis=2)[..., None]; x = x * (1 - M) + M * eau(s.at.lumiere(D_) * .95 + s.E * (phase(D_) * .010)[..., None], .72)
        return x
