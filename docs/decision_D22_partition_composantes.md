# Décision D22 : partition par composantes du graphe « même plante possible » (écart à D14)

**Rédigée le 23 décembre 2026**, en réponse à l'expertise S9 (Q2 et recommandation R3 : « auditer les composantes de fuite et statuer sur D14 »). **Statut : proposée, à valider par l'équipe et par l'encadrant.** Tant qu'elle n'est pas validée, aucun entraînement n'est lancé sur la nouvelle partition (protocole S8 v3, en tête).

## 1. Pourquoi rouvrir D14

D14 (29/11) gelait la partition par séances de 60 s « quels que soient les résultats de R3 ». L'expertise S9 demande de la rouvrir : l'objectif est d'évaluer des **plantes** indépendantes, pas seulement des fichiers séparés, et une seule contamination peut déjà compromettre une affirmation d'indépendance stricte. Cet écart est demandé par l'encadrant ; il est déclaré ici et dans la suite du registre, `docs/registre_decisions_suite.md` (règle 3 du registre ; le registre lui-même reste gelé dans sa version du 06/12).

Les lectures R3 ne permettent pas de conclure : la grille du lecteur 1 signale 31 paires sur 60 comme même plante (MF ou MP), celle du lecteur 2 en signale 58 sur 60, et l'inspection D20 une seule. La revue n'est pas close (pas de lecteur qualifié indépendant, pas d'arbitrage). **D22 ne dépend pas de l'issue de cette revue** : elle regroupe par précaution toutes les images qui pourraient être la même plante, ce que l'expertise autorise (« retenues conservativement par un protocole explicite », « les cas incertains peuvent être regroupés par précaution »).

## 2. Données consultées

Uniquement les métadonnées des images (appareil, date et heure de prise de vue, `out/r4/seances_long2023.csv`) et les groupes de la partition D14 (`out/long2023_seances60/metadata.csv`). **Aucune prédiction, aucun score**, ni de validation, ni du test interne, ni de Getachew.

## 3. Audit du graphe (`python graphe_fuites.py audit`, `out/r3/graphe/audit_graphe.md`)

Arête entre deux photos consécutives du même appareil, le même jour, si leur écart est au plus le seuil ; plus les groupes existants de D14.

| Seuil | Composantes | Coupées par D14 | Images val/test reliées à une autre partition | Composantes de la classe la plus pauvre | Partition possible |
|---|---|---|---|---|---|
| 60 s (D14) | 655 | 0 | 0 / 318 | 61 (saine) | oui |
| 120 s | 434 | 80 | 190 / 318 | 32 | oui |
| **300 s** | **169** | **81** | **295 / 318** | **10 (saine)** | **oui** |
| 600 s | 83 | 54 | 312 / 318 | 8 | oui |
| 1 800 s | 48 | 42 | 317 / 318 | 5 | à la limite |
| 3 600 s | 35 | 31 | 318 / 318 | 3 (rouille brune) | non |
| jour × appareil | 26 | 25 | 318 / 318 | 3 (rouille brune) | non |

« Partition possible » : au moins 5 composantes par classe (2 en validation, 2 en test, 1 en entraînement).

**Constat.** Dès qu'on admet qu'une même plante peut être photographiée à plus de 60 s d'intervalle, presque toutes les images de validation et de test de D14 ont une image « reliée » dans une autre partition. Le risque n'est donc pas limité à quelques paires : il est **structurel**. « Reliée » signifie « pourrait être la même plante », pas « est la même plante ».

## 4. Décision proposée

1. **Seuil retenu : 300 s.** C'est le plus grand écart **effectivement inspecté** en R3 (paires de 60 à 300 s), sur lequel les deux grilles humaines signalent de nombreuses paires comme même plante, y compris celle du lecteur 1, qui n'a fait aucun signalement sur les témoins négatifs. Au-delà, aucune observation ne justifie un seuil plutôt qu'un autre, et les seuils de 3 600 s et jour × appareil rendent la partition impossible (3 groupes seulement pour la rouille brune).
2. **Partition** : `python graphe_fuites.py partition --seuil 300` → `out/long2023_composantes300/`. 169 composantes, **aucune coupée** ; train 679, validation 161, test 159 ; au moins 2 composantes par classe en validation et en test ; graine 20261223 ; deux exécutions donnent des manifestes identiques. Empreintes dans `out/long2023_composantes300/SHA256SUMS` et dans le protocole v3, § 1.
3. **Conséquences** (expertise S9, Q2) : les résultats S5–S6 sont **conservés comme historiques** et ne sont plus mis à jour ; la référence E1 est **réentraînée** sur la nouvelle partition (5 graines) et le seuil d'adoption est **redéfini** par une règle fixée avant tout essai (protocole v3, § 2) ; la nouvelle validation est gelée par ses empreintes.
4. **Statut du nouveau test** : 16 images viennent de l'ancien test interne, 30 de l'ancienne validation, 113 de l'ancien train. Il ne sert qu'à une évaluation interne **descriptive** ; la confirmation est réservée à Getachew (S10).

## 5. Limites

- Le lien « même appareil, même jour, ≤ 300 s » est une **approximation**, pas une preuve biologique. Deux photos de la même plante prises à plus de 300 s d'intervalle, un autre jour ou avec un autre appareil ne sont pas reliées.
- Les classes saine (3 composantes en validation, 2 en test) et rouille brune restent représentées par **peu de groupes** : les intervalles de confiance sont fragiles, ce qui est rapporté dans chaque tableau.
- Regrouper par précaution peut réunir des plantes distinctes : la partition est plus déséquilibrée en nombre de groupes, mais les effectifs par classe restent à moins d'une image des cibles 68 / 16 / 16 dans chaque partition.

## 6. Ce qui ne change pas

- La revue humaine R3 (D21) reste utile pour **décrire** la fréquence des fuites dans l'ancienne partition (et donc l'optimisme possible des résultats historiques). Elle n'est plus une condition de validité de la nouvelle partition.
- Getachew n'est pas touché ; le test interne historique n'est pas relu.
