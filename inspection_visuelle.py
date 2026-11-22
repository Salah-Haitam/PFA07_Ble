#!/usr/bin/env python3
"""R5 : planches d'inspection visuelle des classes communes Long / Getachew, et des doublons retires.

Pour chaque classe commune (healthy, septoria, yellow_rust), une planche montre N images tirees au hasard (graine fixe)
dans Long (en haut) et dans Getachew (en bas), a la meme echelle. Une planche supplementaire montre cote a cote,
pour chaque groupe de doublons de Getachew, l'image gardee et l'image retiree.
Les planches servent a remplir la fiche docs/fiche_inspection_R5.md. Aucune prediction du modele n'est utilisee.

Usage: python inspection_visuelle.py --long data/long2023 --getachew data/getachew --dir-getachew out/getachew --out out/r5
Dependances: pillow.
"""
import argparse, csv, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

PAIRES = {"healthy": "Healthy", "septoria": "septoria", "yellow_rust": "stripe_rust"}
EXT = {".jpg", ".jpeg", ".png"}


def vignette(p, t):
    with Image.open(p) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        return ImageOps.pad(im, (t, t), color=(235, 235, 235))


def planche(lignes, titres, t, chemin, titre):
    n = max(len(l) for l in lignes); marge, entete = 150, 34
    W, H = marge + n * (t + 4), entete + len(lignes) * (t + 22)
    pl = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(pl)
    d.text((8, 8), titre, fill="black")
    for i, (ligne, tt) in enumerate(zip(lignes, titres)):
        y = entete + i * (t + 22)
        d.text((8, y + t // 2), tt, fill="black")
        for j, (p, legende) in enumerate(ligne):
            x = marge + j * (t + 4)
            pl.paste(vignette(p, t), (x, y)); d.text((x, y + t + 3), legende[:22], fill=(80, 80, 80))
    pl.save(chemin)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--long", required=True); ap.add_argument("--getachew", required=True)
    ap.add_argument("--dir-getachew", required=True, help="dossier de l'audit externe (doublons_externe.csv)")
    ap.add_argument("--out", required=True); ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--taille", type=int, default=170); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(a.seed)
    journal = []
    for cl, cg in PAIRES.items():
        fl = sorted(p for p in (Path(a.long) / cl).iterdir() if p.suffix.lower() in EXT)
        fg = sorted(p for p in (Path(a.getachew) / cg).iterdir() if p.suffix.lower() in EXT)
        if not fl or not fg: raise SystemExit(f"ERREUR: dossier vide pour {cl} / {cg}")
        sl, sg = rng.sample(fl, min(a.n, len(fl))), rng.sample(fg, min(a.n, len(fg)))
        planche([[(p, p.name) for p in sl], [(p, p.name) for p in sg]], [f"Long\n{cl}", f"Getachew\n{cg}"],
                a.taille, out / f"planche_{cl}.png", f"R5 - classe commune '{cl}' : Long (haut) / Getachew '{cg}' (bas) - graine {a.seed}")
        journal += [{"classe": cl, "corpus": "long", "fichier": p.name} for p in sl]
        journal += [{"classe": cl, "corpus": "getachew", "fichier": p.name} for p in sg]
    paires = []
    with open(Path(a.dir_getachew) / "doublons_externe.csv", newline="") as f:
        for r in csv.DictReader(f):
            g = Path(a.getachew) / r["image_gardee"]
            for ret in r["images_retirees"].split(" | "):
                paires.append([(g, "gardee " + Path(r["image_gardee"]).name), (Path(a.getachew) / ret, "retiree " + Path(ret).name)])
    if paires:
        planche(paires, [f"groupe {i+1}" for i in range(len(paires))], 260, out / "planche_doublons_getachew.png",
                "R5 - doublons Getachew : image gardee (gauche) / image retiree (droite)")
    with open(out / "echantillon_inspection.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["classe", "corpus", "fichier"]); w.writeheader(); w.writerows(journal)
    print(f"planches ecrites dans {out}")


if __name__ == "__main__":
    main()
