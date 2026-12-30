# Avenant D27 : refuser les photos qui ne montrent pas de blé

**Rédigé le 30 décembre 2026, avant toute mesure du filtre.**

## 1. Problème

Le modèle ne connaît que 5 classes de feuilles de blé. Il range donc toute photo dans l'une d'elles : une voiture ou une rue reçoit un nom de maladie, est enregistrée dans « Mes fiches » et compte dans les analyses de la semaine. La règle d'abstention (H5) ne corrige pas ce défaut : elle a été réglée sur des photos de blé seulement.

## 2. Solution

Un **filtre d'entrée**, avant le diagnostic. Le modèle retenu, T et t **ne changent pas**, et les résultats publiés non plus.

- Extracteur : MobileNetV3 pré-entraîné sur ImageNet (MediaPipe Image Embedder, Google, licence Apache 2.0), utilisé tel quel, sans réentraînement. La version « small » est prise par défaut (4 Mo).
- Décision : régression logistique sur le vecteur de l'image, « blé » contre « autre ».
- Photo refusée : « Aucune feuille de blé reconnue », sans maladie, sans score, sans fiche, et sans effet sur le compteur.

## 3. Données

| Rôle | Blé | Autre |
|---|---|---|
| Apprentissage | Long, train D22 (679) ; iNaturalist, moitié | COCO val2017, moitié ; PlantDoc, dossier train |
| Réglage du seuil | Long, validation D22 (161) ; iNaturalist, quart | — |
| Mesure | iNaturalist, quart restant | COCO, moitié restante ; PlantDoc, dossier test |

- iNaturalist (blé tendre, rouilles, septoriose et oïdium) apporte du blé pris par d'autres personnes, avec d'autres appareils. Le découpage se fait par observation. Ces photos ne sont pas vérifiées par un expert.
- **Ni le test interne D22, ni Getachew ne sont lus.**

## 4. Règle fixée avant la mesure

- Seuil : la plus grande valeur qui accepte **au moins 97 %** des photos de chacun des deux lots de réglage. Refuser du vrai blé est plus gênant que laisser passer une photo.
- Le filtre est intégré si, sur le lot de mesure, il refuse **au moins 95 %** des photos COCO et accepte **au moins 90 %** du blé iNaturalist.
- Le taux de refus des feuilles d'autres plantes (PlantDoc) est rapporté, sans objectif : elles ressemblent davantage au blé.
- Si la version « small » échoue, la version « large » (11 Mo) est essayée une fois, et les deux résultats sont rapportés.

## 5. Statut

Exploratoire. Le filtre dit si une photo **ressemble** à du blé. Il n'améliore pas le diagnostic lui-même.

## 6. Exécution (30 décembre 2026)

Règle respectée avec la version « small » : **98,3 %** des photos COCO refusées, **94,5 %** du blé iNaturalist accepté. Détails et limites : `out/filtre_d27/resultat.md`. L'entrée du réseau est en [0 ; 1] : une première extraction faite en [-1 ; 1] a été remplacée avant tout calcul de résultat.

Sur le Galaxy A35 (`FiltreTest`), les 60 photos essayées donnent les mêmes décisions que sur le PC (écart maximal du score : 8e-6), en 28 ms par photo (compilation de débogage). Le test de parité du diagnostic redonne ses 200 sorties, identiques octet par octet.
