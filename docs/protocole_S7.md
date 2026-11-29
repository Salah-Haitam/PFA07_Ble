# Protocole S7 : règles de décision après consultation du test (R5 de l'expertise S5–S6)

**Rédigé et commité le 29 novembre 2026, avant toute analyse de S7.** Le commit qui contient ce fichier fait foi.

## 1. Statut des données d'évaluation

| Jeu | Statut au 29/11/2026 | Usage autorisé à partir de maintenant |
|---|---|---|
| Validation (161 images, partition par séance) | utilisée pour tous les choix S5–S6 | **seul jeu permis pour tout nouveau choix** |
| Test interne (157 images, partition par séance) | **consulté** (campagne S5–S6, voir le journal) | **aucun choix** ; seulement des **ré-analyses descriptives** de résultats déjà figés (par exemple les intervalles de confiance de R4) et l'évaluation finale des choix gelés |
| Getachew (405 images) | **jamais consulté** | **évaluation externe finale unique (S10)**, après le gel de toutes les décisions |

Toute consultation du test interne ou de Getachew est consignée dans `docs/journal_consultations_test.md` (date, commit, raison, ce qui a été regardé).

## 2. Modèle de référence gelé

- Modèle principal : **E1 MobileNetV3Large dégelé** (choisi sur la validation, protocole S5–S6).
- Modèle secondaire, pour la discussion coût–qualité seulement : **E2 EfficientNet-B0 dégelé**. Il ne remplacera pas E1 a posteriori.
- Partition principale : **`out/long2023_seances60`**. Elle **ne change plus**, quels que soient les résultats des analyses de sensibilité de R3.

## 3. Analyses S7 (descriptives, sans aucun choix de modèle)

| Analyse | Recommandation | Ce qui est produit | Ce qui est interdit |
|---|---|---|---|
| Sensibilité du seuil de séance (30, 60, 120, 300 s) | R3 | combien d'images de validation et de test seraient exposées à chaque seuil ; paires d'images proches de part et d'autre de la frontière ; planche à inspecter | changer la partition principale ou le test |
| Incertitude de l'écart avec E0 | R4 | les 5 écarts par graine ; IC par bootstrap **par séance**, comparé au bootstrap par image | présenter l'IC comme une garantie pour de nouvelles plantes |
| Premier essai Android (FP32, 10 images fixes) | R9 | tenseurs d'entrée, logits, classes et temps, comparés à Python | utiliser des images de test pour régler quoi que ce soit |

## 4. Expériences S7–S8 qui feront des choix : sur la validation uniquement

1. **Ablation A (R7)** : E1 dégelé + pondération des classes (poids inverses des effectifs du train) ; une seule modification.
2. **Ablation B (R7)** : E1 dégelé + augmentation enrichie (rotation ±15°, luminosité ±15 %, zoom 0,9–1,1) ; une seule modification.
3. **Contrôle C (R8, facultatif)** : MobileNetV3Large initialisé au hasard, même protocole ; il ne remplace jamais le modèle principal.

**Règle de décision, fixée maintenant :** une modification n'est adoptée que si le macro-F1 moyen de **validation** sur 5 graines dépasse celui d'E1 dégelé (0,867) d'au moins un écart-type entre graines de la référence (0,012). Les résultats de test de ces expériences ne seront calculés qu'**après** la décision, puis rapportés sans modifier celle-ci.

## 5. Écarts au protocole

*Aucun à ce stade.*
