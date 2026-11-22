#!/usr/bin/env python3
"""Benchmark du modele TFLite sur PC (CPU), sans dependance supplementaire.
Usage: python benchmark_pc.py --model out/e0/cnn_e0_float32.tflite --img 224 --runs 100 --warmup 10
Mesure: latence par image (median, moyenne, P95), taille du fichier.
"""
import argparse, platform, statistics, time
from pathlib import Path
import numpy as np, tensorflow as tf

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--threads", type=int, default=1)
    a = ap.parse_args()

    taille = Path(a.model).stat().st_size / 1e6
    inter = tf.lite.Interpreter(model_path=a.model, num_threads=a.threads)
    inter.allocate_tensors()
    i_in = inter.get_input_details()[0]; i_out = inter.get_output_details()[0]
    x = np.random.rand(1, a.img, a.img, 3).astype(np.float32)

    for _ in range(a.warmup):
        inter.set_tensor(i_in["index"], x); inter.invoke(); inter.get_tensor(i_out["index"])

    temps = []
    for _ in range(a.runs):
        t = time.perf_counter()
        inter.set_tensor(i_in["index"], x); inter.invoke(); inter.get_tensor(i_out["index"])
        temps.append((time.perf_counter() - t) * 1000)  # ms

    temps.sort()
    print(f"Appareil: PC ({platform.system()} {platform.machine()}, {a.threads} thread(s))")
    print(f"Modele: {a.model}  |  taille: {taille:.2f} Mo")
    print(f"Images: {a.runs} (apres {a.warmup} de prechauffage)")
    print(f"Latence par image:")
    print(f"  mediane: {statistics.median(temps):.1f} ms")
    print(f"  moyenne: {statistics.mean(temps):.1f} ms")
    print(f"  P95:     {temps[int(0.95 * len(temps)) - 1]:.1f} ms")
    print(f"  min/max: {min(temps):.1f} / {max(temps):.1f} ms")

if __name__ == "__main__":
    main()
