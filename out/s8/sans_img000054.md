# Macro-F1 de validation S5-S6 sans l'image img000054 (consequence de R3, paire P081)

Image retiree : **img000054** (validation, rouille brune ; paire P081 jugee MP par prudence). Validation : 161 images avant, 160 apres. Script : `recalcul_sans_img000054.py`.

**Analyse descriptive, decidee avant de la calculer.** La partition (D14) et le modele principal (D12) ne changent pas, quel que soit le resultat. Le test interne et Getachew ne sont pas lus.

| Variante | Macro-F1 val. d'origine (5 graines) | Sans img000054 | Difference |
|---|---|---|---|
| E0 | 0,577 ± 0,076 | 0,582 ± 0,076 | +0,005 |
| E1 gel | 0,812 ± 0,019 | 0,810 ± 0,019 | -0,002 |
| E1 degel | 0,867 ± 0,012 | 0,866 ± 0,012 | -0,001 |
| E2 gel | 0,782 ± 0,007 | 0,780 ± 0,007 | -0,002 |
| E2 degel | 0,835 ± 0,014 | 0,834 ± 0,014 | -0,001 |

Par graine (E1 dégel, modele principal) :

| Graine | Avant | Apres | Prediction pour img000054 |
|---|---|---|---|
| 42 | 0,881 | 0,880 | brown_rust |
| 43 | 0,870 | 0,869 | brown_rust |
| 44 | 0,848 | 0,847 | brown_rust |
| 45 | 0,868 | 0,867 | brown_rust |
| 46 | 0,871 | 0,869 | brown_rust |

Meilleure variante pre-entrainee en validation : **E1 degel** avant, **E1 degel** apres. Le classement est **inchange**.

Limite : ce controle ne retire que la fuite trouvee dans l'echantillon de 60 paires ; il ne corrige pas d'eventuelles autres fuites et ne constitue pas une nouvelle validation independante (expertise S8, § 5.1).
