# Transformer : un robot original né d'un 4x4

Projet à part. Il lit, sans jamais le modifier, le modèle du Cherokee rangé dans `../jeep/` (`rendu/voiture.py` en extrait une copie dans `travail/`), puis en fait un robot : un dessin original, avec des pièces de la voiture (calandre et phares en poitrine, portes dans le dos, roues avant aux épaules, roues arrière dans les chevilles) et une mécanique modélisée ici. Aucun nom, insigne ni personnage de film.

**La règle : rien ne vole.** Le robot est replié dans la voiture. Chaque tôle reste à l'échelle 1, rigide, et ne bouge que par des charnières, des rails et des bielles décrits dans `mecanisme.py`. Au temps 0, on retrouve exactement la voiture.

- `mecanisme.py` : la pose repliée et les modules (une suite de charnières `R` et de rails `P`, avec leurs instants). `transfo.py` : le mouvement du corps pendant la transformation (14,5 s, puis il reste debout) : appui sur les mains, genou gauche au sol, pied droit devant, poussée main sur le genou, buste penché, le pied arrière rejoint. Les repères de temps viennent de deux captures de la base CMU (114_02 et 111_07), ralenties de 1,8 fois pour la taille du robot. `squelette.py`, `rig.py` : os, pivots, IK, vérins ; une matrice par pièce.
- `armure.py` : découpe les pièces de la voiture et les attache aux os et aux modules.
- `meca.py`, `peau.py`, `organes_robot.py` : vocabulaire hard surface. `peau.py` enroule un motif (lames, jours, ouïes, nid d'abeille, trappes, vis) sur une surface facettée ; `organes_robot.py` fournit ressorts, pignons, biellettes, tubes rigides, distributeurs, flasques ajourés, disques et servomoteurs.
- `tete.py`, `tronc.py`, `bras.py`, `jambes.py` : la mécanique, membre par membre ; `carapace_*.py` : le blindage en couches par-dessus ; `doublures.py` : l'envers des tôles, les passages de roue ; `liaisons.py` : les bras visibles qui tiennent chaque tôle, dimensionnés sur toute la course.
- `volets.py`, `pieds.py` : les coques qui élargissent les membres en se déployant, et les pieds avec la roue arrière dans la cheville.
- `relief.py` : le détail posé d'office sur chaque lame de blindage : découpes décrochées, seconde marche, poches, stries, platines, marquages.
- `ecailles.py` : découpe les tôles de la Jeep en plaques jointives quand la voiture est fermée ; debout, elles s'écartent de quelques millimètres et certaines se retournent sur leur face mécanique. Après tout changement du dessin : `python ecailles.py travail/voiture.pkl`, qui réécrit `ecailles.json`. `ossature.py` : longerons, traverses et vis sous ces plaques, envers blindés, panneau dorsal.
- `construire.py` : assemble tout et calcule l'occlusion (`--vite` sans occlusion, `--leger=16` : sommets regroupés tous les 16 mm, pour régler le mouvement ; `--leger=5` pour une vidéo).
- `mains.py` : le jeu des poignets et des doigts. Chaque doigt a ses clés, décalées des voisins ; au sol la main touche du bout des doigts, s'écrase quand le poids arrive, puis se déroule ; sur le genou chaque phalange se referme jusqu'à toucher la rotule ; ailleurs, doigts et poignets traînent derrière le bras. Elle écrit `mains.json`. À relancer avant `simulation.py` après tout changement du mouvement des bras.
- `sauts.py` : contrôle des à-coups ; aucun os ne doit changer de vitesse de plus de 0,5 m/s en 1/96 s.
- `simulation.py` : simulation simple des tôles articulées. Chaque panneau est un corps rigide sur sa charnière, tenu par un ressort amorti : il s'écarte s'il est gêné, traîne, tape sa butée et rebondit, vibre à chaque appui du robot. Elle écrit `simulation.json`, ajouté aux angles commandés par `mecanisme.py`. À relancer après tout changement de mouvement.
- `esquisse.py`, `traversees.py` (demandent numba) : aperçu logiciel en quelques secondes ; mesure des surfaces visibles qui se traversent, par paire de pièces et par instant.
- `controles.py` : rien ne dépasse de la voiture fermée, rien ne passe sous le sol, pièces rigides, pieds et mains posés qui ne glissent pas.
- `exporter_robot_blend.py` : fichier Blender riggé, un os par articulation et par charnière.
- `outils/`, `rendu/` : copies autonomes du noyau géométrique et des matières, pour que rien ici ne dépende de l'atelier.
- `animation.py`, `film.py`, `rendu/trames.py`, `rendu/mouvement.py` : le premier film (arrivée, marche, pose). Ils utilisent encore l'ancienne transformation, où des pièces volaient : à reprendre avant de refaire un film. Seules les poses d'`animation.py` servent aujourd'hui.

Il faut Python avec shapely, triangle, scipy, manifold3d et embreex, plus Playwright et ffmpeg. Tout ce qui est produit va dans `travail/`, hors du dépôt. Depuis ce dossier :

    python rendu/voiture.py                              # copie des pièces de la voiture
    mkdir -p travail/m travail/ml travail/decor
    python construire.py travail/voiture.pkl travail/ml --vite --leger   # modèle allégé, 20 s
    python controles.py travail/ml voiture ; python controles.py travail/ml mouvement
    python construire.py travail/voiture.pkl travail/mb --leger=22 --vite ; python mains.py travail/mb ; python simulation.py travail/mb   # mains, puis tôles simulées, 3 min
    python traversees.py mb .4 14.4 .4 4                 # ce qui se traverse encore
    python construire.py travail/voiture.pkl travail/m   # robot complet et occlusion, 2 min
    python exporter_robot_blend.py travail/m travail/transformer.blend
    python rendu/lieu.py derelict_airfield_02_16k.hdr travail/decor      # lu au chargement de la page de rendu
    python construire.py travail/voiture.pkl travail/mv --leger=5         # modèle de la vidéo, 8 millions de triangles
    MODELE=mv python rendu/apercu.py travail 1           # matrices de la transformation en studio, image carrée
    MODELE=mv node rendu/rendre.js 1080 1080 2 0 1 travail/apercu apercu   # au plus deux calculs en parallèle (mémoire)
    rendu/montage.sh travail/apercu.mp4 16 travail/apercu apercu

    # le même film en lancer de rayons, dans Blender (demande bpy ; le débruitage demande pyoidn, OpenEXR et opencv)
    python exporter_robot_blend.py travail/mv travail/film.blend --film=travail/trames/apercu.json
    python rendu/film_cycles.py travail/film.blend travail/cycles 1080 16 --hdr=studio_small_09_4k.hdr &      # reprend où il s'est arrêté
    python rendu/debruite.py --suite travail/cycles
    python rendu/debruite.py --tirage travail/cycles travail/tirage 1.15
    rendu/montage.sh travail/film.mp4 16 travail/tirage image
    python rendu/image_cycles.py travail/film.blend tete.exr 400 regard 1440 1440 64 studio_small_09_4k.hdr      # image fixe
    python rendu/preparer_blend.py travail/transformer.blend travail/transformer-xj.blend studio_small_09_4k.hdr      # fichier à livrer : studio du film, prêt à rendre
    python rendu/tour_studio.py travail/transformer.blend travail/tour 720x900 16 --hdr=studio_small_09_4k.hdr      # robot debout en studio gris : tour complet ou angles choisis

Le dossier `partage/` prépare les modèles à réutiliser ailleurs : la Jeep seule et le robot seul, en GLB et en fichier Blender.

    # le film « ras du sol » : arrivée sur la route, transformation, caméra à 15 cm du bitume, décor réel
    python rendu/ras_du_sol.py travail/mv travail/trames/ras.json         # mouvements, caméra, appuis ; --camera ne refait que la prise de vue
    python exporter_robot_blend.py travail/m travail/ras.blend --film=travail/trames/ras.json
    python rendu/ciel_sans_soleil.py goegap_road_16k.hdr travail/goegap.exr 8192
    python rendu/monter_route.py travail/ras.blend travail/ras_decor.blend dossier_tex travail/goegap.exr --film=travail/trames/ras.json      # dossier_tex : textures 4K et modèles glTF 1K de Poly Haven, un sous-dossier chacun
    python rendu/film_cycles.py travail/ras_decor.blend travail/ras 1600x900 16 --decor=1 &
    python rendu/debruite.py --suite travail/ras
    python rendu/debruite.py --tirage travail/ras travail/tirage_ras 1.35 0/1 travail/trames/ras.json      # la poussière est posée ici, à sa vraie profondeur

    # le film « après l'orage » : mêmes mouvements, sept plans montés sur une route mouillée, soleil hors champ à droite (AZ=-6 pour revenir au contre-jour), format 2,39:1
    python rendu/plans.py                                                 # découpage : ras.pkl et ras.json -> orage.json (caméra, coupes, mise au point)
    python rendu/pluie.py travail/mv travail/trames/ras.pkl travail/trames/orage.json travail/trames/pluie.npz      # averse simulée : abri, impacts sur les tôles, ruissellement, 40 s
    python rendu/ciel_orage.py cedar_bridge_sunset_1_16k.hdr travail/orage.exr travail/orage_2k.npy
    python rendu/monter_orage.py travail/ras.blend travail/orage.blend dossier_tex travail/orage.exr travail/trames/orage.json
    python rendu/film_cycles.py travail/orage.blend travail/orage 1600x670 12 --decor=2 &
    python rendu/debruite.py --suite travail/orage
    python rendu/debruite.py --orage travail/orage travail/tirage_orage .92 0/1 travail/trames/orage.json travail/orage_2k.npy travail/trames/pluie.npz      # brume, flou, pluie, eau projetée et courbe AgX

    # la version retenue : le pont devant une vraie ville photographiée (tirage à .62)
    python rendu/skyline.py durban_pier_dawn_16k.hdr travail/orage.exr travail/pont.exr -82      # le même angle que AZ dans plans.py
    python outils/carte_degats.py travail/degats 4096      # rayures, entailles, éclats et bosses : relief et rugosité, sans raccord, 12 s
    python rendu/monter_orage.py travail/ras.blend travail/pont.blend dossier_tex travail/pont.exr travail/trames/orage.json --projo=.5 --degats=travail/degats
    python rendu/film_cycles.py travail/pont.blend travail/pont 1600x670 110 --decor=2 --fin=1 --seuil=.01      # --fin=1 : image poussée, reflets de reflets
    python rendu/debruite.py --suite travail/pont .4      # .4 : part de l'image brute rendue après le filtre, pour garder rayures et gouttes
    python rendu/son.py travail/trames/ras.pkl travail/trames/ras.json travail/trames/orage.json travail/trames/pluie.npz dossier_sons travail/film.wav
    rendu/montage_son.sh travail/tirage_pont travail/film.wav film.mp4 24 17

    # variante non retenue, une avenue en 3D : ajouter --ville à monter_orage.py, puis tirer à .66 et poser le son
    python rendu/monter_orage.py travail/ras.blend travail/ville.blend dossier_tex travail/orage.exr travail/trames/orage.json --ville=dossier_ville
    python rendu/son.py travail/trames/ras.pkl travail/trames/ras.json travail/trames/orage.json travail/trames/pluie.npz dossier_sons travail/film.wav
    rendu/montage_son.sh travail/tirage_ville travail/film.wav film.mp4 24 17

La lumière du film « après l'orage » suit la façon dont on éclaire une voiture noire au cinéma : le soleil bas derrière elle borde les arêtes, un grand ciel doux se reflète dans les tôles, et la face reste sombre. `decor_orage.py` pose la route, les flaques, les glissières et les lampadaires ; `etalonnage.py` tire la brume de la lumière du ciel lui-même ; `embruns.py` ajoute l'eau des roues, des impacts et des tôles.

L'averse est simulée par `pluie.py` : tailles de gouttes de Marshall et Palmer, vitesses de chute d'Atlas, vent. Une carte des hauteurs du robot, vue dans l'axe de la pluie, arrête les gouttes à chaque image : dessous il fait sec, dessus elles éclatent sur la tôle et repartent avec elle, puis l'eau s'écoule par les points bas. Dans Blender, `decor_orage.py` fait naître des ronds dans les flaques et pose un film d'eau et des perles sur toutes les matières. `--pluie=0` et l'absence de `pluie.npz` rendent la version sans pluie. `NIVEAU=.28 python rendu/plans.py` règle la lumière du ciel par rapport à la photo (1 : fin d'orage claire) ; la brume, la pluie et le contre-jour suivent, les phares, les lampadaires et les yeux gardent leur puissance.

Le fond du film est un matte painting : `skyline.py` détoure la skyline du panorama « Durban Pier Dawn » (Poly Haven, CC0), la remet à contre-jour sur le ciel d'orage, la voile de pluie et garde ses lampes à leur vraie intensité. Aucun immeuble en 3D. Lumière de côté : quand le soleil est à plus de 60 degrés de l'axe du pont, `monter_orage.py` pose une lumière principale chaude de trois quarts avant, un grand banc doré du même côté et un filet froid à l'opposé, qui ne touche que le robot. `decor_orage.garde_corps` pose la main courante du pont.

Hauteur du soleil : `monter_orage.py --cle_haut=5` (rasant, orange) à `--cle_haut=75` (presque au zénith, blanc) ; la couleur et le grand banc doré suivent. Le niveau du ciel se règle avec `NIVEAU` dans `plans.py` : .17 pour un soleil à 5 degrés, .29 à 30, .50 à 75. Éclairage retenu pour le film : soleil à 5 degrés, tirage à 1.12 (ce sont les valeurs par défaut).

**Air et objectif** (`rendu/ambiance.py`, posés au tirage à partir de la profondeur, rien à recalculer dans Cycles). Nappes de brouillard au ras de la route et bancs plus hauts, poussés par le vent, éclairés par le soleil au-dessus du parapet et par les lampadaires ; le robot y découpe son ombre (`pluie.py` enregistre le corps vu depuis le soleil). Lampes lointaines en ovales lumineux, gouttes floues sur la lentille et juste devant, bruit de capteur. **Le décor reste net exprès** : un arrière-plan flou fait passer le robot pour une maquette. Réglages : variables `BROUILLARD`, `BOKEH`, `GOUTTES`, `GRAIN` (1 = film, 0 = éteint).

**La voiture qui roule** (`rendu/roulage.py`, puis `rendu/gros_plans.py` dans Blender) : six gros plans (phare, roue, pare-brise, vitres, calandre, feu), un passage devant une caméra posée au bord de la route, et le freinage devant l'objectif (la voiture s'arrête en 0, là où commence la transformation). Le rétroviseur reste défini mais n'est pas monté. Chaque prise a son propre morceau de route : la caisse est portée par une suspension simulée sur une chaussée irrégulière tirée au sort, donc aucun plan ne partage le mouvement d'un autre. Le rythme vient de vraies prises de vues mesurées : environ 3 secondes ou plus par plan, caméra qui oscille à 0,4 à 0,9 Hz sans vibration rapide. Tout est en temps réel, à 90 km/h sur les gros plans et 79 km/h au passage : un premier montage au ralenti (45 km/h filmés deux fois trop vite) donnait 22 km/h à l'écran, la voiture se traînait et le décor aussi. `gros_plans.prolonger` allonge le pont pour ces distances. `python rendu/roulage.py` écrit un `gp_<nom>.json` et un `gp_<nom>.npz` (pluie recalculée) par prise ; calcul par `film_cycles.py … --flou=.5 --prises=gp_phare.json,…` ; tirage par `debruite.py --orage` avec le json et le npz de la prise. Réglages par plan dans `roulage.py` : part de la grande source dorée (`BANC`), usure de la peinture (`DEGATS`), soleil direct sur la voiture (`ECLAT`). Une prise du genre « robot » garde l'animation du film et ne change que la caméra. Montage dans l'ordre : `rendu/montage_orage.sh dossier_prises dossier_film sortie.mp4 [2|1]`.

**Étalonnage** (`rendu/look.py`) : variable `LOOK` = ambre, acier, braise, nuit, absinthe ou pellicule (0 : image neutre). Avec `AVANT_LOOK=1`, le tirage garde l'image d'avant étalonnage ; `look.py avant.npz sortie [noms]` la décline ensuite en quelques secondes.

**Caméra qui tremble** (`rendu/secousse.py`) : posée au tirage, avant l'objectif, donc sans recalculer les images ; les gouttes de la lentille ne bougent pas avec la scène. Quatre causes réglées plan par plan : tenue à l'épaule, vibration de la voiture-caméra (des séries de bosses, puis du calme), sol qui gronde quand la voiture frôle l'objectif, chocs des mains et des pieds du robot. `SECOUSSE=0` l'enlève, `SECOUSSE=1.5` la renforce.

Objectif : `etalonnage.optique` courbe l'image comme un vieux grand-angle (barillet, franges de couleur échantillonnées par longueur d'onde, coins mous et sombres). L'image est calculée plus large que le résultat (`SURCADRE=1.46` dans `plans.py` : 2336x978 donne 1600x670), les longues focales sont moins déformées. Au tirage, `OPTIQUE=.5` adoucit l'effet et `PLUIE=6` renforce l'averse, sans recalculer les images.

Variante : une avenue en 3D, montée par `ville.py` : immeubles faits des travées « Modular Urban Apartments Facade » (Poly Haven), boutiques garnies derrière leur vitre, fenêtres éclairées par de vraies photos panoramiques d'intérieurs regardées en parallaxe, tours, rue transversale, feux, berlines, arbres d'hiver, enseignes. `plans.py` place le soleil dans l'axe de l'avenue (`AZ`). `projecteurs` ajoute l'éclairage de tournage, réservé au robot et à la route. Au tirage, `etalonnage.py` pose les rayons qui passent autour de la silhouette, les faisceaux des phares dans la pluie et l'étalonnage froid.

`son.py` calcule la bande-son à partir de l'animation (écho de pont ouvert et vent) : chaque pièce qui s'arrête net claque, sa vitesse fait chanter les vérins, les appuis au sol donnent les impacts, le moteur suit la vitesse. Moteur, vérins, impacts graves et cuivres sont synthétisés ; pluie, tonnerre et métal viennent d'enregistrements CC0.

`liaisons.py` relie les pièces par des vérins à leur longueur exacte ; les roues arrière, les flasques et les fourches y sont tenues pendant toute la transformation.

Rugosité : `textures/imperfections_a.jpg` (micro-rayures, traces de chiffon, coulures) et `imperfections_b.jpg` (voile de saleté, gouttes séchées, éraflures), tirées des matières ambientCG Scratches003 et 004, Smear003 et 004, SurfaceImperfections003, 008, 012 et 013 (CC0). Route : HDRI « Goegap Road », textures « Gravel Stones », « Rocky Trail », « Gravelly Sand », pierres, rochers, plantes du Namaqualand et poteaux électriques de Poly Haven (CC0).

Ville (tout en CC0) : Poly Haven « Modular Urban Apartments Facade », « Modular Fire Escape », « Covered Car », « Street Lamp 01 », « Fire Hydrant », « Utility Box 02 », « Metal Trash Can », « Trashbag », « Concrete Pavement », intérieurs « Comfy Cafe », « Decor Shop », « Gear Store », « Reading Room », « Billiard Hall », « Hotel Room », « Combination Room », « Art Studio » ; ambientCG « Facade012 » à « Facade017 ». Sons : OpenGameArt « Rain (loopable) », « Rain + Long Thunder », « 100 CC0 SFX », « 100 CC0 SFX #2 », « 100 CC0 metal and wood SFX », « 30 CC0 SFX loops ».

Matières usées : `matieres_blender.abimer` pose les cartes de `outils/carte_degats.py` à deux échelles (0,9 m et 3,1 m) ; le même défaut se lit dans le relief, dans la rugosité et, pour les entailles, dans la peinture arrachée. `decor_orage.patiner` sépare le noir du métal (tables `METAUX` et `NOIRS`), oxyde le métal par nappes et par coulures, et ne met les arêtes à nu que par endroits. `decor_orage.reflecteurs` pose deux panneaux hors champ : c'est eux que les tôles reflètent.

Pont : parapet coulé en place par `decor_orage.parapets`, texture « Concrete Wall 008 » de Poly Haven (CC0).

Après l'orage : HDRI « Cedar Bridge Sunset 1 », textures « Clean Asphalt » et « Asphalt Track », glissières « Concrete Road Barrier 02 » de Poly Haven (CC0).

Décor : HDRI de Poly Haven « Derelict Airfield 02 » et texture « Cracked Concrete » (CC0). Trames de matière : ambientCG, sauf les tissus et la patine, calculés. Captures de mouvement étudiées (non incluses) : The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## La fin : le bras-canon et l'autoradio

- `arme.py`, `visee.py` : la main droite devient un canon, il vise l'autoradio posé sur la route, puis renonce. `visee.py` tient aussi les prises de vue (`filmer`) : une seule caméra au ras de la route, coupée par un gros plan pile de face où rien ne bouge (`VISAGE`), puis la même caméra qui glisse (`GLISSE`).
- `autoradio.py` : l'autoradio est lui aussi un robot, de 33 cm. Fermé, c'est l'appareil d'origine, coupé en vingt-huit pièces qui portent leur mécanique ; `etat(t)` donne la place de chacune. Façade = torse, flancs = bras, arrière = jambes, sa charnière au sol = orteils ; la tête sort de la trappe du dessus.
- `rendu/arme_blender.py` pose le tout dans la scène du film.
