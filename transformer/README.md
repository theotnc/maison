# Transformer : un robot original né d'un 4x4

Projet à part. Il lit, sans jamais le modifier, le modèle du Cherokee rangé dans `../jeep/` (`rendu/voiture.py` en extrait une copie dans `travail/`), puis en fait un robot : un dessin original, avec des pièces de la voiture (calandre et phares en poitrine, portes en avant-bras, roues aux épaules et aux mollets) et une mécanique modélisée ici. Aucun nom, insigne ni personnage de film.

- `squelette.py` : os, pivots, cinématique, IK des bras et des jambes. `rig.py` : place chaque pièce entre la voiture et le robot ; vérins qui se visent, membres en télescope.
- `armure.py` : découpe les pièces de la voiture et les attache aux os.
- `meca.py`, `peau.py`, `organes_robot.py` : vocabulaire hard surface. `peau.py` enroule un motif (lames, jours, ouïes, nid d'abeille, trappes, vis) sur une surface facettée ; `organes_robot.py` fournit ressorts, pignons, biellettes, tubes rigides, distributeurs, flasques ajourés, disques et servomoteurs.
- `tete.py`, `tronc.py`, `bras.py`, `jambes.py` : la mécanique, membre par membre. `construire.py` assemble tout et calcule l'occlusion.
- `animation.py`, `film.py` : arrivée, transformation, marche ; découpage, caméras, lumière.
- `exporter_robot_blend.py` : fichier Blender riggé et animé.
- `outils/`, `rendu/` : copies autonomes du noyau géométrique et des matières, pour que rien ici ne dépende de l'atelier.

Il faut Python avec shapely, triangle, scipy, manifold3d et embreex, plus Playwright et ffmpeg. Tout ce qui est produit va dans `travail/`, hors du dépôt. Depuis ce dossier :

    python rendu/voiture.py                              # copie des pièces de la voiture
    mkdir -p travail/m travail/decor
    python construire.py travail/voiture.pkl travail/m   # robot et occlusion
    python rendu/lieu.py derelict_airfield_02_16k.hdr travail/decor
    # et les trois images « Cracked Concrete » de Poly Haven dans travail/hdri/dl : cracked_concrete_Diffuse.jpg, cracked_concrete_arm.jpg, cracked_concrete_nor_gl.jpg
    python rendu/trames.py                               # matrices de chaque image
    python rendu/mouvement.py                            # contrôle : à-coups, pieds qui glissent
    (cd .. && python3 -m http.server 8123) &
    node rendu/rendre.js 1920 1080 4 0 1 travail/final arrivee verrous transfo main tete marche pose
    # plan de présentation sur plateau : trames.py tour, puis rendre.js ... tour
    rendu/montage.sh travail/robot.mp4 15 travail/final arrivee verrous transfo main tete marche pose
    python exporter_robot_blend.py travail/m travail/robot.blend

Décor : HDRI de Poly Haven « Derelict Airfield 02 » et texture « Cracked Concrete » (CC0). Trames de matière : ambientCG, sauf les tissus et la patine, calculés.
