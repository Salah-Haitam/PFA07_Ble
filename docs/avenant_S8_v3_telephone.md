# Avenant au protocole S8 v3 : mesures exploratoires sur le Galaxy A52

**Rédigé le 24 décembre 2026, avant toute mesure.** Le protocole v3 (`docs/protocole_S8_v3.md`) n'est pas modifié. Cet avenant remplace seulement sa mention « Mesures sur le téléphone : hors périmètre » par le cadre ci-dessous.

## 1. Motif et statut

L'équipe décide le 24/12 de réintégrer les mesures sur le téléphone, retirées le 23/12. Le Samsung Galaxy A52 (SM-A525F, Android 14, Snapdragon 720G) est disponible.

Le modèle final n'existe pas encore : la campagne S8 attend l'accord de l'encadrant. Les mesures portent donc sur le **modèle de référence actuel** : E1 MobileNetV3 dégelé, graine 42, partition historique `out/long2023_seances60` (`out/s5s6/e1_mobilenetv3/seed_42/degel/`).

Ces mesures sont **exploratoires**. Elles valident la chaîne d'exécution sur le téléphone, la parité avec le PC et l'ordre de grandeur de la latence et de la mémoire. Elles **ne choisissent pas** le format retenu : ce choix reste celui du § 8 de la v3, sur le modèle final. Les mêmes scripts seront relancés sur le modèle final.

Aucune donnée de test n'est lue. Getachew n'est pas touché.

## 2. Ce qui est mesuré

Le § 9 de la v2 s'applique, avec les écarts du § 3.

- **Lot fixe** : **50 images de validation, 10 par classe**, tirées avec la graine **20261206** dans `out/long2023_seances60/split_val.csv`. Le manifeste (identifiant, chemin, classe, SHA-256 de l'image et du tenseur) est commité **avant** la mesure.
- **Formats** : FP32 (le fichier `modele_float32.tflite` existant, SHA-256 `cfe6d4f8…`), FP16 (poids float16) et INT8 (entier, entrée et sortie float32). FP16 et INT8 sont convertis depuis `modele.keras` avec les réglages de `quantifier.py`. La calibration INT8 utilise 240 images du **train** de la partition du modèle (48 par classe, stratifiées par appareil, graine 20261206), avec un manifeste commité.
- **Parité**, pour chaque format et chaque image, téléphone contre PC (même fichier `.tflite`, exécuté par LiteRT en Python) :
  - probabilités (softmax des logits) : écart absolu maximal ≤ **1e-3** pour FP32 et FP16 ; pour INT8, ≤ **1e-2**, comparé au INT8 exécuté sur PC (l'arrondi entier peut différer d'un moteur à l'autre) ;
  - classes prédites : **100 %** identiques au PC pour chaque format ;
  - résultats donnés **par classe**, et pour chacune des **3 sessions**.
- **Latence du moteur seul** (`benchmark_model`) : 10 passages d'échauffement, puis 100 mesures ; médiane et P95 ; 1 et 4 threads ; délégué XNNPACK (CPU) par défaut ; **3 sessions** séparées de **5 minutes** de repos. Pour chaque session, on rapporte : le format, les threads, le délégué, la mémoire maximale, la température et le niveau de la batterie au début et à la fin.
- **Écart de format** (FP16 et INT8 contre FP32, sur le téléphone) : concordance des classes et écart maximal des probabilités, sur les 50 images. C'est descriptif : les critères du § 8 de la v3 portent sur toute la validation et ne sont pas évalués ici.

## 3. Écarts au § 9 de la v2, déclarés avant la mesure

1. **Images PNG et non JPEG.** Toute la validation de Long 2023 est en PNG. Le décodage PNG est sans perte : la tolérance de 2 niveaux, prévue pour les décodeurs JPEG, est sans objet.
2. **Tenseurs d'entrée préparés sur le PC.** Il n'y a pas encore d'application Android, et donc pas de décodage ni de redimensionnement sur le téléphone. La parité porte sur le **moteur** (tenseur identique → sorties). La parité du prétraitement et la chaîne complète « photo → affichage » ne sont pas mesurées. Aucune conclusion n'est tirée sur elles.
3. **Mode avion et écran.** On relève l'état réel du téléphone, sans le modifier, sauf l'écran. Celui-ci est maintenu allumé pendant la mesure (`svc power stayon usb`), puis le réglage d'origine est rétabli.
4. **Délégué.** Si XNNPACK refuse un graphe (cas déjà observé sur PC pour INT8 et hard-swish), le format est exécuté avec les noyaux LiteRT par défaut (`--use_xnnpack=false`). Ce changement est déclaré dans les résultats.

## 4. Fichiers

- Script : `mesures_telephone.py` (étapes `preparer` et `comparer`) et `out/s9/telephone/essai_telephone.sh` (exécuté sur le téléphone).
- Manifestes : `out/s9/telephone/lot_parite.csv`, `out/s9/telephone/calibration_int8.csv`.
- Résultats : `out/s9/telephone/resultat.json` et `resultat.md`.

## 5. Ajout du 24/12, après les mesures du moteur : application WheatScan

*Section ajoutée après les mesures des §§ 2 à 4. Ces mesures n'ont pas été modifiées.*

L'écart 2 du § 3 (pas de prétraitement sur le téléphone) est levé par l'application de démonstration **WheatScan** (`WheatScan/`, D23). Elle reproduit le prétraitement de l'entraînement en Kotlin.

- **Parité de bout en bout.** Les 50 images du même lot passent par le vrai pipeline de l'application : décodage PNG, orientation EXIF, redimensionnement bilinéaire, puis inférence LiteRT FP32 à 4 threads. Le test est `PariteTest`. Les tolérances sont celles du § 9 de la v2, fixées avant toute mesure : tenseur ≤ 2 niveaux, probabilités ≤ 1e-3, classes 100 %. Résultats : `out/s9/telephone/resultat_app.md`.
- **Chaîne complète** : durée du fichier jusqu'aux logits, sur 2 passages de 50 images. L'affichage n'est pas inclus.
- **Contrôle de qualité de la photo** : il a été ajouté après une observation. Une photo noire (objectif couvert) était classée « septoriose » avec une confiance de 99,6 %. L'application rejette désormais, avant tout diagnostic, une photo dont la luminance moyenne est inférieure à 25 ou supérieure à 235, ou dont l'écart-type est inférieur à 10. Ces seuils ont été vérifiés sur les 999 images de Long 2023 : aucune n'est rejetée. Ce contrôle ne remplace pas H5 (calibration et rejet), qui reste à faire.
