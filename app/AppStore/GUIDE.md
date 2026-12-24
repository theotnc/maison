# Mettre Moellon sur l'App Store

Tout se fait depuis un navigateur ; aucun Mac n'est nécessaire. Comptez une heure, plus les délais d'Apple.

## 1. Compte développeur
Inscrivez-vous sur [developer.apple.com/programs](https://developer.apple.com/programs/) (99 $ par an). Pour un compte individuel, votre nom légal s'affiche comme vendeur.

## 2. Identifiant de l'app
[Identifiers](https://developer.apple.com/account/resources/identifiers/list) › **+** › App IDs › App. Description : `Moellon`. Bundle ID **Explicit** : `fr.moellon.scan`. Aucune option à cocher.

S'il est déjà pris, choisissez-en un autre et remplacez `fr.moellon.scan` dans `app/Moellon.xcodeproj/project.pbxproj` et dans `.github/workflows/app-publication.yml`.

## 3. Fiche App Store Connect
[Apps](https://appstoreconnect.apple.com/apps) › **+** › Nouvelle app : iOS, `Moellon : Scan 3D Maison`, langue principale français, Bundle ID ci-dessus, SKU `moellon-1`. Ajoutez ensuite la langue « Anglais (Royaume-Uni) ».

Le nom n'est réservé qu'à cette étape. S'il est refusé, changez aussi `app/fastlane/metadata/*/name.txt`.

## 4. Clé d'envoi
1. App Store Connect › Utilisateurs et accès › Intégrations › API App Store Connect › **+**, rôle **Admin** (nécessaire pour qu'Apple gère la signature). Téléchargez le fichier `.p8` : il ne l'est qu'une fois.
2. Sur GitHub : Settings › Secrets and variables › Actions, créez quatre secrets.

| Secret | Valeur |
|---|---|
| `ASC_KEY_P8` | Tout le contenu du fichier `.p8` |
| `ASC_KEY_ID` | Identifiant de la clé |
| `ASC_ISSUER_ID` | Issuer ID, en haut de la page des clés |
| `APPLE_TEAM_ID` | Team ID, sur developer.apple.com › Membership |

Le dépôt est public : ne mettez jamais cette clé dans un fichier.

## 5. Envoi
Fusionnez d'abord la branche dans `main` : GitHub n'affiche le bouton que pour les fichiers de `main`, et les pages Confidentialité et Assistance n'existent en ligne qu'à ce moment.

Ensuite : Actions › **Publication App Store** › Run workflow › `app-et-fiche`. L'app arrive dans TestFlight, avec les textes et les captures.

## 6. Essai sur votre iPad Pro
Installez **TestFlight** et ajoutez-vous comme testeur interne. **Faites cet essai avant la soumission** : la capture n'a jamais tourné sur un vrai LiDAR. Vérifiez au moins :
- un scan d'une pièce, puis du jardin, avec le traitement complet ;
- une cote comparée au mètre ;
- le relevé de pièce, la mise en pause, la reprise d'un scan ;
- un export FBX, une vidéo, un Pack Claude.

## 7. Réponses à donner dans App Store Connect

| Rubrique | Réponse |
|---|---|
| Prix | Gratuit |
| Confidentialité de l'app | « Non, nous ne collectons pas de données » |
| Classification par âge | « Non » ou « Aucun » partout, y compris réseaux sociaux, position partagée et rencontres : résultat attendu 4+ |
| Droits sur le contenu | Aucun contenu tiers |
| Chiffrement | Déjà déclaré dans l'app, aucune question |
| Statut de commerçant (UE) | À vous de déclarer. Une app gratuite publiée à titre personnel relève en général du statut non commerçant |
| Notes de vérification | Copiez `app/AppStore/notes-verification.txt` et ajoutez vos coordonnées |
| Accessibilité (facultatif) | Ne déclarez que ce que vous avez vérifié sur l'iPad |

## 8. Bannières (iPadOS 27 et suivants)
App Store Connect › visuels de la fiche. Elles sont facultatives et se trouvent dans `app/AppStore/banniere/` :

| Fichier | Emplacement |
|---|---|
| `entete-3840x1646.png` | En-tête de la fiche |
| `recherche-3840x2560.png` | Résultats de recherche |
| `universel-5244x2950.png` | Les deux à la fois, si vous n'en voulez qu'un |
| `partage-fr-1200x630.png`, `partage-en-1200x630.png` | Site web et réseaux sociaux (pas pour l'App Store) |

## 9. Soumission
Choisissez le build dans la version 1.0, puis « Ajouter pour vérification ». L'envoi automatique ne soumet jamais l'app à votre place.

## Exigences d'Apple prises en compte
| Exigence | État |
|---|---|
| Xcode 26 et SDK 26 (depuis le 28 avril 2026) | Compilé avec Xcode 26.6 |
| iPadOS 13 au minimum (depuis le 9 septembre 2026) | iPadOS 17 |
| Manifeste de confidentialité | `PrivacyInfo.xcprivacy` |
| Textes d'autorisation (caméra, mouvement, Photos) | Français et anglais |
| Icône 1024 px claire, sombre et teintée | Fournies, sans transparence pour la claire |
| Captures iPad 13 pouces, 2752 × 2064, sans transparence | `app/fastlane/screenshots/` |
| Toutes les orientations, multitâche | Prises en charge |
| App utilisable sans le matériel requis (vérificateurs) | Exemple et démonstration inclus |
| Pages de confidentialité et d'assistance | `app/confidentialite.html`, `app/assistance.html` |

Sources : [exigences à venir](https://developer.apple.com/news/upcoming-requirements/), [captures](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications), [visuels de fiche](https://developer.apple.com/help/app-store-connect/reference/app-information/creative-assets-specifications), [classification par âge](https://developer.apple.com/news/?id=yxkh08us).
