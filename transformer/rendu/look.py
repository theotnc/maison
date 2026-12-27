"""Étalonnage « cinéma » du film, dans l'image déjà développée (0 à 1, après la courbe AgX). Variable LOOK : ambre (réglage du film), acier, braise, nuit, absinthe, pellicule, ou 0 pour l'image neutre.

Dans l'ordre, comme sur une table d'étalonnage : balance ; dynamique locale ; courbe de copie film (pied doux, épaule longue, noirs jamais tout à fait à zéro) ; deux tons opposés (ombres sarcelle, lumières ambre) ;
densité des couleurs (soustractive : une couleur vive s'assombrit au lieu de devenir fluorescente) ; fenêtre qui garde l'œil sur le sujet ; halation rouge autour des hautes lumières."""
import cv2, os, numpy as np
A = lambda v: np.asarray(v, np.float32); Y_ = A([.2126, .7152, .0722]); lum = lambda x: (x @ Y_)[..., None]
pas = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
LOOKS = {      # ombres, demi-teintes, lumières (gains de couleur) ; contraste ; pivot ; saturation ; densité ; noir ; blanc ; fusion (0 : couleurs de la scène, 1 : tout prend la teinte)
    'ambre': dict(ombres=(.72, 1.0, 1.24), milieux=(.97, 1.0, 1.03), lumieres=(1.08, 1.0, .86), contraste=1.22, pivot=.30, sat=1.04, densite=.30, noir=(.012, .018, .024), blanc=(1., .985, .94)),
    'acier': dict(ombres=(.80, .99, 1.20), milieux=(.92, 1.0, 1.10), lumieres=(.99, 1.0, 1.0), contraste=1.40, pivot=.27, sat=.34, densite=.10, noir=(.010, .014, .020), blanc=(.97, .985, 1.)),
    'braise': dict(ombres=(1.04, .96, .98), milieux=(1.12, .99, .80), lumieres=(1.12, .99, .76), contraste=1.26, pivot=.30, sat=1.08, densite=.42, noir=(.020, .014, .014), blanc=(1., .97, .88)),
    'nuit': dict(ombres=(.52, .92, 1.52), milieux=(.62, .98, 1.38), lumieres=(.90, 1.0, 1.12), contraste=1.24, pivot=.33, sat=.80, densite=.25, noir=(.006, .014, .030), blanc=(.94, .98, 1.), fusion=.55),
    'absinthe': dict(ombres=(.72, 1.06, .96), milieux=(.94, 1.05, .82), lumieres=(1.05, 1.02, .80), contraste=1.28, pivot=.29, sat=.72, densite=.28, noir=(.010, .018, .014), blanc=(.99, 1., .90), fusion=.30),
    'pellicule': dict(ombres=(.96, .99, 1.06), milieux=(1.02, 1.0, .97), lumieres=(1.05, 1.0, .92), contraste=1.10, pivot=.32, sat=.94, densite=.34, noir=(.034, .032, .036), blanc=(.985, .965, .915))}


def fenetre(o, d, r, h, k, av, aspect, surcadre=1.):
    """Où est le sujet dans l'image finie : centre et demi-tailles, en fraction de l'image."""
    w = np.asarray([av + .9, 0., 2.3]) - o; q = max(float(w @ d), .8); e = .5 * surcadre / (k * q); return float(np.clip(.5 + (w @ r) * e / aspect, .1, .9)), float(np.clip(.5 - (w @ h) * e, .1, .9)), float(np.clip(3.4 * e / aspect, .16, 1.2)), float(np.clip(3.4 * e, .35, 1.6))


def courbe(l, c, p):
    """Contraste autour d'un gris pivot, avec un pied et une épaule qui ne coupent rien."""
    l = np.clip(l, 1e-5, 1); a = p * (l / p) ** c; b = 1 - (1 - p) * ((1 - l) / (1 - p)) ** (c * .92); return np.where(l < p, a, b)


def etalonner(x, sujet=None, nom='ambre', force=1.):
    """x : image 0-1. sujet : (cx, cy, rx, ry) en fraction de l'image, fenêtre de lumière sur le robot."""
    k = LOOKS[nom]; x = A(x); H, W = x.shape[:2]; x0 = x; l = lum(x)
    b = cv2.GaussianBlur(l[..., 0], (0, 0), H * .045)[..., None]; g = np.clip(1 + .17 * (l - b) / (b + .12), .80, 1.22); x = x * g      # dynamique locale : le métal se détache, sans liseré
    if sujet is not None:
        Y, X = np.mgrid[:H, :W].astype(np.float32); q = np.hypot((X / W - sujet[0]) / sujet[2], (Y / H - sujet[1]) / sujet[3]); f = pas(q, 1.75, .55)[..., None]; x = x * (.80 + .30 * f)
    l = lum(x); m = courbe(l, k['contraste'], k['pivot']); x = x * (m / np.maximum(l, 1e-5)); l = m
    fu = k.get('fusion', 0.); x = x * (1 - fu) + l * fu; t = pas(l, .02, .62); w0, w2 = (1 - t) ** 2, t ** 2; w1 = 1 - w0 - w2; y = x * (A(k['ombres']) * w0 + A(k['milieux']) * w1 + A(k['lumieres']) * w2); fr = w0 * .045 * (l / .10).clip(0, 1); y = y + fr * (A(k['ombres']) - 1); y = np.maximum(y, 0); bl = .75 * pas(l, .55, .95); y = y * (1 - bl) + lum(y) * A([1.02, 1., .95]) * bl; y = y * l / np.maximum(lum(y), 1e-5)
    c = y - l; s = np.abs(c).max(2, keepdims=True) / (l + .06); y = l + c * (1 + (k['sat'] - 1) * pas(s, .02, .35)); y = y * (1 - k['densite'] * .5 * pas(s, .35, 1.3))
    h = pas(l, .72, 1.) * A([1., .30, .10]); h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), H * .0075) * .16 + cv2.GaussianBlur(h.astype(np.float32), (0, 0), H * .03) * .07; y = 1 - (1 - np.clip(y, 0, 1)) * (1 - h)
    y = A(k['noir']) + y * (A(k['blanc']) - A(k['noir'])); return np.clip(x0 + (y - x0) * force, 0, 1)


if __name__ == '__main__':      # python look.py avant.npz sortie [noms…] : le même tirage dans plusieurs étalonnages (avant.npz : variable AVANT_LOOK de debruite.py)
    import sys; from PIL import Image
    q = np.load(sys.argv[1]); x = q['x'].astype(np.float32); su = tuple(q['sujet']); H, W = x.shape[:2]; r = np.random.default_rng(551); n = cv2.GaussianBlur(r.normal(0, 1, (H, W, 3)).astype(np.float32), (0, 0), .8 * H / 800); n /= n.std(); n = .72 * n[..., :1] + .28 * n
    for nom in sys.argv[3:] or LOOKS: y = etalonner(x, su, nom); l = lum(y); y = y + n * .022 * (4 * l * (1 - l)).clip(0) ** .5 * (1 - .4 * l); Image.fromarray((np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{sys.argv[2]}/{nom}.jpg', quality=95, subsampling=0)
