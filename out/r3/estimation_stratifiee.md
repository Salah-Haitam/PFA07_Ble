# R3 : estimation du taux de fuite selon le plan de sondage stratifie

Verdicts lus : `out/r3/inspection/verdicts_finaux.csv` (colonne `verdict_final`). Une paire compte comme fuite si son verdict est MF ou MP.
Script : `estimation_r3.py`. Aucun verdict n'est modifie.

## Population

- 244 paires, **toutes entre deux partitions differentes** : 217 entre le train et la validation ou le test, 27 entre la validation et le test.
- Ce sont des paires **candidates** : images consecutives du meme appareil, a 60-300 s d'ecart. Elles ne couvrent pas les photos eloignees dans le temps ou non consecutives.
- Repartition des verdicts lus : MP : 1, PD : 59.

## Toutes les paires inter-partitions

| Strate | N_h (population) | n_h (tirees) | x_h (MF/MP) | paires MF/MP | Paires concernees dans la strate, IC 95 % exact (hypergeometrique) |
|---|---|---|---|---|---|
| 60-120 s | 110 | 27 | 1 | P081 | 1 a 18 |
| 120-300 s | 134 | 33 | 0 | - | 0 a 12 |

| Estimateur | Estimation | IC 95 % |
|---|---|---|
| **Stratifie** (poids N_h/N, correction de population finie, IC de Korn-Graubard, n effectif 60.0, plafonne a n) | **1.67 %** | **0.04 % a 8.94 %** |
| Stratifie, IN compte comme fuite (analyse prudente) | 1.67 % | 0.04 % a 8.94 % |
| Binomial simple x/n (indicatif, ne respecte pas le plan) | 1.67 % | 0.04 % a 8.94 % |

Le tirage etant **proportionnel** aux strates, l'estimateur stratifie est presque identique a x/n ; l'ecart ne vient que des arrondis d'allocation. La correction de population finie reduit la variance.

## Paires train vs validation/test

| Strate | N_h (population) | n_h (tirees) | x_h (MF/MP) | paires MF/MP | Paires concernees dans la strate, IC 95 % exact (hypergeometrique) |
|---|---|---|---|---|---|
| 60-120 s | 98 | 21 | 1 | P081 | 1 a 21 |
| 120-300 s | 119 | 27 | 0 | - | 0 a 13 |

| Estimateur | Estimation | IC 95 % |
|---|---|---|
| **Stratifie** (poids N_h/N, correction de population finie, IC de Korn-Graubard, n effectif 48.0, plafonne a n) | **2.15 %** | **0.06 % a 11.18 %** |
| Stratifie, IN compte comme fuite (analyse prudente) | 2.15 % | 0.06 % a 11.18 % |
| Binomial simple x/n (indicatif, ne respecte pas le plan) | 2.08 % | 0.05 % a 11.07 % |

Le tirage etant **proportionnel** aux strates, l'estimateur stratifie est presque identique a x/n ; l'ecart ne vient que des arrondis d'allocation. La correction de population finie reduit la variance.

## Limites

- **Dependance entre paires** : 4 image(s) sur 116 apparaissent dans plusieurs paires tirees ; les paires ne sont donc pas tout a fait independantes. Les intervalles ci-dessus sont des ordres de grandeur, pas une inference exacte.
- **Unite** : le taux porte sur les **paires candidates**, pas sur les images ni sur l'ensemble des photos du corpus.
- **Fiabilite des verdicts** : l'estimation suppose des verdicts justes. Elle ne mesure ni la sensibilite ni la specificite du jugement (voir la revue humaine D21 et ses temoins).
- **Correction** : la regle de trois invoquee pour D19 (borne de 4.87 % en exact) ne vaut que si **aucun** cas n'est observe ; elle ne s'applique pas au resultat observe (1 paire).
