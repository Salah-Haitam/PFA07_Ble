# WheatScan : diagnostic des maladies du blé, sur le téléphone

Application Android native du projet PFA 07 (EMSI). Elle reconnaît 5 classes à partir d'une photo de feuille de blé : rouille brune, rouille jaune, oïdium, septoriose et feuille saine.

**Toute l'inférence se fait sur le téléphone.** L'application n'a pas de serveur ni de permission `INTERNET`. Les photos restent dans le cache de l'application et ne sont jamais envoyées.

## Ce que fait l'application

| Écran | Contenu |
|---|---|
| Accueil | Écran qui défile sur un fond fixe. Première vue : nombre d'analyses de la semaine (depuis lundi), feuille animée, « Découvrir ». Puis la pastille « Modèle prêt · hors ligne », affichée seulement quand le modèle est chargé, les boutons « Diagnostiquer », « Galerie » et « Mes fiches », et une présentation de l'application. Après une première analyse, l'accueil s'ouvre directement sur les boutons. |
| Appareil photo | Aperçu CameraX, cadre vert de 72 % de la largeur, pastille « Lumière correcte », « Trop sombre » ou « Trop clair », niveau à bulle, galerie, déclencheur et flash. Avant la première demande d'accès à la caméra, un écran explique pourquoi elle est nécessaire. |
| Résultat | Photo, durée mesurée du modèle, classe et nom latin, « Score du modèle » (barre verte au-dessus de 70 %, orange en dessous), avertissement, fiche de la maladie avec sa source, 2 autres possibilités, « Détails techniques » et partage. Si le score est inférieur à **t = 0,3617**, l'écran affiche « Diagnostic incertain », **sans maladie, ni fiche, ni partage**. Une photo sans blé (voiture, rue, autre plante) donne « Aucune feuille de blé reconnue ». |
| Mes fiches | Les 100 derniers diagnostics, le plus récent en premier. Un appui rouvre le résultat ; la suppression demande une confirmation. Les analyses incertaines et les photos rejetées ne sont ni enregistrées ni comptées. |

L'interface suit la maquette `../docs/maquette_finale.html`, en thème clair et sombre.

**Données.** Les fiches (un fichier JSON et des photos réduites) restent dans le stockage privé de l'application. Rien n'est envoyé. « Partager » ouvre la feuille de partage d'Android : c'est l'utilisateur qui choisit le destinataire. La photo partagée est recompressée, donc sans position GPS.

**Textes des maladies.** Ils résument les sources affichées dans l'application, sans chiffre, ni gravité, ni perte de rendement : [rouille brune](https://extensionpubs.unl.edu/publication/g2180/na/html/view), [rouille jaune](https://extension.usu.edu/crops/research/wheat-stripe-rust), [septoriose](https://ohioline.osu.edu/factsheet/plpath-cer-07), [oïdium](https://ohioline.osu.edu/factsheet/plpath-cer-11). **Ils n'ont pas été relus par un agronome.**

**Contrôle de qualité.** Avant le diagnostic, l'application rejette une photo trop sombre, trop claire ou uniforme. La raison : le premier modèle embarqué répondait « Septoriose à 99,6 % » pour une photo entièrement noire. Les seuils (luminance moyenne < 25 ou > 235, écart-type < 10) ne rejettent aucune des 999 images du jeu Long 2023. La pastille de lumière de la caméra utilise les mêmes limites.

## Le modèle

| | |
|---|---|
| Modèle embarqué | **E1 MobileNetV3 dégelé, partition D22, FP16, graine 42** : le modèle retenu par la campagne S8. Macro-F1 sur 5 graines : 0,632 ± 0,023 en validation (`../out/s9/campagne/decision.md`) et 0,643 ± 0,022 sur le test interne. La graine 42 est embarquée par convention (avenant D26). |
| Décision (H5) | probabilités = softmax(logits / T), T = 1,821 ; abstention si la plus grande est < t = 0,3617. T et t sont ceux de `../out/s9/h5/calibration_gelee.json`. |
| Fichier | `app/src/main/assets/modele_e1_d22_fp16.tflite` (6,05 Mo, SHA-256 `c25dd52a…4db2`) |
| Entrée | 1 × 224 × 224 × 3, float32, RGB, **pixels bruts [0, 255]**. La normalisation est intégrée au modèle. |
| Sortie | 5 logits ; la température et le softmax sont appliqués dans l'application |
| Ordre des classes | `brown_rust, healthy, powdery_mildew, septoria, yellow_rust` |

Le contrat est décrit dans `app/src/main/assets/modele.json`. **Pour changer de modèle**, copiez le `.tflite` dans `assets/`, puis modifiez dans `modele.json` les champs `fichier`, `temperature` et `seuil_abstention` (propres à chaque modèle) et, si besoin, le champ `normalisation`. Par exemple, le CNN E0 se déclare ainsi : `"fichier": "cnn_e0_float32.tflite", "normalisation": "div255"`.

### Prétraitement identique à l'entraînement

`ml/Pretraitement.kt` reproduit `tf.image.resize(method="bilinear", antialias=False)` de TensorFlow, avec la même formule à demi-pixels et le même ordre des calculs en float32. Les autres règles sont les mêmes qu'à l'entraînement :
- l'image **entière** est redimensionnée en 224 × 224, sans recadrage ;
- le canal alpha est ignoré ;
- aucune conversion de couleurs n'est appliquée ;
- l'orientation EXIF est appliquée.

C'est vérifié de deux façons :
- **Tests unitaires** (`app/src/test`) : sur la JVM, le bilinéaire est égal au bit près aux valeurs de TensorFlow. Les 8 orientations EXIF, le softmax calibré, la règle d'abstention, les seuils du score, le compteur de la semaine et la limite de 100 fiches sont aussi testés.
- **Test de parité sur le téléphone** (`app/src/androidTest/.../PariteTest.kt`). Les 50 images du lot de parité du projet passent par le vrai pipeline de l'application. Résultat sur le Galaxy A35 (`../out/s9/telephone_final_a35/resultat_app.md`) : le tenseur d'entrée est **identique au bit près** à celui de TensorFlow sur PC, l'écart des probabilités vaut 2e-6 et les classes concordent à **50/50**.

## Performances mesurées (modèle embarqué, FP16 ; Samsung Galaxy A35, Android 17)

| Étape | Durée (médiane) |
|---|---|
| Inférence dans l'application (LiteRT, XNNPACK, 4 threads) | 24 ms |
| Décodage, EXIF et redimensionnement d'une image de validation | 35 ms |
| Chaîne complète (PNG → logits) | 60 ms |

Mesures faites avec la version 1.1 en compilation de débogage ; l'affichage n'est pas compté. La refonte 1.2 ne touche pas au dossier `ml/`, et ses 200 sorties du test de parité sont identiques octet par octet. La version 1.3 (accueil) n'y touche pas non plus. La version 1.4 ajoute un filtre d'entrée (D27) : le diagnostic est inchangé, vérifié par les 200 mêmes sorties sur le A35. Le filtre refuse 98,3 % de photos sans rapport et accepte 94,5 % de photos de blé d'une autre origine, mais seulement 86 % des gros plans de feuilles malades (`../out/filtre_d27/resultat.md`).

## Compiler et installer

Il faut **JDK 17** et le **SDK Android** : plateforme 35 et build-tools 35. Android Studio les installe lui-même.

### Avec Android Studio
1. *File → Open* → choisir le dossier `WheatScan/`.
2. Brancher le téléphone, avec le débogage USB activé.
3. Cliquer sur *Run ▶*.

### En ligne de commande (Windows)
```bash
cd WheatScan
# si le SDK n'est pas au chemin par defaut, creer local.properties :
#   sdk.dir=C\:\\Users\\<vous>\\AppData\\Local\\Android\\Sdk
./gradlew assembleRelease          # APK : app/build/outputs/apk/release/app-release.apk
adb install -r app/build/outputs/apk/release/app-release.apk
```
`./gradlew assembleDebug` produit une version de débogage, plus lente : environ 2,5 fois plus lente pour le prétraitement.

L'APK release est signé avec la clé de débogage locale. Cela suffit pour une démonstration. Pour une diffusion, il faudrait créer une clé de signature dédiée.

### Tests
```bash
./gradlew testDebugUnitTest                       # tests JVM (pretraitement, abstention, score, fiches, lumiere, niveau)

# parite sur le telephone (depuis le dossier projet/) :
python preparer_parite_app.py --lot out/s9/telephone_final_a35/lot_parite.csv   # copie les 50 PNG du lot (SHA-256 verifies)
cd WheatScan && ./gradlew installDebug installDebugAndroidTest && cd ..
adb shell am instrument -w -e class ma.emsi.wheatscan.PariteTest ma.emsi.wheatscan.test/androidx.test.runner.AndroidJUnitRunner
adb exec-out run-as ma.emsi.wheatscan tar c -C files parite > parite.tar   # puis extraire dans out/s9/telephone_final_a35/app/
python mesures_telephone.py comparer-app --modele-final --format-app fp16 --out out/s9/telephone_final_a35 \
    --appareil "Samsung Galaxy A35 5G" --avenant docs/avenant_D26_modele_final_telephone.md
```

## Structure

```
app/src/main/java/ma/emsi/wheatscan/
├── MainActivity.kt                 point d'entrée, thème, navigation
├── navigation/AppNavigation.kt     accueil, appareil photo, résultat, mes fiches
├── ml/
│   ├── TFLiteClassifier.kt         interpréteur unique (singleton), softmax calibré, tri, latence
│   ├── Pretraitement.kt            décodage, EXIF, bilinéaire TensorFlow, contrôle qualité
│   └── Prediction.kt               Prediction, Diagnostic
├── donnees/                        Fiche (JSON, compteur de la semaine), DepotFiches (stockage privé, 100 au plus)
├── partage/Partage.kt              feuille de partage d'Android (FileProvider)
└── ui/
    ├── WheatScanViewModel.kt       état de l'analyse et fiches ; libère l'interpréteur dans onCleared
    ├── camera/                     mesure de la lumière, niveau à bulle
    ├── composants/                 feuille en Canvas, icônes, effet verre, animations désactivables
    ├── contenu/                    seuils du score, textes des maladies et sources
    ├── screens/                    HomeScreen, CameraScreen, ResultScreen, FichesScreen
    └── theme/                      Color, Theme (clair et sombre), Typography
```

## Choix techniques

| Choix | Raison |
|---|---|
| **LiteRT 1.4.2** (`com.google.ai.edge.litert:litert`) au lieu de `org.tensorflow:tensorflow-lite:2.14.0` | LiteRT est le nouveau nom de TensorFlow Lite, avec la même API `org.tensorflow.lite.Interpreter`. La version 2.14 est trop ancienne pour un modèle converti avec TensorFlow 2.21. |
| Sélecteur de photos Android pour la galerie | Aucune permission de stockage n'est nécessaire. Le sélecteur est rétroporté jusqu'à Android 8. La seule permission demandée est la caméra. |
| Photo en 1280 × 960 | Cette taille est proche de celle des images d'entraînement (environ 700 × 950). Elle évite de décoder des photos de 12 Mpx, que le modèle réduit de toute façon à 224 × 224. |
| Polices Inter et Fraunces embarquées (`res/font`, licence SIL OFL 1.1) | Elles ne nécessitent aucun téléchargement, donc l'application reste hors ligne. |

## Limites

- **Le modèle se trompe souvent.** Sur le test interne, une réponse acceptée sur quatre à cinq est fausse, et la plupart des feuilles saines sont prédites oïdium (65 sur 95, 5 graines réunies).
- Les pourcentages sont calibrés par une température ajustée sur la validation. Cette calibration ne se transfère pas bien : sur le test interne, elle dégrade l'erreur de calibration (0,08 → 0,14). Une forte probabilité n'est donc pas une garantie.
- Le modèle est sensible au flou et à la compression JPEG forte ; l'application ne contrôle pas encore la netteté.
- Le modèle ne sait pas dire « ce n'est pas une feuille de blé ». Le contrôle de qualité n'écarte que les photos inutilisables (noire, blanche, uniforme).
- **Sur le corpus externe Getachew, l'exactitude n'est que de 34 %** (moyenne de 5 graines, `../out/s10/getachew/resultats.md`). Environ une feuille saine sur huit y est reconnue. Le modèle n'a pas été évalué au champ.
- Le cadre vert sert seulement à cadrer la photo : le modèle analyse l'image entière, comme à l'entraînement.
