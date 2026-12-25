"""Pièces extérieures en cage autres que les grandes tôles : vitrages, calandre, pare-chocs, rétroviseurs, baguettes, accessoires."""
from surf import *
from cage import *
from cage import _anneau
from toles import X, lin, rang, bornes, decale, empiler
import shapely.affinity
def rayon(pts, d=None):
    """Contour de contrôle : chaque sommet [x, y, r] devient deux points de part et d'autre de l'angle (un seul si r = 0)."""
    q = [np.array(p[:2], float) for p in pts]; R = [p[2] if len(p) > 2 else 0 for p in pts]; n = len(q); o = []
    for i in range(n):
        a, b = q[i - 1] - q[i], q[(i + 1) % n] - q[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if R[i] <= 0: o.append(q[i]); continue
        c = np.clip(a @ b / la / lb, -1, 1); t = R[i] / np.tan(max(np.arccos(c), .15) / 2) * .8 if c > -.98 else R[i]; o += [q[i] + a / la * min(t, la * .42), q[i] + b / lb * min(t, lb * .42)]
    return np.array(o)
def barre(S, sgn=0, niv=2, pose=0, pas=0):
    """Solide balayé : sections S (n, m, 3) fermées (m pair) prises comme polygone de contrôle ; pose > 0 : la surface passe par les points."""
    S = A(S, float)
    S = np.concatenate([S[:1], S[:1] * .92 + S[1:2] * .08, S[1:-1], S[-1:] * .92 + S[-2:-1] * .08, S[-1:]]) if pas == 0 else S
    C = nappe(S, (False, True), (True, True), pose, niv); v = C[0][C[1]]; vol = np.einsum('ij,ij->', v[:, 0], np.cross(v[:, 1], v[:, 2])); return C if vol > 0 else Cage(C.V, C.Q[:, ::-1], niv)
def balayer(P, sec, niv=2):
    """Section de contrôle sec (m, 2) balayée le long de P."""
    from kit import _frames
    P, sec = A(P, float), A(sec, float); T, N, B = _frames(P); return barre(P[:, None] + sec[None, :, :1] * N[:, None] + sec[None, :, 1:] * B[:, None], niv=niv)
def tuyau(P, r, m=8, niv=1, r1=None):
    """Tube plein de section ronde le long de P."""
    from kit import _frames
    P = A(P, float); T, N, B = _frames(P); t = 2 * np.pi * np.arange(m) / m; R = np.linspace(r, r if r1 is None else r1, len(P)) * (6 / (4 + 2 * np.cos(2 * np.pi / m))); return barre(P[:, None] + (np.cos(t)[None, :, None] * N[:, None] + np.sin(t)[None, :, None] * B[:, None]) * R[:, None, None], niv=niv)
def boite(x0, y0, z0, x1, y1, z1, r=3, n=(1, 1, 1), f=None, niv=1):
    """Pavé à arêtes adoucies, tout en quadrilatères, avec une ligne de soutien à r mm de chaque arête."""
    L = [np.r_[a, a + min(r, (b - a) * .3), np.linspace(a, b, k + 1)[1:-1], b - min(r, (b - a) * .3), b] for a, b, k in zip((x0, y0, z0), (x1, y1, z1), n)]; p = []; Q = []; o = 0; D = {}
    for ax in range(3):
        u, v = [k for k in range(3) if k != ax]
        for s in (0, -1):
            g = np.meshgrid(np.arange(len(L[u])), np.arange(len(L[v])), indexing='ij'); id_ = np.empty(g[0].shape, int)
            for i, j in np.ndindex(id_.shape):
                k = [0, 0, 0]; k[ax] = 0 if s == 0 else len(L[ax]) - 1; k[u], k[v] = i, j; id_[i, j] = D.setdefault(tuple(k), len(D))
            q = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4); Q.append(q if (s == -1) == (ax != 1) else q[:, ::-1])
    V = np.array([[L[a][k[a]] for a in range(3)] for k in D], float); return Cage(V if f is None else f(V), np.vstack(Q), niv)
def arrondi(c, q, w):
    """Milieu de l'arrondi du contour fermé c voisin de q et demi-longueur de cet arrondi (recherche à ± w mm)."""
    l = longueur(c); T = l[-1]; L = shapely.LineString(c); s0 = L.project(shapely.Point(*q)); t = np.linspace(-w, w, 241); p = np.stack([np.interp((s0 + t) % T, l, c[:, k]) for k in (0, 1)], 1); e = np.diff(p, axis=0); a = np.unwrap(np.arctan2(e[:, 1], e[:, 0])); m = (t[1:] + t[:-1]) / 2; d = a - a[0]
    if abs(d[-1]) < .3: return A(q, float), min(6., w * .3)
    d = np.maximum.accumulate(d / d[-1]); i, j, k = (np.interp(x, d + np.arange(len(d)) * 1e-9, m) for x in (.1, .5, .9)); return A(L.interpolate((s0 + j) % T).coords[0]), max((k - i) / 1.6, .8)
def cotes(pg, coins, n, ks=(0,), sou=1.3):
    """Contours concentriques de pg (décalés de ks vers l'intérieur) échantillonnés côté par côté : bas gauche, haut gauche, haut droit, bas droit.
    Chaque arrondi reçoit un point au milieu et un à chaque naissance ; sou : ligne de soutien au-delà (0 : aucune). Rend (contours, intervalles par côté)."""
    L = []; n = [max(x, 1) for x in n]
    for k in ks:
        r = pg.buffer(-k) if k else pg; r = max(getattr(r, 'geoms', [r]), key=lambda g: g.area); c = _anneau(r); C = []; cc = [A(shapely.get_coordinates(shapely.line_interpolate_point(shapely.LineString(c), shapely.LineString(c).project(shapely.Point(*q)))))[0] for q in coins]; m = len(cc); cote = [np.linalg.norm(cc[i] - cc[i - 1]) for i in range(m)]
        for i, q in enumerate(cc): C.append(arrondi(c, q, .3 * min(cote[i], cote[(i + 1) % m])))
        if k == ks[0]: h0 = [x[1] for x in C]
        L.append(tour(r, [x[0] for x in C], [Pas((C[i][1], C[i][1] + sou * h0[i]) if sou else (C[i][1],), n[i], (C[j][1] + sou * h0[j], C[j][1]) if sou else (C[j][1],)) for i, j in ((i, (i + 1) % m) for i in range(m))])[0])
    return L, [x + (4 if sou else 2) for x in n]
def remplir(p, c, n):
    """Remplit par une grille le contour c échantillonné par n[0], n[1], n[0], n[1] intervalles (gauche, haut, droite, bas)."""
    a, b = n; g, h, d, f = c[:a + 1], c[a:a + b + 1], c[a + b:2 * a + b + 1], np.vstack([c[2 * a + b:], c[:1]]); p.bloc(f[::-1], h, g, d[::-1]); return p
def coins_de(pg):
    """Les quatre coins d'un contour à peu près rectangulaire."""
    c = _anneau(pg); x0, y0 = c.min(0); x1, y1 = c.max(0); q = (c - [x0, y0]) / [x1 - x0, y1 - y0]; return [c[k.argmin()] for k in (q @ [1, 1], q @ [1, -1], q @ [-1, -1], q @ [-1, 1])]
def pastille(f, pg, n=(3, 4), ks=None, hem=2, retour=8, sgn=1, ep=0., coins=None, nom='', niv=2, sou=1.3):
    """Pièce à quatre coins arrondis : anneaux concentriques puis grille."""
    p = Plan(); C = coins or coins_de(pg); c = _anneau(pg); ks = ks or (0, .5 * 1.27 * min(arrondi(c, q, .25 * min(np.ptp(c, 0)))[1] for q in C)); L, m = cotes(pg, C, [*n, *n], ks, sou); p.anneau(*L); remplir(p, L[-1], m[:2]); return tole(p, f, pg, hem, retour, sgn, nom, ep, 50., niv)
def cadre(f, pe, pi, n=(3, 4), t=(0, .5, 1), hem=2, retour=8, sgn=1, coins=None, nom='', niv=2, sou=1.3):
    """Bande entre deux contours (joints, cerclages)."""
    c = coins or coins_de(pi); N = n if len(n) > 2 else [*n, *n]; e, i = cotes(pe, [shapely.get_coordinates(shapely.shortest_line(shapely.Point(*q), pe.exterior))[1] for q in c], N, sou=sou)[0][0], cotes(pi, c, N, sou=sou)[0][0]; return tole(Plan().anneau(*[e + (i - e) * k for k in t]), f, pe.difference(pi), hem, retour, sgn, nom, 0., 50., niv)
def ligne(f, uv): return f(A(uv, float))
def trois(f, pg, coins, n=2, ks=(0, 5), hem=2, retour=6, sgn=1, nom='', niv=2):
    """Pièce triangulaire : trois blocs autour d'un point central."""
    p = Plan(); L, m = cotes(pg, coins, [n] * 3, ks, 0); p.anneau(*L); c = L[-1]; k = m[0]; h = k // 2; N = 3 * k; o = c[[h, k + h, 2 * k + h]].mean(0); g = lambda a, b: c[[(a + i * (1 if b > a else -1)) % N for i in range(abs(b - a) + 1)]]
    for i in range(3): a = i * k; b, w = g(a, a + h), g(a, a - h); p.bloc(b, lin(w[-1], o, h), w, lin(b[-1], o, h))
    return tole(p, f, pg, hem, retour, sgn, nom, 0., 50., niv)
def tourner(P, m, d, o, niv=1):
    """Solide de révolution : profil de contrôle P (rayon, hauteur) du bas vers le haut autour de l'axe d passant par o."""
    d = X(*d) / np.linalg.norm(d); e = np.cross(d, X(.3, .5, .8)); e /= np.linalg.norm(e); g = np.cross(d, e); t = 2 * np.pi * np.arange(m) / m; k = 6 / (4 + 2 * np.cos(2 * np.pi / m)); return barre(np.stack([X(*o) + d * h + (np.outer(np.cos(t), e) + np.outer(np.sin(t), g)) * r * k for r, h in P]), niv=niv, pas=1)
def poignee(x0, x1, z0, z1, y):
    """Poignée de porte : platine creusée, palette, bouton de serrure."""
    pg = rect(x0, z0, x1, z1, 6); cu = rect(x0 + 43, z0 + 2, x1 - 19, z1 - 12, 7); zc = (z0 + z1) / 2; L = []
    def f(p): q = shapely.points(p); d = np.where(shapely.contains(cu, q), 1, -1) * shapely.distance(cu.exterior, q); return np.c_[p[:, 0], y + 9 - 14 * sig(d / 1.6), p[:, 1]]
    p = Plan(); n = (0, 2, 0, 2); C = coins_de(pg); D = coins_de(cu); (L, m), (M, _) = cotes(pg, C, n, (0,), 1.), cotes(cu.buffer(1.6), D, n, (0, 1.6, 3.4, 6), 1.); L += M; p.anneau(*L); remplir(p, L[-1], m[:2]); a = x0 + 6; b = x1 - 30
    P_ = X((a, y + 3, zc + 1), (a + 8, y + 8, zc + 3), (a + 22, y + 13.5, zc + 7), (a + 40, y + 15, zc + 8), ((a + b) / 2, y + 15.5, zc + 8), (b - 24, y + 15, zc + 8), (b - 8, y + 11.5, zc + 7), (b, y + 4, zc + 6)); r = X(*[(9, 4), (9, 5), (9, 5), (9, 4.4), (9, 4.4), (9, 4.4), (9, 5), (9, 4)]); sec = X((1, .45), (.45, 1), (-.45, 1), (-1, .45), (-1, -.45), (-.45, -1), (.45, -1), (1, -.45)) * 1.12
    T = unit(np.gradient(P_, axis=0)); N = unit(np.cross(T, X(0, 0, 1)[None])); B = np.cross(N, T); pal = barre(P_[:, None] + B[:, None] * sec[None, :, :1] * r[:, None, :1] + N[:, None] * sec[None, :, 1:] * r[:, None, 1:])
    return [tole(p, f, pg, 2.5, 9, -1, 'poignee', 0., 50.), pal, tourner([(9.5, 4), (9.5, 11), (9, 12.4), (7.5, 12.8)], 8, (0, 1, 0), (x1 - 20, y, zc))]
def pied_barre(x, s, zt, z1):
    """Pied de barre de toit : embase, montant qui s'affine, retour vers la barre."""
    S = []
    for y, z, a, b, k in ((560, zt - 2, 64, 17, 0), (560, zt + 5, 65, 18, 0), (560, zt + 13, 60, 16, 0), (559, zt + 22, 40, 12, .1), (558, (zt + z1) / 2 + 8, 27, 9.5, .15), (553, z1 - 7, 21, 9, .6), (542, z1 + 2, 19, 8.5, 1.2), (524, z1 + 4, 18.5, 8.2, 1.5)):
        S.append([(x + a * u, s * (y - b * v * np.cos(k)), z - b * v * np.sin(k)) for u, v in ((1, .5), (.8, 1), (0, 1), (-.8, 1), (-1, .5), (-1, -.5), (-.8, -1), (0, -1), (.8, -1), (1, -.5))])
    return barre(np.array(S))
# ---------- vitres de porte ----------
def jalons(c, q, h, d=20.):
    """Ligne c échantillonnée avec un pli marqué au point q : un point au pli, un de chaque côté à h."""
    L = longueur(c)[-1]; s = shapely.LineString(c).project(shapely.Point(*q)); return sur(c, [0, d, s - h, s, s + h, (s + h + L - d) / 2, L - d, L])
def vitre_porte(f, gl, lang, nom='', pli=None):
    """Vitre : corps trapézoïdal et talon plus étroit qui descend dans la porte."""
    x0, z0, x1, z1 = lang.bounds; c = _anneau(gl); zb = gl.bounds[1]; pg = gl.union(lang); C = coins_de(gl); p = Plan(); bas = lambda a, b, n: np.c_[np.linspace(a, b, n + 1), np.full(n + 1, zb)]
    b = np.vstack([bas(C[0][0], x0, 1)[:-1], bas(x0, x1, 5)[:-1], bas(x1, C[3][0], 1)]); b[0], b[-1] = C[0], C[3]; n = len(b) - 1
    p.bloc(b, sur(arc(c, C[1], C[2]), Pas((22,), n - 2, (22,))), jalons(arc(c, C[0], C[1]), pli, 18.) if pli else sur(arc(c, C[0], C[1]), Pas((20,), 3, (20,))), sur(arc(c, C[3], C[2]), Pas((20,), 5 if pli else 3, (20,)))); p.bloc(bas(x0, x1, 5) * [1, 0] + [0, z0], b[1:-1], lin((x0, z0), (x0, zb), 2), lin((x1, z0), (x1, zb), 2)); return tole(p, f, pg, .6, 0, -1, nom, 4., 40.)
# ---------- calandre ----------
def contour_rr(x0, z0, x1, z1, r, k, ys, zs):
    """Rectangle arrondi agrandi de k : milieu de chaque arrondi et points des côtés aux abscisses ys et hauteurs zs, à partir du coin bas gauche en montant."""
    x0, z0, x1, z1, e = x0 - k, z0 - k, x1 + k, z1 + k, (r + k) * (1 - .5 ** .5); return X((x0 + e, z0 + e), *[(x0, z) for z in zs], (x0 + e, z1 - e), *[(y, z1) for y in ys], (x1 - e, z1 - e), *[(x1, z) for z in zs[::-1]], (x1 - e, z0 + e), *[(y, z0) for y in ys[::-1]])
def calandre(f, pg, FENTES, FENTE, PH, CLI):
    """Anneaux autour de chaque ouverture ; les lignes du logement de phare tournent dans l'angle au lieu de filer à travers les fentes."""
    p = Plan(); z = X(718, 755, 786, 807, 852, 939, 981); zi, m = z[1:-1], X(1, 1)
    for c in FENTES: b = FENTE(c).bounds; ys = (c - 36, c + 36); p.anneau(*[contour_rr(*b, 15, k, ys, zi) for k in (0, 8, 11.5, 15.5)], contour_rr(c - 74, z[0], c + 74, z[-1], 0, 0, ys, zi))
    for s in (1, -1):
        M = X(s, 1); co = X((551.5, 810.5), (555.5, 814.5), (560.5, 819.5)); ext = 793.
        L = [np.vstack([[(a, 981), (a, 942), (a, 852)], [c], [(y0, b), (y1, b), (ext, b)]]) for a, b, c, y0, y1 in ((548, 807, co[0], 588, 766), (553.5, 812.5, co[1], 595, 758), (559, 818, co[2], 603, 749))]; p.grille(np.stack(L) * M)
        zc = X(718, 746, 786, 807, 852, 942, 981); p.grille(np.stack([np.c_[np.full(7, y), z + (zc - z) * t] for y, t in ((518, 0), (538, .7), (543, .85))] + [np.vstack([[(548, 718), (548, 746), (548, 786)], [co[0]], L[0][2::-1]])]) * M)
        r = lambda q, e: q + X(*e); a = contour_rr(*PH.bounds, 30, 0, (603, 749), (852, 942)); b = np.vstack([[co[2]], [(559, 852), (559, 942)], [(559, 981)], [(603, 981), (749, 981)], [(787.5, 975.5)], [(ext, 942), (ext, 852)], [(ext, 818)], L[2][5:3:-1]]); p.anneau(a * M, b * M)
        a = contour_rr(*CLI.bounds, 12, 0, (580, 772), (746, 786)); b = np.vstack([[(548, 718), (548, 746), (548, 786)], [co[0]], L[0][4:6], [(ext, 807)], [(ext, 786), (ext, 746)], [(787.5, 723.5)], [(766, 718), (588, 718)]]); p.anneau(a * M, b * M)
    return tole(p, f, pg, 3.5, 30, -1, 'calandre', 0., 50.)
def porte_calandre(f, pg, sm, levre):
    """Cadre de la face avant : bandes haute et basse, montants resserrés dans l'angle, anneau autour du feu latéral."""
    p = Plan(); m = np.linspace(0, 735, 8); col = X(808, 820, 834, 850); L = cotes(sm, coins_de(sm), (3, 1, 3, 1), (0,), 0)[0][0]; zi = X(749, 815, 890, 949); ys = (888, 944)
    for s in (1, -1):
        M = X(s, 1); y = np.r_[m, 773, 790, col, ys, 982, 989, 1000]; k = len(m) + 1
        for zz, zc in (((694, 704, 714), 721), ((985, 990.5, 996), 978)): G = np.stack([np.c_[np.full(3, a), zz] for a in y]); G[k, 2 if zc < 800 else 0] = (790, zc); p.grille(G * M)
        p.grille(np.stack([np.vstack([[(790, 721)], np.c_[np.full(4, 797), (738, 815, 890, 961)], [(790, 978)]])] + [np.c_[np.full(6, a), np.r_[714, zi + (X(738, 815, 890, 961) - zi) * t, 985]] for a, t in zip(col, (.6, .4, .2, 0))]) * M)
        p.grille(np.stack([np.c_[np.full(6, a), np.r_[714, zi, 985]] for a in (982, 989, 1000)]) * M); p.anneau(L * M, contour_rr(850, 714, 982, 985, 0, 0, ys, zi) * M)
    y = np.r_[-y[:0:-1], y] * .996; return [tole(p, f, pg, 5, 26, -1, 'porte_calandre', 0., 50.), nappe(np.stack([levre(np.c_[y, np.full(len(y), 994.)], k) for k in range(6)]), sgn=1)]
# ---------- auvent ----------
def auvent(f, pg, fentes, coin):
    """fentes : abscisses des fentes ; coin : bord haut des oreilles qui remontent le long du pare-brise."""
    e = sorted([c + k for c in fentes if c > 0 for k in (-4, 4)]); v = np.r_[-13, -6, 2, 12, 26, 30, 50, 70, 74, 86, 99]; y = np.r_[0, 65, 130, 195, 240, e, max(e) + 7, 690, 718, 737, 750, 761]; y = np.r_[-y[:0:-1], y]; haut = lambda a: np.interp(abs(a), [640, 665, 690], [99, 100.5, 104]); G = np.stack([np.c_[np.full(len(v), a), np.r_[v[:-1], haut(a)]] for a in y]); T = []
    for i, (a, b) in enumerate(zip(y[:-1], y[1:])):
        if abs(b - a - 8) < 1e-6 and any(abs((a + b) / 2 - c) < 1e-6 for c in fentes): T.append((i, i + 1, 4, 8))
    p = Plan().grille(G, T)
    for s in (1, -1):
        b = G[-5:, -1] if s > 0 else G[:5, -1][::-1]; g = sur(X(*[(s * a, z) for a, z in coin[0]]), Pas((), 3, (9,))); d = sur(X(*[(s * a, z) for a, z in coin[1]]), Pas((), 3, (9,))); g[0], d[0] = b[0], b[-1]; p.bloc(b, sur(np.stack([g[-1], d[-1]]), 4), g, d)
    return tole(p, f, pg, 1.6, 10, 1, 'auvent', 0., 40., 1)
# ---------- jupe avant ----------
def jupe(f, pg, logements):
    c = _anneau(pg); c = c[c[:, 0] >= 0]; bas = c[(c[:, 1] < 470)]; bas = bas[np.argsort(bas[:, 0])]; zb = lambda y: float(np.interp(y, bas[:, 0], bas[:, 1])); cy = np.r_[420, 460, 500, 540, 580]; zz = np.r_[446, 474, 502]; p = Plan(); tr = max(c.tolist(), key=lambda q: q[0] + q[1]); br = X(672, zb(672))
    for s in (1, -1):
        G = np.stack([np.c_[np.full(7, y), [zb(y), 434, *zz, 515, 526]] for y in np.r_[0, 140, 280, 350, cy]]); G[:, -1, 1] = tr[1]; H = G * [s, 1]; p.grille(H, [(4, 8, 2, 4)]); lb = logements[0]; b = lb.bounds; R = np.vstack([G[4, 2:4], G[4:8, 4], G[8, 4:2:-1], G[8:4:-1, 2]])
        def u(k): a = np.r_[b[0] + k, 480, 500, 520, b[2] - k]; z = np.r_[b[1] + k, 474, b[3] - k]; return np.vstack([np.c_[np.full(2, a[0]), z[:2]], np.c_[a[:4], np.full(4, z[2])], np.c_[np.full(2, a[4]), z[:0:-1]], np.c_[a[:0:-1], np.full(4, z[0])]])
        L = [R, u(-7), u(0), u(5), u(12)]; p.anneau(*[q * [s, 1] for q in L]); q = L[-1]; p.grille(np.stack([np.c_[np.full(3, x), [q[0, 1], 474, q[2, 1]]] for x in q[2:7, 0]]) * [s, 1])
        d = arc(_anneau(pg), br, tr, (695, 490)); y = np.r_[580, 620, 655]; ba = np.vstack([np.c_[y, [zb(t) for t in y]], br]); ha = np.c_[np.r_[y + 8 * np.r_[0, 1, 2], tr[0]], np.full(4, tr[1])]; ha[0, 0] = 580; fr = (G[8, :, 1] - G[8, 0, 1]) / (G[8, -1, 1] - G[8, 0, 1]); g = coons(ba, ha, G[8], sur(d, fr * longueur(d)[-1])); p.grille(g * [s, 1])
    return tole(p, f, pg, 6, 18, -1, 'jupe', 0., 40.)
# ---------- élargisseurs, baguettes, montant ----------
def elargisseur(cu, Yf, n=15):
    o, i = [sur(np.array(c, float), Courbe((14, 45), n - 4, (45, 14))) for c in cu]; S = []
    for a, b in zip(o, i):
        y0 = float(Yf(a[0], max(a[1], 440))); S.append([(a[0] + (b[0] - a[0]) * k, y, a[1] + (b[1] - a[1]) * k) for k, y in ((0, y0 - 1), (0, y0 + 4), (.05, y0 + 9), (.22, y0 + 15), (.45, 873), (.72, 880.5), (.9, 881.5), (.975, 879), (1.0, 872), (1., 858), (.97, 838))])
    return nappe(np.array(S), tours=6)
def baguette(f, x0, x1, s0, s1):
    d = np.r_[1, 6, 11, 17, 25]; z = np.r_[620 + d, 654, 688 - d[::-1]]; g, h = x0 + s0 * (688 - z) / 68, x1 + s1 * (688 - z) / 68; n = max(1, int(round((x1 - x0) / 130))); G = np.stack([np.c_[np.r_[a + d, np.linspace(a + 25, b - 25, n + 1)[1:-1], b - d[::-1]], np.full(9 + n, k)] for a, b, k in zip(g, h, z)], 1)
    return tole(Plan().grille(G), f, Polygon([(x0 + s0, 620), (x1 + s1, 620), (x1, 688), (x0, 688)]).buffer(-1, join_style=2), 1.5, 8, -1, 'baguette')
# ---------- rétroviseur ----------
def retroviseur(c=(806, 990, 1192), a=100., b=113., h=74.):
    """Coque en dôme, rebord et logement du miroir d'un seul tenant, bras tiré d'une ouverture de la coque."""
    c = X(*c); n = 4; m = 4 * n; P = []; Q = []; per = [(-1 + 2 * k / n, -1) for k in range(n)] + [(1, -1 + 2 * k / n) for k in range(n)] + [(1 - 2 * k / n, 1) for k in range(n)] + [(-1, 1 - 2 * k / n) for k in range(n)]
    def sup(u, v): t = np.arctan2(v, u); q = (abs(np.cos(t)) ** 3 + abs(np.sin(t)) ** 3) ** (-1 / 3); return X(np.cos(t) * q, np.sin(t) * q)
    xd = lambda r: -a * (1 - min(r, 1.) ** 2.25) ** (1 / 2.25)
    def disque(r0, prof, fl):      # grille centrale : carré ramené à une forme arrondie de rayon r0
        o = len(P)
        for i in range(n + 1):
            for j in range(n + 1): u, v = -1 + 2 * i / n, -1 + 2 * j / n; k = max(abs(u), abs(v)); y = sup(u, v) * k * r0 if k else X(0, 0); P.append(prof(k * r0, y))
        for i in range(n):
            for j in range(n): q = [o + i * (n + 1) + j, o + (i + 1) * (n + 1) + j, o + (i + 1) * (n + 1) + j + 1, o + i * (n + 1) + j + 1]; Q.append(q[::-1] if fl else q)
        return [o + int(round((u + 1) * n / 2)) * (n + 1) + int(round((v + 1) * n / 2)) for u, v in per]
    dome = lambda r, y: X(c[0] + xd(r), c[1] + b * y[0], c[2] + h * y[1]); fond_ = lambda r, y: X(784, c[1] + b * y[0], c[2] + h * y[1]); an = [disque(.42, dome, True)]; tr = set()
    def rang_(pts): o = len(P); P.extend(pts); return list(range(o, o + m))
    for r in (.66, .84, .935, .985): an.append(rang_([dome(r, sup(*q) * r) for q in per]))
    for r, x in ((1., 806 - 7), (1., 806), (.962, 806), (.952, 800), (.945, 784)): an.append(rang_([X(x, c[1] + b * (sup(*q) * r)[0], c[2] + h * (sup(*q) * r)[1]) for q in per]))
    j0 = 3 * n + 1      # côté caisse (-Y), un peu sous le milieu
    trou = {(k, j) for k in (2, 3) for j in (j0 + 1, j0 + 2)}
    for k in range(len(an) - 1):
        for j in range(m):
            if (k, j % m) in {(x, y % m) for x, y in trou}: continue
            A0, B0, J = an[k], an[k + 1], (j + 1) % m; Q.append([A0[j], B0[j], B0[J], A0[J]][::-1])
    e = disque(.72, fond_, False); A0 = an[-1]
    for j in range(m): J = (j + 1) % m; Q.append([A0[j], e[j], e[J], A0[J]][::-1])
    j1, j2, j3 = (j0 + 1) % m, (j0 + 2) % m, (j0 + 3) % m; L = [an[2][j1], an[3][j1], an[4][j1], an[4][j2], an[4][j3], an[3][j3], an[2][j3], an[2][j2]]; V = np.array(P); prec = L; ce = V[L].mean(0)
    for o, r in ((X(771, 893, 1161), 29), (X(768, 874, 1153), 26), (X(766, 850, 1144), 27)):
        d = X(-.1, -.92, -.38); d /= np.linalg.norm(d); w = V[L] - ce; w -= np.outer(w @ d, d); w /= np.linalg.norm(w, axis=1)[:, None]; s = len(P); P.extend(o + w * r * 1.1); cur = list(range(s, s + 8)); Q += [[prec[i], prec[(i + 1) % 8], cur[(i + 1) % 8], cur[i]] for i in range(8)]; prec = cur
    Q += [[prec[k] for k in q] for q in fond(8).tolist()]; V, Q = np.array(P), np.array(Q)
    E, _, ct = topo(Q, len(V)); assert (ct == 2).all(), 'rétroviseur ouvert'; Q = orienter(Q, len(V)); C = Cage(V, Q, 2); v = C[0][C[1]]; return C if np.einsum('ij,ij->', v[:, 0], np.cross(v[:, 1], v[:, 2])) > 0 else Cage(V, Q[:, ::-1], 2)
def orienter(Q, n):
    """Rend toutes les faces d'une surface connexe orientées dans le même sens."""
    from collections import defaultdict
    D = defaultdict(list); Q = Q.copy()
    for i, q in enumerate(Q.tolist()):
        for a, b in zip(q, q[1:] + q[:1]): D[min(a, b), max(a, b)].append(i)
    vu = {0}; f = [0]
    while f:
        i = f.pop(); q = Q[i].tolist(); s = set(zip(q, q[1:] + q[:1]))
        for a, b in list(s):
            for j in D[min(a, b), max(a, b)]:
                if j in vu: continue
                w = Q[j].tolist()
                if (a, b) in set(zip(w, w[1:] + w[:1])): Q[j] = Q[j][::-1].copy()
                vu.add(j); f.append(j)
    return Q
