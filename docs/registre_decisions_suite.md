# Registre des décisions : suite (décisions postérieures à la version gelée du 06/12/2026)

Le registre `docs/registre_decisions.md` est gelé dans sa version du 06/12/2026 (`docs/fiche_gel_S7.md`, empreinte `9b5795b1…`), en attente des accords datés demandés par les expertises S8 et S9 (R1). Pour ne pas modifier ce document gelé, les décisions suivantes sont inscrites **ici**, avec les mêmes colonnes et les mêmes règles (section 1 du registre). Ce fichier sera fusionné dans la prochaine version signée du registre.

| N° | Date | Décision | Données vues | Preuve | Statut |
|---|---|---|---|---|---|
| D21 | 13/12 | **Écart à D20**, demandé par l'expertise S8 : revue humaine des 60 paires par 2 lecteurs de l'équipe et un arbitre, à l'aveugle, avec 20 témoins cachés (10 négatifs, 10 positifs probables, graine 20261213) ; verdicts D20 conservés comme historiques. *Ligne ajoutée le 23/12 : elle avait été omise du registre le 13/12.* | images de l'échantillon, sans partition ni prédiction | `docs/methode_R3_revue_humaine.md` | grilles reçues le 14/12 (lecteur 2 en échec sur les 10 témoins négatifs) ; **non close** : nouveau lecteur et arbitrage demandés (expertise S9, Q1, R2) |
| D22 | 23/12 | **Écart à D14**, demandé par l'expertise S9 (Q2, R3) : partition par **composantes** du graphe « même plante possible » (même appareil, même jour, ≤ 300 s entre photos consécutives, plus les groupes D14) ; aucune composante coupée ; référence E1 réentraînée et seuil redéfini avant tout essai ; résultats S5–S6 conservés comme historiques | métadonnées seulement (appareil, date), aucune prédiction | `docs/decision_D22_partition_composantes.md`, `graphe_fuites.py`, `out/long2023_composantes300/SHA256SUMS`, `docs/protocole_S8_v3.md` | **proposée** : à valider (équipe, encadrant) |
| D23 | 24/12 | **Réintégration des mesures sur le téléphone**, retirées du protocole v3 le 23/12 : avenant exploratoire sur le modèle de référence actuel (E1 dégelé, graine 42), lot de parité de 50 images de validation (graine 20261206), formats FP32 / FP16 / INT8, tolérances du § 9 de la v2, 3 sessions ; puis application Android de démonstration **WheatScan** (inférence locale) et parité de bout en bout de son prétraitement. Aucun choix de format ni de modèle n'en découle | validation seulement (50 images), aucune donnée de test, Getachew non touché | `docs/avenant_S8_v3_telephone.md`, `mesures_telephone.py`, `out/s9/telephone/resultat.md`, `out/s9/telephone/resultat_app.md`, `WheatScan/` | **exécutée** (exploratoire) ; à refaire sur le modèle final |
| D24 | 30/12 | **Changement de téléphone** : le Galaxy A52 n'est plus disponible ; les mesures exploratoires de D23 sont refaites à l'identique sur le **Galaxy A35 5G** (SM-A356E, Exynos 1380, Android 17), matériel désormais accessible (plan de rédaction, § 6.2) : mêmes entrées copiées, mêmes modèles, mêmes tolérances, 3 sessions, puis parité de l'application WheatScan. Mesures du A52 conservées ; aucun choix de format, de modèle ni de téléphone n'en découle | validation seulement (50 images), aucune donnée de test, Getachew non touché | `docs/avenant_D24_telephone_A35.md`, `out/s9/telephone_a35/resultat.md`, `out/s9/telephone_a35/resultat_app.md` | **exécutée** (exploratoire) ; à refaire sur le modèle final |

## Historique

| Date | Modification |
|---|---|
| 23/12/2026 | Création : D21 (proposée le 13/12, omise du registre) et D22 (écart à D14, proposée) |
| 24/12/2026 | D23 : mesures exploratoires sur le Galaxy A52 et application WheatScan |
| 30/12/2026 | D24 : changement de téléphone, mesures refaites sur le Galaxy A35 |
