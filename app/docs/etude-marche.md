# Applications de scan 3D sur iPad : étude et choix pour Moellon

Relevé du 24 décembre 2026 sur l'App Store français (280 fiches lues par l'API publique d'Apple).
Le tableau reprend ce que chaque fiche annonce ; une case vide veut dire « non annoncé », pas « impossible ». Je n'ai pas testé ces apps sur un appareil.

## L'essentiel

1. **La plus proche de votre besoin est [Orbit](https://apps.apple.com/fr/app/orbit-scanner-3d-lidar/id6475423608)** : jardin, calcul sur l'appareil, sans compte, OBJ et GLB gratuits. Mais la vidéo, le DXF et le FBX demandent Orbit Pro, et sa fiche n'annonce le FBX que pour les plans de pièces, pas pour un scan texturé.
2. **Le jardin est peu servi.** Sur les fiches qui parlent de LiDAR, quatre seulement citent le jardin : 3d Scanner App, Orbit, PlanEditor et Live Home 3D. Les deux dernières servent surtout à dessiner un projet.
3. **Le LiDAR d'un iPad porte à environ 5 m.** C'est la limite physique de toutes ces apps : un toit ou une façade haute demande de la photogrammétrie en complément, ou un drone.
4. **Le scan « prêt pour une IA » commence à peine.** Deux petites apps sans avis s'y essaient : [RawScan](https://apps.apple.com/fr/app/rawscan-free-3d-scanner/id6846376661) exporte des données brutes documentées, à nettoyer ensuite sur ordinateur ; [LiDAR Room Scanner](https://apps.apple.com/fr/app/lidar-room-scanner-plan-maison/id6785267658) prépare un paquet pour ChatGPT, limité aux pièces et payant. Moellon livre un modèle déjà nettoyé et texturé, avec les vues cotées, les plans, les photos situées et le mode d'emploi.

## Fonctions annoncées par app

| App | Note FR (avis) | LiDAR | Photo-gramm. | Splats | Plan 2D | Mesure | OBJ | FBX | GLB | USDZ | Points | Sur l'appareil | Vidéo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Polycam** | 4,60 (4 693) | ● | ● | ● | ● | | ● | ● | ● ¹ | ● ¹ | ● | | |
| **Scaniverse** | 4,75 (1 904) | | | ● | | | | ● | ● | | ● | ● | |
| **3d Scanner App** | 4,42 (1 897) | ● | ● | | ● ² | ● | ● | | ● | ● | ● | | |
| **Orbit** | 4,76 (17) | ● | ● | ● | ● Pro | ● | ● | ● Pro, plans | ● | ● | | ● | ● Pro |
| **KIRI Engine** | 4,29 (177) | ● | ● | ● | | | ● | ● | ● | ● | ● | | |
| **Abound** | 4,41 (140) | ● | ● | | | ● | ● | ● | ● | ● | ● | ● (LiDAR) | ● 4K |
| **Modelar** | 4,44 (18) | ● | | | | ● | ● | | ● | ● | ● | ● | |
| **MagiScan** | 4,39 (398) | ● | ● | | ● | ● | ● | ● | ● | ● | ● | | |
| **RealityScan Mobile** | 4,49 (74) | | ● | | | | | | | | | | |
| **Qlone** (petits objets, tapis imprimé) | 3,71 (383) | | | | | | ● | ● | ● | ● | ● | | |
| **Metaroom** (exports dans son service en ligne) | 4,41 (17) | ● | | | ● | ● | ● | ● | ● | | | | ● |
| **PlanEditor** (plans et projet) | 5,0 (1) | ● | | | ● | ● | | | | | | | ● |
| **Live Home 3D** (conception) | 4,47 (5 163) | ● | | | ● | | | | | | | | ● |
| **magicplan** | 4,53 (9 761) | | | | ● | ● | | | | | | | |
| **Matterport** | 4,67 (606) | ⁴ | | | ● | ● | ● | | | | ● | | |
| **PIX4Dcatch** | 4,71 (38) | ● | ● | | | ● | | | | | | | |
| **SiteScape (FARO)** | 4,46 (107) | ● | | | | ● | | | | | | | |
| **RTAB-Map** (libre) | 4,38 (8) | ● | | | | | ● | | | | ● | | |
| **Dot3D** | 4,00 (12) | ● | | | | ● | | | | | ● | ● | |
| **Moellon** | – | ● | ● ³ | par export | ● DXF, SVG | ● | ● | ● | ● | ● | ● (PLY maillé) | ● | ● 4K |

¹ Indiqué sur la page tarifaire de Polycam, pas dans la fiche App Store. ² Image de plan en DXF. ³ Moteur d'Apple, expérimental sur iPad : voir « Limites ». ⁴ La fiche cite le LiDAR de sa caméra Pro3, pas celui de l'iPad.

Luma 3D Capture (4,43, 249 avis) n'a pas été mise à jour depuis janvier 2026. Canvas, Trnio, EveryPoint, WIDAR et CubiCasa n'apparaissent pas dans mon relevé français.

## Prix

Les prix viennent surtout de comparatifs tiers et changent souvent ; vérifiez-les avant de décider.

| App | Gratuit | Payant |
|---|---|---|
| Polycam | Export GLTF seulement | Basic environ 150 $/an ou 30 $/mois ; Business environ 400 $/an par personne, avec les plans ([comparatif SkyeBrowse](https://www.skyebrowse.com/news/posts/polycam-vs-scaniverse), [page officielle](https://poly.cam/pricing/basic-plan)) |
| Scaniverse | Splats illimités sur l'appareil | Plus environ 20 $/mois, Pro environ 50 $/mois, pour le calcul en ligne ([source](https://www.skyebrowse.com/news/posts/polycam-vs-scaniverse)) |
| KIRI Engine | Exports standards ; la fiche App Store dit « au moins 3 par semaine », un [article de 2025](https://digitalproduction.com/2025/09/13/faster-wider-cleaner-kiri-engine-4-0-drops-mobile-scan-limits/) dit illimités | Pro 79,99 $/an ([page officielle](https://kiriengine.app/pricing)) |
| Metaroom | Scan gratuit, exports pendant 30 jours | Abonnement obligatoire ensuite (fiche App Store) |
| Modelar | Tout, sans abonnement (fiche App Store) | – |
| Orbit | Scans, OBJ, GLB, USDZ, splats | Pro pour vidéo, plan PDF/DXF, FBX (prix non indiqué dans la fiche) |

## Ce que les utilisateurs perdent aujourd'hui, et la réponse de Moellon

| Manque constaté | Dans Moellon |
|---|---|
| FBX et plans souvent derrière un abonnement | Tous les exports inclus, sans compte |
| Images traitées sur un serveur chez plusieurs acteurs | Calcul entièrement sur l'iPad, aucune donnée collectée |
| On découvre les trous une fois rentré | Hachures en direct sur ce qui n'est pas encore scanné, mini-carte, reprise d'un scan plus tard |
| Outil de pièce d'un côté, scan d'extérieur de l'autre | Un seul projet pour la maison et le jardin, avec des réglages dédiés |
| Scan texturé livré d'un bloc | Surfaces séparées et nommées : murs, sols, toiture, végétation, portes, fenêtres |
| Aucune orientation | Sol à zéro, murs alignés sur les axes, nord relevé à la boussole |

## Mes besoins pour travailler ensuite sur vos scans

J'ai conçu le « Pack Claude » à partir de ce qui me manque quand je reçois un fichier 3D. Je ne « vois » pas un FBX : je lis du texte et des images, et j'exécute du code.

| Ce que vous me demanderez | Ce dont j'ai besoin | Dans le pack |
|---|---|---|
| « Quelle est la largeur de la terrasse ? » | Une échelle sûre et une incertitude | Mètres réels, mesures enregistrées avec leur marge |
| « Montre-moi la façade sud » | Des images où chaque pixel a une position | Vues orthographiques à échelle connue, avec la formule pixel → mètres |
| « Enlève la haie, ajoute une pergola » | Des objets séparés et nommés | Modèle GLB découpé par nature de surface |
| « De quelle pierre s'agit-il ? » | Des photos nettes et situées | Photos choisies pour couvrir le site, avec leur position |
| « Où sera l'ombre à 17 h ? » | Le nord et les hauteurs | Azimut, niveaux, carte des hauteurs du terrain |
| « Dessine le plan » | Des murs en vecteurs | Plans SVG et DXF par niveau |
| Reprendre dans trois mois | Un mode d'emploi dans le dossier | `CLAUDE.md` : repères, fichiers, limites, votre demande |
| Refaire un meilleur modèle plus tard | Les données brutes | Export « Photos et poses » : images, profondeurs, positions (formats Nerfstudio et COLMAP) |

**Taille des envois.** Le pack compact reste sous 24 Mo, car un projet Claude limite chaque fichier à 30 Mo ([aide Anthropic](https://support.claude.com/en/articles/8241126)) et l'envoi par le site de GitHub à 25 Mo. L'aide annonce 500 Mo par fichier en conversation, mais d'autres sources donnent moins : le pack compact passe dans tous les cas. Le pack complet est prévu pour Claude Code.

## Limites que Moellon ne peut pas contourner

- **iPad Pro obligatoire pour scanner.** L'iPad **Air** M1 n'a pas de LiDAR ; l'iPad **Pro** M1 (2021) l'a.
- **Portée d'environ 5 m**, précision du centimètre dans de bonnes conditions : environ 1 cm en mouvement selon [Teo et Yang](https://doaj.org/article/9cbab8e9cd04423aae61f174ca458b1e), moins de 2 cm à courte distance selon [Spreafico et al.](https://isprs-archives.copernicus.org/articles/XLIII-B1-2021/63/2021/). Ce n'est pas un relevé de géomètre.
- **Vitres, miroirs et eau** trompent le LiDAR, comme dans toutes les apps.
- **Feuillage et vent** : une haie ressort en volume, pas feuille par feuille.
- **Photogrammétrie d'Apple sur iPad** : prévue pour des objets et limitée au niveau de détail réduit ([documentation](https://developer.apple.com/documentation/realitykit/photogrammetrysession/request/detail)). Moellon ne l'utilise qu'en complément de forme, et l'écarte si elle ne s'aligne pas avec le LiDAR.
- **Gaussian splatting** : pas calculé dans l'app. L'export « Photos et poses » permet de le faire ailleurs.

## Pistes pour la suite

1. Photos en 12 Mpx pour des textures plus fines.
2. Import de photos de drone pour les toits.
3. Comparaison de deux scans du même lieu (avant et après travaux).
4. Rendu en gaussian splatting sur l'iPad.
