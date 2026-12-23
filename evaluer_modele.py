#!/usr/bin/env python3
"""Predit une partition avec un modele deja entraine et ecrit predictions_<partition>.csv (meme format que
train_transfert.py). Sert a predire le TEST interne APRES la decision (protocole S8 v3, § 3), pour des entrainements
lances avec --sans-test. Chaque lecture du test est ajoutee a out/journal_lectures_test.csv (date UTC, modele, SHA-256).

Usage: python evaluer_modele.py --modele out/s9/campagne/reference/seed_42/degel/modele.keras --root data/long2023 \
           --splits out/long2023_composantes300 --partition test
Dependances: tensorflow, numpy.
"""
import argparse, csv, datetime as dt, hashlib, json
from pathlib import Path
import numpy as np, tensorflow as tf

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", required=True); ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True)
    ap.add_argument("--partition", choices=("val", "test"), required=True); ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--normalisation", choices=("brut", "div255"), default="brut")
    ap.add_argument("--journal", default="out/journal_lectures_test.csv")
    a = ap.parse_args()
    with open(Path(a.splits) / f"split_{a.partition}.csv", newline="", encoding="utf-8") as f:
        man = list(csv.DictReader(f))
    X = np.stack([tf.image.resize(tf.io.decode_image(tf.io.read_file(str(Path(a.root) / r["path"])), channels=3,
                                                     expand_animations=False), (a.img, a.img)).numpy() for r in man])
    if a.normalisation == "div255": X = X / 255.0
    m = tf.keras.models.load_model(a.modele)
    L = m.predict(X, batch_size=32, verbose=0)
    sortie = Path(a.modele).parent / f"predictions_{a.partition}.csv"
    if sortie.exists(): raise SystemExit(f"{sortie} existe deja : une partition n'est predite qu'une fois")
    with open(sortie, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe_vraie", "classe_predite"] + [f"logit_{c}" for c in CLASSES])
        for r, lg in zip(man, L):
            w.writerow([r["id"], str(Path(a.root) / r["path"]).replace("\\", "/"), r["classe"], CLASSES[int(np.argmax(lg))]] + [f"{v:.6f}" for v in lg])
    if a.partition == "test":
        j = Path(a.journal); neuf = not j.exists()
        with open(j, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if neuf: w.writerow(["date_utc", "modele", "sha256_modele", "splits", "predictions"])
            w.writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), a.modele,
                        hashlib.sha256(Path(a.modele).read_bytes()).hexdigest(), a.splits, str(sortie)])
    y = np.array([IDX[r["classe"]] for r in man]); p = L.argmax(1)
    print(json.dumps({"predictions": str(sortie), "n": len(y), "exactitude": round(float((y == p).mean()), 4)}))


if __name__ == "__main__":
    main()
