# R3 : sensibilite du seuil de seance (partition `out/long2023_seances60`, seuil retenu 60 s)

| Seuil | Seances | Seances >= 2 images (taille moy.) | Taille max | Seances coupees | Images val+test exposees |
|---|---|---|---|---|---|
| 30 s | 817 | 128 (2.42) | 11 | 0 | 0 / 318 (0.0 %) |
| 60 s | 655 | 190 (2.81) | 14 | 0 | 0 / 318 (0.0 %) |
| 120 s | 434 | 195 (3.9) | 39 | 80 | 177 / 318 (55.7 %) |
| 300 s | 169 | 119 (7.97) | 71 | 81 | 293 / 318 (92.1 %) |

Paires consecutives a 60–300 s dans des partitions differentes : **244** (dont 239 de meme classe, 217 entre le train et val/test). Les 12 plus proches sont dans `planche_paires_frontiere.png`, a inspecter a la main.
