"""EXR à passes de Cycles -> image finie : débruitage (Intel Open Image Denoise), éclat autour des lumières, tirage photo.

    python debruite.py entree.exr sortie.jpg [exposition]                image fixe
    python debruite.py --suite dossier                                   film : débruite les images à mesure qu'elles arrivent (film_*.exr -> net_*.exr)
    python debruite.py --orage dossier sortie exposition k/n orage.json ciel2k.npy [pluie.npz]      tirage du film « après l'orage »
    python debruite.py --tirage dossier sortie [exposition] [k/n] [ras.json]    film (ras.json : ajoute la poussière) : stabilise d'une image à l'autre, ajoute le flou de mouvement et tire les JPEG

Demande OpenEXR, pyoidn, opencv, Pillow, numpy."""
import glob, os, sys, time, cv2, numpy as np, OpenEXR
from PIL import Image
I_ = np.array([[.59719, .35458, .04823], [.076, .90834, .01566], [.0284, .13383, .83777]], np.float32); O_ = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]], np.float32); OBTU = .36


def passes(f):
    C = {k: v.pixels for p in OpenEXR.File(f).parts for k, v in p.channels.items()}
    def lit(nom, axes='XYZ'):
        """Une passe, rangée en (h, l, voies)."""
        for k, v in C.items():
            if nom in k.split('.') and v.ndim == 3: return np.nan_to_num(np.ascontiguousarray(v[:, :, :len(axes)], np.float32))
        return np.nan_to_num(np.ascontiguousarray(np.stack([next(v for k, v in C.items() if k.split('.')[-2:] == [nom, a]) for a in axes], 2), np.float32))
    return lit


_DV = []


def guide(nom, a):
    """Nettoie une passe guide (teinte ou normale) avant de s'en servir, comme le réglage « Accurate » de Blender."""
    from pyoidn import device, filter as fi, capi
    if not _DV: _DV.append(device.Device()); _DV[0].commit()
    o = np.zeros_like(a); f = fi.Filter(_DV[0], 'RT'); F3 = capi.oidn.OIDN_FORMAT_FLOAT3 if hasattr(capi, 'oidn') else 3; f.set_image(nom, a, F3); f.set_image('output', o, F3); f.commit(); f.execute(); e = _DV[0].get_error(); f.release()
    if e: raise RuntimeError(e)
    return o


def debruiter(lit, brut=0.):
    """brut : part de l'image non filtrée que l'on garde (image poussée : les passes guides sont assez propres pour servir telles quelles, la matière n'est plus lissée)."""
    from pyoidn import denoise
    if not brut: return np.asarray(denoise(lit('Combined'), albedo=guide('albedo', lit('Denoising Albedo')), normal=guide('normal', lit('Denoising Normal')), hdr=True, clean_aux=True))
    x = lit('Combined'); y = np.asarray(denoise(x, albedo=lit('Denoising Albedo'), normal=lit('Denoising Normal'), hdr=True, clean_aux=True)); return y + brut * np.clip(x - y, -.5 * (y + .02), 1.5 * (y + .02))      # une luciole ne passe pas


def tirer(x, sortie, ex=1., g=1):
    """Éclat, vignettage, courbe de film, grain."""
    H, W = x.shape[:2]; vif = np.minimum(np.maximum(x - 1.1, 0), 9); x = x + sum(p * cv2.GaussianBlur(vif, (0, 0), H * s) for p, s in ((.07, .003), (.04, .012), (.02, .04)))      # seules les lumières débordent
    Y, X = np.mgrid[:H, :W]; d = np.hypot(X / W - .5, Y / H - .5); x = x * (1 - .30 * np.clip((d - .30) / .45, 0, 1) ** 2)[:, :, None] * ex
    x = np.maximum(x, 0) @ I_.T; x = (x * (x + .0245786) - .000090537) / (x * (.983729 * x + .432951) + .238081); x = np.clip(x @ O_.T, 0, 1)
    x = x * (1 - .16) + .16 * x * x * (3 - 2 * x); x = np.maximum(x - .004, 0) / .996      # contraste de tirage
    x = np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055); x = x + np.random.default_rng(g).normal(0, .005, (H, W))[:, :, None]
    Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(sortie + '.tmp', 'JPEG', quality=95, subsampling=0); os.rename(sortie + '.tmp', sortie)


def suite(D, brut=0.):
    while True:
        fini = os.path.exists(D + '/fini'); L = sorted(f for f in glob.glob(D + '/film_*.exr') if '.tmp' not in f)
        for f in L:
            lit = passes(f); x = debruiter(lit, brut); n = f.replace('film_', 'net_'); z = lit('Depth', 'Z')
            try: v = lit('Vector', 'XYZW')
            except StopIteration: v = np.zeros(z.shape[:2] + (4,), np.float32)      # calculée avec son flou de mouvement : Cycles ne donne pas les vecteurs
            try: brume = lit('Mist', 'Z')[:, :, 0]
            except Exception: brume = None
            OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.minimum(x, 6e4).astype(np.float16), **{'v' + a: v[:, :, k].astype(np.float16) for k, a in enumerate('XYZW')}, 'Z': np.minimum(z[:, :, 0], 1e4).astype(np.float16), **({'M': brume.astype(np.float16)} if brume is not None else {})}).write(n + '.tmp'); os.rename(n + '.tmp', n); os.remove(f)
        if fini and not L: break
        time.sleep(1)


def net(D, i):
    f = f'{D}/net_{i:04d}.exr'
    if not os.path.exists(f): return None
    c = {k: v.pixels for k, v in OpenEXR.File(f).channels().items()}; return np.ascontiguousarray(c['RGB'], np.float32), np.stack([c['v' + a] for a in 'XYZW'], 2).astype(np.float32), c['Z'].astype(np.float32)


def log_(x): return np.log1p(np.maximum(x, 0) * 4)


def stable(D, i, coupes=()):
    """Moyenne de l'image avec ses voisines recalées par leur mouvement ; une voisine qui sort de la plage locale est ramenée dedans (pas de traînée)."""
    x, v, z = net(D, i); v = v.copy(); H, W = z.shape
    if i in coupes: v[:, :, :2] = v[:, :, 2:]      # au changement de plan, le mouvement ne vaut que d'un côté
    if i + 1 in coupes: v[:, :, 2:] = v[:, :, :2]
    Y, X = np.mgrid[:H, :W].astype(np.float32); y = log_(x); k = np.ones((3, 3), np.uint8); m = cv2.blur(y, (5, 5)); e = np.sqrt(np.maximum(cv2.blur(y * y, (5, 5)) - m * m, 0)); bas, haut = np.minimum(m - 1.1 * e, cv2.erode(y, k) * .5 + y * .5), np.maximum(m + 1.1 * e, cv2.dilate(y, k) * .5 + y * .5); S, P = y * 1., np.ones((H, W, 1), np.float32)
    for j, a, sg in ((i - 1, 0, 1), (i + 1, 2, -1)):      # Cycles : vers l'image d'avant (X, Y), depuis la suivante (Z, W)
        o = net(D, j) if max(i, j) not in coupes else None
        if o is None: continue
        mx, my = X + sg * v[:, :, a], Y - sg * v[:, :, a + 1]; w = cv2.remap(log_(o[0]), mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); zz = cv2.remap(o[2], mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); p = ((np.abs(zz - z) < .02 * z + .04) & (mx >= 0) & (mx < W) & (my >= 0) & (my < H)).astype(np.float32)[:, :, None] * .75; S += np.clip(w, bas, haut) * p; P += p
    return np.expm1(S / P) / 4, v, z


def bouge(x, v, z, n=15):
    """Flou de mouvement : chaque point est étalé le long du mouvement dominant autour de lui, l'avant-plan passant devant."""
    H, W = z.shape; u = np.stack([(v[:, :, 0] + v[:, :, 2]) / 2, -(v[:, :, 1] + v[:, :, 3]) / 2], 2) * OBTU / 2; r = np.hypot(u[:, :, 0], u[:, :, 1]); lim = H * .03; u *= np.minimum(1, lim / np.maximum(r, 1e-6))[:, :, None]; r = np.minimum(r, lim); t = 24
    if r.max() < .4: return x
    h, w = -(-H // t), -(-W // t); R = np.pad(r, ((0, h * t - H), (0, w * t - W))).reshape(h, t, w, t).transpose(0, 2, 1, 3).reshape(h, w, -1); U = np.pad(u, ((0, h * t - H), (0, w * t - W), (0, 0))).reshape(h, t, w, t, 2).transpose(0, 2, 1, 3, 4).reshape(h, w, -1, 2); a = R.argmax(2); q, s = np.take_along_axis(R, a[:, :, None], 2)[:, :, 0], np.take_along_axis(U, a[:, :, None, None], 2)[:, :, 0]
    Q, S_ = q.copy(), s.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): a, b = np.roll(q, (dy, dx), (0, 1)), np.roll(s, (dy, dx), (0, 1)); g = a > Q; Q[g] = a[g]; S_[g] = b[g]
    M = cv2.resize(S_, (w * t, h * t), interpolation=cv2.INTER_LINEAR)[:H, :W]; L = np.maximum(np.hypot(M[:, :, 0], M[:, :, 1]), 1e-3); Y, X = np.mgrid[:H, :W].astype(np.float32); al = np.random.default_rng(7).random((H, W), np.float32) - .5; pt = 1 / np.maximum(r, .5); C = x * pt[:, :, None]; P = pt.copy()
    for k in range(n):
        if k == n // 2: continue
        f = ((k + al + .5) / n) * 2 - 1; mx, my = X + M[:, :, 0] * f, Y + M[:, :, 1] * f; ds = np.abs(f) * L; c = cv2.remap(x, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); zz = cv2.remap(z, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); rr = cv2.remap(r, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        e = .02 * z + .02; av, ar = np.clip(1 - (zz - z) / e, 0, 1), np.clip(1 - (z - zz) / e, 0, 1); co = lambda d, r_: np.clip(1 - d / np.maximum(r_, 1e-3), 0, 1); cy = lambda d, r_: 1 - np.clip((d - .95 * r_) / np.maximum(.1 * r_, 1e-3), 0, 1); q = (av * co(ds, rr) / np.maximum(rr, .5) + ar * co(ds, r) / np.maximum(r, .5) + 2 * cy(ds, rr) * cy(ds, r) / np.maximum(rr, .5)); C += c * q[:, :, None]; P += q
    return np.where((L > .4)[:, :, None], C / P[:, :, None], x)


def refroidir(x, k, seuil=.15):
    """Accorde un plan aux autres : les ombres et le ciel vont vers le bleu, les lumières chaudes restent chaudes."""
    y = cv2.GaussianBlur((x @ np.array([.2126, .7152, .0722], np.float32)), (0, 0), 2.); f = (k / (1 + (y / seuil) ** 2))[..., None]; return x * (1 + f * np.array([-.42, -.06, .75], np.float32))


def orage(D, S, ex, k, n, film, ciel, npz=None):
    """Tirage du film « après l'orage » : brume, flou de mouvement, embruns, courbe AgX. Avec npz (pluie.py) : averse, voile de pluie et brume de rebond au ras de la route."""
    import json, ambiance, embruns, pluie; from etalonnage import Atmosphere, rayons, eblouir, pinceaux, phares_face, optique, tirer as tire; from embruns import Embruns
    J = json.load(open(film)); tete = J[0]['_']; ambiance.IPS = embruns.IPS = pluie.IPS = J[0]['_'].get('ips', 24)      # ralenti : plus d'images par seconde de scène
    co = set(J[0]['_']['coupes']); nv, az = J[0]['_'].get('niveau', 1.), J[0]['_'].get('az', -17.); sur = J[0]['_'].get('surcadre', 1.); cle = J[0]['_'].get('cle'); prise = J[0]['_'].get('prise', {}).get('nom', ''); J = J[1:]; at = Atmosphere(ciel, .59985 + az / 360, 230. if npz else 260., niveau=nv, clair=28. if npz else 0.); ras = Atmosphere(ciel, .59985 + az / 360, 90., .12, niveau=nv, clair=9.); em = Embruns(film, at, az); os.makedirs(S, exist_ok=True)
    if npz: from pluie import Pluie; pl = Pluie(npz, film, at, az)
    import ambiance as am; vivant = bool(cle) and npz is not None; f_br, f_bo, f_go, f_gr = (am.reglage(n) if vivant else 0. for n in ('BROUILLARD', 'BOKEH', 'GOUTTES', 'GRAIN')); br = am.Brouillard(at, np.load(npz), nv, cle['az'], cle['haut'], cle['couleur'], cle['energie']) if f_br else None; pl and setattr(pl, 'air', br); go = am.Gouttes(sorted(co), 17 + sum(map(ord, prise))); from look import fenetre; from etalonnage import repere; look = os.environ.get('LOOK', 'ambre') if vivant else '0'; look = None if look == '0' else look; from secousse import Secousse; se = Secousse(J, tete, tete.get('ips', 24)) if vivant and sur > 1 else None
    for i in sorted(int(f[-8:-4]) for f in glob.glob(D + '/net_*.exr'))[k::n]:
        s = f'{S}/image_{i:04d}.jpg'
        if os.path.exists(s): continue
        x, v, z = stable(D, i, co); m = OpenEXR.File(f'{D}/net_{i:04d}.exr').channels()['M'].pixels.astype(np.float32); x = np.nan_to_num(np.minimum(x, 6e4)); z = cv2.medianBlur(cv2.medianBlur(np.minimum(z, 5000).astype(np.float32), 5), 5) if prise else z; m = cv2.GaussianBlur(m, (0, 0), 1.6) if prise else m; x, _ = at.poser(x, z, J[i]['cam'], J[i]['brume'], m)
        if vivant: de = am.derriere(J[i]['cam'], pl.av[i]); x = am.reflets(x.astype(np.float32), z < de)
        if npz: x, _ = ras.poser(x, z, J[i]['cam'], 1., m)
        if f_bo: x = am.bokeh(x.astype(np.float32), z, f_bo, de)
        if br: x = br.poser(x.astype(np.float32), z, J[i]['cam'], i, f_br, 1.8 * z.shape[0] / 488 if prise else 0.).astype(np.float32)
        if npz: x = pinceaux(eblouir(rayons(x, z, J[i]['cam'], pl.S, J[i].get('rayons', .12)), z, J[i]['cam'], pl.S, J[i].get('halo', .35)), z, J[i]['cam'], pl.ph[i], J[i]['phares'] * (not J[i].get('voile')))
        x = em.poser(bouge(x.astype(np.float32), v, z), z, i); x = phares_face(pinceaux(x, z, J[i]['cam'], pl.ph[i], J[i]['phares']), z, J[i]['cam'], pl.ph[i], J[i]['voile']) if J[i].get('voile') else x      # phares face à nous : leur voile passe devant l'eau des pneus
        x = pl.poser(x, z, i) * np.array([.84, 1., 1.24], np.float32) if npz else x; x = se.poser(x.astype(np.float32), i, sur) if se else x; x = go.poser(x.astype(np.float32), i, pl.S, J[i]['cam'], f_go) if f_go else x; x = optique(x.astype(np.float32), J[i].get('optique', 1.) * float(os.environ.get('OPTIQUE', 1)), sur) if sur > 1 else x; x = refroidir(x, J[i]['froid']) if J[i].get('froid') else x; tire(x, s, ex * J[i].get('expo', 1.), i + 1, 1.52 if npz else 1.42, (1.04 if npz else 1.16) * J[i].get('sat', 1.), (1., 1., 1.), deux=((.92, .99, 1.09), (1.01, 1., .99)) if npz else None, objectif=.40 if npz else 1., trainee=(.55 if sur > 1 else .25) if npz else 1., vign=.62 if sur > 1 else .32, grain=1. + 1.5 * f_gr, look=dict(nom=look, sujet=fenetre(*repere(J[i]['cam']), pl.av[i], x.shape[1] / x.shape[0], sur)) if look else None)


def tirage(D, S, ex=1., k=0, n=1, film=None):
    if film: from poussiere import Poussiere; po = Poussiere(film)
    os.makedirs(S, exist_ok=True); L = sorted(int(f[-8:-4]) for f in glob.glob(D + '/net_*.exr'))
    for i in L[k::n]:
        s = f'{S}/image_{i:04d}.jpg'
        if os.path.exists(s): continue
        x, v, z = stable(D, i); y = bouge(x, v, z); tirer(po.poser(y, z, i) if film else y, s, ex, i + 1)


if __name__ == '__main__':
    A = sys.argv[1:]
    if A[0] == '--suite': suite(A[1], float(A[2]) if len(A) > 2 else 0.)
    elif A[0] == '--orage': k, n = map(int, A[4].split('/')); cv2.setNumThreads(2); orage(A[1], A[2], float(A[3]), k, n, *A[5:8])
    elif A[0] == '--tirage': k, n = map(int, (A[4] if len(A) > 4 else '0/1').split('/')); cv2.setNumThreads(2); tirage(A[1], A[2], float(A[3]) if len(A) > 3 else 1., k, n, A[5] if len(A) > 5 else None)
    else: tirer(debruiter(passes(A[0])), A[1], float(A[2]) if len(A) > 2 else 1., int(''.join(c for c in os.path.basename(A[0]) if c.isdigit()) or 1))
