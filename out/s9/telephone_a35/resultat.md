# Mesures exploratoires sur le Samsung Galaxy A35 (avenant `docs/avenant_D24_telephone_A35.md`)

Modèle : E1 MobileNetV3 dégelé, graine 42 (référence actuelle, **pas le modèle final**). Lot : 50 images de validation, 10 par classe, graine 20261206. Tenseurs d'entrée préparés sur le PC : la parité porte sur le moteur, pas sur le prétraitement.

Appareil : SM-A356E | Android 17 | s5e8835 | samsung/a35xjvxx/a35x:17/CP2A.260605.016/A356EXXSDEZL1:user/release-keys

## Parité téléphone / PC (même fichier .tflite)

| Session | Format | Délégué | Images | Classes identiques | Écart proba max | Tolérance | Parité |
|---|---|---|---|---|---|---|---|
| 1 | FP32 | XNNPACK | 50 | 50/50 | 2.62e-06 | 1e-03 | oui |
| 1 | FP16 | XNNPACK | 50 | 50/50 | 1.61e-06 | 1e-03 | oui |
| 1 | INT8 | noyaux LiteRT | 50 | 45/50 | 3.56e-01 | 1e-02 | **non** |
| 2 | FP32 | XNNPACK | 50 | 50/50 | 2.62e-06 | 1e-03 | oui |
| 2 | FP16 | XNNPACK | 50 | 50/50 | 1.61e-06 | 1e-03 | oui |
| 2 | INT8 | noyaux LiteRT | 50 | 45/50 | 3.56e-01 | 1e-02 | **non** |
| 3 | FP32 | XNNPACK | 50 | 50/50 | 2.22e-06 | 1e-03 | oui |
| 3 | FP16 | XNNPACK | 50 | 50/50 | 2.08e-06 | 1e-03 | oui |
| 3 | INT8 | noyaux LiteRT | 50 | 45/50 | 3.56e-01 | 1e-02 | **non** |

Écart maximal des logits entre les 3 sessions : FP32 9.1e-06, FP16 7.6e-06, INT8 0.0e+00

## Parité par classe (session 1)

| Classe | FP32 : identiques / écart proba | FP16 : identiques / écart proba | INT8 : identiques / écart proba |
|---|---|---|---|
| brown_rust | 10/10 · 7.9e-07 | 10/10 · 6.8e-07 | 7/10 · 3.6e-01 |
| healthy | 10/10 · 2.6e-06 | 10/10 · 1.6e-06 | 10/10 · 3.1e-01 |
| powdery_mildew | 10/10 · 9.9e-07 | 10/10 · 1.6e-06 | 10/10 · 1.6e-01 |
| septoria | 10/10 · 4.6e-07 | 10/10 · 7.8e-07 | 9/10 · 2.2e-01 |
| yellow_rust | 10/10 · 1.3e-06 | 10/10 · 1.4e-06 | 9/10 · 2.1e-01 |

## Formats sur le téléphone (descriptif, 50 images)

| Format | Taille (Mo) | Justes / 50 | Classes identiques à FP32 | Écart proba max à FP32 |
|---|---|---|---|---|
| FP32 | 11.94 | 43 | — | — |
| FP16 | 6.05 | 43 | 100% | 0.016 |
| INT8 | 3.52 | 25 | 46% | 0.996 |

## Latence du moteur (benchmark_model, 10 échauffements + 100 mesures)

| Session | Format | Threads | Médiane (ms) | P95 (ms) | Mémoire max (Mo) |
|---|---|---|---|---|---|
| 1 | FP32 | 4 | 8.44 | 8.57 | 43.5 |
| 1 | FP32 | 1 | 22.08 | 23.34 | 43.6 |
| 1 | FP16 | 4 | 8.64 | 8.99 | 36.1 |
| 1 | FP16 | 1 | 21.52 | 21.89 | 36.1 |
| 1 | INT8 | 4 | 13.25 | 68.82 | 15.6 |
| 1 | INT8 | 1 | 24.01 | 24.89 | 14.8 |
| 2 | FP32 | 4 | 10.12 | 14.79 | 43.3 |
| 2 | FP32 | 1 | 21.50 | 24.19 | 43.3 |
| 2 | FP16 | 4 | 8.46 | 12.57 | 37.7 |
| 2 | FP16 | 1 | 21.77 | 23.86 | 37.7 |
| 2 | INT8 | 4 | 9.97 | 10.08 | 16.6 |
| 2 | INT8 | 1 | 27.23 | 27.32 | 15.8 |
| 3 | FP32 | 4 | 13.81 | 30.95 | 41.2 |
| 3 | FP32 | 1 | 21.34 | 24.58 | 41.3 |
| 3 | FP16 | 4 | 11.61 | 21.09 | 35.7 |
| 3 | FP16 | 1 | 24.00 | 26.00 | 35.7 |
| 3 | INT8 | 4 | 15.31 | 62.37 | 14.3 |
| 3 | INT8 | 1 | 27.91 | 32.31 | 14.4 |

## Conditions

| Session | Début | Fin |
|---|---|---|
| 1 | 13:30 · batterie 82 % · 29.5 °C · avion 0 · écran Awake | 13:35 · batterie 82 % · 31.7 °C · avion 0 · écran Awake |
| 2 | 13:40 · batterie 84 % · 32.0 °C · avion 0 · écran Dozing | 13:44 · batterie 85 % · 33.3 °C · avion 0 · écran Awake |
| 3 | 13:49 · batterie 87 % · 32.4 °C · avion 0 · écran Awake | 13:53 · batterie 87 % · 33.2 °C · avion 0 · écran Awake |
