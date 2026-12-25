"""Organes communs : roulements, cardans, pignons, joints, courroies, silentblocs."""
from kit import *
X = lambda *a: np.array(a, float)
P = lambda pts: Polygon(np.array(pts))
def at(m, o, d, up=(0, 0, 1)): return place(m, o, d, up)
def roul_bille(ri, re, w, o, d, n=9):
    """Roulement à billes : dict acier/…"""
    rm = (ri + re) / 2; b = (re - ri) * .3; g = [ring([(ri, 0), (rm - b * .75, 0), (rm - b * .75, w), (ri, w)], .6, 36), ring([(rm + b * .75, 0), (re, 0), (re, w), (rm + b * .75, w)], .6, 36)] + [sphere((rm * np.cos(t), rm * np.sin(t), w / 2), b, 10) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    return at(join(*g), o, d)
def roul_conique(ri, re, w, o, d, n=16):
    """Roulement à rouleaux coniques ; d pointe vers le petit côté."""
    rm = (ri + re) / 2; t = re - ri; cone = ring([(ri, 0), (rm + t * .02, 0), (rm + t * .02, w * .1), (rm - t * .16, w * .85), (ri, w * .85)], .5, 36); cup = ring([(re, w * .15), (re, w), (rm + t * .12, w), (rm + t * .33, w * .15)], .5, 36)
    a, b = X(rm + t * .13, 0, w * .12), X(rm - t * .03, 0, w * .84); r1, r2 = t * .15, t * .12; ro = cyl(a, b, r1, r2, 8, .4)
    return at(join(cone, *[rot(ro, 'z', q) for q in np.linspace(0, 360, n, endpoint=False)]), o, d), at(cup, o, d)
def rouleaux(ri, re, w, o, d, n=14):
    rm = (ri + re) / 2; r = (re - ri) * .28; return at(join(ring([(rm + r, 0), (re, 0), (re, w), (rm + r, w)], .5, 32), *[cyl((rm * np.cos(t), rm * np.sin(t), w * .08), (rm * np.cos(t), rm * np.sin(t), w * .92), r, None, 8, .4) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]), o, d)
def joint_spi(ri, re, w, o, d): return at(ring([(ri, w * .3), (ri + 1.5, 0), (re, 0), (re, w), (re - 2, w), (re - 3, w * .5), (ri + 2, w * .7)], .5, 40), o, d)
def pign(re, z, w, m=2.2, ri=0, hel=0, o=(0, 0, 0), d=(0, 0, 1), bev=.6, tr=None):
    """Pignon cylindrique (droit ou hélicoïdal) de rayon de tête re, z dents, largeur w."""
    h = 2.1 * m; pg = gear2d(re, z, h); c = np.array(pg.exterior.coords)[:-1]
    if tr: pg = tr(pg)
    if hel:
        n = 5; S = [np.c_[c @ rotm('z', hel * k / (n - 1))[:2, :2].T, np.full(len(c), w * k / (n - 1))] for k in range(n)]; m_ = loft(S, True) if not ri else None
        if ri:
            ms = [loft(S, False)]; hole = circ(0, 0, ri, 32)
            for k, up in ((0, 0), (n - 1, 1)): v, f = tri_cap(Polygon(S[k][:, :2]).difference(hole)); ms.append((np.c_[v, np.full(len(v), S[k][0, 2])], f if up else f[:, ::-1]))
            hc = np.array(hole.exterior.coords)[:-1]; ms.append(flip(loft([np.c_[hc, np.zeros(len(hc))], np.c_[hc, np.full(len(hc), w)]], False))); m_ = join(*ms)
        return at(m_, o, d)
    return at(extrude(pg.difference(circ(0, 0, ri, 32)) if ri else pg, w, bev), o, d)
def tri_cap(pg):
    from kit import _tri
    return _tri(pg)
def couronne(re, ri, z, w, o, d, cone=.35, h=9):
    """Couronne hypoïde : dents sur une face conique spiralée."""
    n = z * 4; t = np.linspace(0, 2 * np.pi, n, endpoint=False); L = 6; S = []
    S.append(np.c_[ri * np.cos(t), ri * np.sin(t), 0 * t]); S.append(np.c_[re * np.cos(t), re * np.sin(t), 0 * t]); S.append(np.c_[re * np.cos(t), re * np.sin(t), 0 * t + w * .55])
    for k in range(L):
        q = k / (L - 1); r = re - (re - ri * 1.12) * q; tt = t + .32 * q; dent = np.array([0, 1, 1, 0])[np.arange(n) % 4]; S.append(np.c_[r * np.cos(tt), r * np.sin(tt), w * .62 + (re - r) * cone * -.1 + dent * h * (1 - .25 * q) - (0 if k else 0)])
    S.append(np.c_[ri * np.cos(t + .32), ri * np.sin(t + .32), 0 * t + w * .5]); m = loft(S, False); a, b = S[-1], S[0]; m = join(m, loft([a, b], False)); return at(outward(m), o, d)
def pign_conique(r1, r2, z, w, o, d, sp=.5, h=7):
    """Pignon d'attaque conique spiralé ; d va du gros vers le petit bout."""
    n = z * 6; t = np.linspace(0, 2 * np.pi, n, endpoint=False); de = np.array([0, .7, 1, 1, .7, 0])[np.arange(n) % 6]; S = []
    for q in np.linspace(0, 1, 7): r = r1 + (r2 - r1) * q; rr = r - h * (1 - .35 * q) * (1 - de); S.append(np.c_[rr * np.cos(t + sp * q), rr * np.sin(t + sp * q), 0 * t + w * q])
    return at(loft(S), o, d)
def croisillon(o, a, b, L=82, r=13.5):
    """Croisillon de cardan : a, b axes des tourillons, L entraxe hors cuvettes."""
    o = X(*o); g = [sphere(o, r * 1.25, 14)]; caps = []
    for ax_ in (a, b):
        ax_ = X(*ax_) / np.linalg.norm(ax_)
        for s in (1, -1): g.append(cyl(o, o + ax_ * s * L * .40, r * .62, None, 14)); caps.append(cyl(o + ax_ * s * L * .30, o + ax_ * s * L * .5, r, None, 20, 1))
    return join(*g), join(*caps)
def machoire(o, d, a, L=82, r=13.5, base=30, rb=28, w=30, bore=0):
    """Mâchoire (fourche) de cardan : centre croisillon o, d direction de l'arbre, a axe du tourillon porté."""
    o, d, a = X(*o), X(*d) / np.linalg.norm(d), X(*a) / np.linalg.norm(a); n = np.cross(d, a); h = L / 2
    ear = scut(0, su(9, *[scy(o + a * s * (h - 15), o + a * s * h, r + 7.5, None, 2) for s in (1, -1)], *[scap(o + a * s * (h - 8), o + d * (base * .9) + a * s * (h - 20), 9, 11) for s in (1, -1)], scy(o + d * base, o + d * (base + w), rb, None, 3), scap(o + d * (base + 4) - a * (h - 22), o + d * (base + 4) + a * (h - 22), 12)), scy(o - a * h * 1.2, o + a * h * 1.2, r + .2, None, 0), ssph(o, r * 1.9))
    if bore: ear = scut(0, ear, scy(o, o + d * (base + w + 5), bore, None, 0))
    return cast(ear, 2.8, 2600)
def silentbloc(o, a, R, L, ri=6.5, rin=11):
    """Bague : (acier, caoutchouc)."""
    o, a = X(*o), X(*a) / np.linalg.norm(a); p, q = o - a * L / 2, o + a * L / 2; return join(pipe(p - a * 2, q + a * 2, rin, ri, 20), pipe(p, q, R, R - 2.2, 28)), pipe(p + a * 1.5, q - a * 1.5, R - 2.2, rin, 28)
def rotule(o, d, R=15, L=34, cone=8.5):
    """Rotule : boîtier + soufflet + queue conique ; d sens de la queue."""
    o, d = X(*o), X(*d) / np.linalg.norm(d); hs = at(turn([(R * .8, -R * .95), (R, -R * .6), (R, R * .55), (R * .7, R * .8)], 1.5, 24), o, d); b = at(rev([(R * .75, R * .7), (R * .95, R * 1.0), (R * .7, R * 1.55), (cone * .95, R * 1.7)][::1], 20), o, d); st = at(turn([(cone * .8, R * .6), (cone, R * 1.5), (cone * .86, R * 1.5 + L * .5), (cone * .66, R * 1.5 + L * .52), (cone * .66, R * 1.5 + L)], .5, 16), o, d); return hs, b, st
def collier(o, d, r, w=12):
    """Collier à vis."""
    o, d = X(*o), X(*d) / np.linalg.norm(d); R = frame(d); u = R[:, 0]; return join(at(ring([(r, -w / 2), (r + 1.2, -w / 2), (r + 1.2, w / 2), (r, w / 2)], .2, 32), o, d), at(box(-6, -5, 0, 6, 5, 7, 1), o + u * (r + .5), u), cyl(o + u * (r + 5) - R[:, 1] * 9, o + u * (r + 5) + R[:, 1] * 11, 3.4, None, 10))
def poulie(re, w, gorges=6, moyeu=22, o=(0, 0, 0), d=(0, 0, 1), voile=4, ri=None, ep=5):
    """Poulie Poly-V emboutie ; axe d (vers le moteur) ; voile = retrait du voile par rapport à la face avant."""
    p = [(re, 0)]; pas = (w - 6) / gorges; v = min(voile, w - 7); q = re - ep - 2
    for i in range(gorges): z = 3 + i * pas; p += [(re - 1, z), (re - 4, z + pas / 2)]
    p += [(re - 1, w - 3), (re, w - 2.5), (re, w), (q, w), (q, v + 7), (q - 4, v + 4), (moyeu + 5, v + 4), (moyeu, v + 7), (moyeu * .45, v + 7), (0, v + 7), (0, v - 1), (moyeu * .45, v - 1), (moyeu, v - 1), (moyeu + 5, v), (q - 6, v), (q - 1, v - 3), (q, 0)]
    m = outward(rev(p, 48, closed=True)); return at(m, o, d)
def courroie(cs, w=21, x0=0, ep=4.5, dos=()):
    """Courroie autour de poulies [(y,z,r,sens)] dans le plan x=x0..x0+w ; sens +1 brin intérieur, -1 galet sur le dos."""
    if sum(cs[i - 1][0] * cs[i][1] - cs[i][0] * cs[i - 1][1] for i in range(len(cs))) < 0: cs = cs[::-1]
    n = len(cs); L = []
    for i in range(n):
        a, b = cs[i], cs[(i + 1) % n]; pa, pb = X(*a[:2]), X(*b[:2]); ra, rb = a[2] * a[3], b[2] * b[3]; d = pb - pa; D = np.linalg.norm(d); u = d / D; nv = X(u[1], -u[0]); c = (ra - rb) / D; s = np.sqrt(max(1 - c * c, 0)); m = nv * s + u * c; L.append((pa + m * ra, pb + m * rb))
    pts = []
    for i in range(n):
        c = X(*cs[i][:2]); p, q = L[i - 1][1], L[i][0]; r = cs[i][2]; a0, a1 = np.arctan2(*(p - c)[::-1]), np.arctan2(*(q - c)[::-1]); da = a1 - a0
        if cs[i][3] > 0: da = da % (2 * np.pi)
        else: da = -((-da) % (2 * np.pi))
        k = max(2, int(abs(da) / .12)); pts += [c + r * X(np.cos(a0 + da * j / k), np.sin(a0 + da * j / k)) for j in range(k + 1)]
    C = np.array(pts); keep = np.r_[True, np.linalg.norm(np.diff(C, axis=0), axis=1) > .4]; C = C[keep]; o = Polygon(C).buffer(0); o = max(getattr(o, 'geoms', [o]), key=lambda g: g.area)
    return extrude(o.buffer(ep / 2).difference(o.buffer(-ep / 2)), w, .4, 'x', (x0, 0, 0))
def pneu(R=359, r=190.5, w=228, rim=178):
    """Pneu 225/75R15 : carcasse + pavés tout-terrain (axe local z, centré)."""
    h = R - 9; pr = [(r + 2, -rim / 2 + 5), (r + 9, -rim / 2 + .5), (r + 19, -rim / 2 - 1.5), (r + 34, -rim / 2 - 15), ((r + R) / 2 + 4, -w / 2), (R - 42, -w / 2 + 4), (R - 20, -w / 2 + 14), (h, -w / 2 + 28)]; pr = smooth(pr, 4); k = [(h + 1.5, z) for z in np.linspace(-w / 2 + 40, w / 2 - 40, 7)]
    inn = [(r + 14, rim / 2 - 8), (r + 40, w / 2 - 22), (R - 40, w / 2 - 20), (R - 24, w / 2 - 40), (R - 24, -w / 2 + 40), (R - 40, -w / 2 + 20), (r + 40, -w / 2 + 22), (r + 14, -rim / 2 + 8)]
    prof = [tuple(q) for q in pr] + k + [(q[0], -q[1]) for q in pr[::-1]] + [(r + 2, rim / 2 - 6)] + inn + [(r + 2, -rim / 2 + 6)]; car = outward(rev(prof, 72, closed=True)); bl = []
    def bloc(z0, z1, a0, a1, sk, r0=h - 2, r1=R):
        V = []
        for rr, g in ((r0, 0), (r1, .8)):
            for z, a in ((z0 + g, a0), (z0 + g, a1), (z1 - g, a1 + sk), (z1 - g, a0 + sk)):
                q = rr - 7 * max(abs(z) - 78, 0) / 20; V.append((q * np.cos(a), q * np.sin(a), z))
        return (np.array(V), np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]))
    n = 58; da = 2 * np.pi / n
    for i in range(n):
        a = i * da
        for z0, z1, of, sk in ((-22, 22, 0, .02), (30, 60, .5, .035), (-60, -30, .5, -.035), (67, 99, .15, .02), (-99, -67, .15, .02)): bl.append(outward(bloc(z0, z1, a + of * da, a + of * da + da * .74, sk)))
    fl = []  # crampons d'épaule et lettrage simplifié
    return join(car, *bl)
