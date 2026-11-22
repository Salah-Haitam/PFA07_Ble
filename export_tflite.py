#!/usr/bin/env python3
"""R10 : export flottant du CNN E0 vers LiteRT et test de parite Keras / TFLite.

Charge <out>/cnn_e0_best.keras, l'exporte en float32 (.tflite), compare les logits Keras et TFLite et ecrit:
  <out>/cnn_e0_float32.tflite
  <out>/rapport_parite.json   ecarts des logits et accord des arg-max, globalement ET par classe
  <out>/android_contrat.json  contrat de pretraitement, DEDUIT DU MODELE (taille, type, nombre de sorties)

Echantillon de parite :
  --n 0 (defaut)  TOUTE la validation (153 images, les 5 classes) ;
  --n K > 0       echantillon STRATIFIE de K images (repartition proportionnelle aux classes, au moins 1 par
                  classe, tirage a graine fixe --seed), fixe a l'avance et liste dans le rapport.
Le pretraitement est celui de l'entrainement (decode_image RGB, resize bilineaire, / 255).
Le script echoue si une classe n'est pas couverte, si la taille d'entree du modele differe de --img,
ou si le nombre de sorties differe du nombre de classes.

Usage: python export_tflite.py --root data/long2023 --splits out/long2023 --out out/e0
"""
import argparse, csv, hashlib, json, random, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np, tensorflow as tf

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]


def pretraiter(p, img, div255=True):
    im = tf.io.decode_image(tf.io.read_file(p), channels=3, expand_animations=False)
    x = tf.cast(tf.image.resize(im, (img, img)), tf.float32)
    return (x / 255.0 if div255 else x).numpy()


def echantillon(lignes, n, seed):
    if n <= 0 or n >= len(lignes):
        return lignes
    par_classe = defaultdict(list)
    for l in lignes: par_classe[l["classe"]].append(l)
    rng = random.Random(seed)
    quotas = {c: max(1, round(n * len(v) / len(lignes))) for c, v in par_classe.items()}
    choisies = []
    for c in sorted(par_classe):
        v = sorted(par_classe[c], key=lambda l: l["id"])
        choisies += rng.sample(v, min(quotas[c], len(v)))
    return sorted(choisies, key=lambda l: l["id"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--n", type=int, default=0, help="0 = toute la validation ; K > 0 = echantillon stratifie de K images")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--modele", default="cnn_e0_best.keras", help="fichier Keras dans --out (E1/E2 : modele.keras)")
    ap.add_argument("--normalisation", choices=["div255", "brut"], default="div255",
                    help="div255 : pixels / 255 (E0) ; brut : pixels [0, 255], normalisation integree au modele (E1, E2)")
    a = ap.parse_args()
    out = Path(a.out)
    div = a.normalisation == "div255"

    m = tf.keras.models.load_model(out / a.modele)
    tflite = tf.lite.TFLiteConverter.from_keras_model(m).convert()
    chemin_tflite = out / ("cnn_e0_float32.tflite" if a.modele == "cnn_e0_best.keras" else f"{Path(a.modele).stem}_float32.tflite")
    chemin_tflite.write_bytes(tflite)
    taille = len(tflite); print(f"TFLite float32 ecrit, taille {taille/1e6:.2f} Mo")

    inter = tf.lite.Interpreter(model_content=tflite); inter.allocate_tensors()
    i_in = inter.get_input_details()[0]; i_out = inter.get_output_details()[0]
    forme_in = [int(d) for d in i_in["shape"]]           # [1, H, W, C]
    n_sorties = int(i_out["shape"][-1])
    if forme_in[1:3] != [a.img, a.img] or forme_in[3] != 3:
        sys.exit(f"ERREUR: le modele attend {forme_in[1:]} alors que --img vaut {a.img}")
    if n_sorties != len(CLASSES):
        sys.exit(f"ERREUR: le modele a {n_sorties} sorties pour {len(CLASSES)} classes")

    with open(Path(a.splits) / "split_val.csv", newline="") as f:
        lignes = list(csv.DictReader(f))
    complet = a.n <= 0 or a.n >= len(lignes)
    lignes = echantillon(lignes, a.n, a.seed)
    couvertes = Counter(l["classe"] for l in lignes)
    absentes = [c for c in CLASSES if couvertes[c] == 0]
    if absentes:
        sys.exit(f"ERREUR: classes absentes de l'echantillon de parite : {absentes}")

    X = np.stack([pretraiter((Path(a.root) / l["path"]).as_posix(), a.img, div) for l in lignes]).astype(np.float32)
    k = m.predict(X, verbose=0)
    t = np.zeros_like(k)
    for i, x in enumerate(X):
        inter.set_tensor(i_in["index"], x[None].astype(i_in["dtype"])); inter.invoke()
        t[i] = inter.get_tensor(i_out["index"])[0]
    diff = np.abs(k - t)
    ok = k.argmax(1) == t.argmax(1)
    par_classe = {}
    for c in CLASSES:
        idx = [i for i, l in enumerate(lignes) if l["classe"] == c]
        par_classe[c] = {"n": len(idx), "accord_argmax": float(ok[idx].mean()), "difference_max_logits": float(diff[idx].max())}
    tri = np.sort(k, axis=1)
    marge_min = float((tri[:, -1] - tri[:, -2]).min())  # plus petit ecart entre les deux meilleurs logits (cas limites)

    rapport = {
        "echantillon": "toute la validation" if complet else f"stratifie, {len(lignes)} images, graine {a.seed}",
        "n_images": int(len(X)), "classes_couvertes": dict(couvertes),
        "difference_max_logits": float(diff.max()), "difference_moyenne_logits": float(diff.mean()),
        "accord_argmax_keras_vs_tflite": float(ok.mean()), "desaccords": int((~ok).sum()),
        "par_classe": par_classe,
        "plus_petite_marge_entre_les_2_premiers_logits": marge_min,
        "ids_compares": [l["id"] for l in lignes],
        "modele_tflite": {"fichier": chemin_tflite.name, "taille_fichier_mo": round(taille / 1e6, 3),
                          "sha256": hashlib.sha256(tflite).hexdigest()},
    }
    (out / "rapport_parite.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8", newline="\n")

    h, w = forme_in[1], forme_in[2]
    contrat = {"taille_entree": forme_in[1:], "dtype": np.dtype(i_in["dtype"]).name, "ordre_canaux": "RGB",
               "normalisation": "pixels / 255.0, puis NHWC" if div else
                                "AUCUNE : pixels bruts [0, 255] en float32, NHWC (la normalisation est integree au modele)",
               "classes_ordre_fixe": CLASSES, "fichier_modele": chemin_tflite.name,
               "sha256_modele": rapport["modele_tflite"]["sha256"],
               "sortie_type": f"{n_sorties} logits (pas softmax) ; appliquer softmax cote Android pour afficher un pourcentage",
               "redimensionnement": f"tf.image.resize bilineaire sans antialias, image entiere en {h}x{w}, pas de recadrage ni de letterbox"}
    (out / "android_contrat.json").write_text(json.dumps(contrat, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps({k_: v for k_, v in rapport.items() if k_ != "ids_compares"}, indent=2))


if __name__ == "__main__":
    main()
