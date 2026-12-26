# Atelier Jeep Cherokee XJ 2000, conduite à droite

Modèle 3D démontable de la voiture du propriétaire : 2.5 turbo diesel VM à boîte manuelle, noire. Rendu réaliste, avec fiches de pièces, couples, outils, références d'usine et procédures de dépose. Page web statique, sans compilation.

## Ouvrir l'atelier

```sh
cd jeep && python3 -m http.server 8000   # puis http://localhost:8000
```

Une pièce s'ouvre directement par son identifiant : `index.html#alternateur25`, `index.html#plaquettes-d`.

| Commande | Effet |
| --- | --- |
| Glisser, molette, pincer | tourner, zoomer |
| Toucher une pièce ou une vis | ouvrir sa fiche ; double-clic pour centrer |
| Éclaté | écarter toute la voiture, ou un seul groupe depuis l'onglet Pièces |
| Tout désosser | démontage complet, opération par opération, avec lecture, pause et avance |
| Voir la dépose | dans une fiche : tout ce qu'il faut retirer pour sortir cette pièce, dans l'ordre |
| Rayons X, Coupe, Mesurer | transparence, plan de coupe sur trois axes, cotes en mm |
| En marche | moteur, boîte, arbres et roues en mouvement au ralenti |
| Vues | huit points de vue, et le passage du détail maximal au détail allégé |
| Décor | route de campagne, piste au soleil couchant, Londres par temps couvert, ou studio photo |
| État | voiture lavée, d'usage (par défaut) ou sale : rayures, voile, gouttes séchées, éclats, boue des pneus, poussière de frein, projections dans les passages de roue |

Le détail allégé est choisi d'office sur téléphone : même voiture, mêmes pièces, 2,6 millions de triangles affichés au lieu de 6,9. Une tablette charge le détail maximal ; si la page tombe pendant le chargement, elle repart d'elle-même en détail allégé.

Seule la version diesel est modélisée. Le pont arrière est le Dana 35 en 3,73, seul pont que le catalogue 2000 associe à ce moteur en conduite à droite. L'onglet Données décode le numéro de série sans rien envoyer.

## Poser une question sans la page

```sh
python3 jeep/interroger.py démarreur
python3 jeep/interroger.py 4883447AA
python3 jeep/interroger.py --id radiateur_chauffage
```

## Contenu

- 595 pièces modélisées, 1 030 vis, écrous et agrafes, 4,9 millions de triangles uniques dans 24,9 Mo compressés.
- 187 procédures de dépose rédigées en français, avec la page du manuel correspondante.
- 3 172 lignes du catalogue de pièces 2000, filtrées pour la conduite à droite, la carrosserie 4 portes et le diesel.

| Dossier | Rôle |
| --- | --- |
| `modele/` | géométrie compressée, liste des pièces et de la boulonnerie |
| `data/` | fiches, procédures, données techniques, catalogue |
| `decor/` | lieux (sphère, horizon, sol), studio et trames de matière |
| `js/`, `css/`, `lib/` | application ; three.js 0.180 est fourni (licence MIT) |
| `generateur/` | code Python qui construit la géométrie et la base |

Régénérer : `cd generateur && python3 genere.py ../modele && python3 base.py`, puis contrôler avec `python3 verif_proc.py` et `python3 verif_cotes.py`. Il faut numpy, scipy, shapely, triangle, manifold3d, fast-simplification, pymeshlab (avec le paquet système `libopengl0`), embreex et scikit-image.

## Maillage

La page affiche des triangles, avec des matières projetées sur les pièces ; elle n'a pas d'UV. Le générateur nettoie chaque pièce, puis les ajuste entre elles :

- `cage.py`, `toles.py` et `formes.py` : tout l'extérieur visible est construit à partir d'une cage légère en quadrilatères (tôles, vitrages, pare-chocs, calandre, optiques, rétroviseurs, poignées, élargisseurs, baguettes, barres de toit). Ses lignes suivent les plis et tournent autour des roues, des vitres et des ouvertures ; une subdivision de Catmull-Clark donne la surface finale, puis chaque point est recalé sur la forme cotée. Les écarts sont affichés pendant la génération (`ECART`).
- `kit.py` : soudure exacte, bouts de tubes et de disques pavés sans éventail, simplification qui préserve la régularité, bascule des diagonales, volumes tous orientés vers l'extérieur.
- `ajuster.py` et `regles.py` : réduction des croisements entre pièces. Les règles poussent ou déplacent les pièces mal placées ; ensuite, pour chaque couple restant, la pièce la moins visible reçoit l'empreinte de l'autre, si elle y perd peu de matière. Vitres dans leurs glissières, joints, mousses et engrenages restent en contact, et quelques assemblages soudés ou emboîtés se croisent encore.
- `exporter_blend.py` : fichiers Blender retouchables, un objet par pièce. L'extérieur y est livré en cage, avec un modificateur Subdivision ; le reste est en quadrilatères quand la forme s'y prête. UV dépliés sans recouvrement, noms français, collections par système, pivots, visserie instanciée. `python exporter_blend.py dossier` ; il faut bpy et xatlas en plus. Les fichiers, trop lourds, ne sont pas dans le dépôt.

## Précision

| Cote | Publiée | Modèle |
| --- | --- | --- |
| Empattement | 2 576 mm | 2 576 mm |
| Longueur hors tout | 4 255 mm | 4 255 mm |
| Voie | 1 473 mm | 1 478 mm |
| Hauteur au pavillon | environ 1 625 mm | 1 624 mm |
| Largeur | 1 725 à 1 763 mm selon les sources | 1 764 mm |
| Pneu 225/75 R15 | 718 mm | 718 mm |

- **Coté d'après le manuel** : caisse et longerons, trains, géométrie, freins, alésages, courses, arbres.
- **Reconstitué d'après les planches et l'encombrement** : garnitures, carters, faisceaux, durites, supports, formes des tôles entre les points cotés. En place, mais le détail de forme peut s'écarter de plus d'un centimètre.
- **Compartiment moteur** : disposition, formes visibles et usure relevées sur une photo du compartiment de cette voiture, appareil recalé dans le repère du modèle. L'écart restant est d'environ 1 à 3 cm sur les pièces visibles ; ce que la photo ne montre pas reste reconstitué. La photo n'est pas dans le dépôt.
- **Fini supposé** : dessin des jantes, des sièges, du combiné et des étiquettes établi d'après des photos d'autres Cherokee 97-2001 ; les plaques « XJ 2000 » sont fictives.
- **Boulonnerie** : le couple vient du manuel quand il le donne, sinon c'est la valeur usuelle de la taille. Diamètre, longueur et nombre sont à contrôler sur la voiture avant commande.
- **Références** : catalogue nord-américain révisé 2000. Certaines pièces propres à la conduite à droite n'y figurent pas ; la fiche le dit.
- Le manuel contient des erreurs d'impression, par exemple 614 N·m pour 45 ft·lb. Elles sont signalées dans les fiches concernées.

Ce modèle aide à comprendre et à préparer. Pour les freins, la direction, les airbags et le levage, suivre le manuel.

## Le robot

`robot/` transforme la Jeep en robot : un dessin original, fait des pièces du modèle (calandre et phares en poitrine, portes en avant-bras, roues aux épaules et aux mollets) et d'une mécanique interne modélisée pour l'occasion. L'atelier en ligne ne le contient pas.

- `squelette.py` : os, pivots, cinématique, IK des bras et des jambes. `rig.py` : place chaque pièce entre la voiture et le robot ; les membres se déploient en télescope, les vérins se visent.
- `armure.py` : découpe les pièces de la Jeep et les attache aux os. `meca.py` : vocabulaire hard surface (plaques, blindage en couches, vérins, moyeux, faisceaux). `tete.py`, `tronc.py`, `bras.py`, `jambes.py` : la mécanique.
- `animation.py` : arrivée, transformation, marche, ressorts des tôles. `film.py` : découpage, caméras, lumière, poussière.
- `exporter_robot_blend.py` : fichier Blender riggé et animé.

Refaire le film, depuis `robot/` (il faut en plus shapely, scipy, manifold3d, embreex, Playwright et ffmpeg ; tout ce qui est produit va dans `robot/travail/`, hors du dépôt) :

    python rendu/voiture.py                              # pièces de la Jeep
    mkdir -p travail/m travail/decor
    python construire.py travail/voiture.pkl travail/m   # robot et occlusion
    python rendu/lieu.py derelict_airfield_02_16k.hdr travail/decor
    # et les trois images « Cracked Concrete » de Poly Haven dans travail/hdri/dl : cracked_concrete_Diffuse.jpg, cracked_concrete_arm.jpg, cracked_concrete_nor_gl.jpg
    python rendu/trames.py                               # matrices de chaque image
    python rendu/mouvement.py                            # contrôle : à-coups, pieds qui glissent
    (cd ../.. && python3 -m http.server 8123) &
    node rendu/rendre.js 1920 1080 4 0 1 travail/final arrivee verrous transfo main tete marche pose
    # plan de présentation sur plateau : trames.py tour, puis rendre.js ... tour
    rendu/montage.sh travail/robot.mp4 15 travail/final arrivee verrous transfo main tete marche pose
    python exporter_robot_blend.py travail/m travail/robot.blend

## Sources

Manuels d'atelier 2000 (volumes 1 et 2) et 2001 et catalogue de pièces 2000 révisé, consultables sur archive.org ; les liens sont dans l'onglet Données. Aucune page ni illustration n'en est reproduite ici.

Décor du robot : HDRI de Poly Haven « Derelict Airfield 02 » (16K, CC0). Décors de l'atelier : HDRI de Poly Haven « Rural Asphalt Road », « Goegap Road », « Canary Wharf » (16K) et « Studio Small 09 » (4K). Trames de matière : ambientCG, sauf les tissus et la patine, calculés. Le tout est en licence CC0. `generateur/ambiances.py` prépare les images à partir des fichiers d'origine (il faut en plus opencv-python-headless).

## Modules de l'habitacle et de la peinture

- `sellerie.py` : sièges et banquette en panneaux cousus (surpiqûres, plis, appuie-tête). `planche.py` : planche de bord et bloc central. `garnissage.py` : contre-portes, ceintures, pavillon, montants. `interieur.py` et `habitacle.py` : volant, console, moquettes et assemblage.
- `js/materiaux.js` : l'option `usure` d'un matériau ajoute la patine de la peinture, `roue` la saleté des pneus (1) et des jantes (2), `boue` les projections autour des essieux ; `ETATS` règle les trois niveaux.
- `js/decor.js` : chaque lieu est décrit dans `LIEUX` (position du soleil, axe de la route, puissance mesurée dans l'image HDR).

## Repère

En millimètres. X vers l'arrière depuis l'essieu avant, Y vers la droite de la voiture (côté conducteur), Z vers le haut depuis le sol. Dans les identifiants, `_d` et `_g` désignent droite et gauche, assis dans la voiture ; `25` signale une pièce propre au 2.5 TD.
