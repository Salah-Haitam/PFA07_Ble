#!/usr/bin/env python3
"""R4 : recherche d'un identifiant de plante ou de serie dans le corpus Long, et mesure du risque de fuite.

Les noms de fichiers de Long ne contiennent que la classe et un numero (ex. Septoria1011.png) : aucun identifiant
de plante. En revanche, chaque image conserve dans ses metadonnees XMP l'appareil photo (tiff:Make / tiff:Model)
et l'heure de prise de vue a la fraction de seconde (xmp:CreateDate). On reconstitue des SEANCES : images prises
par le meme appareil, a moins de --gap secondes de l'image precedente. Deux photos d'une meme seance peuvent
montrer la meme plante (ou la meme parcelle, le meme jour, la meme lumiere).

Ce script ne modifie PAS les partitions : il mesure combien de seances sont coupees entre train, val et test,
pour plusieurs seuils, afin d'eclairer la decision R4 (voir docs/decision_R4_independance.md).

Usage: python analyse_independance.py --root data/long2023 --splits out/long2023 --out out/r4
Sorties: seances_long2023.csv (une ligne par image), r4_resume.json, r4_seuils.csv
Dependances: pillow.
"""
import argparse, csv, json, re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from PIL import Image

RX = {k: re.compile(rf'{k}(?:="([^"]*)"|>([^<]*)<)') for k in ("tiff:Make", "tiff:Model", "xmp:CreateDate")}


def lire_meta(p):
    with Image.open(p) as im:
        x = im.info.get("XML:com.adobe.xmp") or im.info.get("xmp") or b""
    if isinstance(x, bytes): x = x.decode("utf8", "ignore")
    v = {}
    for k, rx in RX.items():
        m = rx.search(x); v[k] = (m.group(1) or m.group(2)).strip() if m else ""
    d = v["xmp:CreateDate"]
    t = None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try: t = datetime.strptime(d[:26].split("+")[0], fmt); break
        except ValueError: pass
    return f'{v["tiff:Make"]} {v["tiff:Model"]}'.strip(), t, d


def seances(items, gap):
    """items: liste de (cle, appareil, datetime). Retourne {cle: id_seance}."""
    par_app = defaultdict(list)
    for k, app, t in items:
        if t is not None: par_app[app].append((t, k))
    sid, res = 0, {}
    for app, lst in sorted(par_app.items()):
        lst.sort(); prev = None
        for t, k in lst:
            if prev is None or (t - prev).total_seconds() > gap: sid += 1
            res[k] = f"s{sid:04d}"; prev = t
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True); ap.add_argument("--splits", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--gap", type=float, default=60.0, help="ecart maximal (s) entre deux images d'une meme seance (seuil principal)")
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out); out.mkdir(parents=True, exist_ok=True)

    lignes = []
    for s in ("train", "val", "test"):
        with open(Path(a.splits) / f"split_{s}.csv", newline="") as f:
            for r in csv.DictReader(f):
                app, t, brut = lire_meta(root / r["path"])
                lignes.append({**r, "partition": s, "appareil": app, "date_prise": brut, "_t": t})
    if not lignes: raise SystemExit("ERREUR: aucun manifeste lu")
    items = [(l["id"], l["appareil"], l["_t"]) for l in lignes]
    sans_date = sum(l["_t"] is None for l in lignes)

    def mesurer(gap):
        sm = seances(items, gap)
        parts, classes, taille = defaultdict(set), defaultdict(set), Counter()
        for l in lignes:
            s = sm.get(l["id"])
            if s: parts[s].add(l["partition"]); classes[s].add(l["classe"]); taille[s] += 1
        coupees = [s for s, p in parts.items() if len(p) > 1]
        img_coupees = sum(taille[s] for s in coupees)
        img_val_test_exposees = sum(1 for l in lignes if sm.get(l["id"]) in set(coupees) and l["partition"] != "train"
                                    and "train" in parts[sm[l["id"]]])
        return sm, {"gap_s": gap, "seances": len(parts), "seances_de_plusieurs_images": sum(1 for s in taille if taille[s] > 1),
                    "taille_max": max(taille.values()), "seances_coupees_entre_partitions": len(coupees),
                    "images_dans_seances_coupees": img_coupees,
                    "images_val_test_ayant_une_soeur_en_train": img_val_test_exposees,
                    "seances_multi_classes": sum(1 for s in classes if len(classes[s]) > 1)}

    seuils = []
    for g in (5, 30, 60, 300, 1800):
        seuils.append(mesurer(g)[1])
    sm, principal = mesurer(a.gap)

    n_val_test = sum(1 for l in lignes if l["partition"] != "train")
    jours = Counter((l["appareil"], l["date_prise"][:10]) for l in lignes)
    resume = {
        "images": len(lignes), "images_sans_date": sans_date,
        "appareils": Counter(l["appareil"] for l in lignes).most_common(),
        "appareil_par_classe": {c: Counter(l["appareil"] for l in lignes if l["classe"] == c).most_common()
                                for c in sorted({l["classe"] for l in lignes})},
        "couples_appareil_jour": len(jours),
        "seuil_principal": principal, "images_val_plus_test": n_val_test,
        "part_val_test_exposee": round(principal["images_val_test_ayant_une_soeur_en_train"] / n_val_test, 3),
        "sensibilite_au_seuil": seuils,
        "identifiant_plante_dans_noms": False,
    }
    (out / "r4_resume.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    with open(out / "r4_seuils.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(seuils[0])); w.writeheader(); w.writerows(seuils)
    with open(out / "seances_long2023.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe", "partition", "appareil", "date_prise", f"seance_gap{int(a.gap)}s"])
        for l in sorted(lignes, key=lambda l: (sm.get(l["id"], ""), l["date_prise"])):
            w.writerow([l["id"], l["path"], l["classe"], l["partition"], l["appareil"], l["date_prise"], sm.get(l["id"], "")])
    print(json.dumps({k: resume[k] for k in ("images", "images_sans_date", "appareils", "couples_appareil_jour",
                                             "seuil_principal", "part_val_test_exposee")}, indent=1, ensure_ascii=False))
    for s in seuils: print(s)


if __name__ == "__main__":
    main()
