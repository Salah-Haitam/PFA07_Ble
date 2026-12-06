# Protocole S8–S10 : analyses, ablations, robustesse, calibration, quantification et évaluation externe

**Proposé le 6 décembre 2026, avant tout essai S8.** Statut : **proposition à valider par l'équipe.** Il devient applicable quand l'équipe l'a relu et commité avec la mention « adopté » ; il est ensuite signé avec la fiche de gel S8. Aucune expérience S8 n'a été lancée à cette date. Il répond aux recommandations 3 à 11 de l'expertise S7, aux réponses Q1–Q7 de l'encadrant (registre, § 3) et aux exigences H2 et H5 du cadrage.

## 1. Statut des données

| Jeu | Usage autorisé |
|---|---|
| Train (681 images) | entraînement ; ensemble de calibration INT8 (section 8) |
| Validation (161 images) | **seul jeu permis pour un choix** (ablations, température, seuil d'abstention, acceptation INT8/FP16) |
| Test interne (157 images) | **aucun choix** ; évaluation descriptive des choix gelés, consignée dans le journal |
| Getachew (405 images) | **une seule** évaluation, en S10, après le gel de toutes les décisions (section 10) |

La partition principale `out/long2023_seances60` ne change pas (D14). Toute consultation du test interne ou de Getachew est consignée dans `docs/journal_consultations_test.md`.

## 2. Référence gelée

- Modèle principal : **E1 MobileNetV3Large dégelé**, macro-F1 de validation **0,867 ± 0,012** (5 graines).
- Conditions d'entraînement reprises sans changement du protocole S5–S6 : graines **42 à 46**, entrée 224 × 224, gel (Adam 1e-3, 30 époques au plus) puis dégel sans les BatchNorm (Adam 1e-5, 20 époques au plus), arrêt sur `val_loss` avec patience 6, conteneur `Dockerfile.gpu`.

## 3. Budget d'essais sur la validation (règle 7 du registre, recommandation 6)

Le nombre de variantes est fixé **maintenant**. Chaque variante = 5 entraînements (graines 42 à 46). Toute variante lancée est consignée, même abandonnée.

| Variante | Modification unique par rapport à la référence | Condition pour la lancer |
|---|---|---|
| **A** (R7) | pondération des classes, poids inversement proportionnels aux effectifs du train | toujours |
| **B** (R7) | augmentation enrichie : rotation ±15°, luminosité ±15 %, zoom 0,9–1,1 | toujours |
| **A+B** | les deux | seulement si A **et** B sont adoptées |
| **C** (R8) | même architecture, initialisation aléatoire (section 4) | toujours ; ne remplace jamais le modèle principal |

**Au plus 4 variantes, soit 20 entraînements.** Aucune autre variante (autre taux d'apprentissage, autre architecture, etc.) n'est essayée en S8.

**Règle d'adoption (D15, inchangée) :** une variante est adoptée si son macro-F1 moyen de validation dépasse **0,867 + 0,012 = 0,879**, et si aucun rappel par classe ne baisse de plus de **0,05** par rapport à la référence. C'est un **seuil pratique**, pas un test statistique (précision demandée par l'expertise). Si une variante est adoptée, elle devient le modèle principal pour S9 ; sinon E1 dégelé reste le modèle principal. Les résultats de test des variantes ne sont calculés qu'**après** la décision.

## 4. Contrôle sans ImageNet (R8, Q3)

MobileNetV3Large initialisé au hasard, mêmes partitions, mêmes graines, même prétraitement, deux lectures annoncées à l'avance :

1. **Budget comparable** : même nombre maximal d'images vues que E1 (50 époques au total), Adam 1e-3, arrêt sur `val_loss`, patience 6.
2. **Convergence bornée** : au plus **150 époques**, Adam 1e-3, arrêt sur `val_loss`, patience **15**.

Rapporté : macro-F1 de validation (5 graines), écart-type, heures GPU, nombre d'images vues, époque d'arrêt.

## 5. Analyses descriptives (aucun choix)

| Analyse | Recommandation | Ce qui est produit |
|---|---|---|
| Sensibilité jour × appareil | Rec. 3, Q1 | groupes (date EXIF, appareil) ; effectifs par classe et par groupe ; nombre de groupes coupés entre train et validation/test ; **aucune modification** de la partition |
| Estimand et bootstrap | Rec. 4, Q2 | estimand : écart de macro-F1 moyen sur 5 graines entre deux modèles, sur la population des séances du protocole 60 s ; bootstrap **apparié** par séance (2 000 tirages, graine 20261206), puis par groupe jour × appareil ; un IC est déclaré **fragile** si une classe compte moins de 5 groupes |
| Analyse des erreurs | Rec. 5 | planche des erreurs de **validation** ; matrice de confusion par appareil ; cartes **Grad-CAM** (dernier bloc convolutif) sur les erreurs rouille jaune / rouille brune / septoriose et les photos Nikon ; interprétation prudente |
| Conséquence de R3 | méthode R3, § 5 | macro-F1 de validation S5–S6 recalculé **sans l'image img000054** (paire P081, MP retenue par prudence) ; rapporté à côté de la valeur d'origine ; aucun choix modifié |

## 6. Robustesse aux perturbations (H2)

Évaluation du modèle principal (5 graines) sur la **validation** perturbée, chaque perturbation seule, à deux intensités fixées maintenant :

| Perturbation | Intensités |
|---|---|
| Flou gaussien | σ = 1 et 2 pixels |
| Bruit gaussien | σ = 5 et 10 (échelle 0–255) |
| Luminosité | −30 % et +30 % |
| Contraste | × 0,7 et × 1,3 |
| Compression JPEG | qualité 50 et 20 |
| Rotation | 15° et 30° |
| Recadrage central | 80 % et 60 % de la surface |

Rapporté : macro-F1 et rappels par classe pour chaque condition, et la **baisse** par rapport à l'image intacte. Analyse descriptive : elle ne sert à choisir aucun modèle. La même grille est appliquée une fois au test interne en fin de S9 (descriptif), puis à Getachew en S10.

## 7. Calibration et abstention (H5)

- **Mesures** : ECE (15 classes de confiance égales), score de Brier, diagramme de fiabilité, sur la validation puis, en descriptif, sur le test interne.
- **Calibration** : *temperature scaling*, un seul paramètre, ajusté sur la **validation** en minimisant la log-vraisemblance négative. Aucune autre méthode n'est essayée.
- **Abstention** : le modèle répond « pas sûr » si sa probabilité maximale (après calibration) est inférieure à un seuil. Le seuil est choisi sur la **validation** pour garder **au moins 90 %** des images. Rapporté : courbe risque–couverture, macro-F1 sur les images acceptées, taux d'abstention par classe.
- **Limite déclarée** : la température et le seuil étant ajustés sur la validation, les mesures de validation sont optimistes ; les valeurs de référence sont celles du test interne (descriptif) et de Getachew.

## 8. Quantification FP16 et INT8 (Rec. 8 et 10, Q4 et Q5)

- **Ensemble de calibration INT8** : **240 images du train** (48 par classe), tirées au hasard avec la graine 20261206, en équilibrant les appareils autant que possible ; manifeste des fichiers et empreintes SHA-256 **commités avant l'export**. Jamais d'image de validation ni de test.
- **Exports** : FP32 (référence), FP16, INT8 entier, pour les **5 graines** du modèle principal ; empreinte SHA-256 de chaque fichier `.tflite`.
- **Seuils d'acceptation, fixés maintenant**, sur la validation, en moyenne sur 5 graines :
  - baisse de macro-F1 par rapport à FP32 **≤ 0,01** ;
  - baisse de chaque rappel par classe **≤ 0,03** ;
  - concordance des classes prédites avec FP32 **≥ 98 %** ;
  - INT8 n'est retenu que si son **gain matériel** est réel sur l'A52 : latence médiane du moteur au moins **20 %** plus faible que FP16, ou taille au moins **40 %** plus petite.
- Ces seuils ne sont **jamais** modifiés après avoir vu Getachew.

## 9. Mesures sur le Galaxy A52 (Rec. 9 et 10, Q6)

- **Parité de bout en bout** : 10 puis 50 photos JPEG de validation avec EXIF ; comparaison Python / Android à chaque étape (décodage, orientation, redimensionnement, normalisation, sorties).
- **Latence du moteur** (FP32, FP16, INT8) et **latence de bout en bout** (ouverture de la photo → affichage du résultat) : 10 passages d'échauffement puis 100 mesures ; médiane et P95 ; 1 et 4 threads ; mémoire maximale avec son périmètre défini (processus de l'application) ; téléphone chargé à plus de 50 %, mode avion, écran allumé, 5 minutes de repos entre deux séries.

## 10. Évaluation externe Getachew (Rec. 11 et 12, Q7, D05, D06)

- **Périmètre** : les **405 images**. Seules exclusions possibles, décidées **avant** tout calcul et listées dans une fiche signée : fichier illisible, ou erreur matérielle d'étiquette évidente sans regarder de prédiction.
- **Strate « fond de jean / gros plan »** : définie avant S10 par une inspection visuelle des images **sans prédiction** ; ses effectifs sont gelés dans la fiche ; ses résultats sont rapportés **à part**, et les images restent dans le score principal.
- **Évaluation stricte** (D05) : modèle à 5 sorties ; une prédiction hors des 3 classes communes compte comme une erreur ; la renormalisation à 3 classes n'est qu'une analyse secondaire.
- **Une seule exécution**, avec le modèle, la température, le seuil d'abstention et le format (FP32, FP16 ou INT8) **gelés** avant ; aucune retouche ensuite. Rapporté : prédictions par image, matrice de confusion, F1 par classe, intervalles prudents, puis analyse des erreurs par fond, appareil, lumière et confusion entre rouilles (Rec. 13).

## 11. Écarts au protocole

*Aucun à ce stade.*
