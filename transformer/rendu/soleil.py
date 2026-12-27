"""Couleur du soleil selon sa hauteur : partagée par les lampes de Blender (decor_orage.py) et par le brouillard du tirage (ambiance.py)."""
import numpy as np


def teinte_soleil(haut):
    """haut en degrés : l'air épais de l'horizon ne laisse passer que l'orange."""
    H = (0, 5, 12, 24, 45, 70, 90); return tuple(float(np.interp(haut, H, c)) for c in ((1,) * 7, (.34, .44, .54, .62, .79, .90, .92), (.08, .16, .25, .33, .58, .78, .82)))
