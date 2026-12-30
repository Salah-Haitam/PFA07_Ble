# Filtre D27 : résultats

Extracteur « small », régression logistique (C = 0,01, choisi par validation croisée sur l'apprentissage), seuil -1,111.

| Lot | Résultat | IC 95 % |
|---|---|---|
| Blé iNaturalist, mesure : accepté | 273 / 289 (94,5 %) | [91,2 ; 96,8] |
| dont gros plans de feuilles malades (rouilles, septoriose, oïdium) | 66 / 77 (86 %) | |
| dont rouille brune (*Puccinia triticina*) | 7 / 11 | |
| COCO, mesure : refusé | 2 504 / 2 548 (98,3 %) | [97,7 ; 98,7] |
| dont photos avec une voiture | 99,2 % de 261 | |
| dont photos avec une personne | 99,0 % de 1 377 | |
| PlantDoc test (feuilles d'autres plantes) : refusé | 204 / 220 (92,7 %) | [88,5 ; 95,8] |
| Long, validation D22 (réglage du seuil) : accepté | 161 / 161 | |

La règle fixée avant la mesure est respectée (au moins 95 % de COCO refusé, au moins 90 % du blé accepté) : le filtre est intégré, sans autre réglage. La version « large » n'a pas été essayée.

## Limites

- Le filtre laisse passer environ 2 photos sans rapport sur 100, surtout des herbes sèches, des prairies et des roseaux.
- Il refuse environ 1 gros plan de feuille malade sur 7. Certaines photos iNaturalist ne sont pas des feuilles de blé (vue au microscope, autre graminée hôte) : l'étiquette n'est pas vérifiée.
- Il accepte aussi un épi ou un champ de blé, alors que le modèle a appris sur des feuilles.
- L'intervalle suppose des photos indépendantes ; une observation iNaturalist peut en compter deux.
