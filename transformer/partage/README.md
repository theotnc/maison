# Modèles à réutiliser ailleurs

Deux modèles indépendants, chacun en GLB (page de téléchargement `index.html`) et en fichier Blender :

- la **Jeep seule**, 1 651 pièces, réunie depuis les fichiers de `jeep/` sans y toucher ;
- le **robot seul**, 963 pièces, 369 os, transformation animée depuis la voiture arrêtée. Il est allégé de 19,9 à 2,6 millions de triangles, avec un écart maximal de 0,6 mm.

Dans l'ordre :

1. `python reunir_jeep.py dossier_blend jeep 9 --blend`, puis `node compresser_jeep.mjs jeep.glb jeep-cherokee-xj-2000.glb`
2. `python alleger_robot.py robot.blend robot-xj .6` (`robot.blend` vient de `exporter_robot_blend.py`)
3. `python robot_glb.py robot-xj.blend r0.glb`, puis `node compresser_robot.mjs r0.glb robot-xj.glb`

Il faut `bpy`, `meshoptimizer` (Python) et, côté Node, `@gltf-transform/core`, `extensions`, `functions` et `draco3dgltf`.
Le GLB n'a que des matières simples (couleur, métal, rugosité, creux assombris). Les matières usées du film sont dans le fichier Blender.
Les GLB et les bibliothèques de la page (three.js, dans `lib/`) ne sont pas dans le dépôt.
