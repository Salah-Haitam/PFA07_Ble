# Protocole S5–S6 : E0 contre E1 (MobileNetV3) et E2 (EfficientNet-B0)

**Rédigé et commité le 22 novembre 2026, AVANT tout entraînement de E1 et E2.** Le commit Git qui contient ce fichier fait foi. Toute modification ultérieure sera datée et justifiée en section 8.

## 1. Questions

- **H1 :** le transfert d'apprentissage (poids ImageNet) améliore-t-il le macro-F1 par rapport au CNN entraîné depuis zéro (E0), avec un corpus modéré (999 images) ?
- **H3 :** quelle architecture compacte offre le meilleur compromis entre qualité (macro-F1), taille et latence ?

Ce que la comparaison **ne** dit **pas** : E1 et E2 changent à la fois l'architecture et l'initialisation par rapport à E0. On compare donc des **solutions complètes**, sans isoler l'effet propre des poids ImageNet (voir l'expertise S3–S4, section 8).

## 2. Ce qui est identique pour tous les modèles

| Élément | Valeur |
|---|---|
| Partition | `out/long2023_seances60` (regroupée par séance photo, R4) : 681 / 161 / 157 images |
| Graines | **42, 43, 44, 45, 46** (5 entraînements par modèle et par variante) |
| Taille d'entrée | 224 × 224 × 3, image entière redimensionnée (bilinéaire), sans recadrage |
| Augmentation | retournement gauche-droite aléatoire, train seulement (comme E0) |
| Lot, optimiseur | 32 images, Adam |
| Perte | entropie croisée sur logits, sans pondération de classes |
| Arrêt anticipé et sélection | sur `val_loss`, patience 6, rechargement du meilleur checkpoint (comme E0) |
| Données de test | **jamais** utilisées pour un choix ; consultées une seule fois, à la fin |
| Getachew | **non utilisé** (réservé à S10) |

La pondération des classes et l'augmentation enrichie ne font **pas** partie de cette comparaison. Elles seront testées ensuite, une seule modification à la fois (ablation).

## 3. Modèles

| Code | Modèle | Normalisation d'entrée |
|---|---|---|
| E0 | CNN de référence (`train_cnn_e0.py`, inchangé), momentum BN 0,9 | pixels / 255 |
| E1 | **MobileNetV3Large** (Keras Applications, poids ImageNet, `include_top=False`) + GAP + Dropout 0,3 + Dense 5 | pixels bruts [0, 255] : le modèle Keras contient sa propre couche de prétraitement (**pas de double normalisation**) |
| E2 | **EfficientNet-B0** (Keras Applications, poids ImageNet, `include_top=False`) + GAP + Dropout 0,3 + Dense 5 | pixels bruts [0, 255] : normalisation intégrée au modèle |

## 4. Deux variantes pour E1 et E2 (gel / dégel)

Chaque entraînement de E1 et E2 se déroule en deux phases, et chaque phase produit une variante évaluée :

1. **Variante « gel »** : le backbone est figé, seule la tête est entraînée. Adam à 1e-3, au plus 30 époques.
2. **Variante « dégel »** : on repart de la meilleure tête, puis on dégèle tout le backbone **sauf les BatchNormalization**, qui restent figées et en mode inférence (statistiques ImageNet). Adam à **1e-5**, au plus 20 époques.

Le backbone est toujours appelé avec `training=False`, si bien que ses BatchNorm ne sont jamais mises à jour. Cela évite le problème de momentum observé sur E0.

## 5. Critères et règles de décision (fixés à l'avance)

- **Critère principal :** macro-F1 sur 5 classes. On rapporte aussi l'accuracy, le F1 par classe, la variante stricte R6 (3 classes communes) et le macro-F1 **par appareil photo**.
- **Choix de la variante (gel ou dégel) et du modèle recommandé :** sur la **moyenne du macro-F1 de validation** des 5 graines, **jamais sur le test**.
- **Comparaison avec E0 sur le test :** écart moyen de macro-F1 sur les 5 graines, avec un **intervalle de confiance à 95 % par bootstrap apparié et stratifié par classe** sur les images de test (2 000 tirages). Les mêmes images sont rééchantillonnées pour tous les modèles, et chaque tirage fait la moyenne des 5 graines. On rapporte aussi l'écart-type entre graines. Un écart dont l'intervalle contient 0 est déclaré **non concluant**.
- **Limite du bootstrap :** il s'agit d'un bootstrap par image. Il ne couvre pas les dépendances entre images d'une même plante, qui restent inconnues (R4).
- **Biais d'appareil :** pour chaque modèle, exactitude septoriose et rouille jaune selon que la photo vient du Nikon ou d'un autre appareil, et taux de rouilles jaunes Nikon prédites septoriose (validation et test réunis).
- **Coût (H3) :** taille du fichier `.tflite` float32 et latence PC (4 threads, 3 × 100 mesures) pour chaque architecture. La latence sur l'A52 sera mesurée en S9.

## 6. Reproductibilité

Tous les entraînements tournent dans le conteneur Docker figé (`Dockerfile`, `requirements.txt`), avec des opérations déterministes et une graine appliquée partout. Les poids ImageNet téléchargés sont identifiés par leur SHA-256 dans chaque `metriques.json`. Le script `lancer_s5s6.sh` enchaîne tous les entraînements et peut reprendre après une interruption.

## 7. Ce qui sera livré

- `out/s5s6/<modele>/seed_<s>/…` : historiques, prédictions par image, métriques complètes, modèles ;
- `out/s5s6/comparaison.json` et `comparaison.md` : tableaux agrégés, intervalles de confiance et biais d'appareil ;
- `out/s5s6/export/` : modèles TFLite, parité et benchmarks.

## 8. Écarts au protocole

**22 novembre 2026, avant tout résultat de E1 et E2 :** l'environnement d'exécution passe du **CPU** (conteneur `Dockerfile`) au **GPU NVIDIA RTX 4070 Laptop** (conteneur `Dockerfile.gpu` : mêmes versions, TensorFlow 2.21.0 avec CUDA installé par pip). Le motif est la durée : environ 3 h sur CPU contre environ 30 min sur GPU. La première exécution CPU avait été arrêtée après le seul E0 de la graine 42 ; ses sorties ont été supprimées, et aucun résultat de E1 ou E2 n'avait été produit.

- **Rien d'autre ne change** (partition, graines, hyperparamètres, règles de décision).
- **Toute la campagne, E0 compris, est exécutée sur GPU**, si bien que la comparaison reste homogène.
- **Répétabilité vérifiée sur GPU :** deux entraînements identiques (E1 et E2, graine 42) donnent des poids identiques bit à bit.
- Les valeurs sur GPU diffèrent légèrement des valeurs sur CPU pour une même graine, car l'ordre des calculs n'est pas le même. Les résultats E0 sur CPU (`out/e0`, `out/e0_seances60`) restent valables, mais ne sont pas mélangés à la campagne.
