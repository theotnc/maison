"""Le dernier plan : debout, il voit un autoradio au milieu de la route, sa main devient un canon, il vise, puis d'un coup il renonce.

    python visee.py orage_cote.json arme.json        # contrôle des mouvements et prises de vue ; puis rendu/arme_blender.py les pose dans la scène du film

Montage : la même caméra du début à la fin, coupée une fois par un gros plan du visage quand l'autoradio s'allume.
Le geste part de la pose debout de transfo.py (respiration comprise) : rien n'est refait en dessous de t = 0. Les pieds ne bougent pas, les jambes sont résolues sous le bassin qui se déplace.
Le bras droit est décrit par deux directions dans l'espace, celle du bras et celle de l'avant-bras : pendant la visée, l'avant-bras pointe exactement sur l'autoradio, quel que soit le mouvement du buste.
Temps en secondes depuis le début du plan (image 424 du film). Repère de la scène : mètres, avant vers -X, droite vers +Y."""
import json, os, sys, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, ICI + '/outils']
import squelette as Q, transfo as X, mecanisme as M_, mains as Mn, arme, autoradio, visage
from squelette import rx, ry, rz, mat, autour
from rig import quat, matq, slerp, lisse, rampe
from animation import cles_posees as cles
A = np.asarray; IPS = 24; DEBUT, AVANT = 424, 24      # première image du plan dans le film ; images d'élan avant (pluie, flou de mouvement)
RADIO = A([-5.35, .30, .035])      # l'autoradio, posé sur la route
T_ARME = 2.95      # la main commence à se transformer
T_VISE, T_ALLUME, T_BAISSE, FIN = 5.55, 7.1, 11.1, 20.      # il épaule ; l'autoradio s'allume ; il baisse le bras ; fin du plan
T_RADIO = 12.55      # l'autoradio se transforme à son tour (autoradio.py), le bras finit de descendre
DERIVE = 333      # la caméra dérive de sa première à sa seconde place en 333 images, puis continue du même pas
T_VISAGE = 7.80, 11.0      # gros plan sur le visage ; avant et après, la même caméra
T_POSE = 10.42     # pendant le gros plan rien ne bouge : ni la tête, ni les yeux, ni la caméra ; seule la pluie tombe
E_ = lambda t, a, b: float(lisse(rampe(t, a, b)))
CLACS = [(T_ARME + arme.CAL[n][1] + d, a) for n, d, a in (('bascule', 0, .5), ('fut', 0, 1.), ('glissiere', 0, .35), ('glissiere', .18, .35), ('bobine', .14, .3), ('tube', 0, .6), ('petale', .1, .4))]      # chaque verrouillage secoue l'avant-bras


def amorti(t, f, z): return np.where(t > 0, np.exp(-z * 2 * np.pi * f * np.maximum(t, 0)) * np.sin(2 * np.pi * f * np.maximum(t, 0)), 0.)
def dirige(av, haut): c, s = np.cos(np.radians(haut)), np.sin(np.radians(haut)); a = np.radians(av); return A([-c * np.cos(a), c * np.sin(a), s])      # lacet vers la droite, élévation -> direction
def tourne(a, b, u):
    """Direction entre a et b, le long du grand cercle."""
    w = np.arccos(np.clip(a @ b, -1, 1)); return a if w < 1e-6 else (np.sin((1 - u) * w) * a + np.sin(u * w) * b) / np.sin(w)


JEU = visage.Jeu(T_VISAGE[0], T_ARME, T_VISE, T_ALLUME, T_BAISSE, T_RADIO); REP = visage.reperes()[0]


def corps(t):
    """Pose du robot (os -> matrice, mm) et réglages à l'instant t."""
    fige = gros(t); t = T_POSE if fige else t      # gros plan : il regarde droit dans l'objectif, comme si l'autoradio le regardait
    s = X.DUREE + (DEBUT - 451 + t * IPS) / IPS; W0 = X.corps(s / X.DUREE); L = {o: np.linalg.inv(W0[p]) @ W0[o] for o, (p, _) in Q.OS.items() if p}; W = dict(W0); piv = Q.pivot; monde = lambda o: (W[o] @ np.r_[piv(o), 1])[:3]
    vise = E_(t, T_VISE - .30, T_VISE + .85) * (1 - E_(t, T_BAISSE, T_BAISSE + 1.65)); pret = E_(t, T_ARME - .75, T_ARME + .45); vu = E_(t, .75, 1.65); penche = E_(t, 1.0, 2.3)
    pose = E_(t, T_VISE - .55, T_VISE + .55); lache = E_(t, T_BAISSE - .15, T_BAISSE + 1.9)      # le bassin part avant le bras et revient après lui
    # ---- bassin : il s'ancre, le poids passe en arrière pour porter le canon, puis il se relâche
    e = pose * (1 - lache); q = .30 * pret * (1 - pose) + .18 * lache; tas = 9. * amorti(A(t - T_VISE - .55), 1.6, .30) - 7. * amorti(A(t - T_BAISSE - 1.15), 1.5, .28)
    d = A([46. * e, -34. * e + 16. * q, -58. * e - 20. * q + float(tas)]); R = rz(5.5 * e) @ ry(-3.2 * e - .8 * q) @ rx(1.6 * e); c = monde('bassin'); W['bassin'] = mat(None, d) @ autour(R, c) @ W0['bassin']
    P = {'lombaire': (.4 * e, -2.6 * e - 1.1 * penche * (1 - e), 3.6 * e), 'dorsale': (.8 * e, -3.4 * e - 1.7 * penche * (1 - e), 4.6 * e - 1.2 * lache), 'torse': (1.2 * e - 1.4 * lache, -3.0 * e - 1.5 * penche * (1 - e), 4.4 * e - 1.4 * lache)}; bu, ep = JEU('buste', t), JEU('epaules', t); P['dorsale'] = tuple(A(P['dorsale']) + [0, .45 * bu, 0]); P['torse'] = tuple(A(P['torse']) + [0, .55 * bu, 0])
    for o in ('lombaire', 'dorsale', 'torse', 'clav_d', 'clav_g', 'cou'):
        p = Q.OS[o][0]; W[o] = W[p] @ L[o]
        if o in P: W[o] = W[o] @ autour(Q.euler(P[o]), piv(o))
        if o == 'clav_d': W[o] = W[o] @ autour(Q.euler((-3.2 * pret - 2.6 * vise - .6 * ep, 0, 4.5 * vise)), piv(o))
        if o == 'clav_g': W[o] = W[o] @ autour(Q.euler((ep, 0, 0)), piv(o))
    # ---- jambes : mêmes pieds, même plan de genou
    for c_ in ('_d', '_g'):
        h, k, a = (('cuisse' if z == 'h' else 'tibia' if z == 'k' else 'pied') + c_ for z in 'hka'); H, K, F = ((W0[o] @ np.r_[piv(o), 1])[:3] for o in (h, k, a))
        if np.linalg.norm(d) + abs(5.5 * e) > 1e-6: Q.deux_os(W, h, k, a, F, K - (H + F) / 2, W0[a][:3, :3])
        W['orteil' + c_] = W[a] @ L['orteil' + c_]
    # ---- tête : elle suit le jeu de visage.py ; le cou la porte avec un temps de retard et la recule sans changer sa direction
    T = W['torse'][:3, :3]; r0 = W0['torse'][:3, :3].T @ W0['tete'][:3, :3]; o_ = (W['cou'] @ np.r_[piv('cou'), 1])[:3] + [-60, 0, 330.]; w = RADIO * 1000 - o_; w /= np.linalg.norm(w); az0, el0 = np.degrees(np.arctan2(w[1], -w[0])), np.degrees(np.arcsin(w[2]))
    tourner = lambda t_: matq(slerp(quat(r0), quat(T.T @ rz(-(az0 + JEU('az', t_))) @ ry(el0 + JEU('el', t_)) @ rx(JEU('inc', t_))), E_(t_, .80, 2.0))); r, rc = tourner(t), tourner(t - .13); base = matq(quat(L['cou'][:3, :3])); cou = matq(slerp(quat(base), quat(rc), .42 * E_(t, .80, 2.0))) @ ry(JEU('recul', t)); c = piv('cou')
    W['cou'] = W['cou'] @ autour(np.linalg.inv(L['cou'][:3, :3]) @ cou, c); W['tete'] = W['cou'] @ L['tete']; W['tete'] = W['tete'] @ autour(np.linalg.inv(W['tete'][:3, :3]) @ T @ r, piv('tete'))
    # ---- bras droit
    S = monde('clav_d') * 0 + (W['clav_d'] @ L['bras_d'] @ np.r_[piv('bras_d'), 1])[:3]; l1, l2 = np.linalg.norm(piv('avbras_d') - piv('bras_d')), np.linalg.norm(piv('main_d') - piv('avbras_d')); p0 = {o: (W0[o] @ np.r_[piv(o), 1])[:3] for o in ('bras_d', 'avbras_d', 'main_d')}; u0 = (p0['avbras_d'] - p0['bras_d']) / l1; v0 = (p0['main_d'] - p0['avbras_d']) / l2; v0 = v0 / np.linalg.norm(v0)
    bras = lambda av, ec: A([-np.sin(np.radians(av)) * np.cos(np.radians(ec)), np.sin(np.radians(ec)), -np.cos(np.radians(av)) * np.cos(np.radians(ec))])
    u = tourne(u0, bras(-9., 25.), pret); u = tourne(u, bras(33., 20.), vise); fin = E_(t, T_BAISSE, T_BAISSE + 1.55); reb = .62 * float(amorti(A(t - T_BAISSE - 1.27), 1.15, .22)) * E_(t, T_BAISSE + 1.27, T_BAISSE + 1.47); u = tourne(u, bras(-2. + 4. * reb, 21.), fin)
    E = S + l1 * u; v = tourne(v0, dirige(-4., -14.), pret); vers = RADIO * 1000 - E; vers = vers / np.linalg.norm(vers); v = tourne(v, vers, E_(t, T_VISE - .10, T_VISE + .80) * (1 - fin)); v = tourne(v, dirige(4., -66. + 7. * reb), fin)
    az, el = np.degrees(np.arctan2(v[1], -v[0])), np.degrees(np.arcsin(v[2])); el += sum(a * 1.3 * float(amorti(A(t - t0), 5.2, .16)) for t0, a in CLACS) + 2.6 * float(amorti(A(t - T_VISE - .62), 2.3, .24)) - 2.0 * E_(t, T_BAISSE - .14, T_BAISSE + .02) * (1 - E_(t, T_BAISSE + .1, T_BAISSE + .7)); az += .7 * float(amorti(A(t - T_VISE - .66), 1.9, .22)); k = pret * (1 - .5 * fin); el += k * (.22 * np.sin(2 * np.pi * .43 * t) + .10 * np.sin(2 * np.pi * 1.1 * t + 1)); az += k * (.20 * np.sin(2 * np.pi * .31 * t + 2) + .08 * np.sin(2 * np.pi * .9 * t))
    v = dirige(az, el); W['epauliere_d'] = W['clav_d'] @ L['epauliere_d']; Q.deux_os(W, 'bras_d', 'avbras_d', 'main_d', E + l2 * v, u - v * (u @ v))
    W['epauliere_d'] = W['clav_d'] @ autour(Q.epaule(W['clav_d'][:3, :3].T @ W['bras_d'][:3, :3]), piv('epauliere_d'))
    # ---- bras gauche : il s'écarte un peu pour faire contrepoids
    W['epauliere_g'] = W['clav_g'] @ L['epauliere_g']; W['bras_g'] = W['clav_g'] @ L['bras_g'] @ autour(rx(-7. * e) @ ry(-9. * e + 3. * penche * (1 - e)), piv('bras_g')); W['avbras_g'] = W['bras_g'] @ L['avbras_g'] @ autour(ry(9. * e), piv('avbras_g')); W['main_g'] = W['avbras_g'] @ L['main_g']
    # ---- main droite : le poing se ferme, puis elle bascule sur sa charnière ; doigts de la main gauche
    D, x = arme.etat(t - T_ARME); B = np.eye(4); B[:3, :3] = arme.BASE; B[:3, 3] = arme.W0; Bi = np.linalg.inv(B); an = Mn.angles(s, 0); po = Mn._P['poing'] * 1.; po[16:19] = (112., 112., 112.); an = an + (po - an) * x['poing']; an[20:] = an[20:] * (1 - x['poing']); Rm, w = Mn.locales(an, 1); m = 'main_d'; ec = 1 - .47 * x['reduit']; ch = (B @ np.r_[0, arme.CHARN, 1])[:3]; Z = np.eye(4); Z[:3, :3] *= ec; Z[:3, 3] = ch * (1 - ec)
    W[m] = W['avbras_d'] @ B @ x['main'] @ Bi @ Z @ autour(w, piv(m))
    for n, r in Rm.items(): W[n + '_d'] = W[Q.OS[n + '_d'][0]] @ autour(r, piv(n + '_d'))
    for o, (p, _) in Q.OS.items():
        if o.startswith(('doigt', 'pouce')) and o.endswith('_g'): W[o] = W[p] @ L[o] @ autour(rx(2.2 * e * (1.6 if o[-3] == 'a' else 1.)), piv(o))
    N = {**W, **M_.modules(W, min(s / X.DUREE, 1.))}; N['volet_manche_e_d'] = W['avbras_d'] @ B @ x['capot'] @ Bi @ np.linalg.inv(W['avbras_d']) @ N['volet_manche_e_d']
    tir = (.85 + .15 * np.sin(2 * np.pi * 7. * t) * vise) * x['charge'] * (1 - .93 * E_(t, T_BAISSE - .05, T_BAISSE + .32))
    petit, rg = autoradio.etat(t - T_RADIO); ra = pose_radio(RADIO); tp = (ra @ np.r_[(petit['tete'] @ [32, 0, 30, 1])[:3] / 1000, 1])[:3]; regarde = RADIO + (tp - RADIO) * E_(t, T_RADIO + 1.4, T_RADIO + 2.7)      # il suit la tête du petit robot
    g = W['avbras_d'] @ B; vis = JEU.yeux(t, W['tete'], dict(objectif=(W['tete'] @ np.r_[A(REP['centre'], float) * [1, 0, 1] + [-VISAGE['recul'] * 1000, 0, -40.], 1])[:3] if fige else None, radio=regarde * 1000, canon=(g @ [0, 0, arme.ZP + 60, 1])[:3]), REP)
    return N, {k: B @ m_ @ Bi for k, m_ in D.items()}, dict(t=t, charge=float(tir), visible=bool(x['visible']), yeux=vis['eclat'], visage=vis, radio=float(allumage(t)) * rg['ecran'], petit=petit, petits_yeux=rg['yeux'], monde=x)
def pose_radio(R, lacet=20.):
    """Repère de l'autoradio -> scène, en mètres ; lacet : il n'est pas tombé droit."""
    M = np.eye(4); M[:3, :3] = rz(lacet); M[:3, 3] = (R[0], R[1], -.002); return M
def allumage(t):
    """L'écran de l'autoradio : deux faux contacts, puis il tient."""
    u = t - T_ALLUME; return 0. if u < 0 else 1. if .04 < u < .10 or .20 < u < .25 or u > .38 else .06
def images(): return int(round(FIN * IPS))
def gros(t): return round(T_VISAGE[0] * IPS) <= round(t * IPS) < round(T_VISAGE[1] * IPS)      # cette image est dans le gros plan


# ---- prises de vue : une seule caméra au ras de la route, coupée par un gros plan du visage. Clés : (part du temps, position, visée, champ vertical)
P3 = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]])
LARGE = [(0., (-6.10, .60, .108), (-1.0, .50, 1.80), 61.), (1., (-6.04, .60, .108), (-.95, .48, 1.84), 61.)], 1.7, 8., 1.55
GLISSE = (T_RADIO + 1.25, T_RADIO + 5.1), (-5.665, .726, .100), (-1.046, -.686, 1.394), .74, 10.      # la même caméra glisse vers le petit robot pendant qu'il se lève, pour le détacher du grand : (début, fin), position, visée, mise au point (m), ouverture
VISAGE = dict(recul=2.15, lat=0., haut=0., bas=.03, champ=17.2, ouv=5.6, expo=1.5)      # pile en face, dans l'axe du regard : recul (m), décalages de l'objectif vers la droite du robot et vers le haut, visée sous la ligne des yeux
def doucement(t, a, b): x = min(max((t - a) / (b - a), 0.), 1.); return x * x * x * (x * (6 * x - 15) + 10)
def filmer(src, sortie):
    T = json.load(open(src))[0]['_']; n = images(); sur = T['surcadre']; co = [round(t * IPS) for t in T_VISAGE]; F = []; g = np.random.default_rng(77); ph = g.uniform(0, 6.28, (2, 6, 2)); fr = g.uniform(.12, .55, (2, 6, 2)); X_ = [corps(i / IPS) for i in range(-1, n + 2)]; tete = [(x[0]['tete'] @ np.r_[Q.pivot('tete'), 1])[:3] / 1000 for x in X_]; ancre = np.mean(tete[co[0]:co[1]], 0)
    for i in range(n):
        gros_ = gros(i / IPS); k = int(gros_); s = i / DERIVE; C = LARGE[0]; f = lambda j: A(C[0][j], float) * (1 - s) + A(C[1][j], float) * s; fl = (np.sin(2 * np.pi * fr[k] * i / IPS + ph[k])).sum(1) / 1.6; o, v, champ, roulis = f(1), f(2), float(f(3)), .10 * fl[3]; x = X_[i + 1][2]
        if gros_:      # l'objectif est sur l'axe du visage et penche avec lui : les deux yeux sont à la même hauteur
            G, R = VISAGE, X_[i + 1][0]['tete'][:3, :3]; ce = ((X_[i + 1][0]['tete'] @ np.r_[A(REP['centre'], float) * [1, 0, 1], 1])[:3]) / 1000; o = ce + R @ [-G['recul'], G['lat'], G['haut']]; v = ce + R @ [0, 0, -G['bas']]; champ = G['champ']; av = v - o; av /= np.linalg.norm(av); dr = np.cross(av, [0, 0, 1.]); dr /= np.linalg.norm(dr); roulis = float(np.degrees(np.arctan2(-(R[:, 2] @ dr), R[:, 2] @ np.cross(dr, av)))); mi, ouv, ex = G['recul'] - .22, G['ouv'], G['expo']
        else: (ta, tb), go, gv, gm, gf = GLISSE; w = float(doucement(i / IPS, ta, tb)); mi, ouv, ex = LARGE[1:]; o = o * (1 - w) + A(go) * w + fl[:3] * [.003, .004, .002] * (1 - .6 * w); v = v * (1 - w) + A(gv) * w + fl[3:6] * [0, .008, .007]; mi = 1 / ((1 - w) / mi + w / gm); ouv = ouv * (1 - w) + gf * w
        F.append(dict(s=i / IPS, t=1.2, avance=0., roue=0., v=0., debout=i / IPS, racine=np.eye(4).ravel().tolist(), tete=np.eye(4).ravel().tolist(), cam=dict(p=(P3 @ o).tolist(), c=(P3 @ v).tolist(), f=float(np.degrees(2 * np.arctan(sur * np.tan(np.radians(champ) / 2)))), r=float(roulis)), yeux=x['yeux'], phares=2.4, optique=.6 if gros_ else 1., tenue=0. if gros_ else 1., mise=mi, ouv=ouv, plan=k + 2 * (i >= co[1]), brume=.46, expo=ex, sat=1., froid=.3, charge=x['charge'], radio=x['radio']))
    h = {k: T[k] for k in ('niveau', 'az', 'surcadre', 'cle')} | dict(ips=IPS, n0=0, nt=0, n=n, arret=0, coupes=co, gouttes=[], appuis=[], secousse='arme'); json.dump([dict(_=h)] + F, open(sortie, 'w')); print(n, 'images, coupes', co); return F
def pluie(modele, bras, film, sortie):
    """Pluie simulée sur le robot, son canon et l'autoradio pendant ce plan."""
    import pickle; import animation as an; sys.path.append(ICI + '/rendu'); import pluie as pl; from arme_blender import base, metres
    R = an.ouvrir(f'{modele}/robot.json'); IG = {}; P, bouge = {}, {}; Z = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]])
    for d, neuf in ((modele, False), (bras, True)):
        T = json.load(open(f'{d}/robot.json')); BIN = np.memmap(f'{d}/robot.bin', np.uint8, 'r'); IG |= {} if neuf else {g['nom']: i for i, g in enumerate(T['groupes'])}
        for o in T['objets']:
            if o['g'].startswith('~') or o['g'] == 'antenne': continue
            v = np.frombuffer(BIN[o['p']:o['p'] + o['n'] * 12].tobytes(), np.float32).reshape(-1, 3); P.setdefault(o['g'], []).append(np.concatenate([v[v[:, i].argsort()[[0, -1]]] for i in range(3)] + [v[::max(1, len(v) // 14)]])); bouge[o['g']] = neuf
    P = {k: np.concatenate(v) for k, v in P.items()}; N = []; ra = pose_radio(RADIO)
    for i in range(-1, images() + 1):
        W, D, x = corps(i / IPS); r = R.evaluer(W, 1.)[:, :12].reshape(-1, 3, 4); B0, B1 = Z.T @ r[:, :, :3] @ Z, r[:, :, 3] @ Z; n = {}
        for g, p in P.items():
            if not bouge[g]: n[g] = p @ Z @ B0[IG[g]].T + B1[IG[g]]; continue
            petit = g.startswith('radio_'); M = ra @ metres(x['petit'][g[6:]]) if petit else metres(W['avbras_d']) @ metres(D[g[5:]]); n[g] = p @ Z @ M[:3, :3].T + M[:3, 3] - (0 if x['visible'] or petit else A([0, 0, 40.]))      # tant qu'il est rangé, le canon ne reçoit rien
        N.append(n)
    t = sortie + '.tmp.pkl'; pickle.dump((P, None, None, N), open(t, 'wb')); pl.simuler(f'{modele},{bras}', t, film, sortie, n_pts=240000, seed=91); os.remove(t)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--pluie']: pluie(*sys.argv[2:6]); sys.exit()
    if len(sys.argv) > 2: filmer(sys.argv[1], sys.argv[2])
    import time; t0 = time.time(); L = []
    for i in range(-AVANT, images() + 3):
        N, D, x = corps(i / IPS); L.append((N, x))
    pt = lambda o, i: (L[i + AVANT][0][o] @ np.r_[Q.pivot(o), 1])[:3]; print(len(L), 'images', round(time.time() - t0, 1), 's')
    B = np.eye(4); B[:3, :3] = arme.BASE; B[:3, 3] = arme.W0
    for tt in (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10.5, 11, 11.5, 12.5):
        i = int(tt * IPS); W = L[i + AVANT][0]; g = W['avbras_d'] @ B; b = (g @ [0, 0, arme.ZP + 150, 1])[:3]; z = g[:3, 2] / np.linalg.norm(g[:3, 2]); k = (0 - b[2]) / z[2] if z[2] < 0 else np.nan; s = b + z * k; h = W['tete']
        print(f'{tt:4.1f}s bouche {(b / 1000).round(2)} vise le sol en {(s / 1000).round(2)} ; genou d {pt("tibia_d", i).round()} ; bassin z {pt("bassin", i)[2]:.0f} ; tête {(np.degrees(np.arcsin((h[:3, :3] @ [-1, 0, 0])[2]))):.0f}°')
    V = {o: np.stack([(L[j][0][o] @ np.r_[Q.pivot(o), 1])[:3] for j in range(len(L))]) for o in ('tete', 'avbras_d', 'main_d', 'avbras_g', 'tibia_d', 'tibia_g', 'pied_d', 'orteil_g', 'bassin')}
    for o, v in V.items(): a = np.linalg.norm(np.diff(v, 2, axis=0), axis=1); i = int(a.argmax()); print(o, 'vitesse max', round(np.linalg.norm(np.diff(v, axis=0), axis=1).max() * IPS / 1000, 2), 'm/s ; à-coup max', round(a.max(), 1), 'mm/image² à', round((i + 1 - AVANT) / IPS, 2), 's')
