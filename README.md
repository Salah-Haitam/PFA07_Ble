# PFA 07 : Reconnaissance des maladies foliaires du blé (version propre du projet)

**Équipe G1–MLY :** IKTACHE Chouaib, ZAKI Rim, HAITAM Salah-Eddine. **Encadrant :** Pr. Mohammed MESTARI (EMSI).
**État :** fin S3–S4, avec les corrections demandées par l'expertise du 15 novembre 2026. Prochain jalon : S5–S6 (E1, E2).

Classification de photos de feuilles de blé en **5 classes** (saine, rouille brune, oïdium, septoriose, rouille jaune), puis export **LiteRT** pour un smartphone Android.

## Contenu

```
projet/
├── README.md                     ce fichier
├── requirements.txt              versions EXACTES de l'environnement (pip freeze)
├── audit_split.py                audit des images + partition par groupes (contrôles bloquants)
├── manifest_externe.py           manifeste final du corpus externe Getachew (405 images)
├── analyse_independance.py       R4 : séances photo (métadonnées XMP) et risque de fuite
├── inspection_visuelle.py        R5 : planches d'inspection Long / Getachew et doublons
├── train_cnn_e0.py               E0 : CNN de référence (graine effective, sorties complètes)
├── export_tflite.py              export LiteRT float32, parité Keras / TFLite, contrat Android
├── benchmark_pc.py               latence par image sur PC
├── reproduire.py                 R2 : rejoue toute la chaîne et écrit un journal vérifiable
├── data/
│   ├── long2023/                 999 images, 5 dossiers de classes (Long et al. 2023, CC BY 4.0)
│   └── getachew/                 407 images, 3 dossiers (Getachew 2021, CC BY 4.0)
├── out/
│   ├── long2023/                 audit + partition E0 (split_*.csv, SHA256SUMS de référence)
│   ├── long2023_seances60/       R4 : partition alternative regroupée par séance photo
│   ├── getachew/                 audit externe + manifeste final
│   ├── r4/                       R4 : analyse des séances (json, csv)
│   ├── r5/                       R5 : planches d'inspection (png)
│   ├── e0_publie_2026-11-14/     E0 tel que publié dans le livrable S3–S4 (référence historique)
│   └── journal_execution.txt     dernier journal de reproduire.py
└── docs/
    ├── avenant_R1_changement_culture.md   R1 (à signer)
    ├── decision_R4_independance.md        R4 (à valider)
    ├── fiche_inspection_R5.md             R5 (à signer)
    ├── methodes_E0.md                     versions, graine, critère de sélection, contrôle BatchNorm
    ├── errata_livrable_S3_S4.md           corrections du livrable S3–S4
    ├── explication_projet_PFA07.html      explication illustrée du projet
    └── livrables/                         livrables S2, S3–S4 et rapport d'expertise (PDF)
```

## Installation

```
python -m venv .venv
.venv\Scripts\activate            (Windows)   |   source .venv/bin/activate   (Linux/macOS)
pip install -r requirements.txt
```

## Reproduire

```
python reproduire.py                       # toute la chaîne : audit, R4, R5, E0, export, benchmark
python reproduire.py --sans-entrainement   # audit, R4, R5 seulement (sans TensorFlow, environ 2 min)
python reproduire.py --venv-neuf           # recrée un environnement neuf avec les versions figées
```

Le journal `out/journal_execution.txt` liste les versions, le commit Git, chaque commande et sa sortie, le statut, ainsi que les empreintes SHA-256 des fichiers produits. **Il est écrit même en cas d'échec.** La partition E0 est vérifiée contre `out/long2023/SHA256SUMS`.

Commandes séparées :

```
python audit_split.py --root data/long2023 --out out/long2023 --seed 42 --classes brown_rust,healthy,powdery_mildew,septoria,yellow_rust
python audit_split.py --root data/getachew --out out/getachew --external --classes Healthy,septoria,stripe_rust
python manifest_externe.py --dir out/getachew
python train_cnn_e0.py --root data/long2023 --splits out/long2023 --out out/e0 --seed 42
python export_tflite.py --root data/long2023 --splits out/long2023 --out out/e0
python benchmark_pc.py --model out/e0/cnn_e0_float32.tflite --threads 4
```

## Résultats de référence (E0 publié, 14 novembre 2026)

| Mesure | Validation | Test interne |
|---|---|---|
| Macro-F1 (5 classes) | 0,389 | 0,482 |
| Accuracy | 0,464 | 0,562 |
| Macro-F1 strict, 3 classes communes (R6) | — | 0,601 (n = 108) |
| Export LiteRT float32 | 1,042 Mo ; accord de 50/50 sur 50 images couvrant 3 classes | |
| Latence PC (médiane / P95) | 1 thread : 14,1 / 27,7 ms ; 4 threads : 2,9 / 5,2 ms | |

⚠️ **R4 :** 46 % des images de validation et de test ont une « sœur » de la même séance photo dans le train. Ces scores sont donc probablement optimistes (voir `docs/decision_R4_independance.md`).

## Corrections apportées dans cette version

| Point | Correction |
|---|---|
| R1 | Projet d'avenant rédigé (`docs/avenant_R1_changement_culture.md`), à signer |
| R2 | Dépôt Git ; `reproduire.py` couvre toute la chaîne ; journal écrit même en cas d'échec ; versions figées |
| R4 | Séances photo reconstituées depuis les métadonnées XMP ; risque mesuré ; partition alternative sans séance coupée ; biais d'appareil identifié |
| R5 | Planches d'inspection et fiche pré-remplie (`docs/fiche_inspection_R5.md`) |
| `audit_split.py` | Échoue si le dossier est absent ou vide, si une classe est manquante ou inattendue, si une partition est vide ou si une fuite est détectée ; option `--session-gap`. **La partition E0 reste identique, octet pour octet.** |
| `train_cnn_e0.py` | `--seed` appliqué au mélange ; `PYTHONHASHSEED` effectif ; opérations déterministes ; matrices complètes, logits par image, époque retenue, SHA-256 du modèle et versions dans les sorties ; macro-F1 de validation par époque ; options `--bn-momentum` et `--monitor` |
| Critère de sélection | `val_loss` conservé et justifié par écrit (`docs/methodes_E0.md`, section 4) |
| Livrable S3–S4 | Errata (`docs/errata_livrable_S3_S4.md`) |

## Points encore ouverts

- **TensorFlow est bloqué sur le PC de l'équipe** par Smart App Control (Windows 11) depuis le 22 novembre 2026. Les éléments qui demandent TensorFlow n'ont donc **pas encore été exécutés** avec le nouveau script : réentraînement E0 avec sorties complètes, test de répétabilité, **expérience de contrôle BatchNorm**, nouvel export. Les commandes sont prêtes (`docs/methodes_E0.md`).
- Signatures de R1 et R5 ; validation de la décision R4 par l'encadrant.
- R10 : essai sur le Samsung A52 (adb ne détecte toujours pas l'appareil).

## Données et licences

- Long, Hartley, Morris, Brown (2023), *Classification of wheat diseases using deep learning networks with field and glasshouse images*, Plant Pathology 72(3). Données : Zenodo, DOI 10.5281/zenodo.7573133, **CC BY 4.0**.
- Getachew (2021), *Wheat Leaf Dataset*, Mendeley Data, DOI 10.17632/wgd66f8n6h.1, **CC BY 4.0**.

Les images sont présentes dans `data/` mais **exclues du dépôt Git** à cause de leur taille (2,5 Go). Leur intégrité se vérifie avec les empreintes SHA-256 de `out/long2023/metadata.csv` et `out/getachew/metadata.csv`.
