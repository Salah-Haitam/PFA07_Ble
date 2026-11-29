#!/usr/bin/env python3
"""R9 (expertise S5-S6) : preparation du premier essai Android FP32 sur 10 images fixes.

Choisit 10 images de VALIDATION (2 par classe, graine fixe ; le test interne n'est pas utilise : protocole S7),
les pretraite exactement comme le contrat du modele (decode RGB, resize bilineaire 224 x 224, float32 NHWC,
pixels bruts [0, 255] pour E1/E2 ou / 255 pour E0), et ecrit pour chacune :
  entree_XX.bin             le tenseur d'entree brut (float32 little-endian, 1x224x224x3) a donner au telephone
et un fichier reference.json : identifiants, chemins, classes, empreinte SHA-256 de chaque tenseur, logits et classe
calcules sur PC par LiteRT (meme fichier .tflite que celui envoye au telephone) et par Keras.

Usage (conteneur Docker) :
  python preparer_essai_android.py --modele out/s5s6/e1_mobilenetv3/seed_42/degel/modele_float32.tflite \
      --keras out/s5s6/e1_mobilenetv3/seed_42/degel/modele.keras --normalisation brut \
      --root data/long2023 --splits out/long2023_seances60 --out out/r9_android/entrees
"""
import argparse, csv, hashlib, json, random
from collections import defaultdict
from pathlib import Path
import numpy as np, tensorflow as tf

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", required=True); ap.add_argument("--keras", default=None)
    ap.add_argument("--normalisation", choices=["brut", "div255"], required=True)
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--par-classe", type=int, default=2); ap.add_argument("--seed", type=int, default=42); ap.add_argument("--img", type=int, default=224)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    par_classe = defaultdict(list)
    with open(Path(a.splits) / "split_val.csv", newline="") as f:
        for r in csv.DictReader(f): par_classe[r["classe"]].append(r)
    rng = random.Random(a.seed)
    choix = [r for c in CLASSES for r in rng.sample(sorted(par_classe[c], key=lambda r: r["id"]), a.par_classe)]

    inter = tf.lite.Interpreter(model_path=a.modele); inter.allocate_tensors()
    i_in, i_out = inter.get_input_details()[0], inter.get_output_details()[0]
    keras_m = tf.keras.models.load_model(a.keras) if a.keras else None
    lignes = []
    for k, r in enumerate(choix):
        im = tf.io.decode_image(tf.io.read_file(str(Path(a.root) / r["path"])), channels=3, expand_animations=False)
        x = tf.cast(tf.image.resize(im, (a.img, a.img)), tf.float32)
        x = (x / 255.0 if a.normalisation == "div255" else x).numpy()[None].astype("<f4")
        nom = f"entree_{k:02d}.bin"; x.tofile(out / nom)
        inter.set_tensor(i_in["index"], x); inter.invoke(); lt = inter.get_tensor(i_out["index"])[0]
        lk = keras_m.predict(x, verbose=0)[0] if keras_m is not None else None
        lignes.append({"fichier": nom, "id": r["id"], "path": r["path"], "classe_vraie": r["classe"],
                       "sha256_entree": hashlib.sha256(x.tobytes()).hexdigest(),
                       "min_max_entree": [float(x.min()), float(x.max())],
                       "logits_litert_pc": [round(float(v), 6) for v in lt], "classe_litert_pc": CLASSES[int(np.argmax(lt))],
                       "logits_keras": [round(float(v), 6) for v in lk] if lk is not None else None})
    ref = {"modele": a.modele, "sha256_modele": hashlib.sha256(Path(a.modele).read_bytes()).hexdigest(),
           "entree": {"forme": [int(d) for d in i_in["shape"]], "type": np.dtype(i_in["dtype"]).name, "nom": i_in["name"],
                      "normalisation": a.normalisation, "ordre": "RGB, NHWC, float32 little-endian"},
           "sortie": {"forme": [int(d) for d in i_out["shape"]], "nom": i_out["name"]},
           "jeu": "validation (le test interne n'est pas utilise)", "graine": a.seed, "images": lignes}
    (out / "reference.json").write_text(json.dumps(ref, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in ref.items() if k != "images"}, indent=1))
    for l in lignes: print(l["fichier"], l["classe_vraie"], "->", l["classe_litert_pc"], l["min_max_entree"])


if __name__ == "__main__":
    main()
