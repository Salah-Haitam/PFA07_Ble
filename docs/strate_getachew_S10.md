# Strate « fond de jean / gros plan » de Getachew : critère et procédure (S10)

**Rédigé le 30 décembre 2026, avant toute inspection des 405 images pour cette strate.** Le commit qui contient ce fichier fait foi : le critère, la procédure et l'usage de la strate sont fixés **avant** de regarder les images. Réponse au protocole v2, § 10, et au protocole v3, § 10 (« la strate est définie et ses effectifs gelés avant toute prédiction »).

## 1. Pourquoi une strate

L'inspection R5 (22/11, `docs/fiche_inspection_R5.md`) a montré que Getachew photographie surtout **une feuille en gros plan posée sur un jean**, alors que Long montre le couvert végétal. Une baisse de score sur Getachew mêlera donc l'effet de la maladie et celui du fond. La strate permet de rapporter les résultats séparément selon le fond.

## 2. Critère, fixé avant l'inspection

Chaque image reçoit **un seul** code :

| Code | Strate | Critère |
|---|---|---|
| **J** | fond de jean | du **tissu bleu de type denim** (couleur bleue, texture tissée, couture ou poche) est visible derrière ou autour de la feuille, sur une part notable de l'image |
| **A** | autre fond | aucun tissu bleu visible : sol, papier, main seule, végétation, autre tissu ou fond flou d'une autre couleur |
| **I** | incertain | le fond ne permet pas de trancher (flou, très petite surface, couleur ambiguë) |

Règles :
- seul le **fond** compte ; ni la maladie, ni la qualité de la feuille, ni l'étiquette ne sont jugées ;
- en cas d'hésitation entre J et A, coder **I** ;
- le cadrage « gros plan » n'est pas codé séparément : R5 a montré qu'il concerne presque toutes les images ; la strate porte donc sur le fond.

## 3. Procédure

1. `inspection_strate_getachew.py planches` produit des planches de vignettes (identifiant anonyme sous chaque vignette) à partir de `out/getachew/manifeste_externe_final.csv`, dans l'ordre du manifeste. **Aucun modèle n'est chargé, aucune prédiction n'est calculée.**
2. **Jugement visuel par un assistant IA** (modèle de langage multimodal), déclaré comme tel, comme pour l'inspection R3 (D20, approuvée avec la fiche de gel S7). Il code chaque vignette (J / A / I) dans `out/getachew/strate/codes.csv`.
3. `inspection_strate_getachew.py synthese` compte les effectifs par strate et par classe. Les effectifs sont reportés dans la fiche de gel S10 et **gelés** avant l'évaluation.

## 4. Usage, fixé à l'avance

- Les résultats sur Getachew sont rapportés **globalement**, puis **par strate** (J, A ; I à part), et **avec et sans** les 34 images déjà regardées (R5 et doublons).
- La strate **ne sert à aucune exclusion** et à aucun réglage : toutes les 405 images sont évaluées.
- Les codes ne sont **jamais modifiés** après la première prédiction sur Getachew.

## 5. Limites

Un seul jugement, non humain, sur des vignettes réduites. Le critère « tissu bleu » peut confondre un jean avec un autre tissu bleu. La strate est descriptive.
