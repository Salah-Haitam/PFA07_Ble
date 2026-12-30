# Filtre « est-ce du blé ? » (avenant D27)

À lancer dans un dossier de travail vide, avec Python 3.11, `ai-edge-litert`, `numpy`, `scikit-learn`, `scipy` et `pillow` :

1. `telecharger_inaturalist.py`, `telecharger_plantdoc.py` ; COCO val2017 (images et annotations) dans `coco/` ;
2. l'extracteur `mobilenet_v3_small.tflite` (MediaPipe Image Embedder) dans `modeles/embed_small.tflite` ;
3. `extraire_lots.py small`, puis `entrainer.py small`.

Les photos ne sont pas redistribuées : `out/filtre_d27/photos_inaturalist.csv` donne leurs identifiants et leurs licences.
