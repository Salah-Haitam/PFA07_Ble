# Avenant D24 : mesures exploratoires sur le Galaxy A35 (changement de téléphone)

**Rédigé le 30 décembre 2026, avant toute mesure sur ce téléphone.** Ni le protocole v3 (`docs/protocole_S8_v3.md`) ni l'avenant D23 (`docs/avenant_S8_v3_telephone.md`) ne sont modifiés. Les mesures du Galaxy A52 (`out/s9/telephone/`) restent telles quelles.

## 1. Motif et statut

Le Samsung Galaxy A52 n'est plus le téléphone de l'équipe. Le téléphone désormais disponible est un **Samsung Galaxy A35 5G** (SM-A356E, Exynos 1380 `s5e8835`, Android 17, API 37, arm64-v8a, 7,6 Go de mémoire). Le plan de rédaction de l'encadrant demande des mesures « sur le matériel effectivement accessible » (§ 6.2) : c'est maintenant celui-ci.

Le modèle final n'existe toujours pas : la campagne S8 attend l'accord de l'encadrant. Les mesures portent sur le **même modèle** que D23 : E1 MobileNetV3 dégelé, graine 42, partition historique `out/long2023_seances60`.

Ces mesures sont **exploratoires**, comme celles de D23. Elles ne choisissent ni le format ni le modèle. Aucune donnée de test n'est lue. Getachew n'est pas touché. Elles ne constituent pas une validation d'usage au champ.

## 2. Ce qui est mesuré : exactement D23

Tout ce qui suit est **repris sans changement** de l'avenant D23 (§§ 2, 3 et 5) :

- **mêmes fichiers d'entrée**, copiés de `out/s9/telephone/` sans être recalculés : lot de 50 images de validation (`lot_parite.csv`, SHA-256 `247aa6cf…`), tenseurs `entrees/`, références PC `reference.json`, script `essai_telephone.sh` ;
- **mêmes modèles** : FP32 `cfe6d4f8…`, FP16 `ac8bb79d…`, INT8 `5f8e32b2…` ;
- **mêmes tolérances**, fixées avant la mesure : probabilités ≤ 1e-3 (FP32, FP16) et ≤ 1e-2 (INT8, contre le INT8 du PC) ; classes 100 % identiques au PC ;
- **même procédure** : 3 sessions séparées de 5 minutes de repos ; latence du moteur seul avec 10 échauffements et 100 mesures, 1 et 4 threads, XNNPACK par défaut, repli déclaré sur les noyaux LiteRT si XNNPACK refuse un graphe ; état de la batterie relevé au début et à la fin ;
- **parité de bout en bout de l'application WheatScan** (`PariteTest`) : tenseur ≤ 2 niveaux, probabilités ≤ 1e-3, classes 100 % ; chaîne fichier → logits sur 2 passages.

Les mesures du A35 ne sont **pas comparées pour choisir** entre les deux téléphones. Le tableau qui les met côte à côte est descriptif.

## 3. Écarts déclarés avant la mesure

1. **Android 17 (API 37).** L'application cible l'API 34 (`targetSdk`) et se compile avec l'API 35. Si l'installation ou le test instrumenté échoue pour cette raison, l'échec est rapporté tel quel ; l'application n'est pas modifiée pour l'occasion sans le déclarer.
2. **Autre puce (Exynos 1380 au lieu du Snapdragon 720G).** Les latences ne sont pas comparables entre les deux téléphones au sens d'une mesure de gain. Pour INT8, l'arrondi entier peut différer d'un moteur à l'autre : le critère reste celui de D23 (INT8 du téléphone contre INT8 du PC).
3. Les écarts 1, 3 et 4 du § 3 de D23 (PNG, état du téléphone non modifié sauf l'écran, délégué) s'appliquent tels quels.

## 4. Fichiers

- Entrées (copies) et résultats : `out/s9/telephone_a35/` (`resultat.md`, `resultat.json`, `resultat_app.md`, `resultat_app.json`).
- Mêmes scripts : `mesures_telephone.py --out out/s9/telephone_a35 --appareil "Samsung Galaxy A35" --avenant docs/avenant_D24_telephone_A35.md` et `O=out/s9/telephone_a35 bash lancer_telephone.sh`. Les valeurs par défaut des scripts restent celles du A52.
