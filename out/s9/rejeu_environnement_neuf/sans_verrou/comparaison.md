# Rejeu des entrainements S5-S6 : comparaison avec les resultats d'origine

**0 / 1 entrainements identiques bit a bit** sur 15 prevus (poids, epoque retenue, historique, predictions de validation et de test).

| Entrainement | Graine | Statut | Poids | Epoque retenue | Historique | Pred. validation | Pred. test |
|---|---|---|---|---|---|---|---|
| E0 | 42 | non rejoue | | | | | |
| E0 | 43 | non rejoue | | | | | |
| E0 | 44 | non rejoue | | | | | |
| E0 | 45 | non rejoue | | | | | |
| E0 | 46 | non rejoue | | | | | |
| E1 gel | 42 | IDENTIQUE | oui | oui | oui | oui | oui |
| E1 gel | 43 | non rejoue | | | | | |
| E1 gel | 44 | non rejoue | | | | | |
| E1 gel | 45 | non rejoue | | | | | |
| E1 gel | 46 | non rejoue | | | | | |
| E1 degel | 42 | DIFFERENT | **NON** | oui | **NON** | **NON** | **NON** |
| E1 degel | 43 | non rejoue | | | | | |
| E1 degel | 44 | non rejoue | | | | | |
| E1 degel | 45 | non rejoue | | | | | |
| E1 degel | 46 | non rejoue | | | | | |
| E2 gel | 42 | non rejoue | | | | | |
| E2 gel | 43 | non rejoue | | | | | |
| E2 gel | 44 | non rejoue | | | | | |
| E2 gel | 45 | non rejoue | | | | | |
| E2 gel | 46 | non rejoue | | | | | |
| E2 degel | 42 | non rejoue | | | | | |
| E2 degel | 43 | non rejoue | | | | | |
| E2 degel | 44 | non rejoue | | | | | |
| E2 degel | 45 | non rejoue | | | | | |
| E2 degel | 46 | non rejoue | | | | | |

Le gel et le degel d'E1 et d'E2 viennent du meme entrainement : 15 entrainements donnent 25 lignes.
Le fichier `.keras` n'est pas compare : il contient la date d'enregistrement ; les poids qu'il contient le sont.
