# Décision S8 : variantes A, B, A+B et contrôle C (validation seulement)

Référence E1 dégelé : macro-F1 moyen **0.632** ± 0.023 ; seuil d'adoption gelé **0.655** (moyenne + max(ecart-type, 0.01), arrondi a 3 decimales).

| Variante | macro-F1 moyen ± é.-t. | IC 95 % écart vs réf. | plus forte baisse de rappel | critère F1 | critère rappels | adoptée |
|---|---|---|---|---|---|---|
| A | 0.620 ± 0.050 | [-0.0353, 0.013] | +0.043 (septoria) | non | oui | **non** |
| B | 0.611 ± 0.025 | [-0.0549, 0.0176] | +0.040 (healthy) | non | oui | **non** |

**Modèle retenu : référence E1 dégelé.**

Contrôle sans ImageNet (jamais retenu) :

- C budget égal (époques 1 à 50) : macro-F1 moyen 0.098 ; IC 95 % écart vs référence [-0.751, -0.4091]
- C convergence (≤ 150 époques) : macro-F1 moyen 0.098 ; IC 95 % écart vs référence [-0.751, -0.4091]

Groupes jour × appareil par classe en validation : {'brown_rust': 3, 'healthy': 2, 'powdery_mildew': 3, 'septoria': 7, 'yellow_rust': 3}. **IC fragiles** : moins de 5 groupes pour brown_rust, healthy, powdery_mildew, yellow_rust.
Les 5 graines ne sont pas des échantillons indépendants ; l'IC décrit la variabilité des images, pas une garantie sur de nouvelles parcelles.
