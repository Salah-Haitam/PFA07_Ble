#!/usr/bin/env python3
"""R10 : export flottant du CNN E0 vers LiteRT et test de parite Keras / TFLite.

Charge out/e0/cnn_e0_best.keras, l'exporte en float32 (.tflite), compare les sorties aux images de validation et ecrit:
  out/e0/cnn_e0_float32.tflite
  out/e0/rapport_parite.json   difference maximale et moyenne des logits, accord des arg-max
  out/e0/android_contrat.json  contrat de pretraitement a copier dans l'app Android
Usage: python export_tflite.py --root data/long2023 --splits out/long2023 --out out/e0 --n 50
"""
import argparse, csv, json
from pathlib import Path
import numpy as np, tensorflow as tf

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--img", type=int, default=224); ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    out = Path(a.out)
    m = tf.keras.models.load_model(out / "cnn_e0_best.keras")
    conv = tf.lite.TFLiteConverter.from_keras_model(m)
    tflite = conv.convert()
    (out / "cnn_e0_float32.tflite").write_bytes(tflite)
    taille = len(tflite); print(f"TFLite float32 ecrit, taille {taille/1e6:.2f} Mo")

    inter = tf.lite.Interpreter(model_content=tflite); inter.allocate_tensors()
    i_in = inter.get_input_details()[0]; i_out = inter.get_output_details()[0]

    paths, vrais = [], []
    with open(Path(a.splits) / "split_val.csv", newline="") as f:
        for r in csv.DictReader(f):
            paths.append(str(Path(a.root) / r["path"])); vrais.append(r["classe"])
    paths, vrais = paths[:a.n], vrais[:a.n]
    X = np.stack([tf.image.resize(tf.io.decode_image(tf.io.read_file(p), channels=3, expand_animations=False), (a.img, a.img)).numpy() for p in paths]).astype(np.float32) / 255.0

    k = m.predict(X, verbose=0)
    t = np.zeros_like(k)
    for i, x in enumerate(X):
        inter.set_tensor(i_in["index"], x[None]); inter.invoke()
        t[i] = inter.get_tensor(i_out["index"])[0]
    diff = np.abs(k - t)
    accord = float((k.argmax(1) == t.argmax(1)).mean())
    rapport = {"n_images": int(len(X)), "difference_max_logits": float(diff.max()),
               "difference_moyenne_logits": float(diff.mean()),
               "accord_argmax_keras_vs_tflite": accord, "taille_fichier_mo": round(taille/1e6, 3)}
    (out / "rapport_parite.json").write_text(json.dumps(rapport, indent=2))
    contrat = {"taille_entree": [a.img, a.img, 3], "dtype": "float32", "ordre_canaux": "RGB",
               "normalisation": "pixels / 255.0, puis NHWC",
               "classes_ordre_fixe": CLASSES, "fichier_modele": "cnn_e0_float32.tflite",
               "sortie_type": "logits (pas softmax) ; appliquer softmax cote Android pour afficher un pourcentage",
               "redimensionnement": "tf.image.resize bilineaire sans antialias, image entiere en 224x224, pas de recadrage ni de letterbox"}
    (out / "android_contrat.json").write_text(json.dumps(contrat, indent=2))
    print(json.dumps(rapport, indent=2))

if __name__ == "__main__":
    main()
