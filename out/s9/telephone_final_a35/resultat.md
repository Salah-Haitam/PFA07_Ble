# Mesures exploratoires sur le Samsung Galaxy A35 5G (avenant `docs/avenant_D26_modele_final_telephone.md`)

Modèle : E1 MobileNetV3 dégelé, graine 42 (**modèle retenu par la campagne S8**, partition D22). Lot : 50 images de validation, 10 par classe, graine 20261206. Tenseurs d'entrée préparés sur le PC : la parité porte sur le moteur, pas sur le prétraitement.

Appareil : SM-A356E | Android 17 | s5e8835 | samsung/a35xjvxx/a35x:17/CP2A.260605.016/A356EXXSDEZL1:user/release-keys

## Parité téléphone / PC (même fichier .tflite)

| Session | Format | Délégué | Images | Classes identiques | Écart proba max | Tolérance | Parité |
|---|---|---|---|---|---|---|---|
| 1 | FP32 | XNNPACK | 50 | 50/50 | 1.82e-06 | 1e-03 | oui |
| 1 | FP16 | XNNPACK | 50 | 50/50 | 2.17e-06 | 1e-03 | oui |
| 1 | INT8 | noyaux LiteRT | 50 | 48/50 | 4.24e-01 | 1e-02 | **non** |
| 2 | FP32 | XNNPACK | 50 | 50/50 | 1.82e-06 | 1e-03 | oui |
| 2 | FP16 | XNNPACK | 50 | 50/50 | 2.66e-06 | 1e-03 | oui |
| 2 | INT8 | noyaux LiteRT | 50 | 48/50 | 4.24e-01 | 1e-02 | **non** |
| 3 | FP32 | XNNPACK | 50 | 50/50 | 1.82e-06 | 1e-03 | oui |
| 3 | FP16 | XNNPACK | 50 | 50/50 | 2.66e-06 | 1e-03 | oui |
| 3 | INT8 | noyaux LiteRT | 50 | 48/50 | 4.24e-01 | 1e-02 | **non** |

Écart maximal des logits entre les 3 sessions : FP32 6.2e-06, FP16 4.3e-06, INT8 0.0e+00

## Parité par classe (session 1)

| Classe | FP32 : identiques / écart proba | FP16 : identiques / écart proba | INT8 : identiques / écart proba |
|---|---|---|---|
| brown_rust | 10/10 · 1.5e-06 | 10/10 · 1.0e-06 | 10/10 · 1.8e-01 |
| healthy | 10/10 · 6.0e-07 | 10/10 · 2.0e-06 | 9/10 · 2.8e-01 |
| powdery_mildew | 10/10 · 1.8e-06 | 10/10 · 2.2e-06 | 10/10 · 2.9e-01 |
| septoria | 10/10 · 7.5e-07 | 10/10 · 1.7e-06 | 9/10 · 3.6e-01 |
| yellow_rust | 10/10 · 1.1e-06 | 10/10 · 2.0e-06 | 10/10 · 4.2e-01 |

## Formats sur le téléphone (descriptif, 50 images)

| Format | Taille (Mo) | Justes / 50 | Classes identiques à FP32 | Écart proba max à FP32 |
|---|---|---|---|---|
| FP32 | 11.94 | 28 | — | — |
| FP16 | 6.05 | 29 | 98% | 0.009 |
| INT8 | 3.52 | 12 | 32% | 0.992 |

## Latence du moteur (benchmark_model, 10 échauffements + 100 mesures)

| Session | Format | Threads | Médiane (ms) | P95 (ms) | Mémoire max (Mo) |
|---|---|---|---|---|---|
| 1 | FP32 | 4 | 8.22 | 9.68 | 41.3 |
| 1 | FP32 | 1 | 15.85 | 15.97 | 41.3 |
| 1 | FP16 | 4 | 7.74 | 8.60 | 35.9 |
| 1 | FP16 | 1 | 20.44 | 20.51 | 35.7 |
| 1 | INT8 | 4 | 14.52 | 75.58 | 15.2 |
| 1 | INT8 | 1 | 26.09 | 27.05 | 14.6 |
| 2 | FP32 | 4 | 7.78 | 8.36 | 43.3 |
| 2 | FP32 | 1 | 20.51 | 20.61 | 43.4 |
| 2 | FP16 | 4 | 8.45 | 8.55 | 38.0 |
| 2 | FP16 | 1 | 21.54 | 22.21 | 37.9 |
| 2 | INT8 | 4 | 10.00 | 37.62 | 16.8 |
| 2 | INT8 | 1 | 27.20 | 27.26 | 15.6 |
| 3 | FP32 | 4 | 13.38 | 36.34 | 43.4 |
| 3 | FP32 | 1 | 21.66 | 24.62 | 43.2 |
| 3 | FP16 | 4 | 8.47 | 9.12 | 38.0 |
| 3 | FP16 | 1 | 21.50 | 23.20 | 38.0 |
| 3 | INT8 | 4 | 37.94 | 89.84 | 16.1 |
| 3 | INT8 | 1 | 30.39 | 30.77 | 14.1 |

## Conditions

| Session | Début | Fin |
|---|---|---|
| 1 | 16:19 · batterie 100 % · 26.4 °C · avion 0 · écran Awake | 16:24 · batterie 100 % · 27.7 °C · avion 0 · écran Awake |
| 2 | 16:29 · batterie 100 % · 28.4 °C · avion 0 · écran Awake | 16:33 · batterie 100 % · 30.5 °C · avion 0 · écran Awake |
| 3 | 16:38 · batterie 100 % · 31.3 °C · avion 0 · écran Awake | 16:42 · batterie 100 % · 30.8 °C · avion 0 · écran Awake |
