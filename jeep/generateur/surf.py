"""Surfaces maîtresses de la caisse XJ 2000 (numérisées sur plan 1:1,69 et recalées sur les cotes d'usine)."""
from kit import *
def doux(pts, s=22):
    """Profil passant près des points, à courbure continue (lissage gaussien de l'interpolation, sigma en mm)."""
    from scipy.ndimage import gaussian_filter1d; from scipy.interpolate import CubicSpline
    p = sorted(pts); lo, hi = p[0][0], p[-1][0]; f = interp(pts); m = 4 * s; x = np.arange(lo - m, hi + m, 1.); e = 1.; a, b = (f(lo + e) - f(lo)) / e, (f(hi) - f(hi - e)) / e; y = np.where(x < lo, f(lo) + a * (x - lo), np.where(x > hi, f(hi) + b * (x - hi), f(x))); y = gaussian_filter1d(y, s, mode='nearest'); g = CubicSpline(x[::4], y[::4]); return lambda t: g(np.clip(t, lo, hi))
# largeur demi-caisse en plan (z≈900)
W = doux([(-640, 806), (-600, 818), (-540, 830), (-460, 839), (-300, 846), (0, 849), (600, 850), (1600, 850), (2600, 849), (3050, 846), (3180, 840), (3280, 830), (3350, 815), (3410, 790)], 40)
_lo = doux([(330, -62), (380, -48), (425, -34), (457, -24), (520, -10), (600, -3), (700, 0), (900, 0)], 14)
crease = lambda x: 966 + .0185 * x                      # pli de caisse
_ub = doux([(-700, 838), (1500, 838), (2300, 834), (3000, 822), (3300, 812)], 60)   # demi-largeur ceinture de caisse z=1140
_us = interp([(600, .39), (1600, .392), (3100, .425)])  # dévers des vitres
def sig(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def Y(x, z):
    """Demi-largeur extérieure de caisse en (x,z)."""
    x, z = np.asarray(x, float), np.asarray(z, float); lo = W(x) + _lo(z) - 6 * sig((z - crease(x)) / 13) - .03 * np.maximum(z - crease(x) - 13, 0)
    up = _ub(x) - _us(x) * (z - 1140); d = up - lo; k = 16.  # raccord lisse min(lo,up)
    h = np.maximum(k - np.abs(d), 0) / k; return np.minimum(lo, up) - h * h * k * .25
def side(off=0):
    def f(p): return np.c_[p[:, 0], Y(p[:, 0], p[:, 1]) - off, p[:, 1]]
    return f
# profils longitudinaux
hood_c = doux([(-632, 985), (-618, 1006), (-590, 1023), (-545, 1038), (-400, 1056), (-200, 1083), (0, 1107), (200, 1128), (400, 1143), (560, 1150)], 16)
seam_z = doux([(-632, 975), (-618, 990), (-590, 1000), (-400, 1027), (-200, 1053), (0, 1077), (200, 1091), (350, 1098), (470, 1102), (560, 1122), (620, 1140)], 16)
seam_y = lambda x: 774 - (np.asarray(x) + 620) * (774 - 762) / 1200.      # joint capot-aile, relevé sur photo : presque parallèle au flanc
shld_z = doux([(-640, 975), (-620, 990), (-590, 995), (-300, 1025), (0, 1049), (300, 1064), (480, 1068), (560, 1083), (620, 1105), (660, 1125)], 16)
seam_f = lambda x: seam_z(x) - 9 * sig((np.asarray(x) + 560) / 120)      # arête haute de l'aile, au ras du capot
def hood(p):
    x, y = p[:, 0], p[:, 1]; s = np.abs(y) / seam_y(x); c, e = hood_c(x), seam_z(x)
    z = c - (c - e) * (.42 * s ** 2 + .58 * s ** 7)
    # bossage central large à flancs droits (capot 97+)
    b = 9 * sig((245 + (x + 600) * .075 - np.abs(y)) / 26) * sig((x + 560) / 120); return np.c_[x, y, z + b - 9 * sig((x + 560) / 120)]
def fender(p):
    """v=z jusqu'à 930 puis coupe déroulée 930→1130 vers le joint de capot."""
    x, v = p[:, 0], p[:, 1]; o = np.zeros((len(x), 3)); D = np.linspace(-.17, .17, 35); W_ = 1 + np.cos(np.pi * D / .18); W_ /= W_.sum()
    for d, pw in zip(D, W_):
        s = np.clip((v - 930) / 200 + d * np.clip((v - 930) / 40, 0, 1) * np.clip((1130 - v) / 30, 0, 1), -5, 1); zs = shld_z(x); t = np.clip(s / .5, None, 1); z = np.where(v < 930, v, 930 + (zs - 930) * np.maximum(t, 0)); y = Y(x, np.minimum(z, 1090))
        w = np.clip((s - .5) / .5, 0, 1); o += np.c_[x, y + (seam_y(x) + 2.5 - y) * w, z + (seam_f(x) - z) * w] * pw
    lo = v <= 930; o[lo] = np.c_[x[lo], Y(x[lo], v[lo]), v[lo]]; return o
# pavillon : profil au centre, gouttière
roof_c = doux([(960, 1512), (985, 1531), (1010, 1546), (1050, 1561), (1120, 1573), (1300, 1587), (1600, 1602), (2000, 1613), (2400, 1619), (2800, 1621), (3000, 1620), (3060, 1617), (3110, 1607), (3140, 1594)], 18)
gut_z = doux([(960, 1440), (1000, 1462), (1060, 1508), (1120, 1530), (1300, 1539), (1600, 1551), (2000, 1560), (2400, 1565), (2900, 1565), (3050, 1562), (3100, 1552), (3140, 1534)], 16)
gut_y = lambda x: Y(x, gut_z(x))
def roof(p):
    """u=x, v∈[-1,1] : coupe transversale, v=±1 à la gouttière."""
    x, v = p[:, 0], p[:, 1] / 700.; a = np.abs(v); c, e, g = roof_c(x), gut_z(x), gut_y(x)
    # centre presque plat, épaule de rayon ~70 vers la gouttière
    t = np.clip((a - .80) / .20, 0, 1); y = np.where(a < .8, a / .8 * (g - 92), g - 92 + 92 * np.sin(t * np.pi / 2)); h = c - e
    crown = 16 * (y / g) ** 2; z = c - crown - (h - 16) * np.where(a < .8, 0, 1 - np.cos(t * np.pi / 2)) - 0
    return np.c_[x, np.sign(v) * y, z]
# pare-brise (u=y, v=z)
ws_c = doux([(1130, 520), (1150, 541), (1250, 645), (1350, 757), (1450, 876), (1530, 978), (1560, 1018)], 30)
def ws(p, off=0):
    y, z = p[:, 0], p[:, 1]; x = ws_c(z) + 50 * (np.abs(y) / 760) ** 2.3; return np.c_[x + off * .72, y, z - off * .7]
# face arrière : x=G(y,z)
gate_c = doux([(440, 3398), (560, 3405), (715, 3409), (900, 3408), (990, 3403), (1050, 3394), (1120, 3369), (1310, 3289), (1520, 3199), (1565, 3172), (1590, 3148), (1602, 3118)], 16)
def rear(p, off=0):
    y, z = p[:, 0], p[:, 1]; a = np.abs(y); b = 30 * (a / 700) ** 2.4 + 70 * np.maximum((a - 690) / 140, 0) ** 2.2; return np.c_[gate_c(z) - b - off, y, z]
# face avant (calandre) x=F(y,z)
def front(p, off=0):
    y, z = p[:, 0], p[:, 1]; a = np.abs(y); base = -626 - (985 - np.minimum(z, 985)) * .175; b = 34 * (a / 720) ** 2.2 + 70 * np.maximum((a - 735) / 85, 0) ** 2.2; return np.c_[base + b + off, y, z]
# contours numérisés (x,z)
DOOR_F = smooth([(622, 1112), (596, 1082), (575, 1045), (556, 960), (548, 850), (549, 720), (560, 600), (580, 520), (604, 457)], 5)
B_SEAM = smooth([(1570, 457), (1560, 600), (1557, 720), (1560, 850), (1570, 1010), (1580, 1200), (1600, 1380), (1630, 1548)], 5)
C_SEAM = smooth([(2015, 457), (2040, 510), (2080, 600), (2130, 700), (2190, 805), (2230, 850), (2270, 882), (2312, 903), (2345, 907), (2380, 913), (2400, 930), (2406, 957), (2400, 1000), (2390, 1090), (2370, 1240), (2345, 1440), (2325, 1558)], 4)
GUTTER = [(640, 1120), (760, 1235), (880, 1346), (1000, 1455), (1060, 1503), (1120, 1525), (1300, 1534)]
def gutter(x0, x1, n=24): x = np.linspace(x0, x1, n); return np.c_[x, gut_z(x) - 5]
FLARE_F = (smooth([(-540, 437), (-430, 700), (-340, 832), (-290, 863), (-210, 885), (0, 892), (200, 886), (262, 860), (312, 820), (390, 650), (480, 425)], 8), smooth([(-475, 428), (-360, 690), (-300, 780), (-240, 815), (-180, 826), (0, 828), (140, 826), (200, 812), (260, 770), (320, 670), (415, 427)], 8))
FLARE_R = (smooth([(2032, 427), (2130, 650), (2255, 830), (2310, 865), (2390, 886), (2576, 892), (2790, 886), (2850, 862), (2900, 815), (2960, 720), (3045, 495)], 8), smooth([(2100, 427), (2230, 700), (2290, 780), (2350, 815), (2400, 826), (2576, 828), (2740, 826), (2800, 805), (2860, 740), (2920, 640), (2980, 495)], 8))

def toit_z(x, y):
    """Hauteur du pavillon au-dessus du point (x, y)."""
    y = np.abs(y); c, e, g = roof_c(x), gut_z(x), gut_y(x); q = np.clip((y - g + 92) / 92, 0, 1); return c - 16 * (np.minimum(y, g) / g) ** 2 - (c - e - 16) * (1 - np.sqrt(1 - q * q))
def toit_v(x, y):
    """Paramètre transversal de roof() pour une ordonnée y."""
    g = gut_y(x); a = np.abs(y); q = np.clip((a - g + 92) / 92, 0, 1); return np.sign(y) * 700 * np.where(a < g - 92, .8 * a / (g - 92), .8 + .2 * np.arcsin(q) * 2 / np.pi)
