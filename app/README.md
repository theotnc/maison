# Moellon

App iPad de scan 3D pour les maisons et les jardins : LiDAR, photos, modèle texturé, plans cotés, vidéo, et un dossier prêt à confier à Claude. Tout est calculé sur l'iPad, sans dépendance externe.

| Dossier | Contenu |
|---|---|
| `Moellon/` | L'app (SwiftUI, ARKit, RoomPlan, Metal) |
| `MoellonCore/` | Le moteur en Swift pur : fusion LiDAR, maillage, texture, plans, exports. Compilable sous Linux |
| `MoellonTests/`, `MoellonUITests/` | Tests de l'app et parcours avec captures d'écran |
| `AppStore/` | [Guide de mise en ligne](AppStore/GUIDE.md), bannières, sources du logo |
| `fastlane/` | Textes et captures de la fiche App Store |
| `docs/` | [Étude de marché](docs/etude-marche.md) |

## Travailler sur le code
- **Avec un Mac** : ouvrir `Moellon.xcodeproj` dans Xcode 26, choisir son équipe de signature, lancer sur un iPad Pro.
- **Sans Mac** : pousser une branche `claude/…` ; GitHub Actions compile, teste et publie les captures (`.github/workflows/app-ipad.yml`).
- **Moteur seul** : `cd MoellonCore && swift test -c release -Xswiftc -enable-testing`.
- **Retraiter un scan sur ordinateur** : exporter « Photos et poses » depuis l'app, décompresser, puis `moellon-cli traiter <dossier> <destination> maximale` (Python et Pillow requis).

## Comment un scan est traité
1. **Capture** : ARKit donne la position de l'iPad, la profondeur LiDAR et l'image. Une photo est gardée quand on a assez bougé et qu'elle est nette.
2. **Fusion** : les profondeurs sont fondues dans un volume, puis converties en maillage, nettoyé et simplifié.
3. **Complément** (option) : la photogrammétrie d'Apple ajoute les parties hautes, si elle s'aligne à moins de 15 cm du LiDAR.
4. **Texture** : chaque triangle reçoit les photos les plus nettes et les plus proches, avec égalisation des couleurs.
5. **Sens** : murs, sols, toiture, végétation et ouvertures sont séparés ; le sol passe à zéro et les murs s'alignent sur les axes.

## Précision mesurée
Sur une maison **simulée** (bruit LiDAR et erreurs de position compris, 629 photos), l'écart médian à la scène exacte est de 1,8 mm, et 95 % des points sont à moins de 2 cm. Ce chiffre valide le calcul, pas le capteur : sur un vrai lieu, comptez 1 à 2 cm par pièce.
