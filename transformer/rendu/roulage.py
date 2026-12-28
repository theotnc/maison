"""La voiture qui roule : une vraie prise par plan, chacune sur son propre morceau de route.

    python rendu/roulage.py [travail/mv] [ras.pkl] [orage_cote.json] [dossier] [--seules=phare,passage] [--sans-pluie]      # écrit gp_<nom>.json et gp_<nom>.npz

Ce qui vient de vraies vidéos de voitures (mesuré dessus) : des prises d'environ 3 secondes ou plus, en temps réel (au ralenti, une voiture à 45 km/h en paraît 22 : elle se traîne) ; une caméra qui oscille
lentement, 0,4 à 0,9 fois par seconde, jamais de vibration rapide ; un seul mouvement lent et continu par plan ; et le passage devant une caméra posée au bord de la route, qui pivote avec la voiture.
Vitesse à l'écran : 90 km/h sur les gros plans, 79 au passage. Le freinage part de 79 km/h et finit exactement là où commence la transformation.
La caisse est portée par une suspension simulée (1,4 Hz, amortie) sur une chaussée irrégulière tirée au sort : aucun plan n'a les mêmes mouvements qu'un autre.
Repère : mètres, origine sous l'essieu avant à l'arrêt, avant vers -X, droite vers +Y."""
import json, os, pickle, sys, numpy as np
from scipy.interpolate import PchipInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = np.asarray; IPS = 24; ECRAN = 24; AVANT = 36; EMP = 2.576; RP = .354; P3 = A([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); REF = 5      # AVANT : images calculées avant la prise, pour que l'eau des roues soit déjà en l'air ; REF : image du film où la voiture fermée sert de modèle
TRAINS = ('roue_', 'essieu_', 'fusee_')
# caméra embarquée : durée à l'écran (s), avance au début (m), vitesse (m/s), œil et visée au début, œil et visée à la fin, champ vertical, roulis, point net, ouverture, phares, exposition
PRISES = {
    'phare': (3.0, 140., 25., (-1.55, -1.20, .705), (-.56, -.48, .885), (-1.30, -1.02, .765), (-.55, -.60, .885), 24, 0, (-.62, -.69, .90), 5.6, .9, 1.05),
    'roue': (2.75, 128., 25., (-1.04, -1.60, .265), (.06, -.72, .345), (-.80, -1.47, .22), (.06, -.72, .345), 35, -2, (0, -.82, .36), 5.6, 4.5, 2.8),
    'retro': (3.25, 120., 25., (1.56, -1.18, 1.26), (.74, -.985, 1.185), (1.36, -1.08, 1.245), (.74, -.985, 1.185), 22, 0, (.45, -.92, 1.17), 14., 4.5, 1.10),
    'parebrise': (3.25, 146., 25., (-.70, -.40, 1.21), (1.0, .08, 1.36), (-.50, -.26, 1.26), (1.0, .12, 1.36), 36, 2, (.75, .05, 1.32), 5.6, 4.5, 1.32),
    'vitres': (3.0, 150., 25., (3.05, -1.40, 1.19), (.95, -.80, 1.245), (2.60, -1.28, 1.215), (.85, -.80, 1.245), 34, 0, (1.7, -.76, 1.25), 5.6, 4.5, 1.05),
    'calandre': (2.75, 134., 25., (-2.20, .57, .19), (-.5, -.10, .78), (-1.72, .43, .25), (-.5, -.06, .78), 40, -2, (-.70, 0., .75), 5.6, 2.2, 1.10),
    'feu': (3.0, 143., 25., (4.46, -1.40, .33), (3.25, -.66, .76), (4.16, -1.25, .40), (3.25, -.66, .76), 33, 2, (3.38, -.76, .80), 5.6, 4.5, 1.35)}
# caméra posée au bord de la route : durée, avance au début, vitesse, œil, champ vertical, avance du regard au début, au passage et à la fin (degrés), ouverture, phares, exposition
BANC = dict(passage=.12, vitres=.10, feu=0., freinage=3.3); FILET = dict(freinage=4.); DEGATS = dict(feu=.25, passage=.5, freinage=2.); ECLAT = dict(passage=.15, feu=.35, vitres=.6)      # part de la grande source dorée, de l'usure et du reflet direct du soleil, quand ils se voient trop : la voiture doit rester noire
PASSAGES = {'passage': (4.25, 103., 22., (50., -3.95, .42), 27, (7., 9., 6.), 4., 4.5, 1.15)}
# caméra posée devant laquelle la voiture s'arrête : durée, freinage déjà commencé (s), vitesse, décélération (m/s²), clefs (instant 0..1, œil, visée par rapport à la voiture, champ vertical), ouverture, phares, exposition au début et à la fin
ARRETS = {'freinage': (3.25, .72, 22., 7.2, [(0, (-2.75, -1.75, .13), (.6, .05, .75), 30), (.62, (-2.62, -1.64, .13), (.2, .05, .80), 44), (1, (-2.50, -1.54, .135), (.18, .05, .87), 46)], 4., 4.5, 1.32, 1.)}


def chaussee(g):
    """Profil d'une bonne route (entre les classes A et B de la norme ISO 8608) vu par un pneu : somme de vagues de longueurs et de phases tirées au sort."""
    n = np.geomspace(.06, 1.6, 90); a = np.sqrt(2 * 32e-6 * (n / .1) ** -2 * np.gradient(n)) * np.exp(-(n / 1.1) ** 2); p = g.uniform(0, 2 * np.pi, len(n)); w = 2 * np.pi * n
    return lambda x: -(a * w * w * np.sin(np.multiply.outer(x, w) + p)).sum(-1)      # courbure : multipliée par v², c'est l'accélération que reçoit la suspension


def suspension(t, x, v, seed):
    """Tangage, roulis (radians) et pompage (m) de la caisse par rapport à la route."""
    g = np.random.default_rng(seed); G, D = chaussee(g), chaussee(g); F = 8; tt = np.linspace(t[0] - 3, t[-1], int((t[-1] - t[0] + 3) * IPS * F) + 1); dt = tt[1] - tt[0]; xx = np.interp(tt, t, x); m = tt < t[0]; xx[m] = x[0] - v[0] * (t[0] - tt[m]); vv = np.interp(tt, t, v); w = 2 * np.pi * 1.4; z = 2 * .34 * w; R = []
    for c in (G, D):
        for d in (0., EMP):
            u = -c(xx + d) * vv * vv; q = p = 0.; r = np.empty(len(tt))
            for j, e in enumerate(u): p += (e - z * p - w * w * q) * dt; q += p * dt; r[j] = q
            R.append(np.interp(t, tt, r))
    ga, gr, da, dr = R; return ((gr + dr) - (ga + da)) / 2 / EMP, .45 * ((ga + gr) - (da + dr)) / 2 / 1.5, (ga + gr + da + dr) / 4


def flotte(t, g, amp):
    """Tenue d'une vraie caméra : oscillation lente. t en secondes à l'écran, amp : écart type."""
    f = A([.31, .47, .66, .93, 1.7]); a = A([1., .9, .7, .4, .10]); return amp * (a * np.sin(2 * np.pi * np.multiply.outer(t, f * g.uniform(.9, 1.1, 5)) + g.uniform(0, 6.28, 5))).sum(-1) / np.sqrt((a * a).sum() / 2)



def freiner(t, avant, v0, dec):
    """Position, vitesse et plongée (radians) d'une voiture qui freine depuis l'instant -avant et s'arrête en 0 : la caisse plonge, puis se rassied sur ses ressorts."""
    L = lambda x: min(max(x, 0.), 1.) ** 2 * (3 - 2 * min(max(x, 0.), 1.)); dt = 1 / 960; h = []; q = t[0]; x = 0.; v = v0; th = w = 0.; w0 = 2 * np.pi * 1.35; z = 2 * .26 * w0
    while q < t[-1] + dt:
        a = -dec * L((q + avant) / .32) * (1 - .35 * L(1 - v / 2.2)) if v > 0 else 0.; v = max(v + a * dt, 0.); x += v * dt; w += (-z * w - w0 ** 2 * (th + 2.1 * a / 6.6)) * dt; th += w * dt; h.append((q, x, v, th, a < -1.)); q += dt
    H = A(h, float); x, v, th, fr = (np.interp(t, H[:, 0], H[:, k]) for k in (1, 2, 3, 4)); return H[-1, 1] - x, v, np.radians(th), fr


def mat(tang, roul, pomp, av):
    """Matrice de la caisse, comme dans ras_du_sol.py : elle bascule autour d'un point bas, entre les essieux."""
    c, s, C, S = np.cos(tang), np.sin(tang), np.cos(roul), np.sin(roul); R = A([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ A([[1, 0, 0], [0, C, -S], [0, S, C]]); p = A([1.288, 0, .42]); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p - R @ p + [av, 0, pomp]; return M


def principal(mod, pkl, src, D, seules=None, pluie=True):
    P, os_, E, N = pickle.load(open(pkl, 'rb')); T = json.load(open(src)); m, J0 = T[0]['_'], T[1:]; sur = m['surcadre']; r0 = A(J0[REF]['racine'], float).reshape(4, 4); r0[:3, 3] /= 1000; av0 = J0[REF]['avance']; repos = {g: p.copy() for g, p in N[REF + 1].items()}; R0 = np.linalg.inv(r0); reste = {g: ((p - [av0, 0, 0]) if g.startswith(TRAINS) else p @ R0[:3, :3].T + R0[:3, 3]) for g, p in repos.items()}
    for q, (nom, K) in enumerate([*PRISES.items(), *PASSAGES.items(), *ARRETS.items()]):
        if seules and nom not in seules: continue
        emb = nom in PRISES; stop = nom in ARRETS; du, a0, v0 = K[:3]; n_ = round(du * ECRAN); n = AVANT + n_ + 4; de, fin = AVANT, AVANT + n_; i = np.arange(-1, n + 1); t = i / IPS; av = a0 - v0 * (t - de / IPS); v = np.full(len(i), v0); s = np.clip((i - de) / (n_ - 1), -.2, 1.2); te = (i - de) / ECRAN; g = np.random.default_rng(300 + 17 * q)
        plonge = 0.; tb = (fin - 14) / IPS; fr = np.clip((t - tb) / .15, 0, 1)
        if stop: av, v, plonge, fr = freiner(t - de / IPS, a0, v0, K[3])
        elif not emb: av = av + np.cumsum(np.clip((t - tb) / .3, 0, 1) * 6. * np.clip(t - tb, 0, None)) / IPS; v = -np.gradient(av, t); plonge = np.radians(1.5) * np.clip((t - tb) / .5, 0, 1) ** 2      # à la fin du passage, il commence à freiner
        ta, ro, po = suspension(t, -av, v, 900 + 31 * q)
        ta = ta - plonge
        M = [mat(*z) for z in zip(ta, ro, po, av)]; F = []; O = []
        if emb:
            o0, v0_, o1, v1, ch, rou, pt, ouv, ph, expo = K[3:]; tr = [flotte(te, g, a) for a in (.0022, .0022, .0018, .0022, .0018, .16)]
            for j in range(len(i)):
                c = np.eye(4) * .4 + M[j] * .6; c[:3, 3] = .4 * A([av[j], 0, 0]) + .6 * M[j][:3, 3]; pose = lambda p: c[:3, :3] @ p + c[:3, 3]      # le bras de la voiture-caméra suit une partie des mouvements de la caisse
                O.append((pose(A(o0) * (1 - s[j]) + A(o1) * s[j]) + [tr[0][j], tr[1][j], tr[2][j]], pose(A(v0_) * (1 - s[j]) + A(v1) * s[j]) + [0, tr[3][j], tr[4][j]], ch, rou + tr[5][j], np.linalg.norm(pose(A(pt)) - pose(A(o0) * (1 - s[j]) + A(o1) * s[j])), ouv, ph, expo))
        elif stop:
            C, ouv, ph, ea, eb = K[4:]; f = lambda j: PchipInterpolator([c[0] for c in C], [c[j] for c in C], axis=0)(np.clip(s, 0, 1)); oe, vi, ch = f(1), f(2), f(3); tr = [flotte(te, g, a) for a in (.004, .004, .0025, .14, .14, .16)]; so_ = np.exp(-np.maximum(av + 1, 0) / 7) * np.minimum(1, v / 5)
            for j in range(len(i)): o = oe[j] + [tr[0][j], tr[1][j], tr[2][j]]; d = vi[j] + [av[j], 0, 0] - o; l = np.linalg.norm(d); dr = np.cross(d / l, [0, 0, 1.]); O.append((o, o + d + l * (np.tan(np.radians(tr[3][j])) * dr + np.radians(tr[4][j] + .10 * so_[j] * np.sin(2 * np.pi * 7.3 * t[j])) * A([0, 0, 1.])), ch[j], tr[5][j], np.linalg.norm(A([av[j] - .7, 0, .9]) - o), ouv, ph, ea + (eb - ea) * min(1, s[max(j, 0)] / .6 if s[j] > 0 else 0)))
        else:
            oe, ch, me, ouv, ph, expo = K[3:]; oe = A(oe, float); an = lambda x, y: np.degrees(np.arctan2(-(x - oe[0]), y - oe[1])); cx = av + 1.25; az = an(cx, 0.); al = np.interp(cx - oe[0], (-9, -1, 3, 14), me[::-1][:1] + (me[1], me[1], me[0])); but = az + al; k = np.exp(-.5 * (np.arange(-20, 21) / 4.6) ** 2); k /= k.sum(); vu = np.convolve(np.r_[but[0] + (but[1] - but[0]) * np.arange(-20, 0), but, np.full(20, but[-1])], k, 'valid') + flotte(te, g, .16); L = np.hypot(cx - oe[0], oe[1]); el = np.degrees(np.arctan2(np.interp(L, (4, 9, 30), (.86, .98, 1.75)) - oe[2], L)) + flotte(te, g, .11); fo = np.hypot(np.maximum(np.where(av - .75 > oe[0], av - .75 - oe[0], np.where(av + 3.4 < oe[0], oe[0] - av - 3.4, 0)), 0), -oe[1] - .85)      # il cadre un peu devant la voiture ; à cette vitesse personne ne la tient au plus près : il anticipe, elle traverse l'image, il la rattrape ; il fait le point sur la partie la plus proche
            for j in range(len(i)): a, b = np.radians(vu[j]), np.radians(el[j]); O.append((oe + [0, 0, 0], oe + 6 * A([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)]), ch, float(flotte(te[j:j + 1], np.random.default_rng(5), .2)[0]), fo[j], ouv, ph, expo * float(np.interp(av[j] - oe[0], (8, 45), (1., 1.35)))))      # de loin, seuls les phares éclairent : on ouvre un peu
        for j in range(1, n + 1):
            o, vi, ch, rou, mi, ouv, ph, expo = O[j]; e = dict(s=float(t[j]), t=0., avance=float(av[j]), v=float(v[j]), roue=float(np.degrees(av[j] / RP)), caisse=M[j].ravel().round(7).tolist(), tete=np.eye(4).ravel().tolist(), debout=-9., yeux=0., cam=dict(p=(P3 @ o).tolist(), c=(P3 @ vi).tolist(), f=float(np.degrees(2 * np.arctan(sur * np.tan(np.radians(ch) / 2)))), r=float(rou)), mise=float(mi), ouv=ouv, optique=.55 if emb else float(np.clip(ch / 44, .5, 1)) if stop else .75, phares=ph, brume=.34 if emb else .46 if stop else .40, expo=expo, sat=1., plan=0); e['vcam'] = ((O[j + 1][0] - O[j - 1][0]) * IPS / 2).tolist(); F.append(e)
            e['voile'] = (1. if not emb else .35 if nom == 'calandre' else 0.) * ph / 4.5
            if not emb: e['frein'] = float(fr[j])
        h = dict(niveau=m['niveau'], az=m['az'], surcadre=sur, cle=m['cle'], ips=IPS, appuis=[], gouttes=[], arret=n, n0=n, nt=0, n=n, coupes=[de, fin], prise=dict(nom=nom, genre='roule', embarquee=emb, banc=BANC.get(nom, 1.), filet=FILET.get(nom, 1.), fixe=stop, degats=DEGATS.get(nom, 1.), eclat=ECLAT.get(nom, 1.), de=de, a=fin, ref=dict(image=REF, racine=r0.ravel().tolist(), avance=av0)))
        f = f'{D}/gp_{nom}.json'; json.dump([dict(_=h)] + F, open(f, 'w')); print(f"{nom} : {n_} images, la voiture va de x={av[de + 1]:.0f} à {av[fin]:.0f} m ; caisse : pompage ±{1000 * np.abs(po[de:fin]).max():.1f} mm, tangage ±{np.degrees(np.abs(ta[de:fin]).max()):.2f}°, roulis ±{np.degrees(np.abs(ro[de:fin]).max()):.2f}°", flush=True)
        if not pluie: continue
        NN = []
        for j in range(n + 2):
            p = {}
            for x, y in reste.items():
                if x.startswith('roue_'): c = (y.min(0) + y.max(0)) / 2; a = (av[j] - av0) / RP; p[x] = (y - c) @ A([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]).T + c + [av[j], 0, 0]
                elif x.startswith(TRAINS): p[x] = y + [av[j], 0, 0]
                else: p[x] = y @ M[j][:3, :3].T + M[j][:3, 3]
            NN.append(p)
        import pluie as pl; tmp = f'{D}/gp_{nom}.tmp.pkl'; pickle.dump((P, os_, None, NN), open(tmp, 'wb')); pl.IPS = IPS; pl.simuler(mod, tmp, f, f'{D}/gp_{nom}.npz', n_pts=200000, seed=50 + q); os.remove(tmp)


if __name__ == '__main__':
    B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'travail'); a = [x for x in sys.argv[1:] if x[:2] != '--']; o = dict((x[2:] + '=').split('=')[:2] for x in sys.argv[1:] if x[:2] == '--'); a += [B + '/mv', B + '/trames/ras.pkl', B + '/trames/orage_cote.json', B + '/trames'][len(a):]; principal(*a[:4], seules=o['seules'].split(',') if o.get('seules') else None, pluie='sans-pluie' not in o)
