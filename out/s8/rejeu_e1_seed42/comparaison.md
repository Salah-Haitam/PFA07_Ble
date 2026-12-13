# Rejeu de l'entraînement de référence E1 dégelé, graine 42 (expertise S8, recommandation 4)

**Date : 13 décembre 2026**, de 14:16 à 14:18 UTC. Résultat d'origine : campagne S5–S6 du 22 novembre 2026 (`out/s5s6/e1_mobilenetv3/seed_42/`).

## Conditions

| | Original (22/11) | Rejeu (13/12) |
|---|---|---|
| Image Docker | `pfa07-gpu:2026-11-22` | **la même image** |
| Commande | `train_transfert.py --arch mobilenetv3 --seed 42` | identique, sortie dans `out/s8/rejeu_e1_seed42/` |
| Environnement | Python 3.11.9, TensorFlow 2.21.0, Keras 3.15.1 | identique |
| Matériel | RTX 4070 Laptop (GPU), WSL2 | identique |
| Poids ImageNet | SHA-256 `88252c55…` | même fichier (cache `.keras_cache`) |
| Code | commit de la campagne | commit `7ee73e7` (même `train_transfert.py`) |

## Résultat : identique bit à bit

| Élément comparé | Gel | Dégel |
|---|---|---|
| Poids du modèle (SHA-256 de tous les tenseurs) | **identiques** (`79ec4c24…`) | **identiques** (`6c6d1a25…`) |
| `model.weights.h5` et `config.json` dans le `.keras` | identiques | identiques |
| Époque retenue | 29 / 29 | 15 / 15 |
| Historique d'entraînement (`historique.csv`) | identique | identique |
| Prédictions de validation (logits par image) | identiques | identiques |
| Prédictions de test (logits par image) | identiques | identiques |
| Macro-F1 de validation | 0,7812 / 0,7812 | **0,8809 / 0,8809** |

Le fichier `modele.keras` lui-même diffère seulement par `metadata.json`, qui contient la date d'enregistrement (`2026-11-22@17:30:11` contre `2026-12-13@14:18:02`).

## Ce que ce rejeu montre, et ce qu'il ne montre pas

- Il montre qu'**un apprentissage complet** (gel puis dégel), et pas seulement l'agrégation des résultats, se reproduit à l'identique dans le même environnement figé. Les opérations déterministes de TensorFlow et les graines fixées suffisent.
- Il porte sur **1 entraînement sur 15**. **Mise à jour du 13/12, 14:53 UTC** : les 15 entraînements ont ensuite été rejoués (`out/s8/rejeu_s5s6/comparaison.md`) : 15 / 15 identiques bit à bit.
- Il a été fait **sur la même machine, par le même opérateur**. L'expertise demande aussi un rejeu par **un autre opérateur, sur un environnement propre** : ce n'est pas encore fait.
- Le script recalcule aussi les prédictions de test ; la consultation est consignée dans `docs/journal_consultations_test.md`. Aucun choix n'en dépend.
