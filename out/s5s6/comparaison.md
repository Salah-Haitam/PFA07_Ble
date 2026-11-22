# Comparaison S5–S6 (généré par comparer_modeles.py)

Moyenne ± écart-type sur les graines. Partition par séance (157 images de test).

| Variante | Graines | Macro-F1 val | Macro-F1 test | Accuracy test | R6 strict test |
|---|---|---|---|---|---|
| E0 | 5 | 0.577 ± 0.076 | 0.629 ± 0.056 | 0.661 ± 0.037 | 0.655 ± 0.065 |
| E1 gel | 5 | 0.812 ± 0.019 | 0.804 ± 0.018 | 0.808 ± 0.017 | 0.852 ± 0.012 |
| E1 degel | 5 | 0.867 ± 0.012 | 0.835 ± 0.023 | 0.837 ± 0.019 | 0.878 ± 0.021 |
| E2 gel | 5 | 0.782 ± 0.007 | 0.767 ± 0.013 | 0.768 ± 0.015 | 0.811 ± 0.013 |
| E2 degel | 5 | 0.835 ± 0.014 | 0.858 ± 0.006 | 0.856 ± 0.006 | 0.881 ± 0.005 |

**Choix sur la validation :** {'variante_retenue_par_architecture': {'E1': 'E1 degel', 'E2': 'E2 degel'}, 'modele_recommande': 'E1 degel'}

| Variante | Écart de macro-F1 test avec E0 | IC 95 % (bootstrap apparié stratifié) | Conclusion |
|---|---|---|---|
| E1 gel | +0.175 | [+0.109 ; +0.242] | superieur a E0 |
| E1 degel | +0.206 | [+0.145 ; +0.270] | superieur a E0 |
| E2 gel | +0.138 | [+0.067 ; +0.211] | superieur a E0 |
| E2 degel | +0.229 | [+0.166 ; +0.297] | superieur a E0 |

| Variante | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| E0 | 0.63 | 0.49 | 0.66 | 0.77 | 0.60 |
| E1 gel | 0.79 | 0.81 | 0.82 | 0.84 | 0.76 |
| E1 degel | 0.84 | 0.87 | 0.82 | 0.88 | 0.76 |
| E2 gel | 0.73 | 0.81 | 0.76 | 0.78 | 0.75 |
| E2 degel | 0.83 | 0.93 | 0.85 | 0.86 | 0.82 |

Biais d'appareil (validation + test, moyenne sur les graines) :

| Variante | Septoriose Nikon / autres | Rouille jaune Nikon / autres | Rouilles jaunes prédites septoriose : Nikon / autres | Macro-F1 iPhone 7 |
|---|---|---|---|---|
| E0 | 0.95 / 0.60 | 0.75 / 0.43 | 0.23 / 0.11 | 0.504 |
| E1 gel | 0.92 / 0.87 | 0.78 / 0.73 | 0.22 / 0.08 | 0.802 |
| E1 degel | 0.94 / 0.89 | 0.76 / 0.77 | 0.24 / 0.06 | 0.858 |
| E2 gel | 0.90 / 0.70 | 0.71 / 0.76 | 0.28 / 0.04 | 0.746 |
| E2 degel | 0.93 / 0.87 | 0.73 / 0.81 | 0.25 / 0.04 | 0.829 |
