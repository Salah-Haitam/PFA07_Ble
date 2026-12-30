# Parité de bout en bout de l'application WheatScan sur le Galaxy A35

SM-A356E | Android 17 | E1 MobileNetV3 degele, graine 42 (reference actuelle du projet PFA07). Lot : les 50 images de validation de `lot_parite.csv`, passées par le **vrai pipeline Kotlin** de l'application (décodage PNG, orientation EXIF, redimensionnement bilinéaire, inférence LiteRT FP32, 4 threads), comparé à TensorFlow sur le PC (`entrees/entree_NN.bin`, `reference.json`).

| Critère (§ 9 v2) | Mesure | Tolérance | Respecté |
|---|---|---|---|
| Tenseur d'entrée, écart max | 0.00e+00 niveau sur 255 | ≤ 2 niveaux | oui |
| Probabilités, écart max | 1.42e-06 | ≤ 1e-3 | oui |
| Classes prédites | 50/50 | 100 % | oui |
| Sorties identiques sur 3 passages | oui | — | — |

| Classe | Images | Classes identiques | Écart tenseur max | Écart proba max |
|---|---|---|---|---|
| brown_rust | 10 | 10 | 0.0e+00 | 5.4e-07 |
| healthy | 10 | 10 | 0.0e+00 | 9.9e-07 |
| powdery_mildew | 10 | 10 | 0.0e+00 | 7.5e-07 |
| septoria | 10 | 10 | 0.0e+00 | 1.4e-06 |
| yellow_rust | 10 | 10 | 0.0e+00 | 9.6e-07 |

**Chaîne complète dans l'application** (fichier PNG → logits ; passages 2 et 3, 100 mesures) :

| Étape | Médiane (ms) | P95 (ms) |
|---|---|---|
| Totale | 60.1 | 79.2 |
| Décodage + EXIF + redimensionnement | 34.2 | 55.8 |
| Inférence | 23.8 | 27.5 |

L'affichage (Compose) n'est pas inclus dans ces durées. Les photos de l'appareil photo (JPEG) ne sont pas comparables au PC : leur décodeur JPEG diffère ; la parité mesurée ici est celle des PNG de validation.
