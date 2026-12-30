# Avenant D26 : le modèle final sur le Galaxy A35 et dans WheatScan

**Rédigé le 30 décembre 2026, avant toute mesure du modèle final sur le téléphone.** Il reprend D23 et D24, qui demandaient de refaire ces mesures « sur le modèle final ». Ni le protocole v3, ni D23, ni D24 ne sont modifiés. Les mesures du modèle intermédiaire (`out/s9/telephone/`, `out/s9/telephone_a35/`) restent telles quelles.

## 1. Modèle mesuré

- **Modèle retenu par la campagne S8** : référence E1 dégelée, partition D22, au format **FP16** (règle du § 8 du protocole v3).
- **Graine 42**, par convention : c'est la première graine, et celle de D23 et D24. Ce n'est pas un choix sur résultat. Il faut toutefois le noter : c'est aussi la graine dont le macro-F1 de validation est le plus haut (0,655). Les 4 autres graines ne sont pas embarquées.
- Fichiers : Keras `out/s9/campagne/reference/seed_42/degel/modele.keras` (SHA-256 `413d384b…`) ; FP32 `out/s9/quantification/seed_42/modele_fp32.tflite` (`157d0b5a…`). Le FP16 et l'INT8 sont reconvertis par `mesures_telephone.py preparer`, avec les réglages de `quantifier.py`. Leur empreinte est comparée à celle de `quantification.json` (FP16 `c25dd52a…`, INT8 `7b2b0a29…`), et tout écart est rapporté.
- Calibration gelée de la graine 42 : T = 1,821, t = 0,3617 (`out/s9/h5/calibration_gelee.json`).

## 2. Ce qui est mesuré

Même procédure, mêmes tolérances et même téléphone que D24 (Samsung Galaxy A35 5G, SM-A356E), avec une seule différence :

- **Lot de parité** : 50 images de la **validation D22** (`out/long2023_composantes300/split_val.csv`), 10 par classe, graine 20261206. Il remplace le lot de la validation D14, que le modèle final n'utilise pas. Le calibrage INT8 est tiré du train D22 (240 images). C'est le même tirage que dans `quantifier.py`.
- Formats FP32, FP16 et INT8, 3 sessions séparées de 5 minutes de repos, latence du moteur seul (1 et 4 threads), mémoire maximale.
- Tolérances, fixées avant la mesure : probabilités ≤ 1e-3 (FP32, FP16) et ≤ 1e-2 (INT8, contre l'INT8 du PC) ; classes 100 % identiques au PC.

Aucune donnée de test n'est lue. Getachew n'est pas touché. **Aucun choix ne découle de ces mesures** : le format FP16 est déjà fixé par la campagne S8.

## 3. Mise à jour de WheatScan

L'application remplace le modèle intermédiaire (E1 graine 42, D14, FP32) par le **modèle final FP16, graine 42**, et ses seuils d'affichage provisoires (0,40 et 0,70) par la **règle H5 gelée** :

- probabilités calibrées : softmax(logits / T), avec T = 1,821 ;
- si la probabilité maximale calibrée est **< t = 0,3617**, l'application **s'abstient**. Elle demande alors une autre photo et n'affiche aucune maladie ;
- sinon, elle affiche la classe et sa probabilité calibrée.

Le contrôle de qualité d'entrée (luminance) est conservé. La parité de bout en bout (`PariteTest`) est refaite sur le nouveau lot, avec les tolérances de D24.

Rappel : la calibration gelée dégrade l'ECE sur le test interne (0,08 → 0,14). La probabilité affichée **n'est donc pas une garantie**. L'application doit continuer à le dire.

## 4. Statut

Exploratoire, comme D23 et D24. Ces mesures ne constituent ni une validation du modèle au champ, ni un diagnostic agronomique.
