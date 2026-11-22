# R4 : indépendance des plantes dans le corpus Long

**Date :** 22 novembre 2026. **Statut :** analyse faite ; **décision à valider par l'équipe et l'encadrant**.
**Scripts :** `analyse_independance.py` (mesure) et `audit_split.py --session-gap 60` (partition alternative).
**Sorties :** `out/r4/` (r4_resume.json, r4_seuils.csv, seances_long2023.csv) et `out/long2023_seances60/`.

## 1. Question

Les 998 groupes de l'audit (doublons exacts et quasi-doublons) ne prouvent pas que les images de train, de validation et de test viennent de **plantes différentes**. Si une même plante est photographiée plusieurs fois et que ses photos se retrouvent dans des partitions différentes, les scores de test sont trop optimistes.

## 2. Recherche d'un identifiant

- **Noms de fichiers :** ils ne contiennent que la classe et un numéro (`Septoria1011.png`). **Aucun identifiant de plante.** 66 numéros reviennent dans plusieurs classes, donc la numérotation n'est pas une clé globale.
- **Métadonnées :** chaque image conserve un bloc XMP avec **l'appareil photo** et **l'heure de prise de vue à la fraction de seconde** (`xmp:CreateDate`). Les 999 images ont une date exploitable.

À défaut d'un identifiant de plante, on reconstitue donc des **séances photo** : des images prises par le même appareil à moins de *N* secondes de l'image précédente. Deux images d'une même séance peuvent montrer la même plante, ou au minimum la même parcelle, le même jour, sous la même lumière.

## 3. Résultats sur la partition E0 publiée (graine 42)

| Seuil *N* | Séances | Séances de ≥ 2 images | Séances coupées entre partitions | Images val + test ayant une « sœur » dans le train |
|---|---|---|---|---|
| 5 s | 968 | 31 | 11 | 11 / 306 (4 %) |
| 30 s | 817 | 128 | 68 | 75 / 306 (25 %) |
| **60 s** | **655** | **190** | **109** | **141 / 306 (46 %)** |
| 300 s | 169 | 119 | 88 | 284 / 306 (93 %) |
| 1 800 s | 48 | 47 | 45 | 303 / 306 (99 %) |

**Lecture.** Au seuil de 60 s, **46 % des images de validation et de test ont été prises moins d'une minute avant ou après une image d'entraînement, avec le même appareil.** Cela ne prouve pas qu'il s'agit de la même plante, mais le risque de fuite est **réel et quantifié**. Les scores publiés de E0 (macro-F1 test 0,482) sont donc probablement **optimistes**.

## 4. Second constat : un biais lié à l'appareil photo

| Classe | Appareils (nombre d'images) |
|---|---|
| brown_rust | iPhone 7 (87), Motorola moto g(6) (41) |
| healthy | iPhone 7 (116), Samsung SM-G920F (6) |
| powdery_mildew | iPhone 7 (77), Motorola moto g(6) play (30), Samsung SM-G920F (29), inconnu (25, fichiers JPEG) |
| septoria | **Nikon D3200 (204)**, iPhone 7 (126), iPhone 6 (19) |
| yellow_rust | iPhone 7 (131), **Nikon D3200 (89)**, iPhone SE (9), Samsung SM-G950F (8), Samsung SM-G800F (2) |

Le Nikon D3200 n'apparaît **que** dans les classes septoriose et rouille jaune, le Motorola moto g(6) **que** dans la rouille brune, etc. Un modèle peut donc apprendre à reconnaître **l'appareil** (couleurs, netteté, format 709×471 contre 709×945) plutôt que la maladie. C'est une explication possible, **non démontrée**, de la sur-prédiction de la septoriose relevée par l'expertise.

## 5. Décision proposée

1. **E0 publié reste la référence historique**, sur la partition d'origine. Il n'est pas recalculé, puisque son test a déjà été consulté.
2. **Une partition regroupée par séance (seuil 60 s)** est produite dans `out/long2023_seances60/`. Aucune séance n'y est coupée (contrôle indépendant : 0 séance coupée, 0 fuite), et les 999 images sont conservées. Effectifs train / val / test : 681 / 161 / 157.
3. **Pour comparer E0, E1 et E2 (H1) équitablement, tous les modèles doivent être entraînés sur la même partition.** L'équipe propose de **réentraîner E0 sur la partition par séance**, puis d'y entraîner E1 et E2. L'écart entre E0 publié et E0 par séance mesurera l'optimisme dû aux séances coupées.
4. **Le seuil de 60 s est un compromis.** À 5 s, il ne capte que les rafales. Au-delà de 300 s, les séances deviennent des journées entières (jusqu'à 71 images) et la stratification devient difficile. Le tableau de sensibilité ci-dessus sera joint au rapport.
5. **Biais d'appareil :** il faut rapporter les performances **par appareil** dès que les prédictions par image sont disponibles (`predictions_*.csv`), et le citer comme limite.
6. **La limite reste écrite dans le rapport :** une séance n'est pas une plante. Même regroupées par séance, deux photos d'une même plante prises à plus d'une minute d'intervalle peuvent encore se trouver dans deux partitions.

## 6. Validation

| | Nom | Date | Décision (acceptée / modifiée) |
|---|---|---|---|
| Équipe | | | |
| Encadrant | | | |
