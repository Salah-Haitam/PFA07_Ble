# Fiche de gel S10 : évaluation externe unique sur Getachew

**Établie le 30 décembre 2026**, après la campagne S8 et la lecture unique du test interne, **avant toute prédiction sur Getachew**. Réponse au protocole S8 v2, § 10, et au protocole S8 v3, § 10 et § 11 (étape 7).

**Getachew n'a encore jamais été passé dans un modèle** : aucune prédiction, aucun score. Cette fiche fixe tout ce que l'évaluation utilisera. L'évaluation n'est lancée qu'**une seule fois**, après l'accord de l'encadrant sur cette fiche. Toute analyse faite ensuite sera déclarée exploratoire.

## 1. Fichiers gelés

Le script refuse de s'exécuter si l'une de ces empreintes a changé (SHA-256 ; fins de ligne ramenées à LF pour les fichiers texte, octets bruts pour les modèles). La liste complète se trouve dans `out/getachew/gel_s10.json`.

| Élément | Fichier | SHA-256 |
|---|---|---|
| Manifeste (405 images : chemin, étiquette, groupe, SHA-256 de chaque image) | `out/getachew/manifeste_externe_final.csv` | `79f0525ef8d2bf714242138430173f684f9932bbddff0d4ea86848a039177c9f` |
| Strate « fond de jean » (codes J / A / I) | `out/getachew/strate/codes.csv` | `70794ba042869fd19236a365886a67a64a58ced039e412eeac5150ffaa999ce2` |
| Images déjà vues avant S10 | `out/getachew/images_vues_avant_s10.csv` | `ce65ba1ae7e248d2691b943ea9d00550c2c69ef9db95ac10845b57bf19e6d368` |
| Température et seuil gelés (H5) | `out/s9/h5/calibration_gelee.json` | `691e31afcdf14f60ce8f0d4199f697dae4eeff1b1c97ab01cb9c2cd45b79cf9c` |
| Script d'évaluation | `evaluer_getachew.py` | `2a3e8de4e083dd654bde1f222eb67c2aadef66267e67dec7d3c90c1a101c2b0e` |
| Perturbations H2 (importées par le script, inchangées depuis S8) | `h2_robustesse.py` | `423e0622f4c0ef9ba42928a52641b776908170191d0c170c1ab4af9954e90e16` |
| Fichier de gel (toutes les empreintes et tous les paramètres) | `out/getachew/gel_s10.json` | `72007334b4749c7277c37f190835041b529687a649b444455f72c5aea74c4e61` |

## 2. Modèle retenu

Décision S8 (`out/s9/campagne/decision.json`) : **référence E1 dégelée** (MobileNetV3, partition D22). Les variantes A et B n'ont pas été adoptées, A+B n'a pas été lancée et C a échoué. Format retenu par la quantification (§ 8 du protocole v3) : **FP16** (les critères sont remplis pour les 5 graines ; INT8 a été rejeté). Les **5 graines** sont évaluées séparément, puis en moyenne. Aucun ensemble de modèles n'est formé.

| Graine | Modèle Keras (SHA-256) | Modèle FP16 évalué : `out/s9/quantification/seed_<g>/modele_fp16.tflite` (SHA-256) | Température T | Seuil t |
|---|---|---|---|---|
| 42 | `413d384b88e09847b3ac209484201bd1ae9e20eb521c082ae49e274c5a640fc7` | `c25dd52a8a81e0ca6f2f91ce3d78679a39be9ee5f8e0147ea1deaa16b39c4db2` | 1,821 | 0,3617 |
| 43 | `567a02e368cba8c454f9b0bd4ae9ea2eed0cdb119da61a34e9f07f7c42e2ab7e` | `fd952f7bea8b768c6cd34b2222af15c34c75ee124f87c0c46a2d93936aab9dbc` | 1,465 | 0,3464 |
| 44 | `ded63301ed942513b4096663bc6430661799cf071228faf3acdd1a7cf0a9c7d3` | `51309749e2b4f19adc83e9b6e132f48a999965f38f4bc42d4b3610dd46b9fc01` | 1,842 | 0,3534 |
| 45 | `511de86345909dcca3df5b11f577aafdee7ca906a9368a9ccdb4ecf247901feb` | `c84ed5b2b00a8f5550924d78b40fc0c2819c441472f032615eefbee897b6c967` | 1,623 | 0,3656 |
| 46 | `1fd9c0cd930e44df03153c69c2b373692a74840179cedaaf2d2fdd59ba514baf` | `14e3b2166dc7698df0ea5d8c61a3cb3b1e8b86bc1b612bd1e3678cfcbded23cd` | 1,839 | 0,3462 |

T et t ont été ajustés sur la validation D22 et gelés avant le test interne. Ils sont appliqués **sans réajustement**. Une image est acceptée si sa probabilité maximale calibrée est ≥ t ; sinon, le modèle s'abstient. Les fichiers FP16 ne sont pas versionnés (taille), mais leurs empreintes figurent aussi dans `out/s9/quantification/quantification.json`, commité pendant la campagne.

## 3. Dictionnaire des classes

| Dossier de Getachew | Classe du modèle | Images |
|---|---|---|
| `Healthy` | `healthy` | 101 |
| `septoria` | `septoria` | 97 |
| `stripe_rust` | `yellow_rust` | 207 |

Aucune image n'est hors périmètre. **Évaluation stricte** (D05) : le modèle garde ses 5 sorties ; une prédiction `brown_rust` ou `powdery_mildew` compte comme une erreur.

## 4. Prétraitement (fixé avant tout calcul)

- décodage JPEG par TensorFlow, le même décodeur que pour la validation ;
- **orientation EXIF appliquée** : 330 images portent le tag 1, 38 le tag 8, 36 le tag 6 et 1 le tag 3 (relevé des métadonnées seulement). Une image n'est pas « vraie » si on ignore son tag : la feuille serait alors couchée. On l'applique donc, comme l'application WheatScan. Les tags miroirs (2, 4, 5, 7), absents de Getachew, provoqueraient un arrêt ;
- redimensionnement bilinéaire en 224 × 224, **sans recadrage**, comme pour la validation. Les images non carrées sont donc déformées : Getachew contient 214 images en 6000 × 4000 et 191 images d'autres tailles, recadrées pour la plupart. Aucune autre correction n'est faite (R7).

## 5. Exclusions

**Aucune.** Les 405 images du manifeste ont été ouvertes sans erreur (contrôle de lecture, sans prédiction). Les 2 doublons retirés en S5 (`Healthy/loh(84).JPG` et `stripe_rust/lolr(197).JPG`, `out/getachew/doublons_externe.csv`) ne font déjà plus partie du manifeste. L'inspection de la strate ne portait que sur le fond : aucune erreur d'étiquette n'y a été remarquée, mais les étiquettes n'ont pas été vérifiées systématiquement. Aucune exclusion ne sera décidée après les prédictions.

## 6. Images déjà vues

**Avant S10, 34 images de Getachew ont été regardées** (erratum E-v3-1 : le protocole v3 indiquait 50 par erreur) :
- les 30 de l'échantillon R5 (22/11, 10 par classe, `out/r5/echantillon_inspection.csv`) ;
- les 4 images des deux paires de doublons, dont 2 ont été retirées.

**32 de ces images sont dans le manifeste** : `img000003, 004, 011, 027, 029, 052, 054, 064, 069, 075, 094, 102, 113, 115, 121, 122, 129, 137, 145, 156, 191, 219, 230, 274, 291, 292, 295, 316, 336, 340, 357, 359` (liste et motifs dans `out/getachew/images_vues_avant_s10.csv`). Les résultats sont rapportés **avec** les 405 images et **sans** ces 32 images (373 images).

En S10, les 405 images ont aussi été vues en vignettes, pour coder la strate (§ 7), comme le prévoit le protocole. Aucune prédiction n'a été calculée à cette occasion.

## 7. Strate « fond de jean »

Le critère a été commité **avant** l'inspection : `docs/strate_getachew_S10.md`, commit `a4d60d0`. Les codes ont été attribués en une seule passe, sur 12 planches de vignettes, sans modèle chargé. Le juge est un **assistant IA** (modèle de langage multimodal), et non un membre de l'équipe, comme pour R3 (D20). Codes et effectifs : commit `ac4789b`.

| Classe | J (jean) | A (autre fond) | I (incertain) | Total |
|---|---|---|---|---|
| healthy | 22 | 79 | 0 | 101 |
| septoria | 79 | 18 | 0 | 97 |
| yellow_rust | 39 | 124 | 44 | 207 |
| **total** | **140** | **221** | **44** | **405** |

La strate est **confondue avec la classe** : 81 % des septorioses sont sur un jean, contre 22 % des feuilles saines. Les résultats par strate sont donc lus classe par classe, et aucune conclusion causale sur l'effet du fond n'en sera tirée.

## 8. Ce qui sera rapporté

Pour chaque graine, puis en moyenne ± écart-type sur les 5 graines :
- exactitude ; rappel, précision et F1 des 3 classes communes ; macro-F1 sur les classes présentes ; part des prédictions hors des 3 classes ;
- matrice de confusion 3 × 5 ;
- avec abstention (t gelé) : couverture et risque ;
- sur les **405 images**, **sans les 32 images vues**, et **par strate** (J, A, I), avec et sans les images vues ;
- IC 95 % de l'exactitude et du macro-F1 moyens, par bootstrap sur les groupes du manifeste (2 000 tirages, graine 20261230) ;
- prédictions par image : `out/s10/getachew/predictions_seed_<g>.csv` ;
- **robustesse H2** (protocole v2, § 6 : la grille est appliquée « au test interne […], puis à Getachew en S10 ») : les 14 perturbations de `h2_robustesse.py`, sans modification, appliquées après l'orientation EXIF, avec le même modèle FP16. Pour chaque condition : exactitude, macro-F1 sur les classes présentes, rappels des 3 classes, baisse par rapport à l'image intacte, et statut « tolérée » ou « sensible » avec les seuils fixés d'avance (baisse de macro-F1 ≤ 0,05 ; aucune baisse de rappel > 0,10).

Les résultats défavorables sont publiés tels quels. **Aucune retouche du modèle**, de T ou de t après lecture des résultats.

## 9. Exécution

**Condition préalable, en plus de l'accord sur cette fiche :** le rejeu de la campagne par un **autre opérateur** (R4, mode d'emploi `docs/rejeu_independant.md`) doit être fait **avant** S10, comme le prévoit la question Q3 de la fiche d'accord de la campagne S8. Il n'est pas encore fait. L'évaluation sur Getachew attend donc ces deux conditions.

- **une seule fois**, dans le conteneur `pfa07-gpu:2026-11-22`, avec `ACCORD_S10=oui python evaluer_getachew.py` ;
- avant l'exécution, une ligne est ajoutée au journal `docs/journal_consultations_test.md` et commitée ;
- le script vérifie toutes les empreintes du § 1. Il refuse de s'exécuter sans `ACCORD_S10=oui`, ou si `out/s10/getachew/resultats.json` existe déjà ;
- il a été testé **seulement sur des images et des modèles synthétiques** (`python evaluer_getachew.py --test-synthetique DIR`). Ce test vérifie la rotation EXIF, les trois refus, le recalcul des mesures à partir des prédictions écrites, l'identité entre l'image intacte de H2 et celle de l'évaluation, et l'effet de chaque perturbation. Aucune image de Getachew n'a été lue par le script.

## 10. Accord de l'encadrant

En donnant son accord, l'encadrant approuve l'ensemble de cette fiche : modèle, format, T et t, dictionnaire, prétraitement, absence d'exclusion, liste des images vues, strate, mesures rapportées et grille H2. Il autorise ainsi l'évaluation unique sur Getachew, qui sera lancée après le rejeu R4 (§ 9).

☐ Accord  ☐ Refus  ☐ Accord avec réserves : …………………………………………
