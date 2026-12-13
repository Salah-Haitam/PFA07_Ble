# R3 : revue humaine des 60 paires (décision D21, proposée)

**Rédigée le 13 décembre 2026, avant toute lecture humaine.** Statut : **proposition à valider par l'équipe et l'encadrant**. Ce document répond à l'expertise S8 (§ 5.1, Q1 ; recommandation 2). Il **complète** `docs/methode_R3_inspection.md` sans le modifier : ce document est gelé (fiche de gel S7, empreinte D20).

## 1. Pourquoi cette revue

L'expertise S8 refuse l'inspection D20 comme **preuve finale**. Elle ne l'accepte que comme **outil de présélection et d'aide à la revue**. Les verdicts de l'assistant IA et le contrôle SIFT/RANSAC sont donc requalifiés :

| | Avant (D20) | Après (D21) |
|---|---|---|
| Verdict qui fait foi | assistant IA + contrôle automatique | **deux membres de l'équipe**, puis un arbitre |
| Rôle de l'IA et de SIFT | jugement 1 et jugement 2 | aucun dans la décision ; comparaison **après** la revue seulement |
| Statut de `out/r3/inspection/synthese_R3.md` | « COMPLET » | exécution complète du dispositif D20, **pas** la satisfaction de la recommandation 2 |

Les fichiers D20 restent tels quels (trace historique). Rien n'est effacé.

## 2. Échantillon

Les **60 mêmes paires** que D19/D20 (tirage stratifié, graine 20261205, `out/r3/inspection/echantillon.csv`). On ne retire pas d'échantillon : le changement porte sur les juges, pas sur les paires.

**Témoins ajoutés** pour mesurer la qualité du jugement (demande de l'expertise : « témoins positifs et négatifs représentatifs, sensibilité et spécificité ») :

| Témoins | Nombre | Construction | Ce qu'ils mesurent |
|---|---|---|---|
| Négatifs | 10 | même classe, **appareils différents et jours différents** (2 par classe) | spécificité : un bon lecteur répond PD |
| Positifs probables | 10 | photos consécutives du **même appareil à moins de 10 s**, même classe | sensibilité, approximative : le même sujet est probable mais **pas certain** |

Les témoins sont tirés avec la graine **20261213**, sans regarder les images ni aucune prédiction. Ils sont mélangés aux 60 paires, sans signe distinctif. **Limite déclarée :** il n'existe pas dans le corpus de vrai témoin « même plante, autre angle » ; les positifs ne mesurent donc que la reconnaissance d'un même sujet à quelques secondes d'intervalle.

## 3. Procédure

1. **Préparation** (`python revue_r3_humaine.py preparer`, déjà faite le 13/12) : 80 paires renumérotées `R01` à `R80` dans un ordre aléatoire. La clé `out/r3/revue_humaine/cle_revue.csv` relie chaque `Rxx` à sa paire d'origine ; **les lecteurs ne l'ouvrent pas**.
2. **Deux lecteurs, séparément** : chacun ouvre sa page (`revue_lecteur_1.html` ou `revue_lecteur_2.html`), où l'ordre des paires et le côté gauche/droit des images sont propres à chacun. La page montre **uniquement les deux images à pleine résolution**. Elle n'affiche ni la partition, ni le verdict IA, ni le score SIFT, ni l'identifiant `P0xx`, ni l'écart de temps, ni l'appareil.
3. **Verdict** : un code par paire (MF, MP, PD, IN), le contexte identique (oui / non) et l'indice observé. Les critères sont ceux de `methode_R3_inspection.md` § 3, inchangés. **IN reste IN** : on ne force pas un verdict.
4. **Aucun échange** entre lecteurs avant que les deux grilles soient déposées. Chaque grille est **commitée dès son dépôt**, avant la comparaison.
5. **Comparaison** (`python revue_r3_humaine.py comparer`) : les divergences de code sont listées dans `arbitrage.csv`.
6. **Arbitrage** par le **troisième membre**, qui n'a pas fait de grille : il voit les deux jugements initiaux, choisit le verdict final (règle de prudence ; IN si le doute persiste) et le justifie. **Les deux jugements initiaux ne sont jamais modifiés.**
7. **Synthèse** (`python revue_r3_humaine.py synthese`) : verdicts finaux, accord entre lecteurs (accord brut et kappa de Cohen, cette fois sur la même échelle), résultats des témoins, comparaison **a posteriori** avec les verdicts IA et SIFT, puis estimation stratifiée du taux de fuite (`estimation_r3.py`).
8. Une **expertise agronomique** peut être sollicitée pour les paires restées IN, si l'encadrant le juge utile.

**Répartition des rôles** : à décider par l'équipe et à inscrire ici **avant** la lecture (lecteur 1, lecteur 2, arbitre).

## 4. Limites déclarées

- **Aveugle partiel.** L'équipe connaît le résultat D20 (1 paire MP, `img000054`), publié dans le livrable S8. La renumérotation et l'absence d'identifiants limitent ce biais sans l'annuler.
- **Les noms de fichiers** apparaissent dans le lien vers l'image à pleine résolution ; ils révèlent la classe, déjà visible sur l'image.
- **Les 60 paires ne couvrent que des paires candidates** (photos consécutives du même appareil à 60–300 s). Les photos éloignées dans le temps ou non consécutives ne sont pas examinées.

## 5. Conséquences, fixées à l'avance

- La partition principale **ne change pas** (D14), quel que soit le résultat.
- Toute paire finale **MF** ou **MP** entre le train et la validation ou le test est listée. Pour chacune, les scores de validation S5–S6 sont recalculés sans l'image concernée, **à côté** des scores d'origine, sans changer le choix du modèle (comme pour `img000054` : `out/s8/sans_img000054.md`).
- Les paires **IN** sont comptées à part, puis comptées comme fuites dans une **analyse prudente distincte**.
- **Extension à 244 paires** si l'une de ces conditions est remplie : au moins une paire finale MF ou MP en plus de P081 ; au moins 3 paires IN ; kappa entre lecteurs (fuite / PD / IN) inférieur à 0,6 ; ou l'encadrant l'exige.

## 6. Statistique

L'estimation suit le plan de sondage (`estimation_r3.py`, résultat actuel D20 : `out/r3/estimation_stratifiee.md`) :

- estimateur stratifié p̂ = Σ (N_h / N) · (x_h / n_h), avec N₁ = 110, n₁ = 27 (60–120 s) et N₂ = 134, n₂ = 33 (120–300 s) ;
- variance avec correction de population finie, intervalle de Korn-Graubard, bornes exactes hypergéométriques par strate ;
- calcul refait sur le **domaine** des 217 paires train vs validation/test.

**Les 244 paires sont toutes inter-partitions** : 217 entre le train et la validation ou le test, 27 entre la validation et le test. Le taux estimé est un taux de fuite parmi les **paires candidates**, pas parmi toutes les photos.

**Correction** : la règle de trois citée dans `methode_R3_inspection.md` § 2 (« moins de 5 % ») ne vaut que si **aucun** cas n'est observé. Avec 1 cas sur 60, l'intervalle exact est 0,04 % à 8,94 %.
