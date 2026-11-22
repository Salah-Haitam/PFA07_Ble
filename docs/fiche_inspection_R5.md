# R5 : fiche d'inspection visuelle des classes communes (Long / Getachew)

**Date :** 22 novembre 2026. **Statut :** **fiche pré-remplie, à relire et signer par l'équipe.**
**Méthode :** `inspection_visuelle.py`, avec un tirage aléatoire de **10 images par classe et par corpus** (graine 42 ; liste exacte dans `out/r5/echantillon_inspection.csv`). Les planches se trouvent dans `out/r5/`. **Aucune prédiction du modèle n'a été utilisée**, et le corpus Getachew n'a servi à aucun réglage.

## 1. Correspondance des étiquettes

| Classe retenue | Long | Getachew | Étiquette cohérente ? | Observations |
|---|---|---|---|---|
| healthy | `healthy` | `Healthy` | **Oui** sur l'échantillon | Aucune lésion visible des deux côtés. Dans Long, quelques pointes de feuilles jaunies (sénescence), sans symptôme typique. |
| septoria | `septoria` | `septoria` | **Plausible** | Getachew : feuilles isolées, largement nécrosées (brun-jaune, lésions allongées), au stade avancé. Long : couvert végétal avec des lésions plus petites. Les pycnides (points noirs) ne sont pas vérifiables à cette résolution. |
| yellow_rust | `yellow_rust` | `stripe_rust` | **Oui** | Pustules jaune-orangé alignées en stries des deux côtés : c'est le symptôme typique de la rouille jaune. |

**Conclusion sur les étiquettes :** aucune incohérence manifeste dans l'échantillon. La correspondance des noms de dossiers est **appuyée visuellement**, mais seulement sur 10 images par classe. Une inspection plus large (par exemple 30 images par classe) renforcerait cette conclusion.

## 2. Écart de prise de vue entre les corpus (constat important)

| | Long | Getachew |
|---|---|---|
| Cadrage | **couvert végétal** : plusieurs feuilles, épis, sol | **une seule feuille en gros plan**, souvent tenue à la main |
| Fond | végétation et sol du champ | **jean (genou)**, **sol rouge**, **feuille de papier blanc**, mains |
| Netteté | toute l'image | faible profondeur de champ (fond flou) |
| Appareil | smartphones et Nikon D3200 | Canon EOS Rebel T6i (reflex), 2 jours de prise de vue |

**Conséquences :**
- Le test externe mesurera **autant le changement de cadrage et de fond que la reconnaissance de la maladie**. Une forte baisse de score sur Getachew est attendue et doit être interprétée en ce sens.
- Le **fond en jean** apparaît dans les classes saine et septoriose de Getachew. Il ne peut donc pas, à lui seul, distinguer ces deux classes à l'intérieur de Getachew, mais il est totalement absent de Long.
- **Aucune correction n'est faite sur Getachew** (ni recadrage ni filtrage), conformément à R7. Le constat sera rapporté avec les scores.

## 3. Doublons retirés de Getachew

| Groupe | Image gardée | Image retirée | Vérification visuelle |
|---|---|---|---|
| 1 (exact) | `Healthy/loh(54).JPG` | `Healthy/loh(84).JPG` | **Identiques** : même photo, même cadrage. Retrait justifié. |
| 2 (quasi) | `stripe_rust/lolr(183).JPG` | `stripe_rust/lolr(197).JPG` | **Même feuille et même lésion**, photographiée deux fois avec une rotation de 90° et un recadrage léger. Retrait justifié. L'image gardée est aussi lisible que l'image retirée. |

La règle « garder le premier chemin dans l'ordre alphabétique » donne ici un choix acceptable dans les deux cas. Les deux identifiants restent archivés dans `out/getachew/doublons_externe.csv`.

## 4. Signatures

| Membre | Date | Signature |
|---|---|---|
| IKTACHE Chouaib | | |
| ZAKI Rim | | |
| HAITAM Salah-Eddine | | |
