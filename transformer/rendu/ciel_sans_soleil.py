"""Retire le disque du soleil d'un HDRI et mesure sa lumière : dans Cycles, une lampe « soleil » la rend à sa place, sans bruit.

    python ciel_sans_soleil.py entree.hdr sortie.exr largeur        écrit aussi sortie.json : direction (u, v) et éclairement du soleil"""
import sys, json, cv2, numpy as np, OpenEXR
f, s, W = sys.argv[1], sys.argv[2], int(sys.argv[3]); I = cv2.imread(f, cv2.IMREAD_UNCHANGED)[:, :, ::-1]; h0, w0 = I.shape[:2]; print(I.shape, I.max())
q = cv2.resize(I, (2048, 1024), interpolation=cv2.INTER_AREA); y, x = np.unravel_index(q.sum(2).argmax(), q.shape[:2]); u, v = (x + .5) / 2048, (y + .5) / 1024
Y = (np.arange(h0) + .5) / h0; r = int(.022 * w0); ya, yb, xa, xb = max(0, int(v * h0) - r), int(v * h0) + r, int(u * w0) - r, int(u * w0) + r; B = I[ya:yb, xa:xb].astype(np.float32); d = np.hypot((np.arange(xa, xb) + .5) / w0 * 360 - u * 360, 0)[None, :] * np.cos((.5 - v) * np.pi), ((np.arange(ya, yb) + .5) / h0 * 180 - v * 180)[:, None]; d = np.hypot(*d)
an = (d > 2.2) & (d < 3.6); seuil = np.percentile(B.max(2)[an], 98); lim = B * np.minimum(1, seuil / np.maximum(B.max(2), 1e-6))[:, :, None]; dw = (np.pi / h0) * (2 * np.pi / w0) * np.cos((.5 - Y[ya:yb]) * np.pi)[:, None, None]
E = ((B - lim) * dw).sum((0, 1)); I = I.copy(); I[ya:yb, xa:xb] = lim; J = cv2.resize(I, (W, W // 2), interpolation=cv2.INTER_AREA); wy = np.cos((.5 - (np.arange(W // 2) + .5) / (W // 2)) * np.pi)[:, None, None]; ciel = (J[:W // 4] * wy[:W // 4] * np.sin((.5 - (np.arange(W // 4) + .5) / (W // 2)) * np.pi)[:, None, None]).sum((0, 1)) * (2 * np.pi / W) * (np.pi / (W // 2))
OpenEXR.File({'compression': OpenEXR.DWAB_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.ascontiguousarray(np.minimum(J, 6e4)).astype(np.float16)}).write(s); json.dump(dict(u=u, v=v, soleil=E.tolist(), ciel=ciel.tolist(), seuil=float(seuil)), open(s.replace('.exr', '.json'), 'w')); print(open(s.replace('.exr', '.json')).read())
