# Registre des décisions et règles de modification du protocole

**Créé le 4 décembre 2026** (recommandation 1 de l'expertise S7). Ce registre liste toutes les décisions qui engagent l'évaluation du projet : ce qui a été décidé, quand, à partir de quelles données, et qui l'a validé. Il est **tenu à jour à chaque nouvelle décision**, dans le même commit que la décision.

## 1. Règles de modification du protocole

1. **Antériorité.** Toute décision qui peut influencer un résultat (données, partition, modèle, hyperparamètre, seuil, métrique, règle de choix) est écrite et **commitée avant** l'expérience qu'elle concerne. Le commit fait foi de la date.
2. **Données vues au moment de la décision.** Chaque décision indique les jeux consultés (train, validation, test interne, Getachew). **Aucune décision ne peut s'appuyer sur le test interne** (consulté en S5–S6) **ni sur Getachew** (jamais consulté).
3. **Écart au protocole.** Un changement après coup n'est pas une correction silencieuse : il est ajouté ici et dans la section « Écarts » du protocole concerné, avec la date, le motif, ce qui avait déjà été produit, et l'effet attendu. Un écart décidé **après** avoir vu un résultat sur le test interne ou Getachew est **interdit**.
4. **Gel.** Une décision marquée « gelée » ne change plus avant la fin du projet. Les analyses de sensibilité sont descriptives et n'en modifient aucune.
5. **Validation.** Une décision qui modifie le cadrage (culture, classes, corpus, critère principal, cible matérielle) n'est valable qu'après **signature de l'encadrant**. Les autres sont validées par l'équipe et rapportées dans le livrable suivant.
6. **Traçabilité des documents signés.** Les documents signés sont identifiés par leur empreinte SHA-256 (`docs/fiche_gel_S7.md`, vérifiable par `python verifier_gel.py`). Après signature, un document n'est plus modifié : une correction prend la forme d'un **erratum daté**. Seul ce registre continue d'évoluer : chacune de ses versions est signée au jalon suivant (fiche de gel S8, S10, etc.), et les lignes déjà signées n'y sont jamais réécrites, seulement complétées.
7. **Budget d'essais.** Le nombre de variantes testées sur la validation est fixé avant les essais (règle de l'expertise S7 contre le biais de sélection répété). Toute variante essayée est consignée, y compris celles qui ne sont pas retenues.

## 2. Décisions prises

Statut : **gelée** (ne change plus), **appliquée** (en vigueur, validée par l'équipe), **à valider** (attend une signature).

| N° | Date | Décision | Données vues | Preuve | Statut |
|---|---|---|---|---|---|
| D01 | S2 (nov.) | Culture : **blé** au lieu de la tomate ; corpus Long et al. (999 images) et Getachew (405) | aucune donnée de modèle | `docs/avenant_R1_changement_culture.md` | **à valider** (signature de l'encadrant) |
| D02 | S2 | **5 classes** : saine, rouille brune, oïdium, septoriose, rouille jaune ; 3 classes communes avec Getachew | listes de fichiers | livrable S2 § 2 | gelée |
| D03 | S2 | Chaîne **TensorFlow/Keras → LiteRT**, cible **Samsung Galaxy A52** | — | livrable S2 § 5 | gelée |
| D04 | S2 | Critère principal **macro-F1** ; F1 par classe, accuracy et matrice rapportés à côté | effectifs du train | livrable S2 § 3 | gelée |
| D05 | S3 | Test externe **strict** : modèle à 5 sorties, une prédiction hors des 3 classes communes compte comme erreur ; renormalisation à 3 classes en analyse secondaire seulement | aucune | livrable S3–S4 § 3 | gelée |
| D06 | 22/11 | Getachew évalué **tel quel** : 405 images, aucun recadrage ni filtrage (fiche R5) | 10 images par classe, sans prédiction | `docs/fiche_inspection_R5.md` | **à valider** (signatures de l'équipe) |
| D07 | 22/11 | E0 : momentum BatchNorm **0,9** et mélange du train ; cause démontrée par une expérience de contrôle | validation | `docs/methodes_E0.md` § 5 | gelée |
| D08 | 22/11 | Sélection du checkpoint sur **val_loss** (patience 6) pour tous les modèles | validation | `docs/methodes_E0.md` § 4 | gelée |
| D09 | 22/11 | Partition principale **par séance photo** (même appareil, < 60 s) : `out/long2023_seances60`, 681 / 161 / 157 | métadonnées XMP, sans prédiction | `docs/decision_R4_independance.md` | **à valider** (équipe et encadrant) |
| D10 | 22/11 | **Protocole S5–S6** (E0 / E1 / E2, gel et dégel, 5 graines, choix sur la validation) commité avant tout entraînement | aucune | `docs/protocole_S5_S6.md`, commit `4419afc` | gelée |
| D11 | 22/11 | **Écart** : campagne exécutée sur **GPU** au lieu du CPU, avant tout résultat d'E1/E2 | aucune | `docs/protocole_S5_S6.md` § 8, commit `347e8cf` | gelée |
| D12 | 22/11 | Modèle principal **E1 MobileNetV3 dégelé** (validation 0,867) ; **E2 dégelé** comme référence secondaire seulement | **validation** (test calculé après le choix) | `out/s5s6/comparaison.md` | gelée |
| D13 | 29/11 | **Protocole S7** : test interne retiré de toute décision, Getachew réservé à une évaluation unique en S10 | aucune nouvelle | `docs/protocole_S7.md`, commit `b13ed2b` | gelée |
| D14 | 29/11 | La partition 60 s **ne change plus**, quels que soient les résultats de R3 | aucune | `docs/protocole_S7.md` § 2 | gelée |
| D15 | 29/11 | Règle d'adoption des ablations R7/R8 : gain de validation ≥ **0,012** (un écart-type entre graines d'E1). **Précision (expertise S7) :** c'est un **seuil pratique** fixé à l'avance, **pas un test statistique** ; il ne garantit rien sur de nouvelles parcelles | validation S5–S6 | `docs/protocole_S7.md` § 4 | appliquée |
| D16 | 29/11 | Essai R9 sur l'A52 : 10 tenseurs fixes de **validation**, 2 par classe | validation | `out/r9_android/` | gelée |
| D17 | 04/12 | Inspection R3 **exhaustive** (244 paires), **2 annotateurs anonymes** et un arbitre pour les désaccords, à l'aveugle de la partition ; critères, arbitrage et conséquences fixés avant l'annotation | aucune (images sans prédiction) | `docs/methode_R3_inspection.md`, commit `80102b3` | **remplacée par D19** (aucun verdict produit) |
| D18 | 04/12 | Les 12 « verdicts » R3 du 29/11 sont requalifiés en **propositions** (une personne, vignettes réduites) ; ils ne comptent pas comme verdicts | — | `docs/methode_R3_inspection.md` § 1 | gelée |
| D19 | 05/12 | **Écart à D17**, avant toute annotation : R3 porte sur **60 paires tirées au hasard** parmi les 244 (stratifiées par écart de temps, graine 20261205) ; 2 annotateurs anonymes jugent seuls, puis règlent leurs désaccords **par consensus**, sans arbitre ; critères et conséquences inchangés | aucune (tirage sur l'écart de temps seul) | `docs/methode_R3_inspection.md` § 2 et § 7, `out/r3/inspection/echantillon.csv` | appliquée (échantillon) ; annotateurs **remplacés par D20** |
| D20 | 06/12 | **Écart à D19** : l'équipe ne fait pas l'annotation. Jugement 1 = verdict visuel d'un **assistant IA**, déclaré comme tel ; jugement 2 = **contrôle automatique** par points-clés (SIFT + RANSAC, au moins 40 inliers et 30 %), règle fixée avant calcul ; désaccords réexaminés et justifiés. Les verdicts **ne sont pas** ceux de l'équipe : **soumis à l'appréciation de l'encadrant** | images de l'échantillon, sans partition ni prédiction | `docs/methode_R3_inspection.md` § 4 et § 8 | **à valider** (encadrant) |

## 3. Décisions à prendre avant S8 (réponses de l'encadrant aux questions Q1–Q7 du livrable S7)

Elles seront **écrites dans `docs/protocole_S8.md` et commitées avant tout essai S8**, puis ajoutées à la section 2.

| Question | Réponse de l'encadrant (expertise S7, § 5) | Décision à inscrire |
|---|---|---|
| Q1 Parcelle | garder la partition 60 s ; sensibilité jour × appareil en parallèle, sans nouveau test | analyse descriptive S8, partition inchangée |
| Q2 Bootstrap | valable pour le protocole 60 s ; IC « fragiles » si peu de groupes | tableaux descriptifs par jour × appareil |
| Q3 Budget R8 | deux lectures : coût égal et convergence bornée annoncée ; mêmes 5 graines | budgets chiffrés dans le protocole S8 |
| Q4 Calibration INT8 | 200 à 300 images **du train**, stratifiées classe / appareil / éclairage | manifeste, graine et empreintes figés avant l'export |
| Q5 Perte INT8 | au plus **0,01** de macro-F1 en validation, avec rappels par classe et parité ; INT8 seulement si gain matériel réel | seuil inscrit avant l'export |
| Q6 Latence | moteur seul **et** chaîne complète (photo → affichage) ; médiane, P95, mémoire, threads | protocole de mesure S9 |
| Q7 Fond de jean | **ne pas exclure** ; garder les 405 images ; strate « jean / gros plan » analysée à part | définition de la strate gelée avant S10 |

## 4. Historique du registre

| Date | Modification |
|---|---|
| 04/12/2026 | Création : D01 à D18, règles de modification, décisions à prendre avant S8 |
| 05/12/2026 | Ajout de D19 (écart R3 : échantillon aléatoire de 60 paires, consensus) ; D17 marquée remplacée |
| 06/12/2026 | Ajout de D20 (écart R3 : jugement par assistant IA et contrôle automatique, à valider par l'encadrant) |
