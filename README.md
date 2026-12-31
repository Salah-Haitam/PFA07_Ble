# PFA 07 : Reconnaissance des maladies foliaires du blé (version propre du projet)

**Équipe G1–MLY :** IKTACHE Chouaib, ZAKI Rim, HAITAM Salah-Eddine. **Encadrant :** Pr. Mohammed MESTARI (EMSI).
**État (31/12/2026) :** campagne finale, test externe et application Android terminés.

| Résultat final (E1 MobileNetV3 dégelé, partition D22, 5 graines) | Valeur |
|---|---|
| Macro-F1 validation / test interne | 0,632 ± 0,023 / 0,643 ± 0,022 |
| Test externe Getachew : exactitude / macro-F1 (3 classes) | 0,343 ± 0,078 / 0,374 ± 0,048 |
| Modèle embarqué | FP16, 6,05 Mo ; 50/50 classes identiques au PC sur Galaxy A35 |

**Le modèle ne se transfère pas à un autre corpus : WheatScan est une démonstration technique, pas un outil de diagnostic.**

Classification de photos de feuilles de blé en **5 classes** (saine, rouille brune, oïdium, septoriose, rouille jaune), puis export **LiteRT** pour un smartphone Android.

## Contenu

```
projet/
├── README.md                     ce fichier
├── requirements.txt              versions EXACTES de l'environnement (pip freeze)
├── audit_split.py                audit des images + partition par groupes (contrôles bloquants)
├── manifest_externe.py           manifeste final du corpus externe Getachew (405 images)
├── analyse_independance.py       R4 : séances photo (métadonnées XMP) et risque de fuite
├── analyse_par_appareil.py       R4 : performances par appareil photo (biais d'appareil, tests de Fisher)
├── sensibilite_seances.py        R3 (S7) : sensibilité du seuil de séance, paires limites à inspecter
├── inspection_r3.py              R3 : échantillon de 60 paires, contrôle SIFT, synthèse D20
├── revue_r3_humaine.py           R3 : revue humaine à deux lecteurs et un arbitre, avec témoins (D21)
├── estimation_r3.py              R3 : taux de fuite selon le plan de sondage stratifié
├── recalcul_sans_img000054.py    R3 : macro-F1 de validation recalculé sans l'image de la paire P081
├── graphe_fuites.py              R3 / D22 : graphe « même plante possible », composantes, partition sans composante coupée
├── train_transfert.py            S5–S6 : E1 MobileNetV3 et E2 EfficientNet-B0 (ImageNet), phases gel puis dégel ; options S8 (A, B, C, --sans-test)
├── comparer_modeles.py           S5–S6 : comparaison multi-graines E0 / E1 / E2 (macro-F1, rappels, bootstrap)
├── lancer_s5s6.sh                campagne S5–S6 : 3 modèles × 5 graines, comparaison, export, benchmark (Docker)
├── rejouer_s5s6.sh               rejeu des entraînements S5–S6 dans le conteneur GPU du 22/11 (sorties dans out/s8/rejeu_s5s6/)
├── comparer_rejeu.py             compare un rejeu aux résultats d'origine (poids, époque, prédictions)
├── comparer_variantes.py         S8 : seuil d'adoption (gelé avant les essais), décision A / B / A+B, contrôle C, bootstrap
├── evaluer_modele.py             prédiction unique et journalisée du test, après la décision
├── h2_robustesse.py              H2 : 7 perturbations × 2 intensités
├── h5_calibration.py             H5 : température, ECE sur 15 tranches, Brier, log-loss, abstention, hors pli
├── quantifier.py                 FP16 / INT8 : manifeste de calibration (train), export, écarts au FP32
├── lancer_s8.sh                  campagne S8 (protocole v3), verrouillée sans accord de l'encadrant
├── incertitude_par_seance.py     R4 (S7) : écarts par graine, bootstrap par séance
├── inspection_visuelle.py        R5 : planches d'inspection Long / Getachew et doublons
├── train_cnn_e0.py               E0 : CNN de référence (graine effective, sorties complètes)
├── export_tflite.py              export LiteRT float32, parité Keras / TFLite, contrat Android
├── benchmark_pc.py               latence par image sur PC
├── preparer_essai_android.py     R9 : premier essai Android FP32 sur 10 images de validation fixes (tenseurs, références PC)
├── comparer_android.py           R9 : compare les sorties du Galaxy A52 aux références PC (logits, classes, latence)
├── mesures_telephone.py          Galaxy A52 : lot de parité, FP16/INT8, références PC, comparaisons (moteur et application)
├── lancer_telephone.sh           Galaxy A52 : envoi, 3 sessions séparées de 5 min, récupération des sorties
├── preparer_parite_app.py        copie les 50 PNG du lot de parité dans le test instrumenté de WheatScan
├── evaluer_getachew.py           S10 : évaluation externe unique sur Getachew (déjà faite, ne pas relancer)
├── filtre/                       D27 : filtre « est-ce du blé ? » (téléchargement, extraction, entraînement)
├── WheatScan/                    application Android native (Kotlin, Compose, CameraX, LiteRT), inférence locale
├── reproduire.py                 R2 : rejoue toute la chaîne et écrit un journal vérifiable
├── Dockerfile                    environnement Linux figé (Python 3.11.9 + requirements.txt)
├── data/
│   ├── long2023/                 999 images, 5 dossiers de classes (Long et al. 2023, CC BY 4.0)
│   └── getachew/                 407 images, 3 dossiers (Getachew 2021, CC BY 4.0)
├── out/
│   ├── long2023/                 audit + partition E0 (split_*.csv, SHA256SUMS de référence)
│   ├── long2023_seances60/       R4 : partition alternative regroupée par séance photo (D14)
│   ├── long2023_composantes300/  D22 : partition par composantes (300 s), utilisée pour la campagne finale
│   ├── getachew/                 audit externe + manifeste final
│   ├── r4/                       R4 : analyse des séances (json, csv)
│   ├── r5/                       R5 : planches d'inspection (png)
│   ├── e0/                       E0 reproductible (Docker, 22/11) : modèle, TFLite, métriques complètes, logits
│   ├── e0_repetition/            seconde exécution identique (preuve de répétabilité)
│   ├── controle_bn/momentum_0.99/ expérience de contrôle BatchNorm
│   ├── e0_seances60/             E0 réentraîné sur la partition par séance (R4)
│   ├── e0_publie_2026-11-14/     E0 tel que publié dans le livrable S3–S4 (référence historique)
│   ├── s9/telephone/             mesures exploratoires sur le Galaxy A52 : moteur (resultat.md) et application (resultat_app.md)
│   ├── s9/telephone_a35/         mêmes mesures sur le Galaxy A35 (D24, changement de téléphone)
│   ├── s9/telephone_final_a35/   mesures du modèle final sur le Galaxy A35 (D26)
│   ├── s10/                      évaluation externe Getachew
│   ├── filtre_d27/               résultats du filtre « est-ce du blé ? » (D27)
│   └── journal_execution.txt     dernier journal de reproduire.py
└── docs/
    ├── avenant_R1_changement_culture.md   R1 (à signer)
    ├── decision_R4_independance.md        R4 (à valider)
    ├── fiche_inspection_R5.md             R5 (à signer)
    ├── methodes_E0.md                     versions, graine, critère de sélection, contrôle BatchNorm
    ├── protocole_S5_S6.md, protocole_S7.md, protocole_S8.md   protocoles commités avant les essais
    ├── protocole_S8_v2.md                 protocole S8 révisé après l'expertise S8 (la version 1 est conservée)
    ├── protocole_S8_v3.md                 protocole S8 révisé après l'expertise S9 (partition D22 ; v1 et v2 conservées)
    ├── decision_D22_partition_composantes.md   écart à D14 : partition par composantes (proposée)
    ├── registre_decisions_suite.md        décisions postérieures au registre gelé du 06/12 (D21 à D27)
    ├── avenant_S8_v3_telephone.md         mesures exploratoires sur le Galaxy A52 et application WheatScan (D23)
    ├── avenant_D24_telephone_A35.md       mêmes mesures sur le Galaxy A35 (D24)
    ├── avenant_D26_modele_final_telephone.md   modèle final sur le téléphone (D26)
    ├── avenant_D27_filtre_hors_sujet.md   filtre des photos sans blé (D27)
    ├── methode_R3_inspection.md           inspection des paires limites (R3, D17 à D20)
    ├── methode_R3_revue_humaine.md        revue humaine des 60 paires R3 (D21)
    ├── registre_decisions.md              décisions D01–D20 et règles de modification du protocole
    ├── fiche_gel_S7.md                    empreintes SHA-256 des documents gelés (python verifier_gel.py)
    └── journal_consultations_test.md      chaque consultation du test interne et de Getachew
```

## Installation

```
python -m venv .venv
.venv\Scripts\activate            (Windows)   |   source .venv/bin/activate   (Linux/macOS)
pip install -r requirements.txt
```

## Reproduire

**Avec Docker (méthode utilisée pour les résultats du 22/11)** :

```
docker build -t pfa07 .
docker run --rm -e GIT_COMMIT=<commit> -v "<chemin>/projet:/work" pfa07 python reproduire.py
```

**Sans Docker** (environnement Python installé avec `requirements.txt`) :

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

## Résultats E0

| Mesure | E0 publié (14/11, Windows) | **E0 reproductible (22/11, Docker)** |
|---|---|---|
| Époque retenue (val_loss) | 5 / 11 | 4 / 10 |
| Macro-F1 validation | 0,389 | **0,449** |
| Macro-F1 test interne | 0,482 | **0,484** |
| Accuracy validation / test | 0,464 / 0,562 | 0,490 / 0,536 |
| Macro-F1 strict, 3 classes communes (R6) | 0,601 | 0,573 |
| Export LiteRT float32 | 1,042 Mo ; accord 50/50 (3 classes couvertes) | 1,04 Mo ; **accord 153/153 sur toute la validation (5 classes)** ; écart max 1,0×10⁻⁵ |
| Latence PC, médiane / P95, 1 thread | 14,1 / 27,7 ms (1 × 100 mesures) | 9,8 / 10,7 ms (3 × 100 mesures, traces brutes en JSON) |
| Latence PC, médiane / P95, 4 threads | 2,9 / 5,2 ms (1 × 100 mesures) | 3,2 / 4,1 ms (3 × 100 mesures, traces brutes en JSON) |

- **Répétabilité :** deux entraînements avec `--seed 42` donnent des poids **identiques bit à bit** et des prédictions identiques octet pour octet.
- **Contrôle BatchNorm :** avec momentum 0,99, toutes les images de validation sont prédites yellow_rust (macro-F1 0,076), contre 0,449 avec 0,9, à mélange et graine identiques. La cause est démontrée.
- L'E0 reproductible sert de **référence de comparaison pour E1 et E2**. Détails dans `docs/methodes_E0.md`.

**R4 :** 46 % des images de validation et de test de la partition E0 ont une « sœur » de la même séance photo dans le train. **E0 réentraîné sur la partition par séance** (`out/e0_seances60`), où aucune séance n'est coupée, obtient un macro-F1 de **0,576 en validation** et **0,567 en test**. **Le score ne diminue pas dans cette expérience** ; comme les images de test ont changé en même temps et qu'il n'y a qu'une exécution par partition, cela **ne prouve pas** l'absence d'effet de la fuite (voir `docs/decision_R4_independance.md`, section 6).

## Corrections apportées dans cette version

| Point | Correction |
|---|---|
| R1 | Projet d'avenant rédigé (`docs/avenant_R1_changement_culture.md`), à signer |
| R10 (export, PC) | Parité sur les 153 images de validation (5 classes), résultats par classe ; contrat Android déduit du modèle (taille, type, sorties, sha256) ; `benchmark_pc.py` lit le type d'entrée (testé en INT8), fait des répétitions et écrit les traces brutes en JSON |
| R2 | Dépôt Git ; `reproduire.py` couvre toute la chaîne ; journal écrit même en cas d'échec ; versions figées ; Dockerfile ; sorties identiques sous Windows et Linux ; répétabilité vérifiée |
| R4 | Séances photo reconstituées depuis les métadonnées XMP ; risque mesuré ; partition alternative sans séance coupée ; E0 réentraîné dessus ; **biais d'appareil mesuré** : exactitude septoriose 0,86 (Nikon) contre 0,30 (iPhone 7), p < 0,0001 |
| R5 | Planches d'inspection et fiche pré-remplie (`docs/fiche_inspection_R5.md`) |
| `audit_split.py` | Échoue si le dossier est absent ou vide, si une classe est manquante ou inattendue, si une partition est vide ou si une fuite est détectée ; option `--session-gap`. **La partition E0 reste identique, octet pour octet.** |
| `train_cnn_e0.py` | `--seed` appliqué au mélange ; `PYTHONHASHSEED` effectif ; opérations déterministes ; matrices complètes, logits par image, époque retenue, SHA-256 du modèle et versions dans les sorties ; macro-F1 de validation par époque ; options `--bn-momentum` et `--monitor` |
| Critère de sélection | `val_loss` conservé et justifié par écrit (`docs/methodes_E0.md`, section 4) |

## Points encore ouverts

- **TensorFlow est bloqué sous Windows** par Smart App Control sur le PC de l'équipe : les entraînements passent par Docker (`Dockerfile`).
- Signatures de R1 et R5 ; validation de la décision R4 par l'encadrant. La partition par séance (D14) a servi à S5–S6, puis a été remplacée par la partition D22 pour la campagne finale.
- Le modèle ne se transfère pas à Getachew et reconnaît mal les feuilles saines : il faut des photos plus variées, puis un nouveau corpus externe pour confirmer tout progrès.
- Le filtre « est-ce du blé ? » refuse à tort environ 1 gros plan de feuille malade sur 7.

## Données et licences

- Long, Hartley, Morris, Brown (2023), *Classification of wheat diseases using deep learning networks with field and glasshouse images*, Plant Pathology 72(3). Données : Zenodo, DOI 10.5281/zenodo.7573133, **CC BY 4.0**.
- Getachew (2021), *Wheat Leaf Dataset*, Mendeley Data, DOI 10.17632/wgd66f8n6h.1, **CC BY 4.0**.

Les images sont présentes dans `data/` mais **exclues du dépôt Git** à cause de leur taille (2,5 Go). Leur intégrité se vérifie avec les empreintes SHA-256 de `out/long2023/metadata.csv` et `out/getachew/metadata.csv`.

## Résultats S5–S6 (22/11, GPU, 5 graines, partition par séance)

| Variante | Macro-F1 val | Macro-F1 test | Écart test avec E0 (IC 95 %) |
|---|---|---|---|
| E0 | 0,577 ± 0,076 | 0,629 ± 0,056 | — |
| E1 MobileNetV3 dégelé (**retenu sur la validation**) | **0,867 ± 0,012** | 0,835 ± 0,023 | +0,206 [+0,145 ; +0,270] |
| E2 EfficientNet-B0 dégelé | 0,835 ± 0,014 | 0,858 ± 0,006 | +0,229 [+0,166 ; +0,297] |

Détails : `out/s5s6/comparaison.md`, protocole `docs/protocole_S5_S6.md`. Les modèles `.keras` de la campagne (565 Mo) sont dans `out/s5s6/` mais pas dans Git.

## Résultats S8 (30/12, partition sans fuite D22, 5 graines)

| Modèle | Macro-F1 validation | Décision |
|---|---|---|
| **E1 dégelé (référence, retenu)** | **0,632 ± 0,023** | seuil d'adoption des variantes : 0,655 |
| A : pondération des classes | 0,620 ± 0,050 | non adoptée |
| B : augmentation | 0,611 ± 0,025 | non adoptée |
| C : sans ImageNet | 0,098 | contrôle en échec (une seule classe prédite) |

Test interne, lu une seule fois : macro-F1 **0,643 ± 0,022**, mais 65 feuilles saines sur 95 prédites oïdium. Format retenu : **FP16** (6,05 Mo) ; INT8 rejeté (macro-F1 de 0,21 à 0,24). Le modèle est sensible au flou et à la compression JPEG. Test externe Getachew, lu une seule fois : exactitude **0,343**, macro-F1 sur 3 classes **0,374 ± 0,048** (`out/s10/getachew/resultats.md`) ; le modèle ne se transfère pas.

Détails : `out/s9/campagne/decision.md`, `out/s9/h2/`, `out/s9/h5/`, `out/s9/quantification/`, `out/s9/h2_test/`, `out/s9/h5_test/` ; protocole `docs/protocole_S8_v3.md` ; fiche de gel de l'évaluation externe `docs/fiche_gel_S10.md`.

## Téléphone et application (24/12, Galaxy A52, exploratoire)

Avenant au protocole : `docs/avenant_S8_v3_telephone.md` (D23). Modèle : E1 dégelé, partition D14, graine 42 (pas le modèle final). Lot : 50 images de validation, 10 par classe.

| Mesure | Résultat | Détails |
|---|---|---|
| Moteur seul, FP32 et FP16 : parité téléphone / PC | 50/50 classes identiques dans les 3 sessions, écart des probabilités ≤ 2,3e-6 | `out/s9/telephone/resultat.md` |
| Moteur seul, INT8 | **non conforme** : 45/50 classes identiques au PC, 25/50 justes (43/50 en FP32) ; XNNPACK refuse le graphe, 35 ms | idem |
| Latence du moteur, 4 threads (médiane) | FP32 11 à 12 ms, FP16 11 à 13 ms, mémoire 32 à 38 Mo | idem |
| Application WheatScan : parité de bout en bout (PNG → décodage → 224 × 224 → logits) | tenseur d'entrée **identique au bit près** à TensorFlow, 50/50 classes, écart des probabilités 2e-6 | `out/s9/telephone/resultat_app.md` |
| Application : chaîne complète (médiane) | 48 ms, dont 20 ms d'inférence | idem |

L'application est décrite dans `WheatScan/README.md`.

**Changement de téléphone (30/12, D24).** Le Galaxy A52 n'étant plus disponible, les mêmes mesures ont été refaites à l'identique sur un **Galaxy A35 5G** (SM-A356E, Exynos 1380, Android 17), selon `docs/avenant_D24_telephone_A35.md`, écrit avant la mesure. Résultats : `out/s9/telephone_a35/resultat.md` et `resultat_app.md`. Les deux téléphones ne sont pas comparés pour choisir.

| Mesure | Galaxy A52 (24/12) | Galaxy A35 (30/12) |
|---|---|---|
| FP32 et FP16 : classes identiques au PC, 3 sessions | 50/50 | 50/50 |
| Écart max. des probabilités FP32 / FP16 | 2,0e-6 / 2,3e-6 | 2,6e-6 / 2,1e-6 |
| Sorties identiques d'une session à l'autre | oui (écart 0) | FP32 / FP16 : écart des logits ≤ 9,1e-6 ; INT8 : 0 |
| INT8 | non conforme : 45/50, 25/50 justes | non conforme : 45/50, 25/50 justes |
| Latence médiane FP32, 4 threads / 1 thread | 11 à 12 ms / 19 ms | 8,4 à 13,8 ms / 21 à 22 ms |
| Mémoire max. FP32 / FP16 / INT8 | 38 / 32 / 14 Mo | 41 à 44 / 36 à 38 / 14 à 17 Mo |
| Application : tenseur, classes, écart des probabilités | 0 niveau, 50/50, 2,0e-6 | 0 niveau, 50/50, 1,4e-6 |
| Application : chaîne complète (médiane), dont inférence | 48 ms, dont 20 ms | 60 ms, dont 24 ms |

**Modèle final (30/12, D26).** Mesures refaites sur le Galaxy A35 avec le modèle retenu : 50/50 classes identiques au PC en FP32 et FP16 (écart des probabilités ≤ 2,7e-6), INT8 non conforme (48/50), chaîne complète de l'application 60 ms environ. Détails : `out/s9/telephone_final_a35/`.

## Application Android

Le dossier `WheatScan/` contient l'application de démonstration **WheatScan** (Kotlin, Jetpack Compose, CameraX, LiteRT). Elle photographie ou importe une feuille et la classe **sur le téléphone, sans réseau** (seule permission : la caméra), avec le modèle retenu par la campagne S8 (E1 dégelé, D22, FP16, graine 42 : `app/src/main/assets/modele_e1_d22_fp16.tflite`). Elle applique la température et le seuil d'abstention gelés : si le modèle n'est pas assez sûr, elle n'affiche aucune maladie.

**Filtre « est-ce du blé ? » (version 1.4, D27).** Avant le diagnostic, un second modèle refuse les photos sans blé : 98,3 % de 2 548 photos COCO et 92,7 % de 220 feuilles d'autres plantes refusées, 94,5 % de 289 photos de blé d'une autre source acceptées. Méthode et limites : `docs/avenant_D27_filtre_hors_sujet.md`, `out/filtre_d27/resultat.md`.

Tout est dans **[`WheatScan/README.md`](WheatScan/README.md)** : écrans, modèle et prétraitement identique à l'entraînement, performances mesurées, compilation et installation, tests (sur PC et sur le téléphone), structure du code, choix techniques et limites.
