# Rejeu indépendant (expertise S9, recommandation R4) : mode d'emploi pour un autre opérateur

But : qu'une **autre personne**, sur **son** ordinateur, rejoue les contrôles et un entraînement, puis compare ses résultats à ceux du projet. Durée : environ 30 minutes de calcul après l'installation.

## 1. Prérequis

- Windows 10/11 ou Linux, **carte NVIDIA** (8 Go de mémoire vidéo suffisent), pilote récent, **Docker Desktop** (ou Docker + NVIDIA Container Toolkit sous Linux), Git, Python 3.
- 15 Go d'espace libre.

## 2. Récupérer le projet et les données

```
git clone https://github.com/Salah-Haitam/PFA07_Ble.git
cd PFA07_Ble
git log -1 --format=%H          # noter le commit
```

Copier le dossier `data/long2023` (999 images, Long et al. 2023, CC BY 4.0) dans `data/`. Ne **pas** copier `data/getachew`, qui n'est pas nécessaire.

Contrôles d'intégrité, sans GPU :

```
python verifier_gel.py                      # « Tous les documents geles sont intacts »
python -c "import hashlib;[print(hashlib.sha256(open(f'out/long2023_seances60/split_{p}.csv','rb').read()).hexdigest(), p) for p in ('train','val','test')]"
```

## 3. Construire l'environnement avec le verrou complet

`requirements-gpu.txt` ne fixe pas certaines dépendances indirectes. Une reconstruction le 23/12/2026 a installé cuDNN 9.29 au lieu de 9.28 : la phase de dégel a alors donné des logits différents d'au plus 0,05, avec des classes et des macro-F1 identiques (`out/s9/rejeu_environnement_neuf.md`). La reconstruction avec le verrou n'a pas encore été vérifiée : deux essais ont échoué le 23/12 pour des raisons de réseau ; en cas d'échec de téléchargement, relancer simplement la construction. Il faut donc construire avec **`requirements-gpu-verrou.txt`**, qui fixe toutes les versions de l'image d'origine :

```
copy requirements-gpu-verrou.txt requirements-gpu.txt          (Windows ; Linux : cp)
docker build --no-cache -f Dockerfile.gpu -t pfa07-gpu:rejeu .
docker image inspect --format "{{.Id}}" pfa07-gpu:rejeu        # noter l'empreinte
docker run --rm pfa07-gpu:rejeu pip freeze > freeze_rejeu.txt
fc freeze_rejeu.txt requirements-gpu-verrou.txt                 (Linux : diff ; seules les 3 lignes de commentaire diffèrent)
```

Ne **pas** créer de dossier `.keras_cache` : les poids ImageNet sont retéléchargés, et leur empreinte est vérifiée à l'étape 5.

## 4. Rejouer l'entraînement de référence

```
mkdir out\rejeu_operateur\e1_mobilenetv3\seed_42
docker run --rm --gpus all -v "%cd%:/work" -w /work pfa07-gpu:rejeu ^
    python train_transfert.py --arch mobilenetv3 --root data/long2023 --splits out/long2023_seances60 ^
    --out out/rejeu_operateur/e1_mobilenetv3/seed_42 --seed 42 > out\rejeu_operateur\entrainement.log 2>&1
```

(Linux : `-v "$(pwd):/work"` et `\` en fin de ligne.) Durée : environ 2 minutes sur une RTX 4070.

## 5. Comparer

```
python comparer_rejeu.py --rejeu out/rejeu_operateur --out out/rejeu_operateur/comparaison
```

Attendu : `E1 gel | 42 | IDENTIQUE` et `E1 degel | 42 | IDENTIQUE` (poids, époque retenue, historique, prédictions de validation et de test). Vérifier aussi, dans `out/rejeu_operateur/e1_mobilenetv3/seed_42/degel/metriques.json`, que `poids_imagenet_sha256` vaut `88252c55061fd4434ccc4c37fd7bb71c8832e9453190e4d8326a7adf58577411`.

## 6. Ce qu'il faut renvoyer

Le dossier `out/rejeu_operateur/` (sans les fichiers `.keras`), `freeze_rejeu.txt`, l'empreinte de l'image, le modèle de la carte graphique et la version du pilote (`nvidia-smi`), le commit noté à l'étape 2, la date, et le nom de l'opérateur. Si un résultat diffère, le renvoyer tel quel : un écart expliqué vaut mieux qu'un résultat corrigé.

**Note** : les prédictions de test recalculées par ce rejeu concernent l'ancienne partition (D14), déjà consultée en S5–S6. Elles ne servent qu'à vérifier l'identité ; ajouter une ligne au journal `docs/journal_consultations_test.md`.
