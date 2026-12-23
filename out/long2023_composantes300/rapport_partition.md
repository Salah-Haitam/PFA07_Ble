# Partition par composantes (seuil 300 s)

Règle du graphe : voir `graphe_fuites.py`. Graine de répartition 20261223, 200000 itérations, coût final 0.0028.
Arêtes : {'groupe actuel': 344, 'meme appareil, ecart <= seuil': 830}.

- composantes : 169 (taille max 71) ;
- coupées par la partition actuelle D14 : 81 ; par la nouvelle : **0** ;
- images de validation / test reliées à une autre partition : D14 295, nouvelle **0**.

| Classe | train | val | test | composantes val | composantes test | jour × appareil val | jour × appareil test |
|---|---|---|---|---|---|---|---|
| brown_rust | 87 | 21 | 20 | 5 | 4 | 3 | 3 |
| healthy | 83 | 20 | 19 | 3 | 2 | 2 | 2 |
| powdery_mildew | 109 | 26 | 26 | 7 | 4 | 3 | 3 |
| septoria | 237 | 56 | 56 | 11 | 10 | 7 | 6 |
| yellow_rust | 163 | 38 | 38 | 5 | 8 | 3 | 6 |
| **total** | 679 | 161 | 159 | | | | |

Mouvements par rapport à D14 (ancienne → nouvelle) :

| | train | val | test |
|---|---|---|---|
| train | 460 | 108 | 113 |
| val | 101 | 30 | 30 |
| test | 118 | 23 | 16 |

Attention : le test de cette partition contient des images de l'ancien test interne, déjà consulté en S5–S6, et
des images de l'ancien train. Il ne remplace pas une cohorte indépendante (Getachew, S10).
