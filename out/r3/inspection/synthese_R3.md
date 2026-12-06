# R3 : synthese de l'inspection des paires limites (echantillon aleatoire)

**Statut : COMPLET.** Methode : `docs/methode_R3_inspection.md` (ecarts D19 et D20).

> **Qui a juge.** Les verdicts visuels sont ceux d'un **assistant IA**, et non de membres de l'equipe. Ils sont croises avec un controle automatique independant (correspondance de points-cles SIFT, regle fixee avant calcul). Il appartient a l'encadrant de juger si ce mode d'inspection repond a la recommandation 2.

| Mesure | Valeur |
|---|---|
| Paires inspectees | 60 sur 244, tirees au hasard (graine 20261205, strates par ecart de temps), a l'aveugle de la partition |
| Repartition des verdicts IA | MP : 1, PD : 59 |
| Paires signalees par le controle automatique | 0 / 60 |
| Concordance IA / controle automatique | 59 / 60 |
| Controle positif de la methode automatique | 60/60 images reconnues (recadrage 80 % + rotation 10 deg) |
| Desaccords reexamines | 1 (`desaccords.csv`) |
| Verdicts finaux | 60 / 60 |
| Repartition finale | MP : 1, PD : 59 |
| Paires PD avec contexte identique | 58 |
| **Fuites residuelles (MF/MP entre train et val/test)** | **1** |
| Images de validation / test concernees | 1 : img000054 |

Lecture : 1 paire(s) MF/MP sur 60 paires tirees au hasard. Proportion observee 1/60 ; c'est une estimation sur l'echantillon, a extrapoler avec prudence. Les verdicts MP retenus par prudence (hesitation) sont comptes comme fuites.
