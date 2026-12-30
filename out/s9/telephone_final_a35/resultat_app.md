# Parité de bout en bout de l'application WheatScan sur le Galaxy A35 5G

SM-A356E | Android 17 | E1 MobileNetV3 dégelé, D22, FP16, graine 42 (modèle retenu par la campagne S8). Lot : les 50 images de validation de `lot_parite.csv`, passées par le **vrai pipeline Kotlin** de l'application (décodage PNG, orientation EXIF, redimensionnement bilinéaire, inférence LiteRT FP16, 4 threads), comparé à TensorFlow sur le PC (`entrees/entree_NN.bin`, `reference.json`).

| Critère (§ 9 v2) | Mesure | Tolérance | Respecté |
|---|---|---|---|
| Tenseur d'entrée, écart max | 0.00e+00 niveau sur 255 | ≤ 2 niveaux | oui |
| Probabilités, écart max | 2.01e-06 | ≤ 1e-3 | oui |
| Classes prédites | 50/50 | 100 % | oui |
| Sorties identiques sur 3 passages | oui | — | — |

| Classe | Images | Classes identiques | Écart tenseur max | Écart proba max |
|---|---|---|---|---|
| brown_rust | 10 | 10 | 0.0e+00 | 1.0e-06 |
| healthy | 10 | 10 | 0.0e+00 | 9.6e-07 |
| powdery_mildew | 10 | 10 | 0.0e+00 | 1.0e-06 |
| septoria | 10 | 10 | 0.0e+00 | 1.1e-06 |
| yellow_rust | 10 | 10 | 0.0e+00 | 2.0e-06 |

**Chaîne complète dans l'application** (fichier PNG → logits ; passages 2 et 3, 100 mesures) :

| Étape | Médiane (ms) | P95 (ms) |
|---|---|---|
| Totale | 60.2 | 80.4 |
| Décodage + EXIF + redimensionnement | 35.1 | 48.9 |
| Inférence | 24.2 | 29.0 |

L'affichage (Compose) n'est pas inclus dans ces durées. Les photos de l'appareil photo (JPEG) ne sont pas comparables au PC : leur décodeur JPEG diffère ; la parité mesurée ici est celle des PNG de validation.
