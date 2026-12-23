#!/usr/bin/env python3
"""H2 (protocole S8 v3, § 6) : robustesse du modele retenu a 7 perturbations x 2 intensites, sur la VALIDATION.

Chaine, identique a l'entrainement pour l'image intacte : tf.io.decode_image (RGB, SANS correction d'orientation EXIF,
comme train_transfert.py), puis tf.image.resize bilineaire 224 x 224, pixels float32 [0, 255].
  - recadrage central : applique AVANT le redimensionnement (on garde 80 % ou 60 % de la surface, centre, meme
    rapport d'aspect), puis redimensionnement 224 x 224 ;
  - toutes les autres : appliquees APRES le redimensionnement, sur l'image 0-255, puis arrondi et ecretage a [0, 255].
| perturbation | intensites | detail |
| flou gaussien | sigma 1 et 2 px | noyau separable de rayon ceil(3 sigma), bords par reflexion |
| bruit gaussien | sigma 5 et 10 | graine 20261206 + rang de l'image dans le manifeste |
| luminosite | x0,7 et x1,3 | multiplication |
| contraste | x0,7 et x1,3 | (x - moyenne en niveaux de gris) * k + moyenne |
| JPEG | qualite 50 et 20 | Pillow, sous-echantillonnage 4:2:0, puis decodage |
| rotation | 15 et 30 deg | bilineaire, bords par reflexion |
| recadrage central | 80 % et 60 % de la surface | voir ci-dessus |
Seuils PRATIQUES (descriptifs, pas une garantie de robustesse) : condition « toleree » si la baisse de macro-F1 <= 0,05
et aucune baisse de rappel par classe > 0,10 ; sinon « sensible ». Moyenne sur les graines.

Usage: python h2_robustesse.py --modeles out/s9/campagne/<retenu>/seed_*/degel/modele.keras \
           --root data/long2023 --splits out/long2023_composantes300 --partition val --out out/s9/h2
Dependances: tensorflow, numpy, pillow.
"""
import argparse, csv, glob, io, json, math, re
from pathlib import Path
import numpy as np, tensorflow as tf
from PIL import Image

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
GRAINE = 20261206
CONDITIONS = [("intacte", None)] + [(f"{n}_{v}", (n, v)) for n, vs in (
    ("flou", (1, 2)), ("bruit", (5, 10)), ("luminosite", (0.7, 1.3)), ("contraste", (0.7, 1.3)),
    ("jpeg", (50, 20)), ("rotation", (15, 30)), ("recadrage", (0.8, 0.6))) for v in vs]
BAISSE_F1, BAISSE_RAPPEL = 0.05, 0.10


def flou(x, s):
    r = int(math.ceil(3 * s)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    p = np.pad(x, ((r, r), (r, r), (0, 0)), mode="reflect")
    h = sum(k[i] * p[:, i:i + x.shape[1] + 0, :][r:r + x.shape[0]] for i in range(2 * r + 1))
    p = np.pad(h, ((r, r), (0, 0), (0, 0)), mode="reflect")
    return sum(k[i] * p[i:i + x.shape[0]] for i in range(2 * r + 1))


def rotation(x, deg):
    h, w = x.shape[:2]; a = math.radians(deg); c = ((w - 1) / 2, (h - 1) / 2)
    cos, sin = math.cos(a), math.sin(a)
    t = tf.constant([[cos, -sin, c[0] - cos * c[0] + sin * c[1], sin, cos, c[1] - sin * c[0] - cos * c[1], 0.0, 0.0]], tf.float32)
    return tf.raw_ops.ImageProjectiveTransformV3(images=tf.constant(x[None], tf.float32), transforms=t, output_shape=[h, w],
                                                 fill_value=0.0, interpolation="BILINEAR", fill_mode="REFLECT")[0].numpy()


def perturber(brute, cond, rang, img):
    """brute : image decodee uint8 (H, W, 3). Renvoie float32 (img, img, 3) dans [0, 255]."""
    if cond and cond[0] == "recadrage":
        h, w = brute.shape[:2]; f = math.sqrt(cond[1]); nh, nw = round(h * f), round(w * f)
        y0, x0 = (h - nh) // 2, (w - nw) // 2
        brute = brute[y0:y0 + nh, x0:x0 + nw]
    x = tf.image.resize(tf.constant(brute), (img, img)).numpy().astype(np.float32)
    if cond is None or cond[0] == "recadrage":
        return x
    n, v = cond
    if n == "flou": x = flou(x, v)
    elif n == "bruit": x = x + np.random.default_rng(GRAINE + rang).normal(0, v, x.shape)
    elif n == "luminosite": x = x * v
    elif n == "contraste":
        m = float((0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]).mean()); x = (x - m) * v + m
    elif n == "jpeg":
        b = io.BytesIO()
        Image.fromarray(np.clip(np.round(x), 0, 255).astype(np.uint8)).save(b, "JPEG", quality=v, subsampling=2)
        x = np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGB"), np.float32)
    elif n == "rotation": x = rotation(x, v)
    return np.clip(np.round(x), 0, 255).astype(np.float32)


def scores(y, p):
    f1, rap = [], []
    for k in range(len(CLASSES)):
        tp = int(((y == k) & (p == k)).sum()); fp = int(((y != k) & (p == k)).sum()); fn = int(((y == k) & (p != k)).sum())
        f1.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn)); rap.append(0.0 if tp + fn == 0 else tp / (tp + fn))
    return float(np.mean(f1)), np.array(rap)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modeles", nargs="+", required=True); ap.add_argument("--root", required=True)
    ap.add_argument("--splits", required=True); ap.add_argument("--partition", default="val", choices=("val", "test"))
    ap.add_argument("--img", type=int, default=224); ap.add_argument("--normalisation", choices=("brut", "div255"), default="brut")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    fichiers = sorted(f for m in a.modeles for f in glob.glob(m))
    with open(Path(a.splits) / f"split_{a.partition}.csv", newline="", encoding="utf-8") as f:
        man = list(csv.DictReader(f))
    y = np.array([IDX[r["classe"]] for r in man])
    brutes = [tf.io.decode_image(tf.io.read_file(str(Path(a.root) / r["path"])), channels=3, expand_animations=False).numpy() for r in man]
    lots = {}
    for nom, cond in CONDITIONS:
        X = np.stack([perturber(b, cond, i, a.img) for i, b in enumerate(brutes)])
        lots[nom] = X / 255.0 if a.normalisation == "div255" else X
    res = {}
    for f in fichiers:
        g = (re.search(r"seed_(\d+)", f.replace("\\", "/")) or [None, f])[1]
        m = tf.keras.models.load_model(f)
        res[g] = {}
        for nom, X in lots.items():
            p = np.argmax(m.predict(X, batch_size=32, verbose=0), 1)
            mf, r = scores(y, p)
            res[g][nom] = {"macro_f1": mf, "rappels": dict(zip(CLASSES, r.tolist()))}
        tf.keras.backend.clear_session()
    synth = {}
    for nom, _ in CONDITIONS:
        mf = np.mean([res[g][nom]["macro_f1"] for g in res])
        rap = {c: float(np.mean([res[g][nom]["rappels"][c] for g in res])) for c in CLASSES}
        synth[nom] = {"macro_f1": mf, "rappels": rap}
    ref = synth["intacte"]
    for nom, s in synth.items():
        s["baisse_macro_f1"] = ref["macro_f1"] - s["macro_f1"]
        s["baisses_rappel"] = {c: ref["rappels"][c] - s["rappels"][c] for c in CLASSES}
        s["statut"] = "référence" if nom == "intacte" else ("tolérée" if s["baisse_macro_f1"] <= BAISSE_F1 + 1e-12 and
                                                             max(s["baisses_rappel"].values()) <= BAISSE_RAPPEL + 1e-12 else "sensible")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "h2.json").write_text(json.dumps({"partition": a.partition, "modeles": fichiers, "par_graine": res, "synthese": synth},
                                            indent=2, ensure_ascii=False), encoding="utf-8")
    L = [f"# H2 : robustesse aux perturbations ({a.partition}, moyenne sur {len(res)} graine(s))", "",
         "| Condition | macro-F1 | baisse | plus forte baisse de rappel | statut |", "|---|---|---|---|---|"]
    for nom, s in synth.items():
        pire = max(s["baisses_rappel"].items(), key=lambda kv: kv[1])
        L.append(f"| {nom} | {s['macro_f1']:.3f} | {s['baisse_macro_f1']:+.3f} | {pire[1]:+.3f} ({pire[0]}) | {s['statut']} |")
    L += ["", f"Seuils pratiques : baisse de macro-F1 ≤ {BAISSE_F1} et aucune baisse de rappel > {BAISSE_RAPPEL}. "
              "Ils décrivent ; ils ne garantissent pas la robustesse sur le terrain."]
    (out / "h2.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
