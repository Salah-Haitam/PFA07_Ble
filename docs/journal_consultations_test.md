# Journal des consultations du test interne et de Getachew (R5)

Chaque ligne indique quand un jeu d'évaluation a été regardé, pourquoi, et si un choix a pu en dépendre. Ce journal est rempli **avant** chaque nouvelle consultation.

| Date | Jeu | Commit | Raison | Un choix en a-t-il dépendu ? |
|---|---|---|---|---|
| 14/11/2026 | test interne, ancienne partition (153 images) | — (livrable S3–S4) | évaluation finale d'E0 | non |
| 22/11/2026 | test interne, ancienne partition | 7eadea6 | E0 reproductible, répétition, contrôle BatchNorm | non (le contrôle BatchNorm a été décidé sur la validation) |
| 22/11/2026 | test interne, partition par séance (157 images) | 96868e3 | E0 réentraîné sur la partition par séance (R4) | non |
| 22/11/2026 | test interne, partition par séance | b2045ab | campagne S5–S6 : évaluation finale d'E0, E1, E2 après choix sur la validation | non : E1 choisi sur la validation (E2 meilleur sur le test, non retenu) |
| 29/11/2026 | test interne, partition par séance | (ce commit et suivants) | R4 : ré-analyse descriptive des prédictions S5–S6 déjà calculées (écarts par graine, bootstrap par séance) | non (aucun nouveau modèle, aucun choix) |
| 04/12/2026 | test interne et validation, partition par séance : **images seules**, sans aucune prédiction | (commit de `docs/methode_R3_inspection.md`) | R3 : inspection visuelle des 244 paires limites (même feuille ? même plante ?), à l'aveugle de la partition | non : la partition est gelée (protocole S7 § 2), aucun modèle n'est concerné |
| 06/12/2026 | validation et test interne : **images seules**, puis étiquettes de partition | (commits R3 du 06/12) | R3 (écart D20) : verdicts visuels de l'assistant IA sur 60 paires tirées au hasard, à l'aveugle de la partition ; contrôle automatique par points-clés ; la partition n'est lue qu'à la synthèse, pour compter les fuites | non : aucune prédiction, aucun modèle, partition gelée |
| 13/12/2026 | test interne, partition par séance | 7ee73e7 (rejeu) | Rejeu de l'entraînement de référence E1 dégelé, graine 42 (expertise S8, rec. 4) : le script recalcule aussi les prédictions de test, comparées octet par octet aux originales. **Ligne ajoutée juste après le rejeu**, et non avant : écart à la règle de ce journal, déclaré | non : seule l'identité avec le résultat du 22/11 est vérifiée ; aucun modèle ni choix nouveau |
| 13/12/2026 | test interne, partition par séance | 8089d4f (rejeu) | Rejeu des 15 entraînements S5–S6 (E0, E1, E2 × 5 graines ; expertise S8, rec. 4) : prédictions de test recalculées et comparées octet par octet aux originales (`out/s8/rejeu_s5s6/comparaison.md`). Ligne ajoutée après le rejeu, comme la précédente | non : vérification d'identité seulement |
| 23/12/2026 | test interne, partition par séance (D14) | (non commité à cette date) | Contrôle du code modifié (`train_transfert.py` avec les options des variantes, lancé **sans option**) : E1 dégelé graine 42 ; les prédictions de test recalculées sont comparées octet par octet aux originales (`out/s9/controle_code_defaut_v2/`). Ligne ajoutée après le contrôle, comme celles du 13/12 | non : vérification d'identité seulement |
| 23/12/2026 | test interne, partition par séance (D14) | ab62897 (clone neuf) | Rejeu d'E1 graine 42 dans un environnement neuf (clone propre, image reconstruite sans cache) : prédictions de test comparées aux originales (classes, écarts de logits, macro-F1). Ligne ajoutée après le rejeu | non : vérification de reproductibilité seulement ; la nouvelle partition D22 n'est pas concernée |
| — | **Getachew** | — | **jamais consulté** | — |
