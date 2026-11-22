# Avenant n°1 au cadrage du PFA 07 : changement de culture (tomate → blé)

**Projet :** PFA 07 : Reconnaissance des maladies foliaires par apprentissage profond et vision artificielle embarquée
**Équipe G1–MLY :** IKTACHE Chouaib, ZAKI Rim, HAITAM Salah-Eddine
**Encadrant :** Pr. Mohammed MESTARI (EMSI)
**Date de l'avenant :** 22 novembre 2026
**Statut :** projet d'avenant, **à faire approuver et signer par l'encadrant**

---

## 1. Objet

Le cadrage initial (compte rendu S1) portait sur la **tomate**, avec PlantVillage comme corpus principal et PlantDoc comme corpus externe. L'équipe a remplacé la culture étudiée par le **blé** à partir de la semaine 2. Cet avenant officialise ce changement et en fixe le nouveau périmètre.

## 2. Motifs

1. **Des données réalistes et ouvertes.** Le jeu de Long et al. (2023) contient des photos de blé prises en champ et en serre, sous licence CC BY 4.0. PlantVillage est photographié sur fond uni, ce qui est peu représentatif du terrain.
2. **Un vrai test externe possible.** Des corpus de blé indépendants existent (Getachew 2021 ; Koli, optionnel), avec des classes en commun.
3. **L'intérêt agronomique.** Les rouilles et la septoriose ont un fort impact sur les rendements du blé.
4. **La cohérence des corpus.** PlantVillage et PlantDoc ne contiennent pas de blé, il fallait donc changer de corpus de toute façon.

## 3. Ce qui change

| Élément | Cadrage S1 (tomate) | Nouveau cadrage (blé) |
|---|---|---|
| Corpus principal | PlantVillage | Long et al. (2023), sous-ensemble libre de 999 images (Zenodo, DOI 10.5281/zenodo.7573133) |
| Corpus externe | PlantDoc (tomate) | Getachew (2021), 405 images finales (Mendeley, DOI 10.17632/wgd66f8n6h.1) ; Koli en option |
| Classes | saine, alternariose précoce, mildiou tardif, septoriose, cladosporiose | **saine, rouille jaune, rouille brune, septoriose, oïdium** (5 classes) |
| Test externe | 5 classes | **3 classes communes** (saine, septoriose, rouille jaune), protocole strict R6 |
| Point d'attention | fond uni contre terrain | les deux corpus sont réalistes : le décalage vient de la provenance et de la prise de vue (voir la fiche R5) |

## 4. Ce qui ne change pas

- **Méthode :** comparaison CNN de référence (E0) contre modèles pré-entraînés MobileNetV3 (E1) et EfficientNet-B0 (E2) ; augmentations, robustesse, calibration et abstention ; quantification FP16 / INT8.
- **Hypothèses H1 à H5**, critère principal **macro-F1**, partitions figées avant tout entraînement.
- **Chaîne technique :** TensorFlow/Keras, puis LiteRT, puis inférence locale sur un smartphone Android (Samsung Galaxy A52).
- **Règles d'évaluation :** aucun réglage sur le test interne ni sur le corpus externe (R7).

## 5. Conséquences sur le planning

Le changement a été absorbé en semaine 2, et les jalons S3–S4 ont été tenus sur le blé. Le calendrier des jalons suivants est inchangé : S5–S6 pour E1/E2, S9 pour la quantification et le téléphone, S10 pour le test externe.

## 6. Approbation

| | Nom | Date | Signature |
|---|---|---|---|
| Pour l'équipe | | | |
| Encadrant | Pr. Mohammed MESTARI | | |
