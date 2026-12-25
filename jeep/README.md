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
| Décor | extérieur (ciel réel) ou studio |

Le détail allégé est choisi d'office sur téléphone et tablette : même voiture, mêmes pièces, 2,2 millions de triangles affichés au lieu de 5,5 et 14 Mo à charger au lieu de 22.

Seule la version diesel est modélisée. Le pont arrière est le Dana 35 en 3,73, seul pont que le catalogue 2000 associe à ce moteur en conduite à droite. L'onglet Données décode le numéro de série sans rien envoyer.

## Poser une question sans la page

```sh
python3 jeep/interroger.py démarreur
python3 jeep/interroger.py 4883447AA
python3 jeep/interroger.py --id radiateur_chauffage
```

## Contenu

- 593 pièces modélisées, 1 522 vis, écrous et agrafes, 3,4 millions de triangles uniques dans 17 Mo compressés.
- 187 procédures de dépose rédigées en français, avec la page du manuel correspondante.
- 3 172 lignes du catalogue de pièces 2000, filtrées pour la conduite à droite, la carrosserie 4 portes et le diesel.

| Dossier | Rôle |
| --- | --- |
| `modele/` | géométrie compressée, liste des pièces et de la boulonnerie |
| `data/` | fiches, procédures, données techniques, catalogue |
| `decor/` | ciel, sol et trames de matière |
| `js/`, `css/`, `lib/` | application ; three.js 0.180 est fourni (licence MIT) |
| `generateur/` | code Python qui construit la géométrie et la base |

Régénérer : `cd generateur && python3 genere.py ../modele && python3 base.py`, puis contrôler avec `python3 verif_proc.py` et `python3 verif_cotes.py`. Il faut numpy, scipy, shapely, triangle, manifold3d, fast-simplification et scikit-image.

## Précision

| Cote | Publiée | Modèle |
| --- | --- | --- |
| Empattement | 2 576 mm | 2 576 mm |
| Longueur hors tout | 4 255 mm | 4 252 mm |
| Voie | 1 473 mm | 1 478 mm |
| Hauteur au pavillon | environ 1 625 mm | 1 624 mm |
| Largeur | 1 725 à 1 763 mm selon les sources | 1 762 mm |
| Pneu 225/75 R15 | 718 mm | 718 mm |

- **Coté d'après le manuel** : caisse et longerons, trains, géométrie, freins, alésages, courses, arbres.
- **Reconstitué d'après les planches et l'encombrement** : garnitures, carters, faisceaux, durites, supports, formes des tôles entre les points cotés. En place, mais le détail de forme peut s'écarter de plus d'un centimètre.
- **Fini supposé** : dessin des jantes, des sièges, du combiné et des étiquettes établi d'après des photos d'autres Cherokee 97-2001 ; les plaques « XJ 2000 » sont fictives.
- **Boulonnerie** : le couple vient du manuel quand il le donne, sinon c'est la valeur usuelle de la taille. Diamètre, longueur et nombre sont à contrôler sur la voiture avant commande.
- **Références** : catalogue nord-américain révisé 2000. Certaines pièces propres à la conduite à droite n'y figurent pas ; la fiche le dit.
- Le manuel contient des erreurs d'impression, par exemple 614 N·m pour 45 ft·lb. Elles sont signalées dans les fiches concernées.

Ce modèle aide à comprendre et à préparer. Pour les freins, la direction, les airbags et le levage, suivre le manuel.

## Sources

Manuels d'atelier 2000 (volumes 1 et 2) et 2001 et catalogue de pièces 2000 révisé, consultables sur archive.org ; les liens sont dans l'onglet Données. Aucune page ni illustration n'en est reproduite ici.

Décor extérieur : HDRI « Driving School » de Poly Haven. Trames de matière : ambientCG. Les deux sont en licence CC0. `generateur/ambiances.py` les prépare à partir des fichiers d'origine.

## Repère

En millimètres. X vers l'arrière depuis l'essieu avant, Y vers la droite de la voiture (côté conducteur), Z vers le haut depuis le sol. Dans les identifiants, `_d` et `_g` désignent droite et gauche, assis dans la voiture ; `25` signale une pièce propre au 2.5 TD.
