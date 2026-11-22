#!/usr/bin/env python3
"""S5-S6 : E1 (MobileNetV3Large) et E2 (EfficientNet-B0) pre-entraines sur ImageNet, protocole docs/protocole_S5_S6.md.

Deux phases dans une meme execution, chacune evaluee comme une variante :
  gel   : backbone fige, tete entrainee (Adam 1e-3, <= --epochs-gel epoques) ;
  degel : backbone degele SAUF les BatchNormalization (figees, mode inference), Adam 1e-5, <= --epochs-degel epoques.
Arret anticipe et checkpoint sur val_loss (patience 6), comme E0. Les images sont donnees en pixels BRUTS [0, 255] :
les modeles Keras Applications contiennent leur propre normalisation (pas de double normalisation).

Usage: python train_transfert.py --arch mobilenetv3 --root data/long2023 --splits out/long2023_seances60 \
           --out out/s5s6/e1_mobilenetv3/seed_42 --seed 42
Sorties: <out>/{gel,degel}/ : modele.keras, historique.csv, predictions_{val,test}.csv, metriques.json ;
         <out>/resume.json
"""
import os, sys, subprocess


def _graine_argv(defaut="42"):
    for i, x in enumerate(sys.argv):
        if x == "--seed" and i + 1 < len(sys.argv): return sys.argv[i + 1]
        if x.startswith("--seed="): return x.split("=", 1)[1]
    return defaut


if os.environ.get("PYTHONHASHSEED") != _graine_argv():   # PYTHONHASHSEED n'agit qu'au demarrage
    sys.exit(subprocess.run([sys.executable] + sys.argv, env=dict(os.environ, PYTHONHASHSEED=_graine_argv())).returncode)

import argparse, csv, hashlib, json, platform, random, time
from pathlib import Path
import numpy as np, tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import sklearn
from sklearn.metrics import confusion_matrix, classification_report, f1_score

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
COMMUNES = ["healthy", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
IDX_COM = [IDX[c] for c in COMMUNES]
EXT_DECODABLES = {".png", ".jpg", ".jpeg", ".bmp", ".gif"}
ARCHS = {"mobilenetv3": "MobileNetV3Large", "efficientnetb0": "EfficientNetB0"}


def charger_split(root, splits_dir, nom):
    ids, xs, ys = [], [], []
    chemin = Path(splits_dir) / f"split_{nom}.csv"
    if not chemin.is_file(): sys.exit(f"ERREUR: manifeste introuvable: {chemin}")
    with open(chemin, newline="") as f:
        for r in csv.DictReader(f):
            p = Path(root) / r["path"]
            if r["classe"] not in IDX: sys.exit(f"ERREUR: classe inconnue '{r['classe']}'")
            if p.suffix.lower() not in EXT_DECODABLES or not p.is_file(): sys.exit(f"ERREUR: image absente ou non decodable: {p}")
            ids.append(r["id"]); xs.append(p.as_posix()); ys.append(IDX[r["classe"]])
    if not xs: sys.exit(f"ERREUR: manifeste vide: {chemin}")
    return ids, xs, np.array(ys, dtype=np.int64)


def dataset(xs, ys, img, batch, seed, train=False):
    def lire(p, y):
        im = tf.io.decode_image(tf.io.read_file(p), channels=3, expand_animations=False)
        return tf.image.resize(im, (img, img)), y          # float32, pixels bruts [0, 255]
    ds = tf.data.Dataset.from_tensor_slices((xs, ys)).map(lire, num_parallel_calls=tf.data.AUTOTUNE, deterministic=True).cache()
    if train:
        ds = ds.shuffle(len(xs), seed=seed, reshuffle_each_iteration=True)
        ds = ds.map(lambda x, y: (tf.image.random_flip_left_right(x, seed=seed), y), num_parallel_calls=tf.data.AUTOTUNE, deterministic=True)
    return ds.batch(batch).prefetch(tf.data.AUTOTUNE)


def construire(arch, img):
    if arch == "mobilenetv3":
        base = keras.applications.MobileNetV3Large(input_shape=(img, img, 3), include_top=False, weights="imagenet",
                                                   include_preprocessing=True)
    else:
        base = keras.applications.EfficientNetB0(input_shape=(img, img, 3), include_top=False, weights="imagenet")
    base.trainable = False
    inp = keras.Input((img, img, 3), name="image_0_255")
    x = base(inp, training=False)                       # BatchNorm du backbone toujours en mode inference
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    out = layers.Dense(len(CLASSES), name="logits")(x)
    return keras.Model(inp, out, name=f"e_{arch}"), base


class MacroF1Validation(keras.callbacks.Callback):
    def __init__(self, ds, y): super().__init__(); self.ds, self.y = ds, y
    def on_epoch_end(self, epoch, logs=None):
        p = np.argmax(self.model.predict(self.ds, verbose=0), axis=1)
        if logs is not None: logs["val_macro_f1"] = float(f1_score(self.y, p, average="macro", zero_division=0))


def sha256_fichier(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def sha256_poids(m):
    return hashlib.sha256(b"".join(np.ascontiguousarray(w).tobytes() for w in m.get_weights())).hexdigest()


def r6(y, p):
    mask = np.isin(y, IDX_COM); yv, pv = y[mask], p[mask]
    return {"n": int(mask.sum()), "macro_f1_strict_sur_5_sorties": float(f1_score(yv, pv, labels=IDX_COM, average="macro", zero_division=0)),
            "accuracy_strict": float((yv == pv).mean())}


def bloc(y, p):
    return {"macro_f1_5_classes": float(f1_score(y, p, average="macro", zero_division=0)), "accuracy": float((y == p).mean()),
            "matrice_confusion": confusion_matrix(y, p, labels=range(len(CLASSES))).tolist(),
            "predictions_par_classe": np.bincount(p, minlength=len(CLASSES)).tolist(),
            "rapport": classification_report(y, p, labels=range(len(CLASSES)), target_names=CLASSES, zero_division=0, output_dict=True)}


def ecrire_predictions(chemin, ids, xs, y, logits):
    with open(chemin, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe_vraie", "classe_predite"] + [f"logit_{c}" for c in CLASSES])
        for i, p, yy, lg in zip(ids, xs, y, logits):
            w.writerow([i, p, CLASSES[yy], CLASSES[int(np.argmax(lg))]] + [f"{v:.6f}" for v in lg])


def phase(nom, m, dtr, dva, yva, epochs, lr, patience, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    ckpt = dossier / "modele.keras"
    m.compile(optimizer=keras.optimizers.Adam(lr), loss=keras.losses.SparseCategoricalCrossentropy(from_logits=True),
              metrics=[keras.metrics.SparseCategoricalAccuracy(name="acc")])
    t0 = time.time()
    m.fit(dtr, validation_data=dva, epochs=epochs, verbose=2, callbacks=[
        MacroF1Validation(dva, yva),
        keras.callbacks.EarlyStopping(monitor="val_loss", mode="min", patience=patience),
        keras.callbacks.ModelCheckpoint(str(ckpt), monitor="val_loss", mode="min", save_best_only=True),
        keras.callbacks.CSVLogger(str(dossier / "historique.csv"))])
    with open(dossier / "historique.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    vl = [float(r["val_loss"]) for r in rows]; i = int(np.argmin(vl))
    return {"phase": nom, "lr": lr, "epoques_executees": len(rows), "epoque_retenue": i + 1, "val_loss_retenue": vl[i],
            "val_macro_f1_retenue": float(rows[i]["val_macro_f1"]), "duree_s": round(time.time() - t0, 1)}, ckpt


def evaluer(ckpt, dossier, dva, dte, iva, xva, yva, ite, xte, yte):
    m = keras.models.load_model(ckpt)
    lva, lte = m.predict(dva, verbose=0), m.predict(dte, verbose=0)
    pva, pte = np.argmax(lva, 1), np.argmax(lte, 1)
    ecrire_predictions(dossier / "predictions_val.csv", iva, xva, yva, lva)
    ecrire_predictions(dossier / "predictions_test.csv", ite, xte, yte, lte)
    return m, {"val": bloc(yva, pva), "test": bloc(yte, pte), "r6_test": r6(yte, pte),
               "modele": {"fichier": ckpt.name, "sha256": sha256_fichier(ckpt), "sha256_poids": sha256_poids(m),
                          "parametres": int(m.count_params())}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", choices=sorted(ARCHS), required=True)
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42); ap.add_argument("--img", type=int, default=224); ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--epochs-gel", type=int, default=30); ap.add_argument("--epochs-degel", type=int, default=20)
    ap.add_argument("--lr-gel", type=float, default=1e-3); ap.add_argument("--lr-degel", type=float, default=1e-5)
    ap.add_argument("--patience", type=int, default=6)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    keras.utils.set_random_seed(a.seed); tf.config.experimental.enable_op_determinism(); random.seed(a.seed); np.random.seed(a.seed)

    itr, xtr, ytr = charger_split(a.root, a.splits, "train")
    iva, xva, yva = charger_split(a.root, a.splits, "val")
    ite, xte, yte = charger_split(a.root, a.splits, "test")
    print(f"{ARCHS[a.arch]} | train {len(xtr)} val {len(xva)} test {len(xte)} | seed {a.seed}")
    dtr = dataset(xtr, ytr, a.img, a.batch, a.seed, train=True)
    dva = dataset(xva, yva, a.img, a.batch, a.seed); dte = dataset(xte, yte, a.img, a.batch, a.seed)

    m, base = construire(a.arch, a.img)
    cache = Path(os.environ.get("KERAS_HOME", Path.home() / ".keras")) / "models"   # ou Keras range les poids telecharges
    motif = "mobilenet" if a.arch == "mobilenetv3" else "efficientnet"
    poids_imagenet = {p.name: sha256_fichier(p) for p in sorted(cache.glob("*")) if motif in p.name.lower()}

    # phase 1 : gel
    sel_gel, ck_gel = phase("gel", m, dtr, dva, yva, a.epochs_gel, a.lr_gel, a.patience, out / "gel")
    m_gel, met_gel = evaluer(ck_gel, out / "gel", dva, dte, iva, xva, yva, ite, xte, yte)

    # phase 2 : degel (on repart du meilleur modele gele ; BatchNorm du backbone figees)
    m2 = m_gel
    base2 = m2.layers[1]
    base2.trainable = True
    n_bn = 0
    for l in base2.layers:
        if isinstance(l, layers.BatchNormalization): l.trainable = False; n_bn += 1
    sel_deg, ck_deg = phase("degel", m2, dtr, dva, yva, a.epochs_degel, a.lr_degel, a.patience, out / "degel")
    _, met_deg = evaluer(ck_deg, out / "degel", dva, dte, iva, xva, yva, ite, xte, yte)

    env = {"python": platform.python_version(), "tensorflow": tf.__version__, "keras": keras.__version__,
           "scikit_learn": sklearn.__version__, "numpy": np.__version__, "plateforme": platform.platform(),
           "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED"), "poids_imagenet_sha256": poids_imagenet}
    for nom, sel, met in (("gel", sel_gel, met_gel), ("degel", sel_deg, met_deg)):
        rapport = {"modele": ARCHS[a.arch], "variante": nom, "config": vars(a), "classes": CLASSES,
                   "effectifs": {"train": len(xtr), "val": len(xva), "test": len(xte)}, "selection": sel,
                   "batchnorm_backbone_figees": n_bn if nom == "degel" else "backbone entierement fige",
                   "normalisation_entree": "pixels bruts [0, 255] (pretraitement integre au modele)", "environnement": env, **met}
        (out / nom / "metriques.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8", newline="\n")
    resume = {v: {"epoque": s["epoque_retenue"], "val_macro_f1": round(mm["val"]["macro_f1_5_classes"], 4),
                  "test_macro_f1": round(mm["test"]["macro_f1_5_classes"], 4), "duree_s": s["duree_s"]}
              for v, s, mm in (("gel", sel_gel, met_gel), ("degel", sel_deg, met_deg))}
    (out / "resume.json").write_text(json.dumps(resume, indent=2), encoding="utf-8", newline="\n")
    print("RESUME", json.dumps(resume))


if __name__ == "__main__":
    main()
