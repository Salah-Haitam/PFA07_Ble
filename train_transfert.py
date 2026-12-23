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

Variantes du protocole S8 (docs/protocole_S8_v3.md). SANS ces options, le comportement est strictement celui de S5-S6
(aucun tirage aleatoire supplementaire, memes operations) :
  --ponderation    variante A : poids de classe N_train / (5 x N_classe) dans la perte ;
  --augmentation   variante B : rotation +-15 deg, luminosite x[0,85 ; 1,15], zoom 0,9-1,1 (une seule transformation
                   projective bilineaire, bords par reflexion), en plus du retournement, tirages sans etat a graine fixe ;
  --sans-imagenet  variante C : weights=None, tout entrainable des le debut (BatchNorm comprises), une phase unique
                   Adam 1e-3, <= 150 epoques, patience 15 ; deux lectures de la MEME trajectoire :
                   <out>/budget_egal  (meilleur val_loss parmi les epoques 1 a 50) et <out>/convergence (toute la trajectoire) ;
  --sans-test      n'ecrit AUCUNE prediction ni metrique du test (le test est predit plus tard par evaluer_modele.py,
                   apres la decision, protocole S8 v3 § 3).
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


def augmentation_b(x, graines, img):
    """Variante B : rotation +-15 deg et zoom 0,9-1,1 (une transformation projective), luminosite x[0,85 ; 1,15]."""
    u = tf.random.stateless_uniform([3], seed=graines, minval=0.0, maxval=1.0)
    ang = (u[0] * 2.0 - 1.0) * (15.0 * np.pi / 180.0)
    zoom = 0.9 + 0.2 * u[1]
    lum = 0.85 + 0.30 * u[2]
    c = (img - 1) / 2.0
    cos, sin = tf.cos(ang) / zoom, tf.sin(ang) / zoom          # sortie -> entree : rotation inverse et zoom
    t = tf.stack([cos, -sin, c - cos * c + sin * c, sin, cos, c - sin * c - cos * c, 0.0, 0.0])
    x = tf.raw_ops.ImageProjectiveTransformV3(images=x[None], transforms=t[None], output_shape=[img, img], fill_value=0.0,
                                              interpolation="BILINEAR", fill_mode="REFLECT")[0]
    return tf.clip_by_value(x * lum, 0.0, 255.0)


def dataset(xs, ys, img, batch, seed, train=False, augmentation=False):
    def lire(p, y):
        im = tf.io.decode_image(tf.io.read_file(p), channels=3, expand_animations=False)
        return tf.image.resize(im, (img, img)), y          # float32, pixels bruts [0, 255]
    ds = tf.data.Dataset.from_tensor_slices((xs, ys)).map(lire, num_parallel_calls=tf.data.AUTOTUNE, deterministic=True).cache()
    if train:
        ds = ds.shuffle(len(xs), seed=seed, reshuffle_each_iteration=True)
        ds = ds.map(lambda x, y: (tf.image.random_flip_left_right(x, seed=seed), y), num_parallel_calls=tf.data.AUTOTUNE, deterministic=True)
        if augmentation:
            alea = tf.data.Dataset.random(seed=seed + 1, rerandomize_each_iteration=True).batch(2)
            ds = tf.data.Dataset.zip((ds, alea)).map(
                lambda xy, r: (augmentation_b(xy[0], tf.cast(r % (2 ** 31 - 1), tf.int32), img), xy[1]),
                num_parallel_calls=tf.data.AUTOTUNE, deterministic=True)
    return ds.batch(batch).prefetch(tf.data.AUTOTUNE)


def construire(arch, img, imagenet=True):
    poids = "imagenet" if imagenet else None
    if arch == "mobilenetv3":
        base = keras.applications.MobileNetV3Large(input_shape=(img, img, 3), include_top=False, weights=poids,
                                                   include_preprocessing=True)
    else:
        base = keras.applications.EfficientNetB0(input_shape=(img, img, 3), include_top=False, weights=poids)
    inp = keras.Input((img, img, 3), name="image_0_255")
    if imagenet:
        base.trainable = False
        x = base(inp, training=False)                   # BatchNorm du backbone toujours en mode inference
    else:
        base.trainable = True                           # variante C : rien a preserver, BatchNorm entrainees
        x = base(inp)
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


class MeilleurAvant(keras.callbacks.Callback):
    """Variante C, lecture « budget egal » : sauvegarde le meilleur val_loss parmi les epoques 1 a `borne`."""
    def __init__(self, chemin, borne): super().__init__(); self.chemin, self.borne, self.best = chemin, borne, np.inf
    def on_epoch_end(self, epoch, logs=None):
        if epoch + 1 <= self.borne and logs["val_loss"] < self.best:
            self.best = logs["val_loss"]; self.model.save(self.chemin)


def phase(nom, m, dtr, dva, yva, epochs, lr, patience, dossier, poids_classes=None, borne=None):
    dossier.mkdir(parents=True, exist_ok=True)
    ckpt = dossier / "modele.keras"
    m.compile(optimizer=keras.optimizers.Adam(lr), loss=keras.losses.SparseCategoricalCrossentropy(from_logits=True),
              metrics=[keras.metrics.SparseCategoricalAccuracy(name="acc")])
    t0 = time.time()
    cbs = [MacroF1Validation(dva, yva),
           keras.callbacks.EarlyStopping(monitor="val_loss", mode="min", patience=patience),
           keras.callbacks.ModelCheckpoint(str(ckpt), monitor="val_loss", mode="min", save_best_only=True),
           keras.callbacks.CSVLogger(str(dossier / "historique.csv"))]
    if borne: cbs.insert(1, MeilleurAvant(str(dossier / f"modele_epoques_1_{borne}.keras"), borne))
    m.fit(dtr, validation_data=dva, epochs=epochs, verbose=2, callbacks=cbs,
          **({"class_weight": poids_classes} if poids_classes else {}))
    with open(dossier / "historique.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    vl = [float(r["val_loss"]) for r in rows]; i = int(np.argmin(vl))
    sel = {"phase": nom, "lr": lr, "epoques_executees": len(rows), "epoque_retenue": i + 1, "val_loss_retenue": vl[i],
           "val_macro_f1_retenue": float(rows[i]["val_macro_f1"]), "duree_s": round(time.time() - t0, 1)}
    if borne:
        j = int(np.argmin(vl[:borne]))
        sel["lecture_budget_egal"] = {"epoques_1_a": borne, "epoque_retenue": j + 1, "val_loss_retenue": vl[j],
                                      "val_macro_f1_retenue": float(rows[j]["val_macro_f1"]),
                                      "arret_avant_borne": len(rows) < borne}
    return sel, ckpt


def evaluer(ckpt, dossier, dva, dte, iva, xva, yva, ite, xte, yte, avec_test=True):
    dossier.mkdir(parents=True, exist_ok=True)
    m = keras.models.load_model(ckpt)
    lva = m.predict(dva, verbose=0); pva = np.argmax(lva, 1)
    ecrire_predictions(dossier / "predictions_val.csv", iva, xva, yva, lva)
    res = {"val": bloc(yva, pva)}
    if avec_test:
        lte = m.predict(dte, verbose=0); pte = np.argmax(lte, 1)
        ecrire_predictions(dossier / "predictions_test.csv", ite, xte, yte, lte)
        res |= {"test": bloc(yte, pte), "r6_test": r6(yte, pte)}
    else:
        res["test"] = "non calcule (--sans-test) : predit apres la decision par evaluer_modele.py"
    return m, res | {"modele": {"fichier": ckpt.name, "sha256": sha256_fichier(ckpt), "sha256_poids": sha256_poids(m),
                                "parametres": int(m.count_params())}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", choices=sorted(ARCHS), required=True)
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42); ap.add_argument("--img", type=int, default=224); ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--epochs-gel", type=int, default=30); ap.add_argument("--epochs-degel", type=int, default=20)
    ap.add_argument("--lr-gel", type=float, default=1e-3); ap.add_argument("--lr-degel", type=float, default=1e-5)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--ponderation", action="store_true", help="variante A")
    ap.add_argument("--augmentation", action="store_true", help="variante B")
    ap.add_argument("--sans-imagenet", action="store_true", help="variante C")
    ap.add_argument("--epochs-c", type=int, default=150); ap.add_argument("--patience-c", type=int, default=15)
    ap.add_argument("--lr-c", type=float, default=1e-3); ap.add_argument("--borne-c", type=int, default=50)
    ap.add_argument("--sans-test", action="store_true")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    keras.utils.set_random_seed(a.seed); tf.config.experimental.enable_op_determinism(); random.seed(a.seed); np.random.seed(a.seed)

    itr, xtr, ytr = charger_split(a.root, a.splits, "train")
    iva, xva, yva = charger_split(a.root, a.splits, "val")
    ite, xte, yte = charger_split(a.root, a.splits, "test")
    print(f"{ARCHS[a.arch]} | train {len(xtr)} val {len(xva)} test {len(xte)} | seed {a.seed}")
    dtr = dataset(xtr, ytr, a.img, a.batch, a.seed, train=True, augmentation=a.augmentation)
    dva = dataset(xva, yva, a.img, a.batch, a.seed); dte = dataset(xte, yte, a.img, a.batch, a.seed)
    avec_test = not a.sans_test
    poids_classes = None
    if a.ponderation:
        n = np.bincount(ytr, minlength=len(CLASSES))
        poids_classes = {k: float(len(ytr) / (len(CLASSES) * n[k])) for k in range(len(CLASSES))}
        print("poids de classe :", {CLASSES[k]: round(v, 4) for k, v in poids_classes.items()})
    variantes = {"A_ponderation": a.ponderation, "B_augmentation": a.augmentation, "C_sans_imagenet": a.sans_imagenet}

    m, base = construire(a.arch, a.img, imagenet=not a.sans_imagenet)
    cache = Path(os.environ.get("KERAS_HOME", Path.home() / ".keras")) / "models"   # ou Keras range les poids telecharges
    motif = "mobilenet" if a.arch == "mobilenetv3" else "efficientnet"
    poids_imagenet = {p.name: sha256_fichier(p) for p in sorted(cache.glob("*")) if motif in p.name.lower()} if not a.sans_imagenet else "aucun (weights=None)"
    env = {"python": platform.python_version(), "tensorflow": tf.__version__, "keras": keras.__version__,
           "scikit_learn": sklearn.__version__, "numpy": np.__version__, "plateforme": platform.platform(),
           "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED"), "poids_imagenet_sha256": poids_imagenet}
    eff = {"train": len(xtr), "val": len(xva), "test": len(xte)}

    if a.sans_imagenet:   # variante C : une seule trajectoire, deux lectures
        sel, ck = phase("sans_imagenet", m, dtr, dva, yva, a.epochs_c, a.lr_c, a.patience_c, out / "convergence",
                        poids_classes, borne=a.borne_c)
        ck50 = out / "convergence" / f"modele_epoques_1_{a.borne_c}.keras"
        lectures = {"convergence": (ck, {k: v for k, v in sel.items() if k != "lecture_budget_egal"}),
                    "budget_egal": (ck50, dict(sel["lecture_budget_egal"], phase="sans_imagenet", lr=a.lr_c,
                                               duree_s=sel["duree_s"], epoques_executees=sel["epoques_executees"]))}
        resume = {}
        for nom, (c, s) in lectures.items():
            _, met = evaluer(c, out / nom, dva, dte, iva, xva, yva, ite, xte, yte, avec_test)
            rapport = {"modele": ARCHS[a.arch] + " sans ImageNet", "variante": f"C ({nom})", "variantes": variantes,
                       "config": vars(a), "classes": CLASSES, "effectifs": eff, "selection": s,
                       "normalisation_entree": "pixels bruts [0, 255] (pretraitement integre au modele)", "environnement": env, **met}
            (out / nom / "metriques.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8", newline="\n")
            resume[nom] = {"epoque": s["epoque_retenue"], "val_macro_f1": round(met["val"]["macro_f1_5_classes"], 4),
                           "duree_s": sel["duree_s"]}
            if avec_test: resume[nom]["test_macro_f1"] = round(met["test"]["macro_f1_5_classes"], 4)
        (out / "resume.json").write_text(json.dumps(resume, indent=2), encoding="utf-8", newline="\n")
        print("RESUME", json.dumps(resume))
        return

    # phase 1 : gel
    sel_gel, ck_gel = phase("gel", m, dtr, dva, yva, a.epochs_gel, a.lr_gel, a.patience, out / "gel", poids_classes)
    m_gel, met_gel = evaluer(ck_gel, out / "gel", dva, dte, iva, xva, yva, ite, xte, yte, avec_test)

    # phase 2 : degel (on repart du meilleur modele gele ; BatchNorm du backbone figees)
    m2 = m_gel
    base2 = m2.layers[1]
    base2.trainable = True
    n_bn = 0
    for l in base2.layers:
        if isinstance(l, layers.BatchNormalization): l.trainable = False; n_bn += 1
    sel_deg, ck_deg = phase("degel", m2, dtr, dva, yva, a.epochs_degel, a.lr_degel, a.patience, out / "degel", poids_classes)
    _, met_deg = evaluer(ck_deg, out / "degel", dva, dte, iva, xva, yva, ite, xte, yte, avec_test)

    for nom, sel, met in (("gel", sel_gel, met_gel), ("degel", sel_deg, met_deg)):
        rapport = {"modele": ARCHS[a.arch], "variante": nom, "config": vars(a), "classes": CLASSES,
                   "effectifs": eff, "selection": sel,
                   "batchnorm_backbone_figees": n_bn if nom == "degel" else "backbone entierement fige",
                   "normalisation_entree": "pixels bruts [0, 255] (pretraitement integre au modele)", "environnement": env, **met}
        if any(variantes.values()): rapport["variantes"] = variantes
        (out / nom / "metriques.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8", newline="\n")
    resume = {v: {"epoque": s["epoque_retenue"], "val_macro_f1": round(mm["val"]["macro_f1_5_classes"], 4),
                  **({"test_macro_f1": round(mm["test"]["macro_f1_5_classes"], 4)} if avec_test else {}), "duree_s": s["duree_s"]}
              for v, s, mm in (("gel", sel_gel, met_gel), ("degel", sel_deg, met_deg))}
    (out / "resume.json").write_text(json.dumps(resume, indent=2), encoding="utf-8", newline="\n")
    print("RESUME", json.dumps(resume))


if __name__ == "__main__":
    main()
