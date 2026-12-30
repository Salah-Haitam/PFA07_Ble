# Getachew : evaluation externe unique (S10)

405 images, dont 32 deja vues ; evaluation stricte a 5 sorties (D05). Moyenne ± ecart-type sur les 5 graines.

| Sous-ensemble | n | exactitude | macro-F1 (classes presentes) | hors classes communes | rappel saine | rappel septoriose | rappel rouille jaune | couverture | risque |
|---|---|---|---|---|---|---|---|---|---|
| toutes | 405 | 0.343 ± 0.070 | 0.374 ± 0.043 | 0.361 ± 0.098 | 0.127 ± 0.037 | 0.544 ± 0.092 | 0.355 ± 0.122 | 0.856 ± 0.022 | 0.641 ± 0.082 |
| sans_images_vues | 373 | 0.343 ± 0.074 | 0.379 ± 0.046 | 0.369 ± 0.099 | 0.142 ± 0.041 | 0.536 ± 0.096 | 0.350 ± 0.128 | 0.858 ± 0.021 | 0.642 ± 0.088 |
| strate_J | 140 | 0.439 ± 0.096 | 0.360 ± 0.066 | 0.369 ± 0.144 | 0.000 ± 0.000 | 0.570 ± 0.104 | 0.420 ± 0.249 | 0.950 ± 0.032 | 0.547 ± 0.099 |
| strate_A | 221 | 0.256 ± 0.046 | 0.281 ± 0.030 | 0.369 ± 0.077 | 0.162 ± 0.047 | 0.433 ± 0.074 | 0.290 ± 0.088 | 0.785 ± 0.016 | 0.743 ± 0.058 |
| strate_I | 44 | 0.477 ± 0.148 | 0.633 ± 0.134 | 0.295 ± 0.118 | — | — | 0.477 ± 0.148 | 0.918 ± 0.065 | 0.517 ± 0.149 |
| strate_J_sans_images_vues | 128 | 0.430 ± 0.102 | 0.353 ± 0.073 | 0.380 ± 0.146 | 0.000 ± 0.000 | 0.553 ± 0.103 | 0.411 ± 0.256 | 0.952 ± 0.032 | 0.557 ± 0.106 |
| strate_A_sans_images_vues | 202 | 0.257 ± 0.049 | 0.285 ± 0.032 | 0.376 ± 0.078 | 0.180 ± 0.052 | 0.453 ± 0.078 | 0.279 ± 0.095 | 0.787 ± 0.016 | 0.743 ± 0.061 |
| strate_I_sans_images_vues | 43 | 0.488 ± 0.151 | 0.643 ± 0.135 | 0.302 ± 0.121 | — | — | 0.488 ± 0.151 | 0.916 ± 0.067 | 0.505 ± 0.152 |

IC 95 % (bootstrap sur les groupes, moyenne des graines) :

- toutes : exactitude [0.3091, 0.3783], macro-F1 [0.3318, 0.4136]
- sans_images_vues : exactitude [0.3056, 0.3802], macro-F1 [0.3332, 0.4225]

Matrices de confusion (toutes les images, lignes = classe vraie, colonnes = prediction) :

Graine 42

| vraie \ predite | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| healthy | 22 | 13 | 5 | 33 | 28 |
| septoria | 31 | 0 | 0 | 42 | 24 |
| yellow_rust | 63 | 1 | 5 | 53 | 85 |

Graine 43

| vraie \ predite | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| healthy | 33 | 15 | 13 | 32 | 8 |
| septoria | 43 | 0 | 1 | 48 | 5 |
| yellow_rust | 107 | 1 | 9 | 57 | 33 |

Graine 44

| vraie \ predite | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| healthy | 28 | 7 | 10 | 24 | 32 |
| septoria | 36 | 0 | 0 | 49 | 12 |
| yellow_rust | 74 | 1 | 4 | 43 | 85 |

Graine 45

| vraie \ predite | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| healthy | 23 | 18 | 17 | 34 | 9 |
| septoria | 28 | 0 | 0 | 57 | 12 |
| yellow_rust | 92 | 0 | 1 | 56 | 58 |

Graine 46

| vraie \ predite | brown_rust | healthy | powdery_mildew | septoria | yellow_rust |
|---|---|---|---|---|---|
| healthy | 21 | 11 | 4 | 37 | 28 |
| septoria | 14 | 0 | 0 | 68 | 15 |
| yellow_rust | 44 | 1 | 3 | 53 | 106 |

Robustesse H2 (405 images, moyenne des graines ; macro-F1 sur les classes presentes) :

| Condition | exactitude | macro-F1 | baisse | plus forte baisse de rappel | statut |
|---|---|---|---|---|---|
| intacte | 0.343 | 0.374 | +0.000 | +0.000 (healthy) | reference |
| flou_1 | 0.345 | 0.313 | +0.061 | +0.103 (yellow_rust) | sensible |
| flou_2 | 0.287 | 0.233 | +0.141 | +0.231 (yellow_rust) | sensible |
| bruit_5 | 0.353 | 0.350 | +0.025 | +0.044 (healthy) | toleree |
| bruit_10 | 0.342 | 0.314 | +0.061 | +0.071 (healthy) | sensible |
| luminosite_0.7 | 0.336 | 0.376 | -0.002 | +0.062 (septoria) | toleree |
| luminosite_1.3 | 0.303 | 0.325 | +0.050 | +0.066 (yellow_rust) | toleree |
| contraste_0.7 | 0.325 | 0.372 | +0.002 | +0.134 (septoria) | sensible |
| contraste_1.3 | 0.326 | 0.341 | +0.033 | +0.048 (healthy) | toleree |
| jpeg_50 | 0.432 | 0.442 | -0.068 | -0.048 (yellow_rust) | toleree |
| jpeg_20 | 0.350 | 0.326 | +0.048 | +0.119 (yellow_rust) | sensible |
| rotation_15 | 0.373 | 0.383 | -0.009 | +0.038 (yellow_rust) | toleree |
| rotation_30 | 0.392 | 0.383 | -0.008 | +0.022 (healthy) | toleree |
| recadrage_0.8 | 0.348 | 0.365 | +0.009 | +0.042 (healthy) | toleree |
| recadrage_0.6 | 0.344 | 0.360 | +0.014 | +0.066 (septoria) | toleree |
