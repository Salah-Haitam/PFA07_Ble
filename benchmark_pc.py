#!/usr/bin/env python3
"""Benchmark d'un modele LiteRT (TFLite) sur PC (CPU).

La forme et le type de l'entree sont LUS DANS LE MODELE (float32, float16 a entree float, ou int8 / uint8).
Pour un modele quantifie, l'entree aleatoire dans [0, 1] est quantifiee avec l'echelle et le zero du modele.
Le temps mesure couvre set_tensor + invoke + get_tensor (hors pretraitement de l'image).

Sorties : affichage console ET fichier JSON (par defaut a cote du modele : benchmark_<nom>_<threads>t.json)
contenant la configuration, la plateforme, l'empreinte SHA-256 du modele, la charge CPU (si disponible)
et TOUTES les durees brutes de chaque repetition.

Usage: python benchmark_pc.py --model out/e0/cnn_e0_float32.tflite --threads 4 --runs 100 --warmup 10 --repetitions 3
"""
import argparse, datetime, hashlib, json, math, os, platform, statistics, time
from pathlib import Path
import numpy as np, tensorflow as tf


def entree_aleatoire(det, rng):
    forme, dtype = det["shape"], np.dtype(det["dtype"])
    x = rng.random(forme, dtype=np.float32)
    if dtype.kind in "iu":  # modele quantifie : x_q = x / echelle + zero
        echelle, zero = det["quantization"]
        if not echelle:
            raise SystemExit("ERREUR: entree entiere sans parametres de quantification")
        info = np.iinfo(dtype)
        return np.clip(np.round(x / echelle + zero), info.min, info.max).astype(dtype)
    return x.astype(dtype)


def stats(t):
    s = sorted(t)
    return {"n": len(s), "mediane_ms": statistics.median(s), "moyenne_ms": statistics.mean(s),
            "p95_ms": s[max(0, math.ceil(0.95 * len(s)) - 1)], "min_ms": s[0], "max_ms": s[-1],
            "ecart_type_ms": statistics.stdev(s) if len(s) > 1 else 0.0}


def charge_cpu():
    try:
        return [round(v, 2) for v in os.getloadavg()]  # Linux / macOS
    except (AttributeError, OSError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--repetitions", type=int, default=3, help="nombre de series de --runs mesures")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--json", default=None, help="fichier de sortie (defaut : a cote du modele)")
    a = ap.parse_args()

    mod = Path(a.model)
    octets = mod.read_bytes()
    inter = tf.lite.Interpreter(model_path=str(mod), num_threads=a.threads)
    inter.allocate_tensors()
    i_in = inter.get_input_details()[0]; i_out = inter.get_output_details()[0]
    x = entree_aleatoire(i_in, np.random.default_rng(a.seed))

    charge_avant = charge_cpu()
    for _ in range(a.warmup):
        inter.set_tensor(i_in["index"], x); inter.invoke(); inter.get_tensor(i_out["index"])
    series = []
    for _ in range(a.repetitions):
        t_ = []
        for _ in range(a.runs):
            t = time.perf_counter()
            inter.set_tensor(i_in["index"], x); inter.invoke(); inter.get_tensor(i_out["index"])
            t_.append((time.perf_counter() - t) * 1000)
        series.append(t_)
    tous = [v for s in series for v in s]
    g = stats(tous)

    rapport = {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "modele": {"chemin": mod.as_posix(), "taille_mo": round(len(octets) / 1e6, 3), "sha256": hashlib.sha256(octets).hexdigest(),
                   "entree": {"forme": [int(d) for d in i_in["shape"]], "type": np.dtype(i_in["dtype"]).name,
                              "quantification": [float(q) for q in i_in["quantization"]]},
                   "sortie": {"forme": [int(d) for d in i_out["shape"]], "type": np.dtype(i_out["dtype"]).name}},
        "config": {"threads": a.threads, "runs": a.runs, "warmup": a.warmup, "repetitions": a.repetitions, "seed": a.seed,
                   "mesure": "set_tensor + invoke + get_tensor, hors pretraitement"},
        "plateforme": {"systeme": platform.platform(), "machine": platform.machine(), "processeur": platform.processor(),
                       "coeurs_logiques": os.cpu_count(), "python": platform.python_version(), "tensorflow": tf.__version__},
        "charge_cpu_1_5_15_min": {"avant": charge_avant, "apres": charge_cpu()},
        "global": g,
        "par_repetition": [stats(s) for s in series],
        "durees_brutes_ms": [[round(v, 4) for v in s] for s in series],
    }
    sortie = Path(a.json) if a.json else mod.with_name(f"benchmark_{mod.stem}_{a.threads}t.json")
    sortie.write_text(json.dumps(rapport, indent=1), encoding="utf-8", newline="\n")

    e = rapport["modele"]["entree"]
    print(f"Appareil: PC ({platform.system()} {platform.machine()}, {a.threads} thread(s), {os.cpu_count()} coeurs logiques)")
    print(f"Modele: {mod.as_posix()}  |  taille: {len(octets)/1e6:.2f} Mo  |  entree {e['forme']} {e['type']}")
    print(f"Mesures: {a.repetitions} x {a.runs} (apres {a.warmup} de prechauffage)  |  charge CPU avant/apres: {charge_avant} / {rapport['charge_cpu_1_5_15_min']['apres']}")
    print("Latence par image:")
    print(f"  mediane: {g['mediane_ms']:.1f} ms")
    print(f"  moyenne: {g['moyenne_ms']:.1f} ms")
    print(f"  P95:     {g['p95_ms']:.1f} ms")
    print(f"  min/max: {g['min_ms']:.1f} / {g['max_ms']:.1f} ms")
    print("  medianes par repetition: " + ", ".join(f"{r['mediane_ms']:.1f}" for r in rapport["par_repetition"]) + " ms")
    print(f"Traces brutes: {sortie.as_posix()}")


if __name__ == "__main__":
    main()
