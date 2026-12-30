# H5 : calibration et abstention (validation)

T et t sont ajustés sur la validation : les colonnes « même validation » sont optimistes. Les colonnes **hors pli**
(5 plis par composante, graine 20261206) sont l'estimation honnête. ECE sur 15 tranches de confiance de largeur égale.

| Graine | T | t | ECE avant | ECE après (même val.) | ECE hors pli | Brier avant | Brier hors pli | log-loss avant | log-loss hors pli | couverture hors pli | risque hors pli [IC 95 %] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 42 | 1.821 | 0.3617 | 0.1005 | 0.0806 | 0.0852 | 0.5073 | 0.5346 | 1.1997 | 1.1789 | 0.8758 | 0.3191 [0.2432, 0.4029] |
| 43 | 1.465 | 0.3464 | 0.1027 | 0.0515 | 0.054 | 0.5411 | 0.5604 | 1.1189 | 1.1688 | 0.8944 | 0.3681 [0.2893, 0.4524] |
| 44 | 1.843 | 0.3534 | 0.1284 | 0.1061 | 0.1307 | 0.5289 | 0.5545 | 1.2284 | 1.217 | 0.882 | 0.3028 [0.2286, 0.3855] |
| 45 | 1.623 | 0.3656 | 0.1036 | 0.0922 | 0.0955 | 0.5105 | 0.519 | 1.1217 | 1.0982 | 0.9068 | 0.3288 [0.2533, 0.4113] |
| 46 | 1.839 | 0.3462 | 0.1116 | 0.0779 | 0.0874 | 0.5099 | 0.5337 | 1.2092 | 1.1909 | 0.9006 | 0.331 [0.2552, 0.414] |

Moyenne ± écart-type sur les graines : temperature 1.7181 ± 0.1688; ece_avant 0.1094 ± 0.0114; ece_apres_meme_validation 0.0817 ± 0.0202; ece_hors_pli 0.0906 ± 0.0274; brier_avant 0.5195 ± 0.0148; brier_hors_pli 0.5404 ± 0.0168; log_loss_avant 1.1756 ± 0.0515; log_loss_hors_pli 1.1708 ± 0.0444; couverture_hors_pli 0.8919 ± 0.0129; risque_hors_pli 0.33 ± 0.024

Rappel par classe hors pli, **rejets comptés au dénominateur** :

| Graine | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| 42 | 0.7143 | 0.8 | 0.4231 | 0.8214 | 0.2105 |
| 43 | 0.5714 | 0.75 | 0.4231 | 0.8214 | 0.1842 |
| 44 | 0.6667 | 0.85 | 0.5 | 0.8214 | 0.2368 |
| 45 | 0.8095 | 0.9 | 0.4231 | 0.7857 | 0.2105 |
| 46 | 0.6667 | 0.85 | 0.4615 | 0.8214 | 0.2105 |

Une couverture de 90 % ne démontre pas un faible risque : lire le risque avec son intervalle.
