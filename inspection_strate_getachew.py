#!/usr/bin/env python3
"""S10 : planches de vignettes de Getachew pour coder la strate « fond de jean » (docs/strate_getachew_S10.md).

AUCUN modele n'est charge, aucune prediction n'est calculee : seules les images et le manifeste sont lus.

Usage :
  python inspection_strate_getachew.py planches   planches de 35 vignettes (7 x 5) dans out/getachew/strate/
  python inspection_strate_getachew.py synthese   effectifs par strate et par classe depuis out/getachew/strate/codes.csv
"""
import argparse, csv, json, collections
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

MAN = Path("out/getachew/manifeste_externe_final.csv"); ROOT = Path("data/getachew"); OUT = Path("out/getachew/strate")
COLS, ROWS, V = 7, 5, 220


def planches():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(MAN, encoding="utf-8")))
    n = COLS * ROWS
    for k in range(0, len(rows), n):
        lot = rows[k:k + n]
        pl = Image.new("RGB", (COLS * V, ROWS * (V + 18)), "white"); d = ImageDraw.Draw(pl)
        for i, r in enumerate(lot):
            im = Image.open(ROOT / r["path"]); im.draft("RGB", (V * 2, V * 2)); im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((V - 6, V - 6))
            x, y = (i % COLS) * V, (i // COLS) * (V + 18)
            pl.paste(im, (x + (V - im.width) // 2, y + (V - im.height) // 2))
            d.text((x + 4, y + V + 2), r["id"], fill="black")
        pl.save(OUT / f"planche_{k // n + 1:02d}.jpg", quality=88)
    print(len(rows), "images,", (len(rows) + n - 1) // n, "planches")


def synthese():
    man = {r["id"]: r for r in csv.DictReader(open(MAN, encoding="utf-8"))}
    codes = {r["id"]: r["code"] for r in csv.DictReader(open(OUT / "codes.csv", encoding="utf-8"))}
    manquants = sorted(set(man) - set(codes)); assert not manquants, f"images non codees : {manquants[:5]}"
    assert set(codes.values()) <= {"J", "A", "I"}
    eff = collections.Counter((man[i]["classe_harmonisee"], c) for i, c in codes.items())
    classes = sorted({k[0] for k in eff})
    res = {"effectifs": {c: {s: eff[(c, s)] for s in "JAI"} for c in classes},
           "total": dict(collections.Counter(codes.values()))}
    json.dump(res, open(OUT / "effectifs_strate.json", "w", encoding="utf-8"), indent=1)
    lignes = ["| Classe | J (jean) | A (autre) | I (incertain) | Total |", "|---|---|---|---|---|"]
    for c in classes:
        e = res["effectifs"][c]; lignes.append(f"| {c} | {e['J']} | {e['A']} | {e['I']} | {sum(e.values())} |")
    t = res["total"]; lignes.append(f"| **total** | {t.get('J', 0)} | {t.get('A', 0)} | {t.get('I', 0)} | {sum(t.values())} |")
    (OUT / "effectifs_strate.md").write_text("# Strate de Getachew : effectifs (sans aucune prediction)\n\n" + "\n".join(lignes) + "\n", encoding="utf-8")
    print("\n".join(lignes))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("etape", choices=("planches", "synthese"))
    {"planches": planches, "synthese": synthese}[ap.parse_args().etape]()
