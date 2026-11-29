#!/usr/bin/env python3
"""R3 (expertise S5-S6) : sensibilite de la definition des seances photo. Analyse DESCRIPTIVE.

Sur la partition principale (par defaut out/long2023_seances60, construite avec un seuil de 60 s), on recalcule
les seances pour plusieurs seuils (30, 60, 120, 300 s) et on mesure, pour chacun, combien de seances seraient
coupees entre train / val / test et combien d'images de validation et de test auraient une "soeur" a
l'entrainement. On liste aussi les paires d'images consecutives (meme appareil) dont l'ecart est juste au-dessus
du seuil retenu et qui tombent dans des partitions differentes : ce sont les cas limites a inspecter a la main.
La partition principale n'est PAS modifiee (docs/protocole_S7.md).

Usage: python sensibilite_seances.py --root data/long2023 --splits out/long2023_seances60 --out out/r3
Sorties: sensibilite.json, sensibilite.md, paires_frontiere.csv, planche_paires_frontiere.png
Dependances: pillow (et analyse_independance.py).
"""
import argparse, csv, json
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from analyse_independance import lire_meta, seances


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--seuils", default="30,60,120,300"); ap.add_argument("--seuil-retenu", type=float, default=60)
    ap.add_argument("--max-ecart-paires", type=float, default=300); ap.add_argument("--n-planche", type=int, default=12)
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out); out.mkdir(parents=True, exist_ok=True)

    lignes = []
    for s in ("train", "val", "test"):
        with open(Path(a.splits) / f"split_{s}.csv", newline="") as f:
            for r in csv.DictReader(f):
                app, t, brut = lire_meta(root / r["path"])
                lignes.append({**r, "partition": s, "appareil": app, "t": t, "date": brut})
    if not lignes: raise SystemExit("ERREUR: aucune image lue")
    par_id = {l["id"]: l for l in lignes}
    items = [(l["id"], l["appareil"], l["t"]) for l in lignes]
    n_vt = sum(l["partition"] != "train" for l in lignes)

    resultats = []
    for g in [float(x) for x in a.seuils.split(",")]:
        sm = seances(items, g)
        parts, taille, classes = defaultdict(set), Counter(), defaultdict(set)
        for l in lignes:
            s = sm[l["id"]]; parts[s].add(l["partition"]); taille[s] += 1; classes[s].add(l["classe"])
        coupees = {s for s, p in parts.items() if len(p) > 1}
        exposees = sum(1 for l in lignes if l["partition"] != "train" and sm[l["id"]] in coupees and "train" in parts[sm[l["id"]]])
        multi = [n for n in taille.values() if n > 1]
        resultats.append({"seuil_s": g, "seances": len(parts), "seances_multi_images": len(multi),
                          "taille_moyenne_seances_multi": round(sum(multi) / len(multi), 2) if multi else 0,
                          "taille_max": max(taille.values()), "seances_multi_classes": sum(len(c) > 1 for c in classes.values()),
                          "seances_coupees": len(coupees), "images_val_test_exposees": exposees,
                          "part_val_test_exposee": round(exposees / n_vt, 3)})

    # paires consecutives (meme appareil) juste au-dessus du seuil retenu, dans des partitions differentes
    par_app = defaultdict(list)
    for l in lignes: par_app[l["appareil"]].append(l)
    paires = []
    for app, lst in par_app.items():
        lst.sort(key=lambda l: l["t"])
        for x, y in zip(lst, lst[1:]):
            d = (y["t"] - x["t"]).total_seconds()
            if a.seuil_retenu < d <= a.max_ecart_paires and x["partition"] != y["partition"]:
                paires.append({"ecart_s": round(d, 1), "appareil": app, "id_a": x["id"], "path_a": x["path"], "classe_a": x["classe"],
                               "partition_a": x["partition"], "id_b": y["id"], "path_b": y["path"], "classe_b": y["classe"], "partition_b": y["partition"]})
    paires.sort(key=lambda p: p["ecart_s"])
    with open(out / "paires_frontiere.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(paires[0]) if paires else ["ecart_s"]); w.writeheader(); w.writerows(paires)

    # planche des paires les plus proches (inspection visuelle : meme feuille ? meme plante ?)
    sel = paires[: a.n_planche]
    if sel:
        t = 220; W, Hh = 2 * t + 260, len(sel) * (t + 30) + 40
        pl = Image.new("RGB", (W, Hh), "white"); d = ImageDraw.Draw(pl)
        d.text((8, 10), f"R3 - paires consecutives (meme appareil) separees par {a.seuil_retenu:g} a {a.max_ecart_paires:g} s, partitions differentes", fill="black")
        for i, p in enumerate(sel):
            y = 40 + i * (t + 30)
            for j, k in enumerate(("a", "b")):
                with Image.open(root / p[f"path_{k}"]) as im:
                    pl.paste(ImageOps.pad(ImageOps.exif_transpose(im).convert("RGB"), (t, t), color=(235, 235, 235)), (j * (t + 10), y))
                d.text((j * (t + 10), y + t + 4), f"{p[f'classe_{k}']} / {p[f'partition_{k}']}", fill=(60, 60, 60))
            d.text((2 * t + 30, y + t // 2), f"ecart {p['ecart_s']} s\n{p['appareil'][:22]}\nverdict : ______", fill="black")
        pl.save(out / "planche_paires_frontiere.png")

    resume = {"partition_analysee": a.splits, "images": len(lignes), "images_val_test": n_vt, "seuil_retenu_s": a.seuil_retenu,
              "sensibilite": resultats, "paires_frontiere": {"n": len(paires), "intervalle_s": [a.seuil_retenu, a.max_ecart_paires],
              "meme_classe": sum(p["classe_a"] == p["classe_b"] for p in paires),
              "dont_train_vers_val_test": sum("train" in (p["partition_a"], p["partition_b"]) for p in paires)}}
    (out / "sensibilite.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    L = [f"# R3 : sensibilite du seuil de seance (partition `{a.splits}`, seuil retenu {a.seuil_retenu:g} s)", "",
         "| Seuil | Seances | Seances >= 2 images (taille moy.) | Taille max | Seances coupees | Images val+test exposees |", "|---|---|---|---|---|---|"]
    for r in resultats:
        L.append(f"| {r['seuil_s']:g} s | {r['seances']} | {r['seances_multi_images']} ({r['taille_moyenne_seances_multi']}) | {r['taille_max']} | "
                 f"{r['seances_coupees']} | {r['images_val_test_exposees']} / {n_vt} ({100*r['part_val_test_exposee']:.1f} %) |")
    pf = resume["paires_frontiere"]
    L += ["", f"Paires consecutives a {a.seuil_retenu:g}–{a.max_ecart_paires:g} s dans des partitions differentes : **{pf['n']}** "
          f"(dont {pf['meme_classe']} de meme classe, {pf['dont_train_vers_val_test']} entre le train et val/test). "
          f"Les {len(sel)} plus proches sont dans `planche_paires_frontiere.png`, a inspecter a la main."]
    (out / "sensibilite.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
