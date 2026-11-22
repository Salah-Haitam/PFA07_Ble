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

**Vérification prévue (répétabilité) :** lancer deux fois `train_cnn_e0.py --seed 42` et comparer les empreintes SHA-256 des modèles et les macro-F1 (voir la section 5 pour l'état d'exécution).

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

## 5. Expérience de contrôle BatchNorm (momentum 0,99 contre 0,9)

**Question :** le blocage de la validation venait-il du momentum de la BatchNormalization, du mélange absent, ou des deux ? Dans la version publiée, les deux corrections ont été faites l'une après l'autre, et le seul essai « mélange avec momentum 0,99 » ne durait que 6 époques.

**Protocole (une seule variable change) :** même partition (E0 publiée), même graine (42), **mélange actif dans les deux cas**, mêmes hyperparamètres, arrêt anticipé sur `val_loss`.

```
python train_cnn_e0.py --root data/long2023 --splits out/long2023 --out out/controle_bn/momentum_0.90 --seed 42 --bn-momentum 0.9
python train_cnn_e0.py --root data/long2023 --splits out/long2023 --out out/controle_bn/momentum_0.99 --seed 42 --bn-momentum 0.99
```

**Mesures à comparer :** val_loss et val_macro_f1 par époque, macro-F1 de validation du modèle retenu, et **distribution des prédictions de validation** (`val.predictions_par_classe`). Une seule classe prédite indique le blocage observé.

**Repère théorique :** avec 22 lots par époque, la part de l'ancienne moyenne glissante encore présente après une époque vaut m²² ≈ **0,80** pour m = 0,99 et ≈ **0,10** pour m = 0,9.

**Observation déjà faite (14 novembre, essai de 6 époques, mélange actif, momentum 0,99) :** en mode évaluation, le modèle prédisait `yellow_rust` pour **toutes** les images, y compris celles du train, alors qu'en mode entraînement les prédictions étaient variées. Ce constat est compatible avec l'hypothèse BatchNorm, mais ne la démontre pas sur un entraînement complet.

**État d'exécution au 22 novembre 2026 : NON EXÉCUTÉE.** Sur le PC de l'équipe, **Smart App Control (Windows 11) est passé en mode actif** et bloque le chargement des bibliothèques de TensorFlow (« An Application Control policy has blocked this file »). Les commandes ci-dessus sont prêtes. Elles seront lancées dès que TensorFlow pourra s'exécuter (autre machine, WSL2, Google Colab, ou décision de l'équipe sur Smart App Control).

| Momentum | Époque retenue | val_loss | Macro-F1 val | Prédictions val par classe |
|---|---|---|---|---|
| 0,9 | *à remplir* | | | |
| 0,99 | *à remplir* | | | |
