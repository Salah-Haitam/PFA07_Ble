# Protocole S8–S10, version 2 : analyses, ablations, robustesse, calibration, quantification et évaluation externe

**Version 2, rédigée le 13 décembre 2026, avant tout essai S8.** Statut : **proposition révisée, à adopter par l'équipe et l'encadrant**. Elle remplace la version 1 (`docs/protocole_S8.md`, 6 décembre), qui est **conservée sans modification**, comme le demande l'expertise S8 (recommandation 3). Elle devient applicable quand l'équipe l'a commitée avec la mention « adopté » et que l'encadrant l'a approuvée par écrit (courriel archivé, expertise S8 § 5.3).

**Conditions préalables à tout entraînement S8** (expertise S8, § 9) : (1) gel S7 approuvé par des accords datés ; (2) revue humaine R3 terminée (`docs/methode_R3_revue_humaine.md`, D21) ; (3) ce protocole adopté.

## 0. Changements par rapport à la version 1

| Point de l'expertise S8 | Version 1 | Version 2 |
|---|---|---|
| « ECE (15 classes) » | formulation fausse | **15 intervalles de confiance** de largeur égale, définis § 7 ; à ne pas confondre avec les 5 classes |
| Référence de comparaison des variantes | implicite | **toujours E1 dégelé gelé** (empreintes § 2) ; départage déterministe (§ 3) |
| Rappel par classe | « aucun rappel ne baisse de plus de 0,05 » | même seuil, mode de calcul précisé (§ 3) |
| Unité du bootstrap | séance, puis groupe | **groupe jour × appareil en unité primaire**, séance en secondaire ; imbrication documentée (§ 5) |
| Budget de C | deux lectures, budget ambigu | **une seule trajectoire par graine**, deux lectures ; 20 entraînements au total (§ 4) |
| Règles d'arrêt | partielles | écrites pour chaque variante et pour la campagne (§ 3, § 4) |
| Perturbations H2 | amplitudes seules | ordre, interpolation, graines, seuils d'acceptation (§ 6) |
| Calibration H5 | méthode résumée | ajustement, ECE, Brier, abstention, risque par classe (§ 7) |
| FP16 | pas de règle | règle explicite ; FP32 gardé si rien ne passe (§ 8) |
| Parité A52 | 10 décisions | tenseurs, probabilités, classes, tolérances, sessions répétées (§ 9) |
| Getachew | « jamais consulté » | accès antérieurs déclarés exactement ; manifeste et correspondances gelés (§ 10) |

## 1. Statut des données

| Jeu | Usage autorisé |
|---|---|
| Train (681 images) | entraînement ; ensemble de calibration INT8 (§ 8) |
| Validation (161 images) | **seul jeu permis pour un choix** (ablations, température, seuil d'abstention, acceptation FP16/INT8) |
| Test interne (157 images) | **aucun choix** ; évaluation descriptive des choix gelés, consignée dans `docs/journal_consultations_test.md` |
| Getachew (405 images) | **une seule** évaluation, en S10, après le gel de toutes les décisions (§ 10) |

La partition principale `out/long2023_seances60` ne change pas (D14).

## 2. Référence gelée

- **Modèle de référence : E1 MobileNetV3Large dégelé**, macro-F1 de validation **0,867 ± 0,012** (5 graines). Sans `img000054` : 0,866 ± 0,012 (`out/s8/sans_img000054.md`, analyse descriptive).
- **Prédictions de validation de référence**, figées par leur SHA-256 :

| Graine | `out/s5s6/e1_mobilenetv3/seed_<g>/degel/predictions_val.csv` |
|---|---|
| 42 | `4e8fb8271ad0920f632cef2d3a574de4b742bced7ca371fbbe2b94aefc96abbd` |
| 43 | `50bddae5f6441f41f507d45cb2976be8357f4f7d9a90bad701943fbef1b6e510` |
| 44 | `7ed55621df62ebbb1491d59bf06e2852466803091fc8a510bee59a14ed3bb816` |
| 45 | `a54beaaad6bec093210f901178c88d68525e42bc0fccc2fd31618f76330c63f9` |
| 46 | `725ff4791c96bf4fe2b10e95fe7922eb2d182240239172fce7f25ff710ac000e` |

- **Conditions d'entraînement** (protocole S5–S6, inchangées) : graines **42 à 46**, entrée 224 × 224, gel (Adam 1e-3, 30 époques au plus) puis dégel sans les BatchNorm (Adam 1e-5, 20 époques au plus), arrêt sur `val_loss` avec patience 6 et restauration du meilleur checkpoint, conteneur `Dockerfile.gpu`.

## 3. Variantes A, B, A+B et règle d'adoption

| Variante | Modification unique par rapport à la référence | Condition pour la lancer |
|---|---|---|
| **A** (R7) | pondération des classes, poids = N_train / (5 × N_classe) | toujours |
| **B** (R7) | augmentation enrichie : rotation ±15°, luminosité ±15 %, zoom 0,9–1,1 (en plus du retournement existant) | toujours |
| **A+B** | les deux | seulement si A **et** B sont adoptées |

**Arrêt** : mêmes règles que la référence (§ 2). Un entraînement interrompu par une panne est relancé **une fois** avec la même graine ; la panne est consignée. Aucune autre relance.

**Calcul des mesures** (identique pour la référence et les variantes) : pour chaque graine, macro-F1 et rappel par classe sur les 161 images de validation ; rappel de la classe k = VP_k / (VP_k + FN_k) ; puis moyenne sur les 5 graines.

**Règle d'adoption** : une variante est adoptée si, **par rapport à E1 dégelé (référence fixe, jamais par rapport à une autre variante)** :
1. son macro-F1 moyen dépasse **0,867 + 0,012 = 0,879** (seuil **pratique**, pas un test statistique) ;
2. **aucun** rappel moyen par classe ne baisse de plus de **0,05**.

**Départage, déterministe** : parmi les variantes adoptées, on retient celle qui a le **macro-F1 moyen le plus élevé** (arrondi à 3 décimales). En cas d'égalité, la **plus simple** (une seule modification avant deux), puis l'ordre **A, puis B**. Si aucune n'est adoptée, E1 dégelé reste le modèle principal. Les résultats de test des variantes ne sont calculés qu'**après** la décision.

**Incertitude rapportée** (descriptive, ne change pas la règle) : différence appariée de macro-F1 variante − référence, par graine et en moyenne, avec IC 95 % par bootstrap (§ 5).

## 4. Contrôle sans ImageNet (variante C, R8)

- **Modèle** : MobileNetV3Large, même tête (GAP, Dropout 0,3, Dense 5), `weights=None` (initialisation aléatoire par défaut de Keras), même prétraitement intégré, **toutes les couches entraînables dès le début**, BatchNorm comprises (pas d'étape de gel : il n'y a rien à préserver).
- **Une seule trajectoire par graine** (42 à 46) : Adam 1e-3, **150 époques au plus**, arrêt si `val_loss` ne s'améliore pas pendant **15** époques. Le checkpoint est sauvegardé à chaque amélioration de `val_loss`.
- **Deux lectures sur la même trajectoire**, annoncées maintenant :
  1. **Budget égal** : meilleur checkpoint (`val_loss`) parmi les époques **1 à 50**, soit autant d'époques au plus que E1 (30 + 20) ;
  2. **Convergence bornée** : meilleur checkpoint sur toute la trajectoire.
  Si l'arrêt survient avant l'époque 50, les deux lectures sont identiques ; c'est rapporté.
- **Budget total de S8 : A, B, A+B, C = 4 variantes × 5 graines = 20 entraînements au plus**, plus les éventuelles relances après panne (consignées). A+B n'est lancé que si A et B sont adoptées ; sinon 15 entraînements.
- **Coût rapporté** pour chaque entraînement : époques, pas d'optimisation, images vues, durée GPU, époque du meilleur checkpoint.
- **C est rapporté même s'il est défavorable.** Son rôle est d'estimer l'effet du pré-entraînement, pas de choisir un modèle : C ne remplace jamais le modèle principal.

## 5. Analyses descriptives (aucun choix)

| Analyse | Ce qui est produit |
|---|---|
| Sensibilité jour × appareil | 26 groupes (jour EXIF, appareil) ; chaque séance appartient à un seul groupe (imbrication vérifiée le 13/12) ; 25 groupes sont coupés entre partitions. Effectifs par classe et par groupe, **cellules vides indiquées**. Aucune modification de la partition |
| Comparaisons appariées | différence de macro-F1 entre deux modèles, **sur les mêmes images**, par graine et en moyenne. Bootstrap **apparié** (2 000 tirages, graine 20261206) : **unité primaire = groupe jour × appareil**, unité secondaire = séance. À chaque tirage, les unités sont rééchantillonnées dans chaque classe, et les prédictions des 5 graines sont prises sur les mêmes images. Les 5 graines **ne sont pas** des échantillons indépendants. Un IC est déclaré **fragile** si une classe compte moins de 5 groupes en validation (actuellement : saine 3, rouille brune 3) |
| Analyse des erreurs | planche des erreurs de validation ; matrice de confusion par appareil ; Grad-CAM (dernier bloc convolutif) sur les confusions rouilles / septoriose et les photos Nikon. **Grad-CAM est une aide qualitative, pas une preuve** que le modèle utilise les symptômes plutôt que le fond |
| Conséquences de R3 | scores de validation sans `img000054` : **fait** (`out/s8/sans_img000054.md`) ; même calcul pour toute nouvelle paire MF/MP issue de la revue humaine D21 |

## 6. Robustesse aux perturbations (H2)

Modèle principal, 5 graines, **validation**. 7 perturbations × 2 intensités = **14 conditions altérées**, plus la référence intacte.

**Chaîne de traitement, fixée** : décodage, orientation EXIF, puis
- **recadrage central** : appliqué **avant** le redimensionnement (on garde 80 % ou 60 % de la surface, centré, même rapport d'aspect), puis redimensionnement à 224 × 224 ;
- **toutes les autres** : appliquées **après** le redimensionnement standard à 224 × 224 (bilinéaire, comme à l'entraînement), sur l'image RGB 0–255, puis arrondi et écrêtage à [0, 255].

| Perturbation | Intensités | Détail |
|---|---|---|
| Flou gaussien | σ = 1 et 2 px | noyau de rayon ⌈3σ⌉ |
| Bruit gaussien | σ = 5 et 10 | graine 20261206 + rang de l'image |
| Luminosité | × 0,7 et × 1,3 | multiplication de tous les pixels |
| Contraste | × 0,7 et × 1,3 | (x − moyenne de l'image en niveaux de gris) × k + moyenne |
| Compression JPEG | qualité 50 et 20 | Pillow, sous-échantillonnage 4:2:0, puis décodage |
| Rotation | 15° et 30° | bilinéaire, bords remplis par réflexion |
| Recadrage central | 80 % et 60 % de la surface | voir ci-dessus |

**Rapporté** : macro-F1 et rappels par classe pour chaque condition, et leur **baisse** par rapport à l'image intacte (moyenne sur 5 graines).

**Seuils pratiques, fixés avant les mesures** : une condition est dite **tolérée** si la baisse de macro-F1 est ≤ **0,05** et si aucun rappel par classe ne baisse de plus de **0,10** ; sinon elle est dite **sensible**. Ces seuils servent à décrire, pas à choisir un modèle. La même grille est appliquée une fois au test interne en fin de S9 (descriptif), puis à Getachew en S10.

## 7. Calibration et abstention (H5)

- **Température** : un seul paramètre T > 0, ajusté **pour chaque graine** sur la **validation** en minimisant la log-vraisemblance négative des probabilités softmax(logits / T), par recherche bornée sur [0,05 ; 10]. Aucune autre méthode n'est essayée.
- **ECE** : confiance = probabilité maximale. **15 intervalles de confiance de largeur égale** : [0 ; 1/15[, [1/15 ; 2/15[, …, [14/15 ; 1]. ECE = Σ_b (n_b / n) · |exactitude_b − confiance moyenne_b| ; les intervalles vides ne comptent pas. Ces 15 intervalles n'ont **rien à voir** avec les 5 classes du modèle.
- **Brier multiclasse** : moyenne sur les images de Σ_k (p_k − y_k)², où y est le vecteur indicateur de la vraie classe (valeur entre 0 et 2).
- **Abstention** : le modèle répond « pas sûr » si sa probabilité maximale calibrée est inférieure à un seuil t. t = plus grande valeur qui garde **au moins 90 %** des images de validation (moyenne sur les graines). **Rapporté** : couverture, **risque** (taux d'erreur) parmi les images gardées, courbe risque–couverture, et **couverture et rappel par classe**.
- **Séparation ajustement / évaluation** : T et t sont ajustés sur la validation ; les mesures de validation sont donc optimistes et seulement indicatives. L'**évaluation indépendante** de la calibration est celle du test interne (descriptive) et de Getachew. T et t sont **gelés avant** la lecture du test interne pour H5 et avant Getachew.

## 8. Quantification FP16 et INT8

- **Ensemble de calibration INT8** : **240 images du train**, 48 par classe ; dans chaque classe, tirage stratifié par appareil, proportionnel aux effectifs du train ; graine 20261206 ; ordre = ordre croissant des identifiants ; même prétraitement que l'inférence (entrée 0–255, 224 × 224). Manifeste (identifiant, classe, appareil, SHA-256) **commité avant l'export**. Jamais d'image de validation ni de test.
- **Exports** : FP32 (référence), FP16, INT8 entier, pour les **5 graines** du modèle principal ; SHA-256 de chaque `.tflite`.
- **Écarts toujours mesurés par rapport au FP32 du même modèle et de la même graine, sur les mêmes 161 images de validation**, puis moyennés sur les 5 graines.
- **Critères de précision** : baisse de macro-F1 ≤ **0,01** ; baisse de chaque rappel par classe ≤ **0,03** ; concordance des classes prédites ≥ **98 %**.
- **Choix du format, dans cet ordre** :
  1. **INT8** s'il remplit les critères de précision **et** si son gain matériel sur l'A52 est réel : latence médiane du moteur au moins **20 %** plus faible que FP16, **ou** taille au moins **40 %** plus petite que FP16 ;
  2. sinon **FP16** s'il remplit les critères de précision ;
  3. sinon **FP32**.
- Ces seuils ne sont **jamais** modifiés après avoir vu le test interne ou Getachew.

## 9. Mesures sur le Galaxy A52

- **Parité de bout en bout** : lot fixe de **50 images JPEG de validation, 10 par classe** (graine 20261206), manifeste commité avant la mesure. Pour chaque image, comparaison Python / téléphone :
  - **tenseur d'entrée** (après décodage, orientation, redimensionnement, ordre RGB) : écart absolu maximal ≤ **2** niveaux sur 255 (différences connues entre décodeurs JPEG) ;
  - **probabilités de sortie** : écart absolu maximal ≤ **1e-3** pour FP32 et FP16 ; pour INT8, comparaison au INT8 exécuté en Python ;
  - **classes prédites** : **100 %** identiques pour FP32 ; pour FP16 et INT8, critères du § 8 ;
  - résultat **par classe**, pas seulement global.
- **Latence** : 10 passages d'échauffement puis 100 mesures ; **médiane et P95** ; 1 et 4 threads ; délégué CPU (XNNPACK) déclaré ; **3 sessions** séparées de 5 minutes de repos. Rapporté avec chaque session : modèle et format, threads, délégué, mémoire maximale du processus, température de la batterie au début et à la fin (état thermique), charge > 50 %, mode avion, écran allumé.
- **Moteur seul** (`benchmark_model`) et **chaîne complète** (photo → affichage) mesurés **séparément**. La chaîne complète suppose une application de démonstration Android, qui n'existe pas encore : si elle n'est pas prête en S9, seule la mesure du moteur est rapportée, et c'est déclaré.

## 10. Évaluation externe Getachew

**Accès antérieurs, déclarés exactement** (réponse à l'expertise S8, § 5.4). Getachew n'a **jamais** été passé dans un modèle : aucune prédiction, aucun score. Il a été **regardé** une fois, le 22/11 (D06, `docs/fiche_inspection_R5.md`) : 10 images par classe, sans aucune prédiction, pour décider de l'évaluer tel quel. C'est de là que vient la connaissance de la strate « fond de jean / gros plan ». Les listes de fichiers et les étiquettes ont aussi été lues pour compter les images (D01, D02).

**À geler avant S10**, dans une fiche signée :
- **manifeste** des 405 images (chemin, SHA-256, étiquette d'origine) ;
- **dictionnaire des classes** : correspondance entre les étiquettes de Getachew et nos 5 classes ; images hors de nos classes = **hors périmètre**, comptées et listées, rapportées à part ;
- **empreinte** du modèle choisi (format, température, seuil d'abstention) ;
- **strate « fond de jean / gros plan »** : définie par inspection visuelle **sans prédiction**, effectifs gelés ;
- seules exclusions possibles, décidées avant tout calcul : fichier illisible, ou erreur d'étiquette évidente constatée sans regarder de prédiction.

**Une seule exécution.** Évaluation stricte (D05) : modèle à 5 sorties ; une prédiction hors des 3 classes communes compte comme erreur. Rapporté : effectifs par classe et par strate, prédictions par image, matrice de confusion, F1 par classe, intervalles prudents, scores globaux **et** par strate, **sans exclusion après prédiction**. Les résultats défavorables sont publiés. **Aucune retouche du modèle** après avoir vu les résultats.

## 11. Écarts au protocole

*Aucun à ce stade.* Tout écart sera ajouté ici et au registre des décisions, avec la date, le motif, ce qui avait déjà été produit et l'effet attendu.
