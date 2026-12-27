"""Ciel du film « après l'orage » : python ciel_orage.py cedar_bridge_sunset_1_16k.hdr sortie.exr sortie.npy [0.35]

sortie.exr : l'HDRI entier, soleil compris, multiplié par 0.35 pour tenir en demi-précision (monter_orage.py --ech_ciel=.35 rend la vraie valeur).
sortie.npy : le même ciel, réduit à 2048 x 1024 et sans facteur, dont la brume tire sa lumière (etalonnage.py)."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, sys, numpy as np, OpenEXR
if __name__ == '__main__':
    hdr, exr, npy = sys.argv[1:4]; k = float(sys.argv[4]) if len(sys.argv) > 4 else .35; a = cv2.imread(hdr, cv2.IMREAD_UNCHANGED)[:, :, ::-1]; np.save(npy, cv2.resize(a, (2048, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)); a = np.ascontiguousarray(a) * np.float32(k); print('maximum', a.max(), '(limite 65504)')
    OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.minimum(a, 65504).astype(np.float16)}).write(exr)
