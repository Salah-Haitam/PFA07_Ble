# Protocole S8–S10, version 3 : partition par composantes, référence réentraînée, variantes, robustesse, calibration, quantification et évaluation externe

**Version 3, rédigée le 23 décembre 2026, avant tout essai S8 et avant tout entraînement sur la nouvelle partition.** Statut : **proposition, à adopter par l'équipe et l'encadrant**. Elle répond à l'expertise S9 du 15 décembre 2026 (Q2, Q3, compléments au protocole v2, recommandations R3 et R5). Les versions 1 (`docs/protocole_S8.md`) et 2 (`docs/protocole_S8_v2.md`) sont **conservées sans modification**. Sauf mention contraire ci-dessous, les règles de la version 2 s'appliquent telles quelles.

**Périmètre.** Les mesures sur le téléphone (Galaxy A52 : parité de bout en bout, latence, mémoire, § 9 de la v2) sont **retirées du périmètre** de ce protocole par décision de l'équipe du 23/12. Elles ne sont pas exécutées, et aucune conclusion de déploiement embarqué n'est tirée.

**Conditions préalables, inchangées** (expertise S9, Q3 et § 9) : accord daté sur les documents gelés (R1) ; décision motivée sur la partition (D22, `docs/decision_D22_partition_composantes.md`) ; adoption de ce protocole. Avant ces trois conditions, seuls sont permis les contrôles de code sur données synthétiques et les contrôles d'intégrité (aucune sélection de modèle, aucune lecture du test).

## 0. Changements par rapport à la version 2

| Point (expertise S9) | Version 2 | Version 3 |
|---|---|---|
| Partition (Q2, R3) | `out/long2023_seances60` (D14, séances de 60 s) | **`out/long2023_composantes300`** (D22) : composantes du graphe « même plante possible » (même appareil, même jour, ≤ 300 s entre photos consécutives) ; aucune composante coupée (§ 1) |
| Référence et seuil (Adoption) | E1 dégelé historique, 0,867 ; seuil 0,879 | **E1 dégelé réentraîné sur la nouvelle partition**, 5 graines ; seuil **calculé par une règle fixée maintenant**, gelé avant toute variante ; aucune valeur historique transposée (§ 2) |
| Agrégation, rappels, égalités | partiellement définis | moyenne sur les 5 graines ; rappel de chaque classe ; égalités à 3 décimales (§ 3) |
| Budget de C | 50 époques mal défini en cas d'arrêt précoce | lecture « budget égal » définie précisément, checkpoint dédié (§ 4) |
| Test des variantes | prédit pendant l'entraînement | **non calculé** pendant l'entraînement (`--sans-test`) ; prédit après la décision, journalisé (§ 3) |
| Inférence | bootstrap jour × appareil | même chose, plus : groupes par classe, classes absentes, famille de comparaisons, critère confirmatoire (§ 5) |
| H2 | seuils sans statut | chaîne exacte du code ; seuils **descriptifs** (§ 6) |
| H5 | « 15 intervalles de confiance » ; T et t ajustés sur la même validation | **15 tranches de confiance** ; Brier, log-loss, température et effectifs des tranches **par graine** ; estimation **hors pli** ; rappel **avec rejets au dénominateur** (§ 7) |
| FP16 / INT8 | tolérances sur F1 et rappels | tolérances aussi sur probabilités et décisions d'abstention ; critère matériel sans téléphone (§ 8) |
| Getachew | manifeste à geler | inchangé, plus la traçabilité des 50 images déjà regardées (§ 10) |

## 1. Partition de travail (D22)

- **Graphe** `G = (V, E)` construit par `graphe_fuites.py` : les sommets sont les 999 images ; une arête relie deux images (1) du même groupe de la partition D14 (séance de 60 s, doublon ou quasi-doublon), ou (2) du même appareil, le même jour, à moins de **300 s** d'intervalle entre deux photos consécutives. Les 25 images sans appareil forment un appareil « inconnu ». Aucune prédiction n'est lue.
- **169 composantes** (taille maximale 71). Chaque composante est placée **en entier** dans une partition : `g(u) = g(v)` pour toute arête. Répartition par recherche locale à graine fixe (20261223), proportions par classe proches de 68 / 16 / 16, au moins 2 composantes par classe en validation et en test.
- **Effectifs** : train 679, validation 161, test 159. Manifestes figés par `out/long2023_composantes300/SHA256SUMS` :
  - `split_train.csv` `ed953652081b7417b25b71222949a446357b05a057bcf4685443a42e8c7396c7`
  - `split_val.csv` `6db65cf840b7dddfba395093506b26a1536c1e89382dfc43d94c1943a90dadd0`
  - `split_test.csv` `dcbf7ba72ca0474c897f0425c3570e06a84ac000d5e2a7b4b3de7e340e826f29`
- **Les 244 paires R3** (dont les 60 de la revue humaine) et les **10 témoins positifs probables** sont chacun dans une seule composante, donc du même côté de la partition (vérifié). Les 10 témoins négatifs (appareils et jours différents) ne sont pas reliés, comme prévu : 6 sont répartis entre deux partitions.
- **Statut du nouveau test** (159 images) : 16 viennent de l'ancien test interne (consulté en S5–S6), 30 de l'ancienne validation et 113 de l'ancien train ; les modèles S5–S6 ont donc déjà vu ou été choisis sur 143 de ces images, et ne doivent jamais être évalués sur ce test. Il sert à une **évaluation interne descriptive** des choix gelés. La **confirmation** des conclusions est réservée à Getachew (S10), seule cohorte indépendante.
- **Limite déclarée** : une même plante photographiée deux jours différents, ou avec deux appareils, n'est pas reliée. La partition par jour × appareil, plus prudente, est **infaisable** (3 groupes seulement pour la rouille brune, 4 pour la saine ; `out/r3/graphe/audit_graphe.md`).

| Classe | train | val | test | composantes val / test | jour × appareil val / test |
|---|---|---|---|---|---|
| brown_rust | 87 | 21 | 20 | 5 / 4 | 3 / 3 |
| healthy | 83 | 20 | 19 | 3 / 2 | 2 / 2 |
| powdery_mildew | 109 | 26 | 26 | 7 / 4 | 3 / 3 |
| septoria | 237 | 56 | 56 | 11 / 10 | 7 / 6 |
| yellow_rust | 163 | 38 | 38 | 5 / 8 | 3 / 6 |

## 2. Référence réentraînée et seuil

- **Référence** : E1 MobileNetV3Large, gel puis dégel, conditions d'entraînement S5–S6 inchangées (graines 42 à 46, 224 × 224, Adam 1e-3 puis 1e-5, patience 6 sur `val_loss`, conteneur `pfa07-gpu:2026-11-22`), lancée **sur la partition D22 avec `--sans-test`**.
- **Seuil d'adoption, règle fixée maintenant** : `seuil = moyenne des 5 macro-F1 de validation de la référence + max(écart-type entre graines, 0,010)`, arrondi à 3 décimales. Il est calculé par `comparer_variantes.py seuil` et écrit dans `out/s9/campagne/seuil.json` **avant** le lancement de la première variante ; ce fichier est commité et n'est plus modifié. (Pour mémoire, la v2 utilisait 0,867 + 0,012 = 0,879 : cette valeur n'est **pas** reprise.)
- **E0 et E2** ne sont pas réentraînés : la comparaison E0 / E1 / E2 de S5–S6 reste historique, sur la partition D14, et n'est plus mise à jour.

## 3. Variantes A, B, A+B et règle d'adoption

Définitions inchangées (v2, § 3) ; options de `train_transfert.py` : `--ponderation` (A), `--augmentation` (B), les deux (A+B). Sans option, le script refait exactement l'entraînement S5–S6 : contrôle du 23/12, E1 graine 42, poids et prédictions identiques bit à bit (`out/s9/controle_code_defaut_v2/`).

- **Agrégation** : pour chaque graine, macro-F1 et rappel de chaque classe sur les 161 images de validation ; puis **moyenne arithmétique sur les 5 graines**. Rappel de la classe k = VP_k / (VP_k + FN_k).
- **Règle** : une variante est adoptée si (1) son macro-F1 moyen, arrondi à 3 décimales, est **≥ seuil** ; (2) **aucun** rappel moyen par classe ne baisse de plus de **0,05** par rapport à la référence ; (3) ses 5 graines sont complètes. A+B n'est lancée et ne peut être adoptée que si A **et** B le sont.
- **Départage** : macro-F1 moyen le plus élevé (3 décimales) ; à égalité, la variante la plus simple (une modification avant deux) ; puis A avant B. Si aucune n'est adoptée, la référence reste le modèle retenu.
- **Test** : aucune prédiction du test n'est calculée pendant les entraînements (`--sans-test`). Après la décision (`out/s9/campagne/decision.json`, commité), **seul le modèle retenu** est prédit sur le test (`evaluer_modele.py`, chaque lecture journalisée dans `out/journal_lectures_test.csv` et `docs/journal_consultations_test.md`).
- **Aucune relance** sauf panne matérielle (une seule, même graine, consignée avec son journal). Un résultat défavorable n'est jamais remplacé par un nouvel essai.

## 4. Contrôle sans ImageNet (variante C)

- `train_transfert.py --sans-imagenet` : MobileNetV3Large `weights=None`, toutes les couches entraînables (BatchNorm comprises), une phase unique, Adam 1e-3, **au plus 150 époques**, arrêt si `val_loss` ne s'améliore pas pendant **15** époques.
- **Une seule trajectoire par graine, deux lectures** :
  1. **budget égal** (`<out>/budget_egal`) : meilleur `val_loss` parmi les époques **1 à 50**. Un checkpoint dédié (`modele_epoques_1_50.keras`) est écrit à chaque amélioration de `val_loss` pendant ces 50 époques. **Si l'arrêt anticipé survient avant l'époque 50**, la lecture porte sur toutes les époques exécutées, elle est alors identique à la lecture 2, et `arret_avant_borne = true` est rapporté ;
  2. **convergence** (`<out>/convergence`) : meilleur `val_loss` sur toute la trajectoire (au plus 150 époques).
- C est rapporté même s'il est défavorable et n'est **jamais** retenu.
- **Budget total** : référence 5 + A 5 + B 5 + A+B 5 (si lancée) + C 5 = **25 entraînements au plus** (20 trajectoires de variantes, comme prévu par l'expertise, plus les 5 de la nouvelle référence).

## 5. Inférence (descriptive)

- **Bootstrap apparié** (`comparer_variantes.py decision`) : unité primaire = **groupe jour × appareil à l'intérieur de chaque classe** ; 2 000 tirages, graine 20261206 ; le même tirage sert à la référence et à toutes les variantes. IC 95 % par percentiles de la différence de macro-F1 moyen (variante − référence).
- **Rapporté** : nombre de groupes par classe en validation, classes avec moins de 5 groupes (IC déclarés **fragiles**), graines, écart-type entre graines.
- **Famille de comparaisons** : A, B, A+B et les deux lectures de C contre la référence, soit au plus 5 comparaisons. **Critère confirmatoire unique** : la règle d'adoption du § 3. Les IC sont **descriptifs** ; aucune correction de multiplicité n'est appliquée parce qu'aucun test n'est conduit.
- Avec 26 groupes jour × appareil au total, la précision est limitée ; c'est écrit dans chaque tableau.

## 6. Robustesse (H2)

Grille de la v2 (7 perturbations × 2 intensités), appliquée par `h2_robustesse.py` au modèle retenu, 5 graines, **validation**. Précisions :
- la chaîne de l'image intacte est **celle de l'entraînement** : `tf.io.decode_image` **sans correction d'orientation EXIF** (le modèle a été entraîné ainsi), redimensionnement bilinéaire 224 × 224 ; la v2 mentionnait une orientation EXIF : c'est corrigé ici pour rester identique à l'entraînement ;
- flou gaussien par noyau séparable de rayon ⌈3σ⌉, bords par réflexion ; rotation par transformation projective bilinéaire, bords par réflexion ; bruit à graine 20261206 + rang de l'image ;
- les seuils (baisse de macro-F1 ≤ 0,05 ; aucune baisse de rappel > 0,10) sont **descriptifs** : « tolérée » ne veut pas dire « robuste sur le terrain ».

## 7. Calibration et abstention (H5)

`h5_calibration.py`, à partir des logits de validation du modèle retenu (5 graines) :
- **Température** T par graine, minimisation de la log-vraisemblance négative, recherche bornée sur [0,05 ; 10].
- **ECE** sur **15 tranches de confiance de largeur égale** ([0 ; 1/15[, …, [14/15 ; 1]), confiance = probabilité maximale. Ce ne sont **pas** des intervalles de confiance statistiques. Les **effectifs de chaque tranche** sont publiés.
- **Publiés par graine** : T, seuil d'abstention t, ECE, **Brier multiclasse**, **log-loss**, exactitude, avant et après calibration.
- **Estimation hors pli** : la validation est répartie en **5 plis par composante** (graine 20261206) ; T et t sont ajustés sur 4 plis et mesurés sur le 5e. Seules ces mesures hors pli servent à décrire la calibration en validation ; les mesures « même validation » sont signalées comme optimistes.
- **Gel** : T et t ajustés sur toute la validation sont écrits dans `calibration_gelee.json` et commités **avant** toute lecture du test pour H5 et avant Getachew ; ils sont ensuite **appliqués sans réajustement** (`h5_calibration.py appliquer`).
- **Abstention** : t = plus grande valeur qui garde au moins 90 % des images. **Couverture** c = acceptées / n et **risque** R = erreurs acceptées / acceptées, chacun avec un IC exact de Clopper-Pearson à 95 %.
- **Rappel par classe avec les rejets au dénominateur** (VP acceptés / effectif de la classe), et, séparément, le rappel conditionnel (VP acceptés / acceptés de la classe). Une couverture de 90 % ne démontre pas un faible risque.

## 8. Quantification FP16 et INT8

`quantifier.py`. Ensemble de calibration INT8 : 240 images **du train de la partition D22** (48 par classe, stratifiées par appareil, graine 20261206), manifeste **commité avant l'export**. Écarts mesurés contre le FP32 du même modèle et de la même graine, sur la validation. **Critères, tous requis** :
- baisse de macro-F1 ≤ **0,01** ; baisse de chaque rappel ≤ **0,03** ; concordance des classes ≥ **98 %** ;
- écart absolu maximal des probabilités (softmax, après la température gelée) ≤ **0,05** ;
- concordance des décisions d'abstention (seuil t gelé) ≥ **97 %**.
**Choix** : INT8 si les critères sont remplis **et** si sa taille est au moins **40 %** plus petite que FP16 (la latence sur téléphone n'étant pas mesurée, le gain de latence n'est pas un critère) ; sinon FP16 si les critères sont remplis ; sinon FP32. Taille et latence PC (4 threads) sont rapportées pour chaque format.

## 9. Mesures sur le téléphone

**Hors périmètre** (voir en tête). Rien n'est exécuté ; aucune conclusion de déploiement embarqué.

## 10. Évaluation externe Getachew

Inchangée (v2, § 10), avec ces précisions :
- les **50 images déjà regardées** le 22/11 (10 par classe, `docs/fiche_inspection_R5.md`) sont listées dans la fiche de gel S10 ; les résultats sont rapportés **avec et sans** ces 50 images ;
- la strate « fond de jean / gros plan » est définie et ses effectifs gelés **avant** toute prédiction ;
- la fiche de gel S10 fixe aussi : modèle retenu et son SHA-256, format (§ 8), température et seuil gelés (§ 7), dictionnaire des classes, exclusions ;
- **une seule exécution**, après l'accord de l'encadrant sur la fiche de gel ; toute analyse faite ensuite est déclarée exploratoire.

## 11. Ordre d'exécution

1. Commit de ce protocole, de D22 et des manifestes ; accord de l'encadrant (R1, R3).
2. Référence E1 sur D22, 5 graines, `--sans-test` ; `comparer_variantes.py seuil` ; commit de `seuil.json`.
3. A et B (10 entraînements) ; A+B seulement si A et B sont adoptées ; C (5 entraînements).
4. `comparer_variantes.py decision` ; commit de `decision.json`.
5. H5 (ajustement et gel), H2 (validation), quantification ; commit.
6. Lecture **unique** du test interne pour le modèle retenu (prédictions, H2 et H5 appliqués, descriptif) ; journal.
7. Fiche de gel S10 ; accord ; évaluation unique sur Getachew.

## 12. Écarts au protocole

*Aucun à ce stade.*
