# R3 : méthode d'inspection exhaustive des paires limites (clôture S7)

**Rédigée le 4 décembre 2026, avant toute annotation.** Le commit qui contient ce fichier fait foi : les critères, la procédure et les conséquences ci-dessous sont fixés **avant** de regarder les paires. Réponse à la recommandation 2 de l'expertise S7 (« nombre de paires inspectées, critères, désaccords, CSV exhaustif »).

## 1. Statut de l'inspection précédente (correction d'une contradiction)

Le livrable S7 (29/11) parlait à la fois de « verdicts de l'équipe en cours » et de « verdicts définitifs consignés dans `out/r3/verdicts_paires.csv` ». La seconde formulation était **inexacte** : ce fichier ne contient que des **propositions**, faites par une seule personne sur des vignettes réduites, pour les 12 paires les plus proches. Les colonnes de l'équipe y sont vides.

Ce fichier est conservé tel quel (trace historique), mais il **n'est pas** un verdict. Les verdicts R3 sont ceux produits par la procédure ci-dessous, sur les **244 paires**.

## 2. Population inspectée

- **Toutes** les paires de `out/r3/paires_frontiere.csv` : **244 paires** d'images consécutives du même appareil, séparées de **60 à 300 s**, placées dans des **partitions différentes** de la partition principale `out/long2023_seances60`. Aucun échantillonnage.
- Chaque paire reçoit un identifiant stable `P001` à `P244` (ordre croissant de l'écart de temps). Les images sont désignées par leurs identifiants anonymes (`img000749`, etc.).

## 3. Critères de verdict

Chaque annotateur choisit **un seul** code par paire :

| Code | Verdict | Critère (au moins un indice net, et aucun indice contraire) |
|---|---|---|
| **MF** | même feuille | même feuille reconnaissable : forme, déchirure, pliure ou **disposition des lésions** identiques, même sous un autre angle ou un autre cadrage |
| **MP** | même plante, autre feuille | feuilles différentes, mais même plant ou même touffe reconnaissable (même tige, même épi, même agencement des feuilles voisines) |
| **PD** | plante différente | aucun élément commun identifiable entre les deux sujets ; un fond, une lumière ou une parcelle semblables **ne suffisent pas** pour MF ou MP |
| **IN** | incertain | résolution, flou ou cadrage insuffisants pour trancher |

Règles d'application :
- Une ressemblance de **contexte** (même parcelle, même jour, même lumière, même fond) n'est **jamais** à elle seule un motif de MF ou MP. Elle est notée en commentaire (`contexte identique : oui/non`).
- En cas d'hésitation entre deux codes, choisir **le plus prudent** pour l'indépendance : MF plutôt que MP, MP plutôt que PD. L'arbitre applique la même règle.
- Ouvrir l'image originale (chemin donné dans la grille) dès que la vignette ne suffit pas.

## 4. Procédure

1. **Préparation** : `python inspection_r3.py preparer` produit les planches (`out/r3/inspection/planche_NN.jpg`, 8 paires par planche, 31 planches), deux grilles vierges (`grille_annotateur_1.csv`, `grille_annotateur_2.csv`) et la grille d'arbitrage (`arbitrage.csv`).
2. **Rôles anonymes** : deux membres de l'équipe sont **annotateurs**, le troisième est **arbitre**. Les fichiers ne portent aucun nom ; la répartition des rôles n'est pas publiée.
3. **Annotation à l'aveugle** : les planches et les grilles **n'indiquent ni la partition (train / val / test), ni le modèle, ni aucune prédiction**. Seuls l'identifiant de paire, l'écart de temps, l'appareil et la classe (visible de toute façon sur l'image) sont affichés.
4. **Indépendance** : chaque annotateur juge **les 244 paires**, seul, sans se concerter ni voir l'autre grille. Il remplit `verdict` (MF / MP / PD / IN), `contexte_identique` (oui / non) et, s'il le souhaite, `commentaire`.
5. **Synthèse et arbitrage** : `python inspection_r3.py synthese` vérifie les deux grilles et liste les paires en désaccord. L'**arbitre** examine **uniquement ces paires** (image originale si besoin) et inscrit son verdict, avec une courte justification s'il le souhaite, dans `arbitrage.csv`. On relance la synthèse jusqu'au statut **COMPLET**.
6. **Mesure de l'accord** : kappa de Cohen entre les deux annotateurs, sur les 4 codes.

## 5. Conséquences, fixées à l'avance

- **La partition principale ne change pas**, quels que soient les verdicts (`docs/protocole_S7.md`, § 2). Le test interne et Getachew ne sont pas touchés.
- Les paires finales **MF** ou **MP** entre le train et la validation ou le test sont **comptées et listées** (images de validation et de test concernées) dans `out/r3/inspection/synthese_R3.md`. Elles sont déclarées comme **fuite résiduelle mesurée**.
- Si au moins une telle paire existe, une **ré-analyse descriptive** des résultats S5–S6 **sans les images concernées** sera faite en S8, sans aucun choix de modèle, et consignée dans `docs/journal_consultations_test.md`.
- Les paires **PD avec contexte identique** documentent la dépendance de parcelle et de jour, déjà déclarée comme limite. Elle sera étudiée en S8 par la sensibilité jour × appareil (recommandation 3 de l'expertise S7).

## 6. Statut de ce document

| Élément | Valeur |
|---|---|
| Paires à inspecter | 244 |
| Annotateurs | 2 membres de l'équipe, anonymes, plus 1 arbitre pour les désaccords |
| Verdicts produits à la date de rédaction | **0** (inspection à faire) |
| Clôture de R3 | quand `synthese_R3.md` indique 244/244 verdicts finaux, désaccords arbitrés |
