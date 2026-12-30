#!/usr/bin/env python3
"""Copie les 50 PNG du lot de parite (par defaut out/s9/telephone/lot_parite.csv ; modele final : --lot out/s9/telephone_final_a35/lot_parite.csv) dans les assets du test instrumente de
l'application WheatScan (WheatScan/app/src/androidTest/assets/parite/NN.png), en verifiant le SHA-256 de chaque image.
Ces copies ne sont pas versionnees (WheatScan/.gitignore) : le manifeste suffit pour les reproduire.

Usage: python preparer_parite_app.py [--lot <lot_parite.csv>]
"""
import argparse, csv, hashlib, shutil
from pathlib import Path

ICI = Path(__file__).resolve().parent
LOT = ICI / "out/s9/telephone/lot_parite.csv"
DEST = ICI / "WheatScan/app/src/androidTest/assets/parite"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lot", default=str(LOT)); a = ap.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    with open(a.lot, newline="", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    for r in lignes:
        src = ICI / "data/long2023" / r["path"]
        if hashlib.sha256(src.read_bytes()).hexdigest() != r["sha256_image"]:
            raise SystemExit(f"ERREUR : empreinte differente pour {src}")
        shutil.copyfile(src, DEST / f"{r['n']}.png")
    print(len(lignes), "images ->", DEST)


if __name__ == "__main__":
    main()
