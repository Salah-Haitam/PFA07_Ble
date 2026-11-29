# R4 : écarts par graine et intervalles de confiance par séance (test interne, partition par séance)

157 images de test réparties en 106 séances (tailles : {1: 82, 2: 15, 3: 4, 4: 1, 5: 2, 6: 1, 13: 1}). Bootstrap : 2000 tirages, stratifiés par classe (majoritaire de la séance).

| Comparaison | Écarts par graine (42, 43, 44, 45, 46) | Moyenne ± é.-t. | IC 95 % par séance | IC 95 % par image | Largeur séance / image |
|---|---|---|---|---|---|
| E1 gel - E0 | +0,169 ; +0,137 ; +0,102 ; +0,252 ; +0,214 | +0,175 ± 0.060 | [+0,102 ; +0,244] | [+0,105 ; +0,240] | × 1.05 |
| E1 degel - E0 | +0,208 ; +0,171 ; +0,129 ; +0,294 ; +0,228 | +0,206 ± 0.062 | [+0,133 ; +0,276] | [+0,141 ; +0,269] | × 1.11 |
| E2 gel - E0 | +0,093 ; +0,105 ; +0,087 ; +0,214 ; +0,191 | +0,138 ± 0.060 | [+0,068 ; +0,211] | [+0,062 ; +0,210] | × 0.97 |
| E2 degel - E0 | +0,190 ; +0,206 ; +0,171 ; +0,305 ; +0,273 | +0,229 ± 0.057 | [+0,160 ; +0,306] | [+0,162 ; +0,295] | × 1.1 |

**Estimand :** l'IC porte sur l'écart des macro-F1 **moyennés sur les 5 graines**, pour une population d'images semblable au test interne. Il reflète la variabilité de l'échantillon de séances, pas celle de nouvelles plantes ou campagnes. Les IC par graine sont dans `incertitude.json`.
