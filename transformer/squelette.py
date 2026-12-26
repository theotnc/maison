"""Squelette du robot : articulations de la pose de repos (mm, repère de la voiture : avant -X, droite +Y, haut +Z), cinématique directe, IK des jambes et des bras."""
import numpy as np
A = np.asarray
# os : (parent, pivot au repos)
JAMBE, PIED, BRAS = 1.32, 1.25, 1.28      # carrure : chaque membre est dessiné plus court puis agrandi d'un bloc, les vis et les pignons restent ronds
SUIT = .30      # part du balancement du bras suivie par l'épaulière
SOL = -700.      # altitude du sol dans la pose de repos : les jambes font 59 % de la hauteur
_C = dict(bassin=(None, (0, 0, 2480)), lombaire=('bassin', (40, 0, 2690)), dorsale=('lombaire', (60, 0, 3010)), torse=('dorsale', (60, 0, 3300)), cou=('torse', (-10, 0, 4075)), tete=('cou', (-40, 0, 4290)))
_L = dict(clav=('torse', (70, 430, 3850)), epauliere=('clav', (50, 985, 3850)), bras=('clav', (50, 985, 3850)), avbras=('bras', (70, 1010, 2950)), main=('avbras', (40, 1010, 2060)),
          cuisse=('bassin', (10, 380, 2400)), tibia=('cuisse', (-34, 420, 1100)), pied=('tibia', (76, 450, SOL + 330 * PIED)), orteil=('pied', (76 - 360 * PIED, 450, SOL + 110 * PIED)))
# doigts : la paume pend sous le poignet, doigts vers le bas, paume tournée vers la cuisse (-Y côté droit)
_D = {}
for i, (x, l) in enumerate(((-105, 1.0), (-36, 1.1), (34, 1.04), (100, .86))):
    z = 1928 + abs(i - 1.3) * 7; a, b = 106 * l, 78 * l
    _D[f'doigt{i}a'] = ('main', (x, 1012, z)); _D[f'doigt{i}b'] = (f'doigt{i}a', (x, 1012, z - a)); _D[f'doigt{i}c'] = (f'doigt{i}b', (x, 1012, z - a - b))
_D['pouce_a'] = ('main', (-104, 978, 2092)); _D['pouce_b'] = ('pouce_a', (-178, 938, 2024)); _D['pouce_c'] = ('pouce_b', (-214, 918, 1946))
ECH_MAIN = 1.42; _P = A(_L['main'][1], float); _D = {k: (p, tuple(A(o, float) + _P - [40, 1010, 2170])) for k, (p, o) in _D.items()}; DOIGTS0 = {k + '_d': A(o, float) for k, (_, o) in _D.items()}      # la main est dessinée à l'échelle 1 puis agrandie autour du poignet
_D = {k: (p, tuple(_P + (A(o, float) - _P) * ECH_MAIN)) for k, (p, o) in _D.items()}
OS = {k: (p, A(o, float)) for k, (p, o) in _C.items()}
for t, s in (('_d', 1), ('_g', -1)):
    for k, (p, o) in {**_L, **_D}.items(): OS[k + t] = (p if p in _C else p + t, A(o, float) * [1, s, 1])
def _dessin():
    h, k, a, t, s, e, w = (pivot(o + '_d') for o in ('cuisse', 'tibia', 'pied', 'orteil', 'bras', 'avbras', 'main')); d = dict(cuisse=h, tibia=h + (k - h) / JAMBE, pied=h + (a - h) / JAMBE, bras=s, avbras=s + (e - s) / BRAS, main=s + (w - s) / BRAS); d['orteil'] = d['pied'] + (t - a) / PIED
    return d, {**{o: (h, h, JAMBE) for o in ('cuisse', 'tibia', 'guetre', 'fourche_e', 'rotule', 'volet_mollet_e', 'volet_mollet_i')}, **{o: (d['pied'], a, PIED) for o in ('pied', 'orteil', 'flasque_e', 'dome', 'volet_pied_e', 'volet_pied_i', 'bequille_e', 'bequille_i')}, **{o: (s, s, BRAS) for o in ('bras', 'avbras', 'organes_bras', 'volet_bras_e', 'volet_bras_i', 'volet_manche_e', 'volet_manche_i')}}
def pivot(o): return OS[o][1]
def rx(a): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def euler(e): return rz(e[2]) @ ry(e[1]) @ rx(e[0])     # roulis, tangage, lacet (degrés)
def mat(R=None, t=(0, 0, 0)):
    M = np.eye(4); M[:3, 3] = t
    if R is not None: M[:3, :3] = R
    return M
def autour(R, c): c = A(c, float); return mat(R, c - R @ c)
def cinematique(pose):
    """pose : {os: euler ou matrice 3x3, '+os': coulissement dans le repère du parent, 'racine': (euler, translation)}. Rend {os: matrice 4x4 repos -> monde}."""
    W = {}; e, t = pose.get('racine', ((0, 0, 0), (0, 0, 0))); R0 = e if np.ndim(e) == 2 else euler(e); base = mat(None, A(t, float) - [0, 0, SOL]) @ autour(R0, OS['bassin'][1])
    for o, (p, c) in OS.items():      # parents déclarés avant les enfants
        r = pose.get(o); d = pose.get('+' + o); W[o] = (base if p is None else W[p]) @ (mat(None, d) if d is not None else np.eye(4)) @ (autour(A(r) if np.ndim(r) == 2 else euler(r), c) if r is not None else np.eye(4))
    return W
def _vers(a, b):
    """Rotation minimale qui amène a sur b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; K = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1 + c, 1e-6)
def deux_os(W, haut, bas, bout, cible, pole, R_bout=None, rentre=(0., 0.), sens=0):
    """IK analytique : haut et bas s'orientent pour que le pivot de bout tombe sur cible, pli dans la direction pole (monde). rentre : course télescopique dont le genou, puis la cheville, sont remontés le long de l'axe du membre ; sens=1 : la charnière garde le signe donné par le plan, sans test. Modifie W ; rend le défaut d'allonge en mm."""
    par = W[OS[haut][0]]; ph, pb, pe = pivot(haut), pivot(bas), pivot(bout); b0, e0 = pb, pe; pb = pb + [0, 0, rentre[0]]; pe = e0 + [0, 0, rentre[1]]; H = (par @ np.r_[ph, 1])[:3]; T = A(cible, float); l1, l2 = np.linalg.norm(pb - ph), np.linalg.norm(pe - b0); d = T - H; D = np.linalg.norm(d); Dm = min(D, (l1 + l2) * .9995); Dm = max(Dm, abs(l1 - l2) * 1.02 + 1)
    u = d / D; p = A(pole, float); p = p - u * (p @ u); p /= max(np.linalg.norm(p), 1e-9); ca = np.clip((l1 * l1 + Dm * Dm - l2 * l2) / (2 * l1 * Dm), -1, 1); K = H + l1 * (u * ca + p * np.sqrt(1 - ca * ca)); E = H + u * Dm
    # repère : l'axe de charnière (Y au repos) reste perpendiculaire au plan du membre
    def orient(a0, a1, b0, b1):
        r = (a1 - a0) / np.linalg.norm(a1 - a0); y = A([0, 1., 0]); y0 = y - r * (y @ r); y0 /= np.linalg.norm(y0); F0 = np.c_[r, y0, np.cross(r, y0)]
        w = (b1 - b0) / np.linalg.norm(b1 - b0); n = np.cross(u, p); n = -n if not sens and n @ (par[:3, :3] @ y) < 0 else n; n = n - w * (n @ w); n /= np.linalg.norm(n); return np.c_[w, n, np.cross(w, n)] @ F0.T
    R1 = orient(ph, pb, H, K); W[haut] = mat(R1, H - R1 @ ph); R2 = orient(b0, pe, K, E); W[bas] = mat(R2, K - R2 @ b0); R3 = R2 if R_bout is None else R_bout; W[bout] = mat(R3, E - R3 @ e0); return D - Dm
def epaule(r, u=1.):
    """Épaulière pour un bras tourné de r : son axe de roue reste parallèle à l'axe de charnière du bras (la roue tourne à plat contre lui, sans le couper) et elle suit une part du balancement."""
    from rig import quat, matq, slerp
    y = A([0, 1., 0]); s = _vers(y, r @ y); b = s.T @ r; a = np.degrees(np.arctan2(b[0, 2], b[0, 0])); q = s @ ry(SUIT * a); return q if u >= 1 else matq(slerp(A([1., 0, 0, 0]), quat(q), u))
def enfants(W, pose, racines):
    """Recalcule les os situés sous les racines (après IK)."""
    fait = set(racines)
    for o, (p, c) in OS.items():
        if p in fait and o not in fait: r = pose.get(o); d = pose.get('+' + o); W[o] = W[p] @ (mat(None, d) if d is not None else np.eye(4)) @ (autour(A(r) if np.ndim(r) == 2 else euler(r), c) if r is not None else np.eye(4)); fait.add(o)
DESSIN, ECHELLE = _dessin(); SOL_D = DESSIN['pied'][2] - 330.      # pivots du côté droit à l'échelle du dessin ; os -> (centre du dessin, centre réel, échelle)
