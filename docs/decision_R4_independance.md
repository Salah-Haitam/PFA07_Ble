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

**Lecture.** Au seuil de 60 s, **46 % des images de validation et de test ont été prises moins d'une minute avant ou après une image d'entraînement, avec le même appareil.** Cela ne prouve pas qu'il s'agit de la même plante, mais le risque de fuite est **réel et quantifié**. La mesure empirique est en section 6 : **le score d'E0 ne diminue pas** après regroupement par séance, ce qui **ne permet pas** de conclure à l'absence d'effet de contamination.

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
3. **Pour comparer E0, E1 et E2 (H1) équitablement, tous les modèles doivent être entraînés sur la même partition.** L'équipe propose d'entraîner E1 et E2 sur la partition par séance. **E0 a déjà été réentraîné sur cette partition** (`out/e0_seances60`, section 6) et constitue la référence de comparaison correspondante.
4. **Le seuil de 60 s est un compromis.** À 5 s, il ne capte que les rafales. Au-delà de 300 s, les séances deviennent des journées entières (jusqu'à 71 images) et la stratification devient difficile. Le tableau de sensibilité ci-dessus sera joint au rapport.
5. **Biais d'appareil :** il faut rapporter les performances **par appareil** (fait, section 7) et le citer comme limite.
6. **La limite reste écrite dans le rapport :** une séance n'est pas une plante. Même regroupées par séance, deux photos d'une même plante prises à plus d'une minute d'intervalle peuvent encore se trouver dans deux partitions.

## 6. Mesure empirique : E0 réentraîné sur la partition par séance

Même code, même graine (42), même environnement Docker (commit `96868e3`). Seule la partition change. Sorties dans `out/e0_seances60/`.

| E0 | Effectifs train / val / test | Époque retenue | Macro-F1 val | Macro-F1 test | Accuracy test | R6 strict |
|---|---|---|---|---|---|---|
| Partition E0 (séances coupées) | 693 / 153 / 153 | 4 / 10 | 0,449 | 0,484 | 0,536 | 0,573 |
| **Partition par séance (60 s)** | 681 / 161 / 157 | 5 / 11 | **0,576** | **0,567** | 0,611 | 0,592 |

F1 de test par classe (BR, H, PM, S, YR) : partition E0 : 0,54 ; 0,27 ; 0,33 ; 0,72 ; 0,56. Partition par séance : 0,59 ; 0,37 ; 0,59 ; 0,75 ; 0,54.

**Lecture :**
- **Le score ne diminue pas dans cette expérience** : sans aucune séance coupée, il est même plus élevé (+0,08 en macro-F1 de test). Mais les images d'entraînement, de validation et de test ont changé en même temps : cela **ne démontre pas** que les séances coupées n'avantageaient pas le premier modèle (correction demandée par l'expertise S5–S6, § 3.2).
- **On ne peut pas pour autant conclure que la partition par séance « rend le modèle meilleur ».** Les deux tests ne contiennent pas les mêmes images (comparaison non appariée), il n'y a qu'**un seul entraînement par partition**, et la variabilité d'un entraînement à l'autre est du même ordre (0,06 en validation entre deux recettes E0 proches). L'écart observé est compatible avec le hasard du tirage des partitions.
- Un E0 de ce niveau (macro-F1 autour de 0,5) exploite peut-être trop peu les détails d'une plante pour profiter d'une « sœur » dans le train. L'effet de fuite pourrait devenir visible avec des modèles plus puissants (E1, E2), ce qui justifie de garder la partition par séance.

**Conséquence pour la décision :** la partition par séance reste **recommandée par prudence méthodologique**, puisqu'elle supprime un risque mesuré sans coûter de données. Ce n'est pas une correction d'un biais démontré. Pour trancher, il faudrait plusieurs graines par partition (par exemple 5), puis comparer les moyennes et les écarts.

## 7. Performances par appareil photo (biais d'appareil)

**Script :** `analyse_par_appareil.py` (sorties `out/r4/par_appareil.json` et `.csv`). Il utilise les prédictions par image de **validation et de test réunies** (images jamais vues à l'entraînement), auxquelles il associe l'appareil lu dans les métadonnées. Aucun réentraînement.

### Exactitude par classe et par appareil (E0, partition E0, 306 images)

| Classe | Appareil | n | Exactitude |
|---|---|---|---|
| septoria | **Nikon D3200** | 65 | **0,86** |
| septoria | iPhone 7 | 33 | 0,30 |
| septoria | iPhone 6 | 8 | 0,38 |
| yellow_rust | **Nikon D3200** | 27 | **0,70** |
| yellow_rust | iPhone 7 | 40 | 0,23 |
| brown_rust | Motorola moto g(6) | 15 | 0,80 |
| brown_rust | iPhone 7 | 25 | 0,72 |
| powdery_mildew | Motorola moto g(6) play | 8 | 0,88 |
| powdery_mildew | iPhone 7 | 29 | 0,21 |
| healthy | iPhone 7 | 38 | 0,32 |

### Tests ciblés : Nikon contre autres appareils, à classe vraie fixée (test exact de Fisher, bilatéral)

| Comparaison | Partition E0 | p | Partition par séance | p |
|---|---|---|---|---|
| Exactitude, rouille jaune | Nikon 19/27 contre autres 11/45 | **0,0002** | Nikon 18/26 contre autres 12/46 | **0,0005** |
| Rouilles jaunes **prédites septoriose** | Nikon **7/27** contre autres **1/45** | **0,004** | Nikon 8/26 contre autres 6/46 | 0,12 |
| Exactitude, septoriose | Nikon 56/65 contre autres 13/41 | **< 0,0001** | Nikon 57/60 contre autres 30/46 | **0,0001** |

### Lecture

1. **La performance dépend fortement de l'appareil**, et cet écart est statistiquement net sur les deux partitions. Pour une même maladie, le modèle reconnaît bien mieux les photos du Nikon D3200 que celles de l'iPhone 7. En moyenne, les photos iPhone 7 sont mal classées dans presque toutes les classes.
2. **Signal compatible avec un raccourci « Nikon → septoriose ».** Sur la partition E0, 26 % des rouilles jaunes prises au Nikon sont prédites septoriose, contre 2 % pour les autres appareils (p = 0,004). Le Nikon n'apparaît que dans ces deux classes, et 70 % de ses images sont des septorioses. Sur la partition par séance, la tendance existe toujours (31 % contre 13 %) mais n'est plus significative (p = 0,12).
3. **Ce n'est pas une preuve que le modèle « regarde l'appareil ».** L'appareil est **confondu** avec d'autres facteurs : le lieu, la date, le stade de la maladie, le cadrage, la distance et la qualité optique. Les photos Nikon sont peut-être simplement plus nettes, ou montrent des symptômes plus marqués. Ces données ne permettent pas de séparer ces causes.
4. **Conséquences pratiques :**
   - le macro-F1 global masque des écarts importants : il faut rapporter les scores **par appareil** à côté des scores globaux pour E1 et E2 ;
   - pour séparer l'appareil de la maladie, on peut tester la robustesse (H2) avec des perturbations de netteté, de couleur et de compression, regarder les cartes Grad-CAM sur les erreurs Nikon, ou faire un test croisé où l'on entraîne sans les images d'un appareil et l'on évalue sur cet appareil ;
   - le test externe sur Getachew (appareil Canon, absent de Long) mesurera directement la généralisation à un appareil inconnu.

## 8. Validation

| | Nom | Date | Décision (acceptée / modifiée) |
|---|---|---|---|
| Équipe | | | |
| Encadrant | | | |
