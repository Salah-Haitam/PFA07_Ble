#!/usr/bin/env python3
"""Quantification FP16 / INT8 (protocole S8 v3, § 8) et comparaison au FP32 du MEME modele, sur la VALIDATION.

Etapes :
  manifeste : ensemble de calibration INT8 = 240 images du TRAIN, 48 par classe ; dans chaque classe, tirage stratifie
              par appareil, proportionnel aux effectifs du train (plus grands restes) ; graine 20261206 ; ordre croissant
              des identifiants ; ecrit <out>/calibration_int8.csv (id, classe, appareil, sha256). A COMMITER AVANT l'export.
  exporter  : pour chaque modele .keras : FP32, FP16 (poids float16) et INT8 entier (entree / sortie float32, calibration
              sur le manifeste), SHA-256 et taille de chaque .tflite ; puis, sur la validation : macro-F1, rappels,
              concordance des classes avec FP32, ecart maximal des probabilites (softmax) avec FP32 et, si une calibration
              H5 gelee est fournie, concordance des decisions d'abstention ; latence PC (benchmark_pc.py, 4 threads).
Criteres (fixes avant l'export) : baisse de macro-F1 <= 0,01 ; baisse de chaque rappel <= 0,03 ; concordance des classes
>= 98 % ; ecart maximal des probabilites <= 0,05 ; concordance des decisions d'abstention >= 97 %.
Choix : INT8 si les criteres sont remplis ET si son gain est reel (taille >= 40 % plus petite que FP16, la latence sur
telephone n'etant pas mesuree dans ce projet) ; sinon FP16 s'il remplit les criteres ; sinon FP32.

Usage: python quantifier.py manifeste --root data/long2023 --splits out/long2023_composantes300 --seances out/r4/seances_long2023.csv --out out/s9/quantification
       python quantifier.py exporter  --modeles out/s9/campagne/<retenu>/seed_*/degel/modele.keras --root data/long2023 \
                                      --splits out/long2023_composantes300 --manifeste out/s9/quantification/calibration_int8.csv \
                                      [--calibration-h5 out/s9/h5/calibration_gelee.json] --out out/s9/quantification
Dependances: tensorflow, numpy.
"""
import argparse, csv, glob, hashlib, json, random, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
GRAINE, PAR_CLASSE = 20261206, 48
CRIT = {"baisse_macro_f1": 0.01, "baisse_rappel": 0.03, "concordance_classes": 0.98, "ecart_proba_max": 0.05,
        "concordance_abstention": 0.97, "gain_taille_int8_vs_fp16": 0.40}


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def manifeste(a):
    with open(Path(a.splits) / "split_train.csv", newline="", encoding="utf-8") as f:
        tr = list(csv.DictReader(f))
    with open(a.seances, newline="", encoding="utf-8") as f:
        app = {r["id"]: r["appareil"] or "inconnu" for r in csv.DictReader(f)}
    rng = random.Random(GRAINE)
    choisies = []
    for c in CLASSES:
        v = sorted((r for r in tr if r["classe"] == c), key=lambda r: r["id"])
        par = defaultdict(list)
        for r in v: par[app[r["id"]]].append(r)
        exact = {k: PAR_CLASSE * len(l) / len(v) for k, l in par.items()}
        q = {k: int(e) for k, e in exact.items()}
        for k in sorted(exact, key=lambda k: (-(exact[k] - q[k]), k))[:PAR_CLASSE - sum(q.values())]: q[k] += 1
        for k in sorted(par): choisies += rng.sample(par[k], min(q[k], len(par[k])))
    choisies.sort(key=lambda r: r["id"])
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "calibration_int8.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe", "appareil", "sha256"])
        for r in choisies: w.writerow([r["id"], r["path"], r["classe"], app[r["id"]], sha(Path(a.root) / r["path"])])
    print(f"{len(choisies)} images ->", out / "calibration_int8.csv", "| sha256 du manifeste", sha(out / "calibration_int8.csv"))


def charger(root, lignes, img):
    import tensorflow as tf
    return np.stack([tf.image.resize(tf.io.decode_image(tf.io.read_file(str(Path(root) / r["path"])), channels=3,
                                                         expand_animations=False), (img, img)).numpy() for r in lignes]).astype(np.float32)


def executer(chemin, X):
    """Interprete LiteRT ; si le delegue XNNPACK refuse le graphe (cas observe pour INT8 + hard-swish), on execute avec
    les noyaux de reference (BUILTIN_WITHOUT_DEFAULT_DELEGATES) et on le declare."""
    import tensorflow as tf
    moteur = "XNNPACK (defaut)"
    try:
        it = tf.lite.Interpreter(model_path=str(chemin), num_threads=4); it.allocate_tensors()
    except RuntimeError:
        moteur = "noyaux LiteRT sans delegue (XNNPACK refuse le graphe)"
        it = tf.lite.Interpreter(model_path=str(chemin), num_threads=4,
                                 experimental_op_resolver_type=tf.lite.experimental.OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
        it.allocate_tensors()
    e, s = it.get_input_details()[0], it.get_output_details()[0]
    out = []
    for x in X:
        it.set_tensor(e["index"], x[None].astype(e["dtype"])); it.invoke(); out.append(it.get_tensor(s["index"])[0].astype(np.float64))
    return np.array(out), moteur


def softmax(L, T=1.0):
    z = L / T; z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)


def scores(y, p):
    f1, rap = [], []
    for k in range(len(CLASSES)):
        tp = int(((y == k) & (p == k)).sum()); fp = int(((y != k) & (p == k)).sum()); fn = int(((y == k) & (p != k)).sum())
        f1.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn)); rap.append(0.0 if tp + fn == 0 else tp / (tp + fn))
    return float(np.mean(f1)), np.array(rap)


def exporter(a):
    import tensorflow as tf
    with open(a.manifeste, newline="", encoding="utf-8") as f:
        cal = list(csv.DictReader(f))
    with open(Path(a.splits) / "split_val.csv", newline="", encoding="utf-8") as f:
        val = list(csv.DictReader(f))
    Xc, Xv = charger(a.root, cal, a.img), charger(a.root, val, a.img)
    y = np.array([IDX[r["classe"]] for r in val])
    h5 = json.loads(Path(a.calibration_h5).read_text(encoding="utf-8")) if a.calibration_h5 else {}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    res = {}
    for f in sorted(x for m in a.modeles for x in glob.glob(m)):
        g = (re.search(r"seed_(\d+)", f.replace("\\", "/")) or [None, Path(f).stem])[1]
        d = out / f"seed_{g}"; d.mkdir(parents=True, exist_ok=True)
        m = tf.keras.models.load_model(f)
        fichiers = {}
        for fmt in ("fp32", "fp16", "int8"):
            conv = tf.lite.TFLiteConverter.from_keras_model(m)
            if fmt == "fp16":
                conv.optimizations = [tf.lite.Optimize.DEFAULT]; conv.target_spec.supported_types = [tf.float16]
            elif fmt == "int8":
                conv.optimizations = [tf.lite.Optimize.DEFAULT]
                conv.representative_dataset = lambda: ([x[None]] for x in Xc)
                conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
            p = d / f"modele_{fmt}.tflite"; p.write_bytes(conv.convert()); fichiers[fmt] = p
        ex = {fmt: executer(p, Xv) for fmt, p in fichiers.items()}
        L = {fmt: v[0] for fmt, v in ex.items()}
        T = h5.get(g, {}).get("temperature", 1.0); t = h5.get(g, {}).get("seuil_abstention")
        P = {fmt: softmax(l, T) for fmt, l in L.items()}
        ref_f1, ref_r = scores(y, P["fp32"].argmax(1))
        r = {"modele_keras": f.replace("\\", "/"), "temperature": T, "seuil_abstention": t}
        for fmt, p in fichiers.items():
            mf, rp = scores(y, P[fmt].argmax(1))
            e = {"fichier": p.name, "sha256": sha(p), "taille_octets": p.stat().st_size, "macro_f1": mf,
                 "baisse_macro_f1": ref_f1 - mf, "baisse_rappel_max": float((ref_r - rp).max()),
                 "concordance_classes": float((P[fmt].argmax(1) == P["fp32"].argmax(1)).mean()),
                 "ecart_proba_max": float(np.abs(P[fmt] - P["fp32"]).max()), "moteur": ex[fmt][1]}
            if t is not None:
                e["concordance_abstention"] = float(((P[fmt].max(1) >= t) == (P["fp32"].max(1) >= t)).mean())
            if fmt != "fp32":
                e["criteres_precision"] = (e["baisse_macro_f1"] <= CRIT["baisse_macro_f1"] + 1e-12 and
                                           e["baisse_rappel_max"] <= CRIT["baisse_rappel"] + 1e-12 and
                                           e["concordance_classes"] >= CRIT["concordance_classes"] and
                                           e["ecart_proba_max"] <= CRIT["ecart_proba_max"] and
                                           e.get("concordance_abstention", 1.0) >= CRIT["concordance_abstention"])
            b = subprocess.run([sys.executable, "benchmark_pc.py", "--model", str(p), "--threads", "4", "--runs", "100",
                                "--repetitions", "3"], capture_output=True, text=True)
            e["benchmark_pc"] = b.stdout.strip().splitlines()[-3:] if b.returncode == 0 else f"echec : {b.stderr[-300:]}"
            r[fmt] = e
        r["int8_gain_taille_vs_fp16"] = 1 - r["int8"]["taille_octets"] / r["fp16"]["taille_octets"]
        res[g] = r
        tf.keras.backend.clear_session()
    ok = lambda fmt: all(res[g][fmt]["criteres_precision"] for g in res)
    gain = all(res[g]["int8_gain_taille_vs_fp16"] >= CRIT["gain_taille_int8_vs_fp16"] for g in res)
    choix = "INT8" if ok("int8") and gain else ("FP16" if ok("fp16") else "FP32")
    (out / "quantification.json").write_text(json.dumps({"criteres": CRIT, "par_graine": res, "choix": choix}, indent=2,
                                                       ensure_ascii=False), encoding="utf-8")
    Lg = ["# Quantification FP16 / INT8 (validation, écarts mesurés contre le FP32 du même modèle)", "",
          "| Graine | Format | taille (Mo) | macro-F1 | baisse F1 | pire baisse rappel | concordance classes | écart proba max | concordance abstention | critères |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for g, r in res.items():
        for fmt in ("fp32", "fp16", "int8"):
            e = r[fmt]
            Lg.append(f"| {g} | {fmt.upper()} | {e['taille_octets'] / 1e6:.2f} | {e['macro_f1']:.3f} | {e['baisse_macro_f1']:+.3f} | "
                      f"{e['baisse_rappel_max']:+.3f} | {e['concordance_classes']:.3f} | {e['ecart_proba_max']:.4f} | "
                      f"{e.get('concordance_abstention', '—')} | {'—' if fmt == 'fp32' else ('oui' if e['criteres_precision'] else 'non')} |")
    Lg += ["", f"**Format retenu : {choix}.** Règle : INT8 si critères remplis et taille ≥ 40 % plus petite que FP16 ; "
               "sinon FP16 si critères remplis ; sinon FP32. La latence sur téléphone n'est pas mesurée (hors périmètre)."]
    (out / "quantification.md").write_text("\n".join(Lg) + "\n", encoding="utf-8")
    print("\n".join(Lg))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("manifeste", "exporter"))
    ap.add_argument("--root", default="data/long2023"); ap.add_argument("--splits", default="out/long2023_composantes300")
    ap.add_argument("--seances", default="out/r4/seances_long2023.csv"); ap.add_argument("--manifeste")
    ap.add_argument("--modeles", nargs="+"); ap.add_argument("--calibration-h5"); ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--out", default="out/s9/quantification")
    a = ap.parse_args()
    manifeste(a) if a.etape == "manifeste" else exporter(a)


if __name__ == "__main__":
    main()
