# Graphe des liens possibles « même plante » (R3 / D14)

Images : 999. Partition évaluée : `out/long2023_seances60/metadata.csv` (partition actuelle, D14). Aucune prédiction n'est lue.

| Seuil | Composantes | Taille max | Coupées par la partition actuelle | Images val/test reliées à une autre partition | comp. brown_rust | comp. healthy | comp. powdery_mildew | comp. septoria | comp. yellow_rust | faisable |
|---|---|---|---|---|---|---|---|---|---|---|
| 60 s | 655 | 14 | 0 | 0 / 318 | 106 | 61 | 76 | 245 | 171 | oui |
| 120 s | 434 | 39 | 80 | 190 / 318 | 78 | 32 | 49 | 159 | 123 | oui |
| 300 s | 169 | 71 | 81 | 295 / 318 | 30 | 10 | 20 | 66 | 51 | oui |
| 600 s | 83 | 71 | 54 | 312 / 318 | 11 | 8 | 10 | 36 | 24 | oui |
| 1800 s | 48 | 71 | 42 | 317 / 318 | 5 | 6 | 6 | 21 | 15 | oui |
| 3600 s | 35 | 91 | 31 | 318 / 318 | 3 | 6 | 6 | 16 | 10 | non |
| jour | 26 | 91 | 25 | 318 / 318 | 3 | 4 | 5 | 11 | 9 | non |

Lecture : à 60 s, aucune composante n'est coupée (c'est la règle D14). Dès qu'on admet qu'une même plante
peut être photographiée à plus de 60 s d'intervalle, presque toutes les images de validation et de test ont
une image reliée dans une autre partition. « Reliée » veut dire « pourrait être la même plante », pas « est la même plante ».
« Faisable » : condition nécessaire d'au moins 5 composantes par classe (2 en validation, 2 en test, 1 en entraînement).
