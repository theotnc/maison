extension ClaudePack {
    /// Aide de lecture livrée dans chaque dossier. Teste : MoellonCore/Tests/pack_test.py
    static let python = #"""
"""Lecture d'un dossier Moellon. Dépendance : numpy (Pillow en option pour les altitudes).

Repère : mètres, Y vertical, main droite. Voir CLAUDE.md.
"""
import json
import struct
from pathlib import Path

import numpy as np

_TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_NB = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def lire_glb(chemin):
    """{catégorie: (sommets Nx3, triangles Mx3)}"""
    b = Path(chemin).read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    doc = json.loads(b[20:20 + n])
    base = 20 + n + 8

    def acc(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        k = _NB[a["type"]]
        d = np.frombuffer(b, _TYPES[a["componentType"]], a["count"] * k, base + v.get("byteOffset", 0) + a.get("byteOffset", 0))
        return d.reshape(-1, k) if k > 1 else d

    out = {}
    for m in doc["meshes"]:
        v = np.asarray(acc(m["primitives"][0]["attributes"]["POSITION"]), float)
        t = np.concatenate([acc(p["indices"]).reshape(-1, 3) for p in m["primitives"]]).astype(np.int64)
        out[m["name"]] = (v, t)
    return out


class Scan:
    def __init__(self, dossier=".", leger=False):
        self.dossier = Path(dossier)
        self.fiche = json.loads((self.dossier / "scan.json").read_text("utf-8"))
        self.objets = lire_glb(self.dossier / "modele" / ("scan_leger.glb" if leger else "scan.glb"))
        p = self.dossier / "photos" / "cameras.json"
        self.cameras = json.loads(p.read_text("utf-8"))["photos"] if p.exists() else []
        self._tri = None

    def triangles(self, *categories):
        """Triangles Mx3x3 des catégories demandées (toutes par défaut)."""
        noms = categories or self.objets
        l = [self.objets[c][0][self.objets[c][1]] for c in noms if c in self.objets]
        return np.concatenate(l) if l else np.zeros((0, 3, 3))

    def bornes(self, *categories):
        t = self.triangles(*categories).reshape(-1, 3)
        return t.min(0), t.max(0)

    def aire(self, *categories):
        t = self.triangles(*categories)
        return float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2)

    def coupe(self, y, *categories):
        """Coupe horizontale : segments Nx2x2 en (x, z)."""
        t = self.triangles(*categories)
        h = t[:, :, 1] - y
        s = h < 0
        t, h, s = (a[(s.any(1)) & (~s.all(1))] for a in (t, h, s))
        pts = np.full((len(t), 2, 2), np.nan)
        n = np.zeros(len(t), int)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            k = np.nonzero(s[:, i] != s[:, j])[0]
            f = (h[k, i] / (h[k, i] - h[k, j]))[:, None]
            q = t[k, i] + (t[k, j] - t[k, i]) * f
            pts[k, n[k]] = q[:, [0, 2]]
            n[k] += 1
        return pts[n == 2]

    def rayon(self, origine, direction, tous=False):
        """Distance au premier triangle touché (inf si rien), ou toutes les distances triées."""
        if self._tri is None:
            t = self.triangles()
            self._tri = (t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        a, e1, e2 = self._tri
        o, d = np.asarray(origine, float), np.asarray(direction, float)
        d = d / np.linalg.norm(d)
        p = np.cross(d, e2)
        det = (e1 * p).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            f = 1 / det
            s = o - a
            u = (s * p).sum(1) * f
            q = np.cross(s, e1)
            v = q @ d * f
            r = (e2 * q).sum(1) * f
        ok = (np.abs(det) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (r > 1e-4)
        r = np.sort(r[ok])
        return r if tous else (float(r[0]) if len(r) else float("inf"))

    def vers_le_bas(self, x, z, y=1000.0):
        """Altitude de la première surface sous (x, y, z)."""
        d = self.rayon([x, y, z], [0, -1, 0])
        return None if np.isinf(d) else y - d

    def _cam(self, nom):
        return next(c for c in self.cameras if c["fichier"] == Path(nom).name)

    def pixel(self, nom, point):
        """(u, v, profondeur) du point dans la photo, ou None s'il est hors champ."""
        c = self._cam(nom)
        m = np.array(c["camera_vers_monde"])
        q = m[:3, :3].T @ (np.asarray(point, float) - m[:3, 3])
        if q[2] > -0.05:
            return None
        u, v = c["fx"] * q[0] / -q[2] + c["cx"], c["cy"] - c["fy"] * q[1] / -q[2]
        return (float(u), float(v), float(-q[2])) if 0 <= u < c["largeur"] and 0 <= v < c["hauteur"] else None

    def photos_de(self, point, tolerance=0.08):
        """Photos où le point est réellement visible, de la plus proche à la plus lointaine."""
        out = []
        for c in self.cameras:
            r = self.pixel(c["fichier"], point)
            if r is None:
                continue
            o = np.array(c["position"])
            d = np.asarray(point, float) - o
            if self.rayon(o, d) >= np.linalg.norm(d) - tolerance:
                out.append((c["fichier"], round(r[0]), round(r[1]), round(r[2], 2)))
        return sorted(out, key=lambda x: x[3])

    def point_3d(self, nom, u, v):
        """Point du modèle sous un pixel de la photo (None dans le vide)."""
        c = self._cam(nom)
        m = np.array(c["camera_vers_monde"])
        d = m[:3, :3] @ np.array([(u - c["cx"]) / c["fx"], -(v - c["cy"]) / c["fy"], -1.0])
        d /= np.linalg.norm(d)
        t = self.rayon(m[:3, 3], d)
        return None if np.isinf(t) else m[:3, 3] + d * t

    def pixel_de_vue(self, fichier, px, py):
        """Point du monde (sur le plan de la vue) sous un pixel d'une vue orthographique de `vues/`."""
        v = next(x for x in json.loads((self.dossier / "vues" / "vues.json").read_text("utf-8"))["vues"] if x["fichier"] == Path(fichier).name)
        o, r, h = (np.array(v[k]) for k in ("origine", "droite", "haut"))
        s = v["pixels_par_metre"]
        return o + r * (px - v["largeur"] / 2) / s + h * (v["hauteur"] / 2 - py) / s


if __name__ == "__main__":
    import sys
    s = Scan(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
    print(s.fiche["nom"], "-", s.fiche["encombrement"]["taille"], "m")
    for c in s.objets:
        print(f"  {c:12s} {len(s.objets[c][1]):7d} triangles {s.aire(c):8.1f} m2")
"""#
}
