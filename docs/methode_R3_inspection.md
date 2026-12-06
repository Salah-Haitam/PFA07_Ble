# R3 : méthode d'inspection des paires limites (clôture S7)

**Rédigée le 4 décembre 2026, modifiée le 5 décembre 2026 (écart D19, section 7) et le 6 décembre 2026 (écart D20, section 8).** Le commit qui contient ce fichier fait foi : les critères, l'échantillon, la procédure et les conséquences ci-dessous sont fixés **avant** de regarder les paires. Réponse à la recommandation 2 de l'expertise S7 (« nombre de paires réellement inspectées, critères des verdicts, désaccords ; CSV exhaustif, identifiants anonymisés et synthèse des jugements »).

## 1. Statut de l'inspection précédente (correction d'une contradiction)

Le livrable S7 (29/11) parlait à la fois de « verdicts de l'équipe en cours » et de « verdicts définitifs consignés dans `out/r3/verdicts_paires.csv` ». La seconde formulation était **inexacte** : ce fichier ne contient que des **propositions**, faites par une seule personne sur des vignettes réduites, pour les 12 paires les plus proches. Les colonnes de l'équipe y sont vides.

Ce fichier est conservé tel quel (trace historique), mais il **n'est pas** un verdict. Les verdicts R3 sont ceux produits par la procédure ci-dessous.

## 2. Population et échantillon

- **Population** : les **244 paires** de `out/r3/paires_frontiere.csv`, c'est-à-dire les images consécutives du même appareil, séparées de **60 à 300 s**, placées dans des **partitions différentes** de la partition principale `out/long2023_seances60`. Chaque paire a un identifiant stable `P001` à `P244` (ordre croissant de l'écart de temps). Les images sont désignées par leurs identifiants anonymes (`img000749`, etc.).
- **Échantillon inspecté** : **60 paires tirées au hasard**, soit 25 % de la population et cinq fois les 12 paires de S7.
  - Tirage **stratifié** par écart de temps, proportionnel à la taille des strates : **27** paires parmi les 110 de 60 à 120 s, **33** parmi les 134 de 120 à 300 s.
  - Graine fixée **avant** le tirage : **20261205**. Le tirage n'utilise **que l'écart de temps**, jamais la partition ni aucune prédiction. Il est reproductible (`inspection_r3.py`, fonction `echantillon`).
  - Liste des paires tirées : `out/r3/inspection/echantillon.csv`.
- **Justification de la taille.** Si aucune paire de l'échantillon n'est une fuite (MF ou MP), le taux de fuite parmi les 244 paires est inférieur à **5 % environ** avec 95 % de confiance (règle de trois : 3 / 60). Si des fuites sont trouvées, leur proportion est rapportée comme une estimation, avec son incertitude, et les images concernées sont listées.

## 3. Critères de verdict

Chaque annotateur choisit **un seul** code par paire :

| Code | Verdict | Critère (au moins un indice net, et aucun indice contraire) |
|---|---|---|
| **MF** | même feuille | même feuille reconnaissable : forme, déchirure, pliure ou **disposition des lésions** identiques, même sous un autre angle ou un autre cadrage |
| **MP** | même plante, autre feuille | feuilles différentes, mais même plant ou même touffe reconnaissable (même tige, même épi, même agencement des feuilles voisines) |
| **PD** | plante différente | aucun élément commun identifiable entre les deux sujets ; un fond, une lumière ou une parcelle semblables **ne suffisent pas** pour MF ou MP |
| **IN** | incertain | résolution, flou ou cadrage insuffisants pour trancher |

Règles d'application :
- Une ressemblance de **contexte** (même parcelle, même jour, même lumière, même fond) n'est **jamais** à elle seule un motif de MF ou MP. Elle est notée dans la colonne `contexte_identique` (oui / non).
- En cas d'hésitation entre deux codes, choisir **le plus prudent** pour l'indépendance : MF plutôt que MP, MP plutôt que PD. La même règle s'applique au règlement des désaccords.
- Ouvrir l'image originale (chemin donné dans la grille) dès que la vignette ne suffit pas.

## 4. Procédure (version D20)

1. **Préparation** : `python inspection_r3.py preparer` tire l'échantillon et produit les planches (`out/r3/inspection/planche_NN.jpg`, 8 paires par planche, 8 planches), la grille vierge (`grille_ia.csv`), la grille de réexamen (`reexamen.csv`) et la liste `echantillon.csv`.
2. **Annotation à l'aveugle** : les planches et la grille **n'indiquent ni la partition (train / val / test), ni le modèle, ni aucune prédiction**. Seuls l'identifiant de paire, l'écart de temps, l'appareil et la classe (visible de toute façon sur l'image) sont affichés.
3. **Jugement 1, visuel** : un **assistant IA (modèle de langage multimodal)** examine les 60 paires sur les planches, puis à pleine résolution chaque fois que la vignette ne suffit pas. Il remplit `verdict` (MF / MP / PD / IN), `contexte_identique` (oui / non) et `commentaire`, en appliquant les critères de la section 3. Ces verdicts sont **commités avant** le jugement 2.
4. **Jugement 2, automatique** : `python inspection_r3.py controle` cherche, pour chaque paire, des points-clés communs aux deux images (SIFT, test du ratio de Lowe à 0,75, puis RANSAC sur la matrice fondamentale, seuil 3 pixels, images ramenées à 1024 pixels de plus grand côté). La paire est **signalée** (même scène vue deux fois) si elle compte **au moins 40 inliers** et si ceux-ci forment **au moins 30 %** des correspondances retenues. Cette règle est fixée **avant** tout calcul ; elle ne sera pas ajustée après coup.
5. **Désaccords** : il y a désaccord quand le verdict visuel est PD et que la paire est signalée, quand il est MF ou MP et qu'elle ne l'est pas, ou quand il est IN. Chaque désaccord est **réexaminé à pleine résolution** ; le verdict final et sa justification sont inscrits dans `reexamen.csv`. La règle de prudence (section 3) s'applique. Les verdicts du jugement 1 ne sont **jamais** modifiés ; les désaccords restent visibles dans `desaccords.csv`.
6. **Synthèse** : `python inspection_r3.py synthese` produit `verdicts_finaux.csv`, `desaccords.csv` et `synthese_R3.md` (concordance entre les deux jugements, répartition des verdicts, fuites résiduelles).

## 5. Conséquences, fixées à l'avance

- **La partition principale ne change pas**, quels que soient les verdicts (`docs/protocole_S7.md`, § 2). Le test interne et Getachew ne sont pas touchés.
- Les paires finales **MF** ou **MP** entre le train et la validation ou le test sont **comptées et listées** (images de validation et de test concernées) dans `out/r3/inspection/synthese_R3.md`. Elles sont déclarées comme **fuite résiduelle mesurée sur l'échantillon**.
- Si au moins une telle paire existe, une **ré-analyse descriptive** des résultats S5–S6 **sans les images concernées** sera faite en S8, sans aucun choix de modèle, et consignée dans `docs/journal_consultations_test.md`.
- Les paires **PD avec contexte identique** documentent la dépendance de parcelle et de jour, déjà déclarée comme limite. Elle sera étudiée en S8 par la sensibilité jour × appareil (recommandation 3 de l'expertise S7).

## 6. Statut de ce document

| Élément | Valeur |
|---|---|
| Paires inspectées | 60 sur 244, tirage aléatoire stratifié, graine 20261205 |
| Jugements | verdict visuel d'un assistant IA + contrôle automatique par points-clés ; désaccords réexaminés (écart D20) |
| Verdicts produits à la date du 6 décembre | 60 verdicts visuels (jugement 1), commités avant le jugement 2 |
| Clôture de R3 | quand `synthese_R3.md` indique 60/60 verdicts finaux, désaccords réexaminés |

## 7. Écart du 5 décembre 2026 (décision D19)

| | Version du 4 décembre (D17) | Version du 5 décembre (D19) |
|---|---|---|
| Paires inspectées | les 244 | **60** tirées au hasard, stratifiées par écart de temps |
| Désaccords | tranchés par un troisième membre (arbitre) | réglés par **consensus** des deux annotateurs, après leurs jugements indépendants |

- **Motif** : la recommandation 2 demande le nombre de paires réellement inspectées, des critères et les désaccords ; elle n'impose ni l'exhaustivité ni un arbitre (le § 3.2 de l'expertise évoque explicitement une « méthode d'échantillonnage »). Un échantillon aléatoire de 60 paires donne une borne chiffrée sur le taux de fuite pour un effort réaliste.
- **Ce qui avait déjà été produit** : les 31 planches et les grilles vierges des 244 paires (commit `80102b3`), **sans aucun verdict** : les deux grilles commitées sont vides, ce que l'historique Git permet de vérifier.
- **Données vues** : aucune. L'écart est décidé **avant toute annotation** et sans consulter les partitions ni les prédictions.
- **Effet attendu** : la conclusion porte sur un échantillon et non sur toutes les paires ; elle est accompagnée d'une borne (section 2).

## 8. Écart du 6 décembre 2026 (décision D20)

| | Version du 5 décembre (D19) | Version du 6 décembre (D20) |
|---|---|---|
| Jugement 1 | un membre de l'équipe | **un assistant IA**, déclaré comme tel |
| Jugement 2 | un second membre de l'équipe | **un contrôle automatique** par points-clés (SIFT + RANSAC), règle fixée avant calcul |
| Désaccords | consensus entre les deux annotateurs | réexamen à pleine résolution, justifié par écrit |
| Accord | kappa de Cohen | concordance entre les deux jugements (le kappa ne s'applique pas : les deux jugements n'ont pas la même échelle) |

- **Motif** : l'équipe n'a pas réalisé l'annotation ; elle a demandé qu'elle soit faite par l'assistant IA, et que ce soit déclaré.
- **Ce qui est déclaré à l'encadrant** : les verdicts R3 **ne sont pas** ceux de membres de l'équipe. L'expertise S7 demandait « des verdicts de l'équipe » ; il appartient à l'encadrant de juger si ce mode d'inspection est acceptable, ou s'il demande une annotation humaine en complément.
- **Ce qui avait déjà été produit** : l'échantillon, les planches et les grilles vierges (commit `4374957`), sans aucun verdict.
- **Ordre des opérations, vérifiable dans Git** : (1) cette section, la règle du contrôle automatique et les 60 verdicts visuels sont commités ensemble ; (2) le contrôle automatique est calculé ensuite ; (3) les désaccords sont réexaminés et la synthèse produite dans un commit suivant. Les verdicts visuels ont été établis en examinant les planches avant l'écriture de cette section ; les critères (section 3) et les conséquences (section 5) sont inchangés depuis le 4 décembre.
- **Limites** : un seul jugement visuel, non humain ; le contrôle automatique détecte la même scène vue deux fois, mais ne sait pas distinguer « même plante » de « même parcelle ». Le résultat vaut pour l'échantillon de 60 paires.
