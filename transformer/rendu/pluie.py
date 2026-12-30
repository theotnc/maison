"""Pluie du film « sous l'averse » : simulation, puis pose dans l'image à la vraie profondeur.

    python rendu/pluie.py modele ras.pkl orage.json pluie.npz      # simulation : abri, impacts sur les tôles, ruissellement (une minute)

Les gouttes suivent la loi de Marshall et Palmer (beaucoup de petites, peu de grosses) et tombent à leur vitesse limite, poussées par le vent. Une carte des hauteurs de la voiture
ou du robot, vue dans l'axe de la pluie, dit à chaque image où l'averse est arrêtée : dessous il fait sec, dessus chaque goutte éclate et rebondit selon la tôle, entraînée par
son mouvement. L'eau reçue s'écoule ensuite par les points bas. Repère de Blender, en mètres et en secondes."""
import cv2, json, os, pickle, sys, numpy as np
A = np.asarray; IPS = 24; VENT = A([-.5, 1.75]); G = 9.81; PENTE = 2.0      # PENTE : exponentielle de Marshall-Palmer (1/mm), environ 35 mm/h
chute = lambda d: 9.65 - 10.3 * np.exp(-.6 * d)      # vitesse limite (m/s) d'une goutte de d mm (Atlas)
VREF = float(chute(2.2)); PAS = .045; X0, Y0, NX, NY = -3.4, -3.0, 236, 176      # carte des hauteurs, suivie avec la voiture


def tirer_diametres(g, n, d0, dmax=5.5): return np.minimum(d0 + g.exponential(1 / PENTE, n), dmax)


def simuler(modele, pkl, film, sortie, n_pts=280000, seed=4):
    P, os_, E, N = pickle.load(open(pkl, 'rb')); J = json.load(open(film))[1:]; n = len(J); g = np.random.default_rng(seed); OBJ = [(o, b) for m in modele.split(',') for b in [np.memmap(m + '/robot.bin', np.uint8, 'r')] for o in json.load(open(m + '/robot.json'))['objets']]; K = [k for k in P]; IG = {k: i for i, k in enumerate(K)}
    # points des surfaces, répartis selon l'aire, avec leur normale
    S = []
    for o, B in OBJ:      # plusieurs modèles séparés par des virgules : le robot, puis son canon
        if o['g'] not in IG: continue
        v = np.frombuffer(B[o['p']:o['p'] + o['n'] * 12].tobytes(), np.float32).reshape(-1, 3); f = np.frombuffer(B[o['f']:o['f'] + o['i'] * 4].tobytes(), np.uint32).reshape(-1, 3); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; S.append((IG[o['g']], a, b - a, c - a))
    ar = [np.linalg.norm(np.cross(s[2], s[3]), axis=1) / 2 for s in S]; tot = sum(x.sum() for x in ar); Q, M, I = [], [], []
    for (k, a, b, c), w in zip(S, ar):
        m = g.poisson(n_pts * w.sum() / tot)
        if not m: continue
        i = g.choice(len(w), m, p=w / w.sum()); u = g.random((m, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; nn = np.cross(b[i], c[i]); Q.append(a[i] + b[i] * u[:, :1] + c[i] * u[:, 1:]); M.append(nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]); I.append(np.full(m, k))
    Q, M, I = np.concatenate(Q).astype(np.float32), np.concatenate(M).astype(np.float32), np.concatenate(I); print(len(Q), 'points sur', round(tot, 1), 'm²', flush=True)
    # mouvement rigide de chaque pièce, retrouvé sur ses points repères
    Pc = [P[k] for k in K]; c0 = A([p.mean(0) for p in Pc]); R = np.zeros((n + 2, len(K), 3, 3), np.float32); t = np.zeros((n + 2, len(K), 3), np.float32)
    for j in range(n + 2):
        c1 = A([N[j][k].mean(0) for k in K]); H = A([(p - a).T @ (N[j][k] - b) for p, k, a, b in zip(Pc, K, c0, c1)]); U, _, V = np.linalg.svd(H); s = np.sign(np.linalg.det(np.einsum('nij,njk->nik', U, V))); V = V.copy(); V[:, 2] *= s[:, None]; r = np.einsum('nij,njk->nik', U, V).transpose(0, 2, 1); R[j] = r; t[j] = c1 - np.einsum('nij,nj->ni', r, c0)
    ph = [np.concatenate([np.frombuffer(B[o['p']:o['p'] + o['n'] * 12].tobytes(), np.float32).reshape(-1, 3) for o, B in OBJ if o['g'] == q and o['m'] in ('verre_optique', 'reflecteur', 'phare')]).mean(0) for q in ('face_d', 'face_g')]; ax = R[1, IG['face_d']].T @ A([-1, 0, -.045])
    W3 = np.r_[VENT, -VREF]; W3 /= np.linalg.norm(W3); hm = np.zeros((n, NX, NY), np.uint16); imp, gou, phares = [], [], np.zeros((n, 2, 6), np.float32); flux = PENTE and 8000 / PENTE * np.exp(-PENTE * 1.5) * VREF; aire = PAS * PAS / IPS; k3 = np.ones((3, 3), np.uint8); bas = [np.flatnonzero(I == i) for i in range(len(K))]; recu = np.zeros(len(K))
    cle = json.load(open(film))[0]['_'].get('cle', dict(az=-114., haut=5.)); from ambiance import Brouillard as Br; az_, ha = np.radians(cle['az']), np.radians(cle['haut']); S3 = A([np.cos(az_) * np.cos(ha), np.sin(az_) * np.cos(ha), np.sin(ha)]); U3 = A([-np.sin(az_), np.cos(az_), 0]); V3 = np.cross(S3, U3); om = np.full((n, Br.NU, Br.NV), -32000, np.int16)      # le corps vu depuis le soleil : le brouillard y lit son ombre
    for i in range(n):
        j = i + 1; q = np.einsum('nij,nj->ni', R[j][I], Q) + t[j][I]; xy = q[:, :2] + VENT * (q[:, 2:] / VREF); dx = round(J[i]['avance'] / PAS) * PAS; a, b = np.floor((xy[:, 0] - dx - X0) / PAS).astype(int), np.floor((xy[:, 1] - Y0) / PAS).astype(int); ok = np.flatnonzero((a >= 0) & (a < NX) & (b >= 0) & (b < NY) & (q[:, 2] > .02)); o = ok[np.argsort(q[ok, 2], kind='stable')]; haut = np.full(NX * NY, -1); haut[a[o] * NY + b[o]] = o; z = np.where(haut >= 0, q[haut, 2], 0).reshape(NX, NY).astype(np.float32); z = np.maximum(z, cv2.morphologyEx(z, cv2.MORPH_CLOSE, k3)); hm[i] = (z * 1000).astype(np.uint16)
        qs = q - A([round(J[i]['avance'] / PAS) * PAS, 0, 0]); a, b = np.floor((qs @ U3 - Br.U0) / Br.PAS_U).astype(int), np.floor((qs @ V3 - Br.V0) / Br.PAS_U).astype(int); ok = (a >= 0) & (a < Br.NU) & (b >= 0) & (b < Br.NV); np.maximum.at(om[i], (a[ok], b[ok]), np.round(qs[ok] @ S3 * 100).astype(np.int16)); om[i] = cv2.morphologyEx(om[i], cv2.MORPH_CLOSE, k3)
        c = np.flatnonzero(haut >= 0); m = g.poisson(flux * aire, len(c)); e = np.repeat(haut[c], m); nn = np.einsum('nij,nj->ni', R[j][I[e]], M[e]); nn *= -np.sign(nn @ W3)[:, None]; u = (np.einsum('nij,nj->ni', R[j + 1][I[e]], Q[e]) + t[j + 1][I[e]] - q[e]) * IPS if j < n + 1 else np.zeros_like(nn); imp.append(np.c_[(i + g.random(len(e))) / IPS, q[e], nn, u, tirer_diametres(g, len(e), 1.5)].astype(np.float32)); recu = recu * .97 + np.bincount(I[e], minlength=len(K))
        w = recu ** .7; w /= max(w.sum(), 1e-9)      # l'eau reçue repart par les points bas de la pièce
        for x in g.choice(len(K), g.poisson(46 * 24 / IPS), p=w) if w.sum() > .5 else ():
            y = bas[x]
            if len(y): h = q[y, 2]; r = y[int(np.argmin(h + g.exponential(.04 * (np.ptp(h) + .02), len(h))))]; gou.append((( i + g.random()) / IPS, *q[r], *((np.einsum('ij,j->i', R[j + 1][x], Q[r]) + t[j + 1][x] - q[r]) * IPS * .8 + g.normal(0, .06, 3)), g.uniform(2.6, 4.6)))
        for s in range(2): x = IG[('face_d', 'face_g')[s]]; phares[i, s] = np.r_[R[j][x] @ ph[s] + t[j][x], R[j][x] @ ax]
    imp = np.concatenate(imp); gou = A(gou, np.float32); np.savez_compressed(sortie, ombre=om, hm=hm, imp=imp, gou=gou, phares=phares, avance=A([round(e['avance'] / PAS) * PAS for e in J], np.float32)); print(len(imp), 'impacts,', len(gou), 'gouttes de ruissellement ; surface mouillée debout', round(float((hm[-1] > 60).sum() * PAS ** 2), 1), 'm²', flush=True)


class Traits:
    """Accumule des traits fins de transparences différentes, par paliers."""
    def __init__(s, H, W, n=14): s.H, s.W, s.n = H, W, n; s.M = np.zeros((H, W), np.float32)
    def poser(s, xa, ya, xb, yb, a, l):
        if not len(xa): return
        q = np.clip(np.round((np.log2(np.maximum(a, 1e-4)) + 10) * 1.6), 0, 16).astype(int); e = np.clip(np.round(l), 1, 9).astype(int); L = (np.stack([np.stack([xa, ya], 1), np.stack([xb, yb], 1)], 1) * 16).astype(np.int32)[:, :, None].transpose(0, 1, 2, 3)
        for c in np.unique(q * 16 + e):
            k = np.flatnonzero(q * 16 + e == c); p = np.zeros((s.H, s.W), np.uint8); cv2.polylines(p, list(L[k]), False, 255, int(c % 16), cv2.LINE_AA, 4); s.M += (1 - s.M) * p * (2 ** (c // 16 / 1.6 - 10) / 255.)


class Pluie:
    COUCHES = ((7., 6., 1.3, .9, 3.6), (22., 11., 2.1, 3.4, 11.), (64., 20., 3.4, 10.5, 34.))      # côté et hauteur de la boîte (m), plus petite goutte (mm), profondeurs montrées
    def __init__(s, npz, film, atmo, az=-17., elev=8.5, soleil=(6.2, 3.4, 1.5), densite=.6):
        D = np.load(npz); s.hm, s.imp, s.gou, s.ph, s.av = D['hm'], D['imp'], D['gou'], D['phares'], D['avance']; s.J = json.load(open(film)); s.sur = s.J[0]['_'].get('surcadre', 1.); s.visible = float(os.environ.get('PLUIE', 1. if abs(az) < 60 else 6.)); s.eclat = .012 * s.visible / 6.;      # éclairée de côté, une goutte brille bien moins qu'à contre-jour
        nv = s.J[0]['_'].get('niveau', 1.); pr = s.J[0]['_'].get('prise', {}); s.gr = 0 if pr.get('genre') == 'robot' else 1000 * sum(map(ord, pr.get('nom', ''))); s.J = s.J[1:]; s.at = atmo; a, e = np.radians(az), np.radians(elev); s.S = A([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); s.E = A(soleil) * nv; s.C = []; g = np.random.default_rng(21 + s.gr); s.F = densite
        for c, h, d0, _, _ in s.COUCHES: n = int(8000 / PENTE * np.exp(-PENTE * d0) * c * c * h * densite); d = tirer_diametres(g, n, d0).astype(np.float32); s.C.append((g.random((n, 3)).astype(np.float32) * A([c, c, h], np.float32), d, chute(d).astype(np.float32)))
        s.r = g.random((65536, 5)).astype(np.float32); s.o = np.argsort(s.imp[:, 0]); s.imp = s.imp[s.o]
    def abri(s, i, x, y):
        a, b = np.floor((x - s.av[i] - X0) / PAS).astype(int), np.floor((y - Y0) / PAS).astype(int); ok = (a >= 0) & (a < NX) & (b >= 0) & (b < NY); h = np.zeros(len(x), np.float32); h[ok] = s.hm[i][a[ok], b[ok]] * .001; return h
    def poser(s, x, z, i, force=1.):
        from etalonnage import repere; from embruns import eau
        t = (i + .0) / IPS; e = s.J[i]; o, d, r, h, k = repere(e['cam']); H, W = z.shape; f = H / 2 / k; loin, pres, feu, dore = Traits(H, W), Traits(H, W), Traits(H, W), Traits(H, W); air = getattr(s, 'air', None); ouv = 1 / 96.; F = 12. * s.sur / k; flou = lambda q: F * F * np.abs(q - e['mise']) / (e['ouv'] * q * (1000 * e['mise'] - F)) / (24 * s.sur) * H      # diamètre du flou de mise au point (pixels)
        def vue(p): w = p - o; q = w @ d; m = np.maximum(q, .05); return W / 2 + f * (w @ r) / m, H / 2 - f * (w @ h) / m, q
        vc = A(e.get('vcam', (0, 0, 0)), float) * ouv      # caméra embarquée : la pluie file à la vitesse de la voiture
        def tracer(a, b, dia, gain, lueur=None, marge=.0, soleil=None):
            xa, ya, za = vue(a + vc); xb, yb, zb = vue(b - vc); ok = np.flatnonzero((za > .22) & (zb > .22) & (np.maximum(xa, xb) > 0) & (np.minimum(xa, xb) < W) & (np.maximum(ya, yb) > 0) & (np.minimum(ya, yb) < H) & (a[:, 2] > 0) & (b[:, 2] > 0))
            if not len(ok): return
            xa, ya, za, xb, yb, zb = (v[ok] for v in (xa, ya, za, xb, yb, zb)); m = z[np.clip((ya + yb) / 2, 0, H - 1).astype(int), np.clip((xa + xb) / 2, 0, W - 1).astype(int)]; v = np.flatnonzero(m > (za + zb) / 2 - marge); ok = ok[v]; xa, ya, za, xb, yb = xa[v], ya[v], za[v], xb[v], yb[v]; l = f * dia[ok] * .001 / za; cf = flou(za); l1 = l + .30 * cf; al = np.minimum(1, 1.5 * np.maximum(l, .6) / (np.maximum(l, .6) + .6 * cf)) * np.clip(np.minimum(1, l) ** .8 * (gain[ok] if np.ndim(gain) else gain), 0, .9) * force; q = za < 1.7
            loin.poser(xa[~q], ya[~q], xb[~q], yb[~q], al[~q], l1[~q]); pres.poser(xa[q], ya[q], xb[q], yb[q], al[q] * .25, l1[q])
            if lueur is not None:
                g = lueur[ok]; c = np.flatnonzero(g > .02)
                if len(c): feu.poser(xa[c], ya[c], xb[c], yb[c], np.clip(np.minimum(1, l[c]) ** .8 * g[c], 0, .9) * force, l[c])
            if soleil is not None:      # la goutte accroche le soleil rasant, sauf dans l'ombre du parapet ou du robot
                g = soleil[ok]; c = np.flatnonzero(g > .02)
                if len(c): dore.poser(xa[c], ya[c], xb[c], yb[c], np.clip(np.maximum(np.minimum(1, l[c]), .12) ** .8 * g[c], 0, .9) * force, .7 * l1[c])
        # ---- les gouttes qui tombent
        for (c, haut, _, d0, d1), (p0, dia, v) in zip(s.COUCHES, s.C):
            p = np.empty_like(p0); ce = o + d * (d0 + d1) / 2.4
            for u in (0, 1): p[:, u] = (p0[:, u] + VENT[u] * t - ce[u] + c / 2) % c + ce[u] - c / 2
            p[:, 2] = (p0[:, 2] - v * t) % haut; w = p - o; q = w @ d; ok = np.flatnonzero((q > max(d0, .25)) & (q < d1) & (np.abs(w @ r) < q * k * W / H * 1.05 + .1) & (np.abs(w @ h) < q * k * 1.05 + .2)); p, w, q, vv, dd = p[ok], w[ok], q[ok], v[ok], dia[ok]; sol = p[:, :2] + VENT * (p[:, 2:] / vv[:, None]); ok = p[:, 2] > s.abri(i, sol[:, 0], sol[:, 1]); p, vv, dd = p[ok], vv[ok], dd[ok]
            u = np.c_[np.broadcast_to(VENT, (len(p), 2)), -vv].astype(np.float32) * ouv; lu = np.zeros(len(p), np.float32)
            if e['phares'] > .05:      # la pluie s'allume dans le faisceau des phares
                for n in range(2): w = p - s.ph[i, n, :3]; l = np.linalg.norm(w, axis=1); co = (w @ s.ph[i, n, 3:]) / np.maximum(l, .05); lu += np.exp(-((1 - co) / .035)) * (co > 0) / (1 + (l / 3.5) ** 2)
            fo = np.clip((q[ok] - d0) / max(.12 * d0, .3), 0, 1) * np.clip((d1 - q[ok]) / (.12 * d1), 0, 1); tracer(p - u, p + u, dd, (.012 if d1 < 5 else .022 if d1 < 20 else .052) * s.visible * fo, lu * .022 * min(1.6, e['phares']) * fo, 0., None if air is None else (air.soleil(p.astype(np.float32), i) + .18) * fo * (.13 if d1 < 5 else .22 if d1 < 20 else .30))
        # ---- ce qui frappe les tôles : couronne de gouttelettes entraînée par la pièce
        a, b = np.searchsorted(s.imp[:, 0], (t - .24, t + .5 / IPS)); q = s.imp[a:b]; n = 5
        if len(q):
            w = q[:, 1:4] - o; m = (w @ d > .3) & (w @ d < 14); idx = (np.arange(a, b)[m] * 7) % 65536; q = q[m]; age = t - q[:, 0]
            for c in range(n):
                g = s.r[(idx + c * 9973) % 65536]; tg = np.stack([g[:, 0] - .5, g[:, 1] - .5, g[:, 2] - .5], 1); tg -= (tg * q[:, 4:7]).sum(1)[:, None] * q[:, 4:7]; tg /= np.maximum(np.linalg.norm(tg, axis=1), 1e-3)[:, None]; v0 = q[:, 4:7] * (.25 + .75 * g[:, 3:4] ** 2) + tg * (.12 + .55 * g[:, 4:5]) + q[:, 7:10] * .6; vie = .06 + .12 * g[:, 0]; ok = np.flatnonzero((age > -.02) & (age < vie)); T_ = np.maximum(age[ok], 0)[:, None]; pos = lambda u: q[ok, 1:4] + q[ok, 4:7] * .004 + v0[ok] * u - A([0, 0, G / 2]) * u * u; tracer(pos(np.maximum(T_ - ouv * .6, 0)), pos(T_ + ouv * .6), q[ok, 10] * (.16 + .24 * g[ok, 1]), .50 * (1 - np.clip(T_[:, 0] / vie[ok], 0, 1)) ** .5, None, .02)
        # ---- ruissellement : l'eau quitte les points bas
        q = s.gou[(s.gou[:, 0] <= t) & (t < s.gou[:, 0] + 1.1)]
        if len(q): u = (t - q[:, 0])[:, None]; pos = lambda u: q[:, 1:4] + q[:, 4:7] * u - A([0, 0, G / 2]) * u * u; tracer(pos(np.maximum(u - ouv, 0)), pos(u + ouv), q[:, 7] * .7, .17)
        # ---- ce qui frappe la route : chaque goutte creuse et relève une petite couronne
        for j in range(max(0, i - 5 * IPS // 24), i + 1):
            g = np.random.default_rng(9000 + j + s.gr); n = int(4200 * 24 / IPS * s.F * min(1.3, 2 * np.arctan(k * W / H) / 1.6)); R_ = .7 + 10. * g.random(n) ** .9; an = np.arctan2(d[1], d[0]) + (g.random(n) - .5) * 2 * np.arctan(k * W / H) * 1.25; p = np.stack([o[0] + R_ * np.cos(an), o[1] + R_ * np.sin(an), np.full(n, .004)], 1); k0 = np.flatnonzero(s.abri(j, p[:, 0], p[:, 1]) < .05); p = p[k0]; n = len(p); t0 = (j + g.random(n)) / IPS; dia = tirer_diametres(g, n, 1.5); age = t - t0
            for c in range(5): az_ = g.random(n) * 6.283; el = np.radians(40 + 42 * g.random(n)); v0 = (.35 + .60 * g.random(n)) * (dia / 2.4) ** .5; v3 = np.stack([v0 * np.cos(az_) * np.cos(el), v0 * np.sin(az_) * np.cos(el), v0 * np.sin(el)], 1); ok = np.flatnonzero((age >= 0) & (age < 2 * v3[:, 2] / G)); T_ = age[ok][:, None]; pos = lambda u: p[ok] + v3[ok] * u - A([0, 0, G / 2]) * u * u; tracer(pos(np.maximum(T_ - ouv * .6, 0)), pos(T_ + ouv * .6), dia[ok] * (.12 + .22 * g.random(len(ok))), .58 * np.clip((R_[k0][ok] - .8) / 1.8, .1, 1), None, .05)
        X, Y = np.meshgrid((np.arange(W) + .5 - W / 2) / f, (H / 2 - np.arange(H) - .5) / f); D_ = d + X[..., None] * r + Y[..., None] * h; D_ /= np.linalg.norm(D_, axis=2)[..., None]; ph = .35 + 9. * np.clip(D_ @ s.S, 0, 1) ** 20; L = eau(s.at.lumiere(D_) * 1.02 + s.E * (ph * .035)[..., None], .45)
        M = loin.M; M = np.maximum(M, .55 * cv2.GaussianBlur(M, (0, 0), H / 260)); N = cv2.GaussianBlur(pres.M, (0, 0), H / 480); M = (1 - (1 - np.clip(M, 0, 1)) * (1 - np.clip(N, 0, .6)))[..., None]; return x * (1 - M) + M * L + (0 if air is None else dore.M[..., None] * air.E * s.eclat) + (feu.M * 1.6)[..., None] * A([1., .92, .78])


if __name__ == '__main__': simuler(*sys.argv[1:5])
