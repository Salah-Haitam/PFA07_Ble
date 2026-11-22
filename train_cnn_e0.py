#!/usr/bin/env python3
"""E0 : CNN de reference pour le PFA 07 (maladies du ble), 5 classes.

Lit les manifestes out/long2023/split_{train,val,test}.csv produits par audit_split.py et entraine un petit CNN
sur les 693 images d'entrainement.

Usage:
  python train_cnn_e0.py --root data/long2023 --splits out/long2023 --out out/e0 --seed 42
  python train_cnn_e0.py ... --bn-momentum 0.99 --out out/controle_bn_099     # experience de controle

Sorties (dans --out):
  cnn_e0_best.keras             poids retenus (critere --monitor, par defaut val_loss)
  historique.csv                perte, accuracy ET macro-F1 de validation, a chaque epoque
  courbes_entrainement.png      courbes perte / accuracy / macro-F1
  matrice_confusion_{validation,test}.png
  predictions_{val,test}.csv    une ligne par image : id, chemin, vraie classe, classe predite, 5 logits
  metriques_internes.json       macro-F1, accuracy, rapports par classe, matrices completes, variante R6,
                                epoque retenue, empreinte SHA-256 du modele, configuration et versions

Reproductibilite:
  - la graine --seed est appliquee a Python, NumPy, TensorFlow ET au melange des lots ;
  - PYTHONHASHSEED doit etre fixe AVANT le demarrage de Python : si ce n'est pas le cas, le script se relance
    lui-meme une fois avec la bonne valeur ;
  - les operations TensorFlow sont rendues deterministes (enable_op_determinism).
Dependances: voir requirements.txt (tensorflow-cpu, scikit-learn, matplotlib, pillow, numpy).
"""
import os, sys, subprocess


def _graine_argv(defaut="42"):
    for i, x in enumerate(sys.argv):
        if x == "--seed" and i + 1 < len(sys.argv): return sys.argv[i + 1]
        if x.startswith("--seed="): return x.split("=", 1)[1]
    return defaut


# PYTHONHASHSEED n'a d'effet qu'au demarrage de l'interpreteur : on relance le script si besoin.
if os.environ.get("PYTHONHASHSEED") != _graine_argv():
    env = dict(os.environ, PYTHONHASHSEED=_graine_argv())
    sys.exit(subprocess.run([sys.executable] + sys.argv, env=env).returncode)

import argparse, csv, hashlib, json, platform, random
from pathlib import Path
import numpy as np, tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import sklearn
from sklearn.metrics import confusion_matrix, classification_report, f1_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
COMMUNES = ["healthy", "septoria", "yellow_rust"]  # classes communes avec Getachew (R6)
IDX = {c: i for i, c in enumerate(CLASSES)}
IDX_COM = [IDX[c] for c in COMMUNES]
EXT_DECODABLES = {".png", ".jpg", ".jpeg", ".bmp", ".gif"}  # formats lus par tf.io.decode_image


def charger_split(root, splits_dir, nom):
    ids, xs, ys = [], [], []
    chemin = Path(splits_dir) / f"split_{nom}.csv"
    if not chemin.is_file():
        sys.exit(f"ERREUR: manifeste introuvable: {chemin}")
    with open(chemin, newline="") as f:
        for r in csv.DictReader(f):
            if r["classe"] not in IDX:
                sys.exit(f"ERREUR: classe inconnue '{r['classe']}' dans {chemin}")
            p = Path(root) / r["path"]
            if p.suffix.lower() not in EXT_DECODABLES:
                sys.exit(f"ERREUR: format non decodable par la chaine d'entrainement: {p}")
            if not p.is_file():
                sys.exit(f"ERREUR: image absente: {p}")
            ids.append(r["id"]); xs.append(p.as_posix()); ys.append(IDX[r["classe"]])
    if not xs:
        sys.exit(f"ERREUR: manifeste vide: {chemin}")
    return ids, xs, np.array(ys, dtype=np.int64)


def dataset(xs, ys, img, batch, seed, augment=False):
    ds = tf.data.Dataset.from_tensor_slices((xs, ys))
    if augment:  # seul le train est melange (le manifeste est trie par classe) ; la graine vient de --seed
        ds = ds.shuffle(buffer_size=len(xs), seed=seed, reshuffle_each_iteration=True)

    def _lire(p, y):
        im = tf.io.decode_image(tf.io.read_file(p), channels=3, expand_animations=False)
        im = tf.image.resize(im, (img, img))
        return tf.cast(im, tf.float32) / 255.0, y

    ds = ds.map(_lire, num_parallel_calls=tf.data.AUTOTUNE, deterministic=True)
    if augment:
        ds = ds.map(lambda x, y: (tf.image.random_flip_left_right(x, seed=seed), y),
                    num_parallel_calls=tf.data.AUTOTUNE, deterministic=True)
    return ds.batch(batch).prefetch(tf.data.AUTOTUNE)


def construire(img, bn_momentum):
    bn = lambda: layers.BatchNormalization(momentum=bn_momentum)
    m = keras.Sequential([
        layers.Input((img, img, 3)),
        layers.Conv2D(32, 3, padding="same", activation="relu"), bn(), layers.MaxPool2D(),
        layers.Conv2D(64, 3, padding="same", activation="relu"), bn(), layers.MaxPool2D(),
        layers.Conv2D(128, 3, padding="same", activation="relu"), bn(), layers.MaxPool2D(),
        layers.Conv2D(128, 3, padding="same", activation="relu"), bn(), layers.GlobalAveragePooling2D(),
        layers.Dropout(0.3), layers.Dense(128, activation="relu"), layers.Dropout(0.3), layers.Dense(len(CLASSES)),
    ], name="cnn_e0")
    m.compile(optimizer=keras.optimizers.Adam(1e-3),
              loss=keras.losses.SparseCategoricalCrossentropy(from_logits=True),
              metrics=[keras.metrics.SparseCategoricalAccuracy(name="acc")])
    return m


class MacroF1Validation(keras.callbacks.Callback):
    """Ajoute 'val_macro_f1' aux journaux de chaque epoque (mode evaluation, sans augmentation)."""
    def __init__(self, ds, y):
        super().__init__(); self.ds, self.y = ds, y

    def on_epoch_end(self, epoch, logs=None):
        p = np.argmax(self.model.predict(self.ds, verbose=0), axis=1)
        if logs is not None:
            logs["val_macro_f1"] = float(f1_score(self.y, p, average="macro", zero_division=0))


def tracer_courbes(h, out):
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
    for a_, k, t in ((ax[0], "loss", "Perte"), (ax[1], "acc", "Accuracy")):
        a_.plot(h["epoch"], h[k], label="train"); a_.plot(h["epoch"], h["val_" + k], label="val")
        a_.set_title(t); a_.set_xlabel("epoque"); a_.legend()
    ax[2].plot(h["epoch"], h["val_macro_f1"], label="val", color="C1")
    ax[2].set_title("Macro-F1 de validation"); ax[2].set_xlabel("epoque"); ax[2].legend()
    plt.tight_layout(); plt.savefig(out / "courbes_entrainement.png", dpi=140); plt.close()


def tracer_cm(cm, labels, titre, chemin):
    fig, ax = plt.subplots(figsize=(5.5, 4.6))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels))); ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right"); ax.set_yticklabels(labels)
    ax.set_xlabel("predit"); ax.set_ylabel("vrai"); ax.set_title(titre)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, cm[i, j], ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() * 0.55 else "black", fontsize=10)
    fig.colorbar(im, fraction=0.045); plt.tight_layout(); plt.savefig(chemin, dpi=140); plt.close()


def metriques_restreintes_r6(y_vrais_idx, y_predits_idx, nom):
    """R6, variante stricte: on garde le modele a 5 sorties.
    On ne garde que les lignes dont la vraie classe est commune. Une prediction HORS communes compte comme erreur."""
    mask = np.isin(y_vrais_idx, IDX_COM)
    y_v, y_p = y_vrais_idx[mask], y_predits_idx[mask]
    cm = confusion_matrix(y_v, y_p, labels=range(len(CLASSES)))
    return {"nom": nom, "n": int(mask.sum()),
            "macro_f1_strict_sur_5_sorties": float(f1_score(y_v, y_p, labels=IDX_COM, average="macro", zero_division=0)),
            "accuracy_strict": float((y_v == y_p).mean()) if len(y_v) else None,
            "matrice_vraies_x_toutes_predites": cm.tolist()}


def sha256(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""): h.update(bloc)
    return h.hexdigest()


def ecrire_predictions(chemin, ids, xs, y, logits):
    with open(chemin, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "path", "classe_vraie", "classe_predite"] + [f"logit_{c}" for c in CLASSES])
        for i, p, yy, lg in zip(ids, xs, y, logits):
            w.writerow([i, p, CLASSES[yy], CLASSES[int(np.argmax(lg))]] + [f"{v:.6f}" for v in lg])


def bloc_metriques(y, p):
    return {"macro_f1_5_classes": float(f1_score(y, p, average="macro", zero_division=0)),
            "accuracy": float((y == p).mean()),
            "matrice_confusion": confusion_matrix(y, p, labels=range(len(CLASSES))).tolist(),
            "predictions_par_classe": np.bincount(p, minlength=len(CLASSES)).tolist(),
            "rapport": classification_report(y, p, labels=range(len(CLASSES)), target_names=CLASSES,
                                             zero_division=0, output_dict=True)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--img", type=int, default=224); ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--epochs", type=int, default=30); ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--bn-momentum", type=float, default=0.9, help="momentum des BatchNormalization (0.9 retenu ; 0.99 = controle)")
    ap.add_argument("--monitor", choices=["val_loss", "val_macro_f1"], default="val_loss",
                    help="critere de selection du checkpoint et d'arret anticipe (voir docs/methodes_E0.md)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    keras.utils.set_random_seed(a.seed)               # Python, NumPy et TensorFlow
    tf.config.experimental.enable_op_determinism()    # operations TensorFlow deterministes
    random.seed(a.seed); np.random.seed(a.seed)

    itr, xtr, ytr = charger_split(a.root, a.splits, "train")
    iva, xva, yva = charger_split(a.root, a.splits, "val")
    ite, xte, yte = charger_split(a.root, a.splits, "test")
    print(f"train {len(xtr)}  val {len(xva)}  test {len(xte)}  | seed {a.seed}  bn_momentum {a.bn_momentum}  monitor {a.monitor}")

    dtr = dataset(xtr, ytr, a.img, a.batch, a.seed, augment=True)   # seules les images d'entrainement sont augmentees
    dva = dataset(xva, yva, a.img, a.batch, a.seed, augment=False)
    dte = dataset(xte, yte, a.img, a.batch, a.seed, augment=False)

    m = construire(a.img, a.bn_momentum); m.summary()
    mode = "min" if a.monitor == "val_loss" else "max"
    ckpt = out / "cnn_e0_best.keras"
    cb = [
        MacroF1Validation(dva, yva),   # doit preceder les callbacks qui lisent 'val_macro_f1'
        keras.callbacks.EarlyStopping(monitor=a.monitor, mode=mode, patience=a.patience, restore_best_weights=True),
        keras.callbacks.ModelCheckpoint(str(ckpt), monitor=a.monitor, mode=mode, save_best_only=True),
        keras.callbacks.CSVLogger(str(out / "historique.csv")),
    ]
    m.fit(dtr, validation_data=dva, epochs=a.epochs, callbacks=cb, verbose=2)

    # historique relu depuis le CSV (source unique), epoque retenue = meilleur critere
    with open(out / "historique.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    h = {k: [float(r[k]) for r in rows] for k in rows[0]}
    h["epoch"] = [int(e) + 1 for e in h["epoch"]]
    crit = h[a.monitor]
    i_best = int(np.argmin(crit) if mode == "min" else np.argmax(crit))
    tracer_courbes(h, out)

    # metriques calculees sur le fichier de poids reellement sauvegarde (celui qui sera exporte)
    m = keras.models.load_model(ckpt)
    lva = m.predict(dva, verbose=0); lte = m.predict(dte, verbose=0)
    pva, pte = np.argmax(lva, 1), np.argmax(lte, 1)
    ecrire_predictions(out / "predictions_val.csv", iva, xva, yva, lva)
    ecrire_predictions(out / "predictions_test.csv", ite, xte, yte, lte)
    rv, rt = bloc_metriques(yva, pva), bloc_metriques(yte, pte)
    tracer_cm(np.array(rv["matrice_confusion"]), CLASSES, "Validation (5 classes)", out / "matrice_confusion_validation.png")
    tracer_cm(np.array(rt["matrice_confusion"]), CLASSES, "Test interne (5 classes)", out / "matrice_confusion_test.png")

    rapport = {
        "config": vars(a), "classes": CLASSES, "classes_communes": COMMUNES,
        "effectifs": {"train": len(xtr), "val": len(xva), "test": len(xte)},
        "selection": {"critere": a.monitor, "epoque_retenue": h["epoch"][i_best], "epoques_executees": len(rows),
                      "val_loss_retenue": h["val_loss"][i_best], "val_macro_f1_retenue": h["val_macro_f1"][i_best]},
        # sha256 du fichier : identifie le fichier livre (l'archive .keras contient une date, il change a chaque ecriture)
        # sha256_poids : empreinte des seuls tenseurs de poids, stable si l'entrainement est reproduit a l'identique
        "modele": {"fichier": ckpt.name, "sha256": sha256(ckpt),
                   "sha256_poids": hashlib.sha256(b"".join(np.ascontiguousarray(w).tobytes() for w in m.get_weights())).hexdigest(),
                   "parametres": int(m.count_params())},
        "environnement": {"python": platform.python_version(), "tensorflow": tf.__version__, "keras": keras.__version__,
                          "scikit_learn": sklearn.__version__, "numpy": np.__version__,
                          "plateforme": platform.platform(), "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED")},
        "val": rv, "test": rt,
        "r6_test_interne_sur_3_classes_communes": metriques_restreintes_r6(yte, pte, "test interne restreint"),
    }
    (out / "metriques_internes.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8", newline="\n")
    print("epoque retenue", h["epoch"][i_best], "sur", len(rows), f"({a.monitor})")
    print("macro-F1 validation", rv["macro_f1_5_classes"])
    print("macro-F1 test", rt["macro_f1_5_classes"])
    print("macro-F1 test restreint aux 3 classes communes (R6, strict)", rapport["r6_test_interne_sur_3_classes_communes"]["macro_f1_strict_sur_5_sorties"])
    print("sha256 modele", rapport["modele"]["sha256"])
    print("sha256 poids ", rapport["modele"]["sha256_poids"])


if __name__ == "__main__":
    main()
