"""Ville photographiée au bout du pont : python skyline.py durban_pier_dawn_16k.hdr ciel.exr sortie.exr [az_soleil=-6] [voile=1] [controle.jpg]

Aucun immeuble en 3D : trois bandes de la vraie skyline du panorama « Durban Pier Dawn » (Poly Haven) sont détourées, puis recomposées sur le ciel d'orage du film comme un matte painting :
immeubles à contre-jour, voile de pluie plus épais vers l'horizon et dans l'axe du soleil, lampes et fenêtres gardées à leur vraie intensité. ciel.exr est la sortie 16384 x 8192 de ciel_orage.py."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, sys, numpy as np, OpenEXR
HAUT, BAS, U_SOLEIL, ECH = 640, 40, .59985, .35      # rangées gardées au-dessus et au-dessous de l'horizon
#        début dans l'aperçu recentré (sur 6000), largeur, bord gauche posé à tant de degrés à droite de l'axe du pont, colonnes utiles
BANDES = [('S2', 572, 438, -33.4, (0, None), 1.09), ('S1', 5270, 1200, -103.5, (0, None), 1.), ('S3', 1300, 1275, -5.6, (0, None), 1.), ('S4', 5880, 590, 61., (None, None), -1.)]      # la quatrième est la première, retournée : jamais dans la même image
lum = lambda x: x @ np.float32([.2126, .7152, .0722])


def flou(x, s): return cv2.GaussianBlur(x, (0, 0), s)


def detourer(v):
    """Alpha des immeubles : GrabCut à demi-résolution, relié au sol, bord affiné sur la photo."""
    H, W = v.shape[:2]; d = np.clip(v / 1.6, 0, 1) ** .45; p = cv2.resize((255 * d).astype(np.uint8), (W // 2, H // 2), interpolation=cv2.INTER_AREA); h, w = p.shape[:2]; m = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(np.float32); e = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)); e = cv2.boxFilter((e > 42).astype(np.float32), -1, (13, 13)); m[e > .30] = cv2.GC_PR_FGD; m[cv2.boxFilter((e > .02).astype(np.float32), -1, (25, 25)) < .01] = cv2.GC_BGD; m[h - (BAS + 46) // 2:] = cv2.GC_FGD; m[:6] = cv2.GC_BGD
    n = max(1, w // 420); r = np.zeros((h, w), np.uint8)
    for k in range(n):      # par fenêtres : le ciel change de teinte d'un bout à l'autre
        a, b = max(0, k * w // n - 60), min(w, (k + 1) * w // n + 60); q = m[:, a:b].copy(); cv2.grabCut(p[:, a:b], q, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK); i, j = k * w // n, (k + 1) * w // n; r[:, i:j] = ((q == 1) | (q == 3))[:, i - a:j - a]
    r = cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); _, L = cv2.connectedComponents(r); r = (L == L[-1, w // 2]).astype(np.uint8); inv = 1 - r; _, L, st, _ = cv2.connectedComponentsWithStats(inv)
    for c in range(1, len(st)):
        if st[c, 1] > 8: r[L == c] = 1 if st[c, 4] < 900 else r[L == c]      # trous fermés : vitres claires prises pour du ciel
    a = cv2.resize(r.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); G = cv2.cvtColor(d.astype(np.float32), cv2.COLOR_BGR2GRAY); f = lambda x: cv2.boxFilter(x, -1, (9, 9)); mg, ma = f(G), f(a); A = (f(G * a) - mg * ma) / (f(G * G) - mg * mg + 4e-4); return np.clip((f(A) * G + f(ma - A * mg) - .12) / .76, 0, 1)


def ville(photo, ciel, az, voile=1.):
    """Rend (bande RVB, première rangée) : la ville posée sur le ciel, dans l'orientation du ciel."""
    H, W = ciel.shape[:2]; hz = H // 2; y0, y1 = hz - HAUT, hz + BAS; px = W / 360; axe = (U_SOLEIL + az / 360) * W; fond = ciel[y0:y1].astype(np.float32); R = fond.copy(); T = np.zeros(fond.shape[:2], np.float32)
    el = (hz - np.arange(y0, y1) - .5) / px; borne = lambda x, m: x * np.minimum(1, m / np.maximum(lum(x), 1e-3))[..., None]; mur = borne(ciel[hz - int(20 * px):hz - int(5 * px)].astype(np.float32), 3.); amb = np.repeat(mur.mean(0)[None], 3, 0); t = lambda x, s: cv2.GaussianBlur(np.concatenate([x[:, -2000:], x, x[:, :2000]], 1), (0, 0), s)[1:2, 2000:-2000]; amb = t(amb, 420)
    bas = np.repeat(borne(ciel[hz - int(7 * px):hz - int(1.2 * px)].astype(np.float32), 2.6).mean(0)[None], 3, 0); bas = t(bas, 260)      # couleur du voile : le ciel juste au-dessus de l'horizon
    noir = np.clip((.62 * lum(bas) - lum(fond)) / (.18 * lum(bas)), 0, 1) * np.clip((7 - el) / 2, 0, 1)[:, None]; noir = cv2.dilate(noir.astype(np.float32), np.ones((9, 9), np.uint8)); cote = ((np.arange(W) - axe + W / 2) % W - W / 2) / px; noir *= np.clip((cote - 15) / 5, 0, 1) * np.clip((80 - cote) / 4, 0, 1); noir = flou(noir, 4)[..., None]; R = R * (1 - noir) + bas * .95 * noir      # les bâtiments sombres du ciel d'origine disparaissent derrière la ville
    for nom, a_, n, deg, (u, z), k in BANDES:
        i = (int(a_ / 6000 * W + W / 2) + np.arange(int(n / 6000 * W))) % W; v = photo[y0:y1][:, i].astype(np.float32)[:, u:z]
        if nom == 'S3': m = np.zeros(v.shape[:2], np.float32); m[405:572, 34:88] = 1; m = flou(m, 2.5)[..., None]; v = v * (1 - m) + np.roll(v, -58, 1) * m      # la bannière au nom de la ville : on prolonge la façade
        if k < 0: v = v[:, ::-1].copy()
        if abs(k) != 1: q = cv2.resize(v, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC); o = int(round(HAUT * k)) - HAUT; v = np.maximum(q[o:o + HAUT + BAS], 0)      # agrandie autour de l'horizon
        a = detourer(v)
        S = v * (1 - (a > .02))[..., None]; w_ = (a <= .02).astype(np.float32); cs = flou(S, 40) / np.maximum(flou(w_, 40), 1e-3)[..., None]; Y = lum(v); lo = flou(np.minimum(Y, 1.5), 6); chaud = v[..., 0] / np.maximum(v[..., 2], 1e-3); vif = np.clip((Y / np.maximum(lo, .05) - 1.25) / .8, 0, 1) * np.clip((chaud - .72) / .25, 0, 1); lampe = np.clip((Y - 1.6) / 1.5, 0, 1); vif = np.maximum(vif, lampe)
        neutre = v / np.float32([.88, 1., 1.20]); x = np.round(axe + deg * px).astype(int) + np.arange(v.shape[1]); x %= W; A_ = amb[:, x]
        cv_ = np.maximum(flou(S, 160) / np.maximum(flou(w_, 160), 1e-3)[..., None], .05); corps = np.minimum(v, 4 * lo[..., None]) / cv_ * borne(bas[:, x], .75) * .92; feux = np.maximum(v - .55 * lo[..., None], 0) * vif[..., None] * 1.2;      # le rapport immeuble / ciel est celui de la photo
        halo = np.maximum(v - cs * 1.06, 0) * np.clip((chaud - .80) / .2, 0, 1)[..., None] * (1 - a)[..., None] * .8
        h = np.clip((.06 + .30 * np.exp(-np.maximum(el, 0) / 2.0)) * voile, 0, .94)[:, None, None].astype(np.float32); B = bas[:, x] * np.float32([.94, .97, 1.03]) * .80; f = corps * (1 - h) + B * h + (feux + halo) * (1 - .45 * h)
        bord = np.minimum(1, np.minimum(np.arange(v.shape[1]), np.arange(v.shape[1])[::-1]) / 24.).astype(np.float32); al = (a * bord)[..., None]; R[:, x] = R[:, x] * (1 - al) + f * al + halo * bord[None, :, None] * (1 - al); T[:, x] = np.maximum(T[:, x], a)
    # l'horizon du ciel d'origine (collines, route) se fond dans le voile
    g = np.clip(1 - np.abs(el) / 2.6, 0, 1)[:, None, None].astype(np.float32) ** 1.2 * .85; loin = np.abs((np.arange(W) - axe + W / 2) % W - W / 2) / px; g = g * np.clip((112 - loin) / 14, 0, 1)[None, :, None].astype(np.float32) * (1 - T)[..., None]; R = R * (1 - g) + bas * .86 * g; return R, y0, T


if __name__ == '__main__':
    A = sys.argv[1:]; photo = cv2.imread(A[0], cv2.IMREAD_UNCHANGED)[:, :, ::-1]; ciel = OpenEXR.File(A[1]).channels()['RGB'].pixels; az = float(A[3]) if len(A) > 3 else -6.; vo = float(A[4]) if len(A) > 4 else 1.
    c = np.array(ciel, np.float16); hz = c.shape[0] // 2; L = c.astype(np.float32); L /= ECH; R, y0, T = ville(photo, L, az, vo); del photo
    if len(A) > 5:
        W = R.shape[1]; axe = (U_SOLEIL + az / 360) * W; i = (int(axe) + np.arange(-int(100 / 360 * W), int(100 / 360 * W))) % W; q = np.clip(R[:, i] * .28 * 1.1, 0, 1) ** (1 / 2.2); n = q.shape[1] // 3; cv2.imwrite(A[5], (255 * np.concatenate([q[:, k * n:(k + 1) * n] for k in range(3)] + [np.repeat(T[:, i][:, n:2 * n, None], 3, 2)]))[..., ::-1], [1, 90])
    if A[2] != '-': c[y0:y0 + len(R)] = np.minimum(R * ECH, 6e4).astype(np.float16); OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': c}).write(A[2])
