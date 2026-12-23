# Rejeu d'E1 (graine 42) dans un environnement neuf, le 23/12/2026

**Opérateur : le même que pour les résultats d'origine, sur la même machine** (RTX 4070 Laptop, pilote 566.07). Ce rejeu ne remplace pas le rejeu par un opérateur indépendant demandé par l'expertise S9 (R4).

## Conditions

- **Clone neuf** du dépôt au commit `ab62897` (code d'origine, non modifié) ; seules les images `data/long2023` et la partition `out/long2023_seances60` sont montées en lecture seule.
- **Image reconstruite sans cache** depuis `Dockerfile.gpu` et `requirements-gpu.txt` : `pfa07-gpu:propre-2026-12-23`, `sha256:da3f37c22addf7d7bb755b82b37f53d3f421c0742f6e43139f6612e4a68ce665` (image d'origine : `sha256:eae8e5d8710485cb04a2c3b839298d199648b7047697beb8d0d16da5847b17c7`).
- **Poids ImageNet retéléchargés** (pas de cache) : empreinte identique, `88252c55061fd4434ccc4c37fd7bb71c8832e9453190e4d8326a7adf58577411`.

## Constat sur l'environnement

`requirements-gpu.txt` ne fixe pas toutes les dépendances indirectes. La reconstruction a installé **cuDNN 9.29.0.40 au lieu de 9.28.1.4** et **NCCL 2.32.7 au lieu de 2.32.6** ; les 55 autres paquets sont identiques (`pip_freeze_image_2026-11-22.txt`, `pip_freeze_image_neuve_sans_verrou.txt`). Le tag d'une image ne garantit donc pas son contenu, comme le signale l'expertise.

## Résultat

| Phase | Poids | Époque retenue | Historique | Prédictions | Écart max des logits | Classes identiques | macro-F1 val / test |
|---|---|---|---|---|---|---|---|
| gel | **identiques bit à bit** | 29 = 29 | identique | identiques | 0 | 100 % | identiques |
| dégel | différents | 15 = 15 | écart max de val_loss 0,0010 | différentes | 0,048 (val), 0,043 (test) | **100 %** (161 + 157 images) | **0,8809 / 0,8715 identiques** |

Interprétation : la phase de gel (backbone figé) ne dépend pas de la version de cuDNN ; la phase de dégel (rétropropagation dans les convolutions) en dépend, au niveau des derniers chiffres. La décision et les scores ne changent pas.

## Correctif

`requirements-gpu-verrou.txt` fixe les 57 paquets de l'image d'origine, y compris cuDNN et NCCL. Une reconstruction avec ce verrou a été tentée deux fois le 23/12 et a échoué pour des raisons de réseau (délai dépassé, puis téléchargement corrompu) : **elle n'est pas encore vérifiée**. Elle fait partie du mode d'emploi du rejeu indépendant (`docs/rejeu_independant.md`).

Fichiers : `sans_verrou/` (comparaison, écarts, journaux ; les fichiers `.keras` ne sont pas conservés).
