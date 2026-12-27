"""Bande-son du film, calée sur l'animation : python rendu/son.py ras.pkl ras.json orage.json pluie.npz dossier_sons sortie.wav

Rien n'est posé à la main sur l'image : les pièces qui s'arrêtent net claquent, leur vitesse fait chanter les vérins, les mains et les pieds frappent quand ils touchent la route, le moteur suit la vitesse
de la Jeep. Chaque source s'éloigne, se décale à gauche ou à droite et s'étouffe selon sa place devant la caméra du plan. dossier_sons : archives CC0 d'OpenGameArt (pluie, orage, métal), une par sous-dossier."""
import glob, json, os, pickle, subprocess, sys, numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt
FE, IPS = 48000, 24; A = np.asarray; b3 = lambda v: A([v[0], -v[2], v[1]], float); rng = np.random.default_rng(7)


def lire(f):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '2', '-ar', str(FE), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float); return x / max(np.abs(x).max(), 1e-6)


def filtre(x, bas=None, haut=None, o=2):
    f = butter(o, [bas, haut], 'band', fs=FE, output='sos') if bas and haut else butter(o, bas or haut, 'high' if bas else 'low', fs=FE, output='sos'); return sosfilt(f, x, axis=0)


class Mixage:
    def __init__(s, n, J): s.n = n; s.J = J; s.x = np.zeros((n, 2)); s.r = np.zeros((n, 2))
    def place(s, i, p, ref=3.):
        """Gain, retard, panoramique et éclat d'un bruit au point p vu par la caméra de l'image i."""
        c = s.J[min(max(int(i), 0), len(s.J) - 1)]['cam']; o, v = b3(c['p']), b3(c['c']); d = (v - o) / np.linalg.norm(v - o); r = np.cross(d, [0, 0, 1.]); w = A(p) - o; l = np.linalg.norm(w); return min(1.6, ref / max(l, .8)), l / 340., float(np.clip(w @ r / max(l, .1), -1, 1)) * .75, float(np.clip(16000 * np.exp(-l / 26.), 1800, 16000))
    def pose(s, x, t, g=1., pan=0., salle=.25):
        a = int(t * FE); x = x if x.ndim == 2 else np.repeat(x[:, None], 2, 1); q = max(0, -a); x = x[q:]; a = max(a, 0); m = min(len(x), s.n - a)
        if m > 0: th = (pan + 1) * np.pi / 4; y = x[:m] * g * A([np.cos(th), np.sin(th)]) * 1.414; s.x[a:a + m] += y; s.r[a:a + m] += y * salle


def rue(d=2.4):
    """Réponse d'une avenue entre des immeubles : premiers échos des façades, puis traîne qui s'assourdit."""
    n = int(d * FE); t = np.arange(n) / FE; h = rng.normal(0, 1, (n, 2)) * np.exp(-t * 3.1)[:, None]; h = .55 * filtre(h, haut=2600) + .45 * filtre(h, haut=6500) * np.exp(-t * 4)[:, None]; h[:int(.018 * FE)] = 0
    for e, g in ((.024, 5.), (.058, 4.), (.071, 3.4), (.118, 2.6), (.152, 2.)): k = int(e * FE); h[k, 0] += g * rng.uniform(.5, 1); h[k + 97, 1] += g * rng.uniform(.5, 1)
    return h / np.sqrt((h ** 2).sum(0)).max()


def pont(d=1.5):
    """Réponse d'un tablier à ciel ouvert : l'écho sec des séparateurs, puis presque rien, un retour lointain de la ville."""
    n = int(d * FE); t = np.arange(n) / FE; h = rng.normal(0, 1, (n, 2)) * np.exp(-t * 6.5)[:, None]; h = .7 * filtre(h, haut=1800) + .3 * filtre(h, haut=5200) * np.exp(-t * 9)[:, None]; h[:int(.012 * FE)] = 0
    for e, g in ((.021, 4.), (.044, 2.6), (.71, .30), (.94, .22)): k = int(e * FE); h[k, 0] += g * rng.uniform(.6, 1); h[k + 97, 1] += g * rng.uniform(.6, 1)
    return h / np.sqrt((h ** 2).sum(0)).max()


def vent(n):
    """Le vent sur le pont : un souffle grave par rafales lentes, et son sifflement dans la main courante."""
    t = np.arange(n) / FE; r = rng.normal(0, 1, (n, 2)); g = np.interp(t, np.arange(0, n / FE + 2, 1.1), rng.uniform(.35, 1., int((n / FE + 2) / 1.1) + 1))[:, None]; f = filtre(r, 45, 420); s_ = filtre(rng.normal(0, 1, (n, 2)), 610, 760); return (f / f.std() * .035 + s_ / s_.std() * .0045 * g ** 2) * g


def coup(force):
    """Le poids : une onde grave qui descend, saturée, avec le choc sec de l'enrobé."""
    n = int(1.5 * FE); t = np.arange(n) / FE; f = 31 + 46 * np.exp(-t * 13); x = np.sin(2 * np.pi * np.cumsum(f) / FE) * np.exp(-t * 3.4); x = np.tanh(x * (1.4 + 1.6 * force)); c = filtre(rng.normal(0, 1, n), 70, 900) * np.exp(-t * 26) * .55; g = filtre(rng.normal(0, 1, n), 900, 5200) * np.exp(-t * 11) * .10; return (x + c + g) * (1 - np.exp(-t * 900))


def moteur(v, regime):
    """Quatre cylindres diesel : une explosion par demi-tour, son souffle grave et son cliquetis."""
    n = len(v); ph = np.cumsum(regime / 60 * 2) / FE; k = np.floor(ph); fr = ph - k; cyl = (k.astype(int) % 4); al = A([1., .86, .95, .80])[cyl] * (1 + .10 * rng.normal(0, 1, int(k[-1]) + 2)[k.astype(int)]); T = np.maximum(regime / 60 * 2, 1); s = fr / T
    gr = np.sin(2 * np.pi * 46 * s) * np.exp(-s * 34) + .7 * np.sin(2 * np.pi * 92 * s + .5) * np.exp(-s * 46) + .4 * np.sin(2 * np.pi * 171 * s) * np.exp(-s * 60); cl = filtre(rng.normal(0, 1, n), 1500, 4200) * np.exp(-s * 210) * .55 + filtre(rng.normal(0, 1, n), 500, 1300) * np.exp(-s * 95) * .5; so = filtre(rng.normal(0, 1, n), 90, 420) * .16; return np.tanh((gr * al + cl * al + so) * 1.1)


def nappe(t, f0, d, monte=.6):
    """Cuivres graves de synthèse : scies désaccordées qui s'ouvrent puis se referment."""
    u = np.arange(int(d * FE)) / FE; x = np.zeros((len(u), 2))
    for h, g in ((1, 1.), (2, .7), (3, .28), (4, .20)):
        for dt in (-.0045, -.0012, .0016, .0051): p = rng.random(); w = 2 * ((u * f0 * h * (1 + dt) + p) % 1) - 1; x[:, 0 if dt < 0 else 1] += g * w; x[:, 1 if dt < 0 else 0] += .45 * g * w
    o = np.clip(u / monte, 0, 1) ** 1.6 * np.exp(-np.maximum(u - monte, 0) * 1.5); a, b = filtre(x, haut=190, o=2), filtre(x, haut=1150, o=2); return np.tanh((a + b * (o ** 2)[:, None] * .55) * o[:, None] * .55)


def composer(pkl, ras, film, npz, sons, sortie):
    P, os_, E, N = pickle.load(open(pkl, 'rb')); T = json.load(open(ras))[0]; T = T.get('_', T); J = json.load(open(film)); co = J[0]['_']['coupes']; J = J[1:]; n = len(J); M = Mixage(int((n / IPS) * FE), J); S = lambda m: [lire(f) for f in sorted(glob.glob(f'{sons}/{m}'))]; te = np.arange(M.n) / FE; im = te * IPS; courbe = lambda v: np.interp(im, np.arange(n) + .5, v); fondu = lambda x, d=.02: x * np.minimum(1, np.minimum(np.arange(len(x)), len(x) - 1 - np.arange(len(x))) / (d * FE))[:, None]
    # ---- l'averse : lit enregistré, plus proche quand la caméra est au ras du sol, et gouttes sur la tôle
    lit = S('Rain_OGG/*.ogg'); L = max(lit, key=len); L = np.concatenate([L] * int(np.ceil(M.n / len(L)))) if len(L) < M.n else L; M.x += filtre(L[:M.n], 120) * .40; B = filtre(rng.normal(0, 1, (M.n, 2)), 900, 7500) * .024; M.x += B
    D = np.load(npz); q = D['imp']; q = q[rng.random(len(q)) < .30]; y = np.zeros((M.n, 2))
    for k in range(0, n, 2):
        w = q[(q[:, 0] >= k / IPS) & (q[:, 0] < (k + 2) / IPS)]; c = J[k]['cam']; o, v = b3(c['p']), b3(c['c']); d = (v - o) / np.linalg.norm(v - o); r = np.cross(d, [0, 0, 1.]); u = w[:, 1:4] - o; l = np.linalg.norm(u, axis=1) + .3; a = np.minimum((w[:, 0] * FE).astype(int), M.n - 1); g = (w[:, 10] / 3.) ** 2 * (2.2 / np.maximum(l, 1.2)) ** 1.5 * rng.uniform(.3, 1, len(w)); p = np.clip(u @ r / l, -1, 1); np.add.at(y[:, 0], a, g * (1 - p) / 2); np.add.at(y[:, 1], a, g * (1 + p) / 2)
    u = np.arange(int(.05 * FE)) / FE; gr = (np.sin(2 * np.pi * 2350 * u) * np.exp(-u * 190) + .7 * np.sin(2 * np.pi * 3870 * u + 1) * np.exp(-u * 260) + .8 * np.sin(2 * np.pi * 760 * u) * np.exp(-u * 120)) + rng.normal(0, .5, len(u)) * np.exp(-u * 700); y = fftconvolve(y, gr[:, None], axes=0)[:M.n]; M.x += y / max(np.abs(y).max(), 1e-9) * .10
    # ---- l'orage : un roulement lointain au début, le grand coup quand il se dresse face à nous
    to = lire(f'{sons}/orage/rain-thunder.ogg'); e = np.convolve((to ** 2).sum(1), np.ones(4800) / 4800, 'same'); k = int(np.argmax(e)); a = max(0, k - int(.35 * FE)); to = filtre(to, haut=2400); M.pose(fondu(to[a:a + int(9 * FE)], .3), .2, .16, -.3, .3); M.pose(fondu(to[a:a + int(8 * FE)], .15), co[5] / IPS - .30, .80, .15, .4)
    # ---- la Jeep : moteur, eau chassée par les pneus, freinage, coupure du contact quand elle se déplie
    v = A([e['v'] for e in E[1:n + 1]]); av = A([e['avance'] for e in E[1:n + 1]]); t0 = next(i for i in range(n) if J[i]['t'] > 0); g, pa, lu = zip(*[(lambda z: (z[0], z[2], z[3]))(M.place(i, (av[i] - .6, 0, .7), 5.)) for i in range(n)]); g, pa = courbe(g), courbe(pa); V = courbe(v); re = 820 + 1500 * np.clip(V / 15.5, 0, 1) ** .8; k = np.clip((im - t0 - 4) / 26, 0, 1); mo = moteur(V, np.maximum(re * (1 - .75 * k), 60)) * (1 - k) ** 1.5; pr = np.clip(g / 1.1, 0, 1); mo = filtre(mo, haut=420) * .9 + filtre(mo, haut=5200) * pr * .8; pa_ = (pa + 1) * np.pi / 4; X = mo[:, None] * np.c_[np.cos(pa_), np.sin(pa_)] * g[:, None] * .52; M.x += X; M.r += X * .3
    ro = filtre(rng.normal(0, 1, (M.n, 2)), 500, 6800) * (np.clip(V / 15.5, 0, 1) ** 1.3 * np.clip(g, 0, 1.2) ** 1.2)[:, None] * .20 + filtre(rng.normal(0, 1, (M.n, 2)), 60, 260) * (np.clip(V / 15.5, 0, 1) * g)[:, None] * .5; M.x += ro; M.r += ro * .2
    dv = np.clip(-np.gradient(v) * IPS / 8, 0, 1); fr = filtre(rng.normal(0, 1, M.n), 700, 2300) * courbe(np.convolve(dv, np.ones(5) / 5, 'same')) * g * .10; M.x += fr[:, None]
    # ---- les pièces : vitesse de chacune, arrêts nets, et chant des vérins
    G = [k for k in P if len(P[k]) > 3]; C = A([[N[i][k].mean(0) for k in G] for i in range(n + 2)]); R = np.zeros((n + 2, len(G)))
    for j, k in enumerate(G): p = A([N[i][k][::max(1, len(N[i][k]) // 24)] for i in range(n + 2)]); R[1:, j] = np.sqrt((np.diff(p, axis=0) ** 2).sum(2)).mean(1) * IPS
    ta = A([np.linalg.norm(np.ptp(P[k], axis=0)) for k in G]); R[: t0 + 1] = 0; ac = lire(f'{sons}/100-CC0-wood-metal-SFX/metal_slam_01.ogg'); petits = S('100-CC0-wood-metal-SFX/metal_hit_*.ogg') + S('sfx_100_v2/sfx100v2_metal_0*.ogg') + S('100-CC0-wood-metal-SFX/hammer_*.ogg') + S('100-CC0-SFX_0/tools_*.ogg'); gros = S('100-CC0-SFX_0/slam_*.ogg') + S('sfx_100_v2/sfx100v2_metal_hit_*.ogg') + S('100-CC0-SFX_0/metal_*.ogg') + [ac]; clic = S('100-CC0-SFX_0/switch_*.ogg') + S('100-CC0-wood-metal-SFX/lock_open_*.ogg') + S('100-CC0-SFX_0/spring_0[1-6].ogg'); ev = []
    for j in range(len(G)):
        for i in range(t0 + 3, n - 1):
            h = R[i - 3:i, j].max(); d = h - R[i + 1, j]
            if h > .55 and d > .55 * h and d >= max(R[q - 3:q, j].max() - R[q + 1, j] for q in range(max(t0 + 3, i - 3), min(n - 1, i + 4))): ev.append((i, d * ta[j] ** .7, j))
    ev.sort(key=lambda e: -e[1]); pris = np.zeros(n + 10); nb = 0; ref = np.percentile([e[1] for e in ev], 96) if ev else 1.
    for i, f, j in ev:
        if pris[max(0, i - 1):i + 2].sum() >= 4 or nb >= 230: continue
        pris[i] += 1; nb += 1; f = min(1.2, f / ref); g_, ret, pa, lu = M.place(i, C[i, j], 4.2); s = (gros if f > .45 else petits)[int(rng.integers(len(gros if f > .45 else petits)))]; h = rng.uniform(.72, .92) if f > .45 else rng.uniform(.85, 1.2); s = s[:int(1.6 * FE)]; u = np.arange(0, len(s) - 1, h); s = np.stack([np.interp(u, np.arange(len(s)), s[:, c]) for c in (0, 1)], 1); M.pose(filtre(fondu(s, .004), haut=lu), i / IPS + rng.uniform(0, .04) + ret, .50 * (.18 + .82 * f) * g_, pa, .35)
        if f > .5: M.pose(filtre(coup(.3), haut=300) * .5, i / IPS + ret, .32 * f * g_, pa, .1)
        if rng.random() < .35: s = clic[int(rng.integers(len(clic)))][:int(.7 * FE)]; M.pose(fondu(s, .004), i / IPS - rng.uniform(.08, .2), .16 * g_, pa, .2)
    en = np.zeros((n, 3)); ax = np.quantile(R[t0 + 3:], .9)
    for i in range(n): w = R[i + 1] * ta ** .5; c = (C[i + 1] * w[:, None]).sum(0) / max(w.sum(), 1e-6); g_, _, pa, _ = M.place(i, c if w.sum() > 1e-3 else (0, 0, 1.5), 3.4); en[i] = w.mean() * g_, pa, np.clip(np.percentile(R[i + 1], 92) / 3., 0, 1)
    f = np.convolve(en[:, 0], np.ones(3) / 3, 'same'); f = courbe(f / max(np.percentile(f, 98), 1e-6)).clip(0, 1.3); hi = courbe(np.convolve(en[:, 2], np.ones(5) / 5, 'same')); pa = (courbe(en[:, 1]) + 1) * np.pi / 4; st = np.c_[np.cos(pa), np.sin(pa)]
    for fo, de, gn in ((118., 260., .050), (173., 410., .034), (242., 660., .020)): p = np.cumsum(fo + de * hi + 6 * np.sin(2 * np.pi * 5.3 * te)) / FE; w = np.tanh(2.2 * (np.sin(2 * np.pi * p) + .5 * np.sin(4 * np.pi * p + .4) + .25 * np.sin(14 * np.pi * p))); X = filtre(w, 150, 3400)[:, None] * st * (f ** 1.4 * gn)[:, None]; M.x += X; M.r += X * .4
    for nom, gn in (('sfx_loops/pump_01.ogg', .16), ('sfx_loops/machine_05.ogg', .10), ('sfx_100_v2/sfx100v2_loop_machine_02.ogg', .09)): b = lire(f'{sons}/{nom}'); b = np.concatenate([b] * int(np.ceil(M.n / len(b))))[:M.n]; X = b * (f ** 1.2 * gn)[:, None] * st; M.x += X; M.r += X * .3
    # ---- les appuis : tout le poids passe dans la route
    ec = S('100-CC0-SFX_0/splash_*.ogg') + S('sfx_100_v2/sfx100v2_footstep_wet_*.ogg'); ap = T.get('appuis', [])
    for k, a in enumerate(ap):
        g_, ret, pa, lu = M.place(a['i'], a['p'], 9.); g_ = min(g_, 1.1); f = min(1.25, .55 + abs(a['v']) * .16) * (1.2 if a['bout'][:4] == 'pied' else 1.); t = a['i'] / IPS + ret * .5; M.pose(coup(f), t, 1.15 * f * min(g_, 1.2), pa * .4, .45); s = gros[(k * 5) % len(gros)][:int(1.8 * FE)]; u = np.arange(0, len(s) - 1, .62); s = np.stack([np.interp(u, np.arange(len(s)), s[:, c]) for c in (0, 1)], 1); M.pose(filtre(fondu(s, .004), haut=lu), t, .80 * f * g_, pa, .5); s = ec[k % len(ec)]; M.pose(fondu(s[:int(1.2 * FE)], .004), t + .01, .34 * f * g_, pa, .2)
    # ---- le regard qui s'allume, et les cuivres : à la main qui frappe la route, puis à la fin
    al = next((i for i in range(n) if J[i]['yeux'] > .05), None)
    if al: u = np.arange(int(1.1 * FE)) / FE; w = np.sin(2 * np.pi * np.cumsum(70 + 520 * u ** 2.2) / FE) * np.exp(-((u - .55) / .30) ** 2) * .5 + filtre(rng.normal(0, 1, len(u)), 1800, 5200) * np.exp(-((u - .5) / .16) ** 2) * .10; M.pose(w, al / IPS - .25, .30, 0, .6)
    mains = [a['i'] for a in ap if a['bout'][:4] == 'main']; M.pose(nappe(0, 36.7, 3.4, .10), (mains[0] if mains else co[2]) / IPS, .26, 0, .5); M.pose(nappe(0, 43.65, 5., 2.6), co[3] / IPS - .3, .20, 0, .4); M.pose(nappe(0, 36.7, 5.4, .22), co[5] / IPS, .50, 0, .6)
    # ---- salle, limiteur, fondu final
    h = pont(); w = np.stack([fftconvolve(M.r[:, c], h[:, c])[:M.n] for c in (0, 1)], 1); x = M.x + w * .38 + vent(M.n); x = filtre(x, 24); x = x / np.percentile(np.abs(x), 99.5) * .80; x = np.tanh(x) * .89; k = int(.8 * FE); x[-k:] *= (np.linspace(1, 0, k) ** 1.5)[:, None]; x[:int(.15 * FE)] *= np.linspace(0, 1, int(.15 * FE))[:, None]
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(FE), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', sortie], input=x.astype(np.float32).tobytes(), check=True); print(nb, 'claquements sur', len(ev), 'arrêts,', len(ap), 'appuis, yeux image', al, ', contact coupé image', t0, ';', round(M.n / FE, 2), 's')


if __name__ == '__main__': composer(*sys.argv[1:7])
