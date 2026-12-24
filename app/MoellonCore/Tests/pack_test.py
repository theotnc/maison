"""Vérifie un Pack Claude écrit par l'app : python3 pack_test.py <dossier du pack>"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.simplefilter("error")
d = Path(sys.argv[1])
sys.path.insert(0, str(d / "outils"))
import moellon  # noqa: E402

s = moellon.Scan(d)
info = json.loads((d / "scan.json").read_text())
cams = json.loads((d / "photos/cameras.json").read_text())["photos"]
assert cams, "aucune photo"
for c in cams:
    assert (d / "photos" / c["fichier"]).exists(), c["fichier"]
# Un point visé au centre d'une photo doit se reprojeter au centre de cette photo.
n = 0
for c in cams:
    if "point_au_centre" not in c:
        continue
    m = np.array(c["camera_vers_monde"])
    p = np.linalg.inv(m) @ np.append(c["point_au_centre"], 1)
    u, v = c["fx"] * p[0] / -p[2] + c["cx"], c["cy"] - c["fy"] * p[1] / -p[2]
    assert abs(u - c["cx"]) < 2 and abs(v - c["cy"]) < 2, (c["fichier"], u, v)
    n += 1
assert n > len(cams) / 2
y = info["repere"]["sol_du_niveau_0"] or 0
assert len(s.coupe(y + 1.1)) > 0
for f in json.loads((d / "vues/vues.json").read_text()).get("vues", []):
    assert (d / "vues" / f["fichier"]).exists(), f
total = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
print("pack valide :", len(cams), "photos,", round(total / 1e6, 1), "Mo")
