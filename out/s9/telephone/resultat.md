# Mesures exploratoires sur le Samsung Galaxy A52 (avenant au protocole S8 v3)

Modèle : E1 MobileNetV3 dégelé, graine 42 (référence actuelle, **pas le modèle final**). Lot : 50 images de validation, 10 par classe, graine 20261206. Tenseurs d'entrée préparés sur le PC : la parité porte sur le moteur, pas sur le prétraitement.

Appareil : SM-A525F | Android 14 | SM7125 | samsung/a52qnsxx/a52q:14/UP1A.231005.007/A525FXXSCFYF1:user/release-keys

## Parité téléphone / PC (même fichier .tflite)

| Session | Format | Délégué | Images | Classes identiques | Écart proba max | Tolérance | Parité |
|---|---|---|---|---|---|---|---|
| 1 | FP32 | XNNPACK | 50 | 50/50 | 1.97e-06 | 1e-03 | oui |
| 1 | FP16 | XNNPACK | 50 | 50/50 | 2.29e-06 | 1e-03 | oui |
| 1 | INT8 | noyaux LiteRT | 50 | 45/50 | 3.56e-01 | 1e-02 | **non** |
| 2 | FP32 | XNNPACK | 50 | 50/50 | 1.97e-06 | 1e-03 | oui |
| 2 | FP16 | XNNPACK | 50 | 50/50 | 2.29e-06 | 1e-03 | oui |
| 2 | INT8 | noyaux LiteRT | 50 | 45/50 | 3.56e-01 | 1e-02 | **non** |
| 3 | FP32 | XNNPACK | 50 | 50/50 | 1.97e-06 | 1e-03 | oui |
| 3 | FP16 | XNNPACK | 50 | 50/50 | 2.29e-06 | 1e-03 | oui |
| 3 | INT8 | noyaux LiteRT | 50 | 45/50 | 3.56e-01 | 1e-02 | **non** |

Écart maximal des logits entre les 3 sessions : FP32 0.0e+00, FP16 0.0e+00, INT8 0.0e+00

## Parité par classe (session 1)

| Classe | FP32 : identiques / écart proba | FP16 : identiques / écart proba | INT8 : identiques / écart proba |
|---|---|---|---|
| brown_rust | 10/10 · 6.7e-07 | 10/10 · 2.3e-06 | 7/10 · 3.6e-01 |
| healthy | 10/10 · 2.0e-06 | 10/10 · 1.6e-06 | 10/10 · 3.1e-01 |
| powdery_mildew | 10/10 · 1.4e-06 | 10/10 · 1.3e-06 | 10/10 · 1.6e-01 |
| septoria | 10/10 · 4.3e-07 | 10/10 · 4.3e-07 | 9/10 · 2.2e-01 |
| yellow_rust | 10/10 · 1.2e-06 | 10/10 · 1.8e-06 | 9/10 · 2.1e-01 |

## Formats sur le téléphone (descriptif, 50 images)

| Format | Taille (Mo) | Justes / 50 | Classes identiques à FP32 | Écart proba max à FP32 |
|---|---|---|---|---|
| FP32 | 11.94 | 43 | — | — |
| FP16 | 6.05 | 43 | 100% | 0.016 |
| INT8 | 3.52 | 25 | 46% | 0.996 |

## Latence du moteur (benchmark_model, 10 échauffements + 100 mesures)

| Session | Format | Threads | Médiane (ms) | P95 (ms) | Mémoire max (Mo) |
|---|---|---|---|---|---|
| 1 | FP32 | 4 | 11.61 | 12.83 | 37.7 |
| 1 | FP32 | 1 | 18.85 | 19.06 | 37.6 |
| 1 | FP16 | 4 | 13.44 | 17.39 | 32.2 |
| 1 | FP16 | 1 | 19.36 | 20.56 | 32.2 |
| 1 | INT8 | 4 | 35.34 | 41.50 | 13.6 |
| 1 | INT8 | 1 | 28.87 | 29.07 | 13.8 |
| 2 | FP32 | 4 | 11.13 | 12.90 | 37.7 |
| 2 | FP32 | 1 | 18.93 | 19.22 | 37.6 |
| 2 | FP16 | 4 | 10.87 | 13.96 | 32.3 |
| 2 | FP16 | 1 | 18.83 | 19.08 | 32.2 |
| 2 | INT8 | 4 | 35.43 | 105.28 | 13.6 |
| 2 | INT8 | 1 | 28.69 | 28.79 | 13.8 |
| 3 | FP32 | 4 | 12.27 | 17.43 | 37.7 |
| 3 | FP32 | 1 | 19.08 | 19.64 | 37.6 |
| 3 | FP16 | 4 | 10.80 | 12.42 | 32.2 |
| 3 | FP16 | 1 | 18.97 | 19.28 | 32.2 |
| 3 | INT8 | 4 | 35.87 | 59.69 | 13.8 |
| 3 | INT8 | 1 | 28.77 | 28.87 | 13.8 |

## Conditions

| Session | Début | Fin |
|---|---|---|
| 1 | 17:26 · batterie 66 % · 27.2 °C · avion 0 · écran Awake | 17:30 · batterie 68 % · 27.4 °C · avion 0 · écran Awake |
| 2 | 17:35 · batterie 72 % · 27.7 °C · avion 0 · écran Awake | 17:39 · batterie 74 % · 28.2 °C · avion 0 · écran Awake |
| 3 | 17:45 · batterie 77 % · 28.4 °C · avion 0 · écran Awake | 17:49 · batterie 79 % · 29.0 °C · avion 0 · écran Awake |
