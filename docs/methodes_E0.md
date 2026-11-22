# E0 : méthodes, reproductibilité et expérience de contrôle

**Date :** 22 novembre 2026. Ce document complète le livrable S3–S4 et répond aux points de l'expertise.

## 1. Versions figées

Toutes les versions de l'environnement d'entraînement sont dans `requirements.txt` (sortie de `pip freeze`). Les principales :

| Paquet | Version |
|---|---|
| Python | 3.11.9 |
| tensorflow-cpu | 2.21.0 |
| keras | 3.15.1 |
| scikit-learn | 1.9.1 |
| numpy | 2.4.6 |
| pillow | 13.0.0 |
| matplotlib | 3.11.2 |

`reproduire.py --venv-neuf` recrée un environnement à partir de ces versions exactes. À chaque exécution, `reproduire.py` écrit aussi les versions réellement installées dans `out/requirements_execution.txt`, et `train_cnn_e0.py` les recopie dans `metriques_internes.json` (clé `environnement`).

### Portabilité Windows / Linux

Les manifestes publiés le 14 novembre avaient été écrits sous Windows, avec des chemins de la forme `brown_rust\BrownRust1018.png`. Sous Linux, `train_cnn_e0.py` ne pouvait pas les lire, et un audit relancé produisait des octets différents. Le premier lancement sous Docker l'a révélé : le contrôle `SHA256SUMS` de `reproduire.py` a échoué comme prévu. Corrections :

- `audit_split.py` écrit désormais les chemins au format POSIX (`brown_rust/BrownRust1018.png`), trie les fichiers sur ce chemin et fixe les fins de ligne ;
- **vérifié :** l'audit lancé sous Windows et sous Linux (Docker) produit des fichiers **identiques octet pour octet** (manifestes, metadata, effectifs, rapport de fuites, manifeste externe) ;
- **vérifié :** les manifestes contiennent **les mêmes images, dans le même ordre et avec les mêmes identifiants** que la partition publiée ; seul le séparateur change. La partition E0 est donc inchangée ;
- les empreintes de référence (`out/long2023/SHA256SUMS`) correspondent au nouveau format.

### Image Docker

Smart App Control (Windows 11) bloque TensorFlow sur le PC de l'équipe depuis le 22 novembre 2026. Les entraînements sont donc exécutés dans un conteneur Linux construit à partir de `Dockerfile` (Python 3.11.9 et `requirements.txt`) :

```
docker build -t pfa07 .
docker run --rm -e GIT_COMMIT=<commit> -v "<chemin>/projet:/work" pfa07 python reproduire.py
```

## 2. Graine et déterminisme

| Problème relevé (expertise S3–S4) | Correction dans `train_cnn_e0.py` |
|---|---|
| La graine du mélange des lots était **écrite en dur (42)** dans `dataset()` et ignorait `--seed` | `dataset()` reçoit la graine de `--seed`, utilisée pour le mélange **et** pour le retournement aléatoire |
| `PYTHONHASHSEED` était fixé **après** le démarrage de Python, donc sans effet | Si la variable ne vaut pas la graine, le script **se relance lui-même une fois** avec la bonne valeur (sous-processus). La valeur effective est enregistrée dans le JSON. |
| Les opérations TensorFlow n'étaient pas déterministes | `keras.utils.set_random_seed(seed)` et `tf.config.experimental.enable_op_determinism()` ; lectures `tf.data` en mode déterministe |

**Vérification de répétabilité (faite le 22 novembre 2026, Docker, commit `06a6b16`) :** E0 a été entraîné deux fois avec `--seed 42` (`out/e0` et `out/e0_repetition`). Résultat :

- `historique.csv`, `predictions_val.csv` et `predictions_test.csv` sont **identiques octet pour octet**, logits compris ;
- les 28 tenseurs de poids sont **identiques bit à bit** (`sha256_poids` = `ea03ff2de6978f61…` dans les deux cas) ;
- seul le SHA-256 du **fichier** `.keras` diffère, car l'archive enregistre la date d'écriture des poids. C'est pourquoi le JSON contient aussi `sha256_poids`, l'empreinte stable des poids.

**L'entraînement E0 est donc entièrement répétable** dans l'environnement Docker figé.

**Remarque :** l'E0 publié le 14 novembre (Windows, sans déterminisme) n'est pas reproductible bit à bit avec le nouveau code, car le mélange, le déterminisme et la plateforme diffèrent. Il reste la **référence historique** du livrable S3–S4. L'E0 reproductible du 22 novembre devient la **référence de comparaison** pour E1 et E2, entraînés avec le même code et le même environnement.

| E0 | Plateforme | Époque retenue | Macro-F1 val | Accuracy val | Macro-F1 test | Accuracy test | R6 strict |
|---|---|---|---|---|---|---|---|
| Publié (14/11) | Windows | 5 / 11 | 0,389 | 0,464 | 0,482 | 0,562 | 0,601 |
| Reproductible (22/11) | Linux (Docker) | 4 / 10 | **0,449** | 0,490 | **0,484** | 0,536 | 0,573 |

Les deux exécutions donnent un macro-F1 de test très proche (0,482 contre 0,484). L'écart de 0,06 en validation entre deux entraînements de la même recette illustre la **variabilité d'un entraînement à l'autre** à cette taille de jeu de données. Pour comparer E0, E1 et E2, il faudra plusieurs graines.

## 3. Contenu de `metriques_internes.json` (version corrigée)

En plus des macro-F1, accuracies, rapports par classe et de la variante R6 :

- `val.matrice_confusion`, `test.matrice_confusion` : **matrices 5×5 complètes** ;
- `val.predictions_par_classe`, `test.predictions_par_classe` : nombre de prédictions par classe ;
- `selection.epoque_retenue`, `selection.epoques_executees`, `val_loss_retenue`, `val_macro_f1_retenue` ;
- `modele.sha256` : **empreinte du fichier `cnn_e0_best.keras`** ;
- `environnement` : versions et `PYTHONHASHSEED`.

Les **logits par image** sont dans `predictions_val.csv` et `predictions_test.csv` (identifiant, chemin, vraie classe, classe prédite, 5 logits). Les métriques sont calculées **après rechargement** du fichier de poids sauvegardé, c'est-à-dire exactement celui qui sera exporté.

## 4. Choix du critère de sélection du modèle (val_loss)

**Règle fixée à l'avance pour E0, E1 et E2 :** l'arrêt anticipé et le choix du checkpoint se font sur la **perte de validation** (`val_loss`). Le **macro-F1** reste le **critère principal d'évaluation et de comparaison** des modèles.

**Justification :**
1. **Stabilité.** Avec 153 images de validation, le macro-F1 varie par sauts : une seule image qui change de classe modifie le F1 d'une classe rare (19 images) de plusieurs points. La perte est continue et tient compte de la confiance du modèle, donc elle est moins bruitée pour choisir une époque.
2. **Neutralité.** Choisir l'époque qui maximise le macro-F1 de validation reviendrait à optimiser directement le critère de comparaison sur un petit échantillon, avec un risque de sur-ajustement à la validation.
3. **Pratique courante.** La perte de validation est le critère par défaut de l'arrêt anticipé, et il sera **le même pour tous les modèles** (règle annoncée avant E1 et E2).

**Transparence :** le macro-F1 de validation est désormais **enregistré à chaque époque** (`historique.csv`, colonne `val_macro_f1`, et troisième courbe). On peut ainsi vérifier a posteriori si l'époque choisie par `val_loss` est aussi bonne en macro-F1. L'option `--monitor val_macro_f1` existe pour une analyse de sensibilité, mais **ce n'est pas la règle principale**. Pour l'E0 publié du 14 novembre, le macro-F1 par époque n'avait pas été enregistré : cette vérification n'est possible que sur les nouvelles exécutions.

**Vérification a posteriori (E0 reproductible du 22/11) :** macro-F1 de validation par époque : 0,076 ; 0,170 ; 0,313 ; **0,449** ; 0,425 ; 0,337 ; 0,389 ; 0,378 ; 0,257 ; 0,463. L'époque retenue par `val_loss` (époque 4, F1 = 0,449) est à **0,014** du maximum de F1 (époque 10, 0,463). La règle `val_loss` ne pénalise donc pas sensiblement le critère principal. Ce maximum tardif n'est pas utilisé, pour respecter la règle annoncée.

## 5. Expérience de contrôle BatchNorm (momentum 0,99 contre 0,9)

**Question :** le blocage de la validation venait-il du momentum de la BatchNormalization, du mélange absent, ou des deux ? Dans la version publiée, les deux corrections ont été faites l'une après l'autre, et le seul essai « mélange avec momentum 0,99 » ne durait que 6 époques.

**Protocole (une seule variable change) :** même partition (E0), même graine (42), **mélange actif dans les deux cas**, mêmes hyperparamètres, arrêt anticipé sur `val_loss`. Le bras « 0,9 » est l'E0 reproductible (`out/e0`).

```
python train_cnn_e0.py --root data/long2023 --splits out/long2023 --out out/e0 --seed 42 --bn-momentum 0.9
python train_cnn_e0.py --root data/long2023 --splits out/long2023 --out out/controle_bn/momentum_0.99 --seed 42 --bn-momentum 0.99
```

**Mesures à comparer :** val_loss et val_macro_f1 par époque, macro-F1 de validation du modèle retenu, et **distribution des prédictions de validation** (`val.predictions_par_classe`). Une seule classe prédite indique le blocage observé.

**Repère théorique :** avec 22 lots par époque, la part de l'ancienne moyenne glissante encore présente après une époque vaut m²² ≈ **0,80** pour m = 0,99 et ≈ **0,10** pour m = 0,9.

**Observation déjà faite (14 novembre, essai de 6 époques, mélange actif, momentum 0,99) :** en mode évaluation, le modèle prédisait `yellow_rust` pour **toutes** les images, y compris celles du train, alors qu'en mode entraînement les prédictions étaient variées. Ce constat est compatible avec l'hypothèse BatchNorm, mais ne la démontre pas sur un entraînement complet.

**Exécutée le 22 novembre 2026** (Docker, commit `06a6b16`). Résultats :

| Momentum | Époques | Époque retenue | val_loss retenue | Macro-F1 val | Macro-F1 test | Prédictions val par classe (BR, H, PM, S, YR) |
|---|---|---|---|---|---|---|
| **0,9** | 10 | 4 | 1,300 | **0,449** | **0,484** | [38, 22, 24, 49, 20] |
| **0,99** | 7 | 1 | 1,667 | **0,076** | 0,076 | **[0, 0, 0, 0, 153]** |

Effectifs réels de validation : [20, 19, 25, 53, 36].

**Constats :**
1. Avec momentum 0,99, le modèle prédit **yellow_rust pour les 153 images de validation** à chaque époque. La val_loss monte de 1,67 à 6,01, et l'arrêt anticipé coupe à l'époque 7 en gardant l'époque 1.
2. Les courbes **d'entraînement** (perte et accuracy du train) sont **identiques au chiffre près** entre les deux exécutions sur les 7 époques communes. C'est attendu : le momentum ne modifie que les moyennes glissantes utilisées en **évaluation**, pas le calcul en mode entraînement. Les deux modèles apprennent donc exactement la même chose, seule leur évaluation diffère.

**Conclusion :** à mélange, graine et données identiques, **le momentum 0,99 suffit à bloquer l'évaluation**, et le passage à 0,9 suffit à la débloquer. Pour cette configuration (22 lots par époque), la cause est **démontrée**. L'effet propre du mélange reste un contrôle de diagnostic, sans intérêt pour le benchmark : le mélange est de toute façon indispensable, puisque le manifeste est trié par classe.

**Note sur l'exécution :** depuis le 22 novembre 2026, Smart App Control (Windows 11) bloque TensorFlow sur le PC de l'équipe. Toutes les exécutions TensorFlow de ce document ont donc été faites dans le conteneur Docker (section 1).

## 6. Export LiteRT et benchmark PC (R10)

**Exécution :** Docker, commit `04421ad`, sorties dans `out/e0/`.

### Parité Keras / LiteRT (`rapport_parite.json`)

| | Livrable S3–S4 (14/11) | Version corrigée (22/11) |
|---|---|---|
| Échantillon | 50 premières lignes du manifeste (3 classes : 20 BR, 19 H, 11 PM) | **toute la validation : 153 images, 5 classes** |
| Accord des arg-max | 50 / 50 | **153 / 153** (100 % dans chaque classe) |
| Écart maximal des logits | 4,8×10⁻⁶ | 1,0×10⁻⁵ |
| Plus petite marge entre les deux premiers logits | non mesurée | 0,0052, soit environ 500 fois l'écart maximal : aucune prédiction n'est à la limite |

Le script échoue désormais si une classe manque dans l'échantillon, si `--img` ne correspond pas à l'entrée du modèle, ou si le nombre de sorties ne correspond pas au nombre de classes. `--n K` permet un échantillon **stratifié** fixé à l'avance, dont les identifiants sont listés dans le rapport.

### Contrat Android (`android_contrat.json`)

La taille d'entrée, le type et le nombre de sorties sont **lus dans le modèle exporté**, et non plus écrits en dur. Le contrat contient aussi l'empreinte SHA-256 du fichier `.tflite`, pour que l'application vérifie qu'elle charge le bon modèle.

**Limite qui demeure :** la parité porte sur des tenseurs préparés sur PC. Elle ne vérifie ni l'orientation EXIF, ni le décodage, ni le redimensionnement faits par Android. Ces points restent à contrôler sur le téléphone, à partir des mêmes fichiers image.

### Benchmark PC (`benchmark_cnn_e0_float32_{1,4}t.json`)

`benchmark_pc.py` lit maintenant la forme et le type d'entrée dans le modèle. Pour un modèle INT8, l'entrée est quantifiée avec l'échelle et le zéro du modèle. **Testé** sur un modèle INT8 de test : entrée int8, 0,28 Mo, médiane de 1,3 ms avec 4 threads. Le script fait 3 répétitions de 100 mesures et enregistre les durées brutes, la plateforme, la charge CPU et le SHA-256 du modèle.

| Threads | Médiane | P95 | Min / max | Médianes des 3 répétitions |
|---|---|---|---|---|
| 1 | 9,8 ms | 10,7 ms | 8,8 / 14,3 ms | 9,77 ; 9,69 ; 9,81 |
| 4 | 3,2 ms | 4,1 ms | 2,7 / 6,5 ms | 3,24 ; 3,25 ; 3,10 |

Les trois répétitions sont très stables (écart inférieur à 0,2 ms). La charge moyenne enregistrée (environ 23 sur 32 cœurs pendant la première minute) est celle de la machine virtuelle de Docker : elle inclut l'entraînement terminé juste avant, ce qui illustre l'intérêt de l'enregistrer. Ces mesures concernent le PC (conteneur Linux sur le processeur de l'équipe) et **ne remplacent pas la mesure sur le Samsung A52**.
