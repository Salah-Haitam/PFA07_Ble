#!/usr/bin/env python3
"""R4 (suite) : performances du modele PAR APPAREIL PHOTO, pour tester le biais d'appareil.

Constat de l'analyse R4 : certains appareils n'apparaissent que dans certaines classes (le Nikon D3200 seulement
dans septoria et yellow_rust). Si le modele reconnait l'appareil plutot que la maladie, alors :
  - au sein d'une meme classe, l'exactitude depend fortement de l'appareil ;
  - les images Nikon d'une classe autre que septoria sont plus souvent predites "septoria" que les autres.
Ce script mesure ces deux signaux sur les predictions par image (predictions_val.csv / predictions_test.csv),
en joignant l'appareil lu dans les metadonnees (out/r4/seances_long2023.csv). Il n'entraine rien.

Usage: python analyse_par_appareil.py --runs out/e0 out/e0_seances60 --appareils out/r4/seances_long2023.csv --out out/r4
Sorties: <out>/par_appareil.json et <out>/par_appareil.csv
Dependances: scipy (test exact de Fisher).
"""
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

CIBLE = "septoria"


def court(app):
    if not app: return "inconnu (JPEG)"
    return app.replace("NIKON CORPORATION NIKON", "Nikon").replace("Apple ", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="dossiers contenant predictions_val.csv et predictions_test.csv")
    ap.add_argument("--appareils", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--min-n", type=int, default=5, help="effectif minimal pour afficher une case classe x appareil")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(a.appareils, newline="") as f:
        app = {r["id"]: court(r["appareil"]) for r in csv.DictReader(f)}

    resultat, lignes_csv = {}, []
    for run in a.runs:
        preds = []
        for part in ("val", "test"):
            p = Path(run) / f"predictions_{part}.csv"
            if not p.is_file(): raise SystemExit(f"ERREUR: {p} introuvable (lancer train_cnn_e0.py d'abord)")
            with open(p, newline="") as f:
                for r in csv.DictReader(f):
                    if r["id"] not in app: raise SystemExit(f"ERREUR: appareil inconnu pour {r['id']}")
                    preds.append({**r, "partition": part, "appareil": app[r["id"]]})
        # 1) exactitude par classe x appareil (val + test reunis : images jamais vues a l'entrainement)
        cases = defaultdict(lambda: [0, 0])
        for r in preds:
            c = cases[(r["classe_vraie"], r["appareil"])]; c[0] += 1; c[1] += r["classe_predite"] == r["classe_vraie"]
        tableau = []
        for (cl, ap_), (n, ok) in sorted(cases.items()):
            tableau.append({"classe": cl, "appareil": ap_, "n": n, "correctes": ok, "exactitude": round(ok / n, 3)})
            lignes_csv.append({"run": run, "classe": cl, "appareil": ap_, "n": n, "correctes": ok, "exactitude": round(ok / n, 3)})
        # 2) taux de prediction "septoria" sur les images NON septoria, selon l'appareil
        vers_cible = defaultdict(lambda: [0, 0])
        for r in preds:
            if r["classe_vraie"] != CIBLE:
                k = (r["classe_vraie"], r["appareil"]); vers_cible[k][0] += 1; vers_cible[k][1] += r["classe_predite"] == CIBLE
        taux = [{"classe_vraie": cl, "appareil": ap_, "n": n, f"predites_{CIBLE}": m, "taux": round(m / n, 3)}
                for (cl, ap_), (n, m) in sorted(vers_cible.items())]
        # comparaison ciblee : yellow_rust Nikon contre yellow_rust autres appareils
        def agr(filtre):
            sel = [r for r in preds if filtre(r)]
            n = len(sel); return {"n": n, "exactitude": round(sum(r["classe_predite"] == r["classe_vraie"] for r in sel) / n, 3) if n else None,
                                  f"taux_predites_{CIBLE}": round(sum(r["classe_predite"] == CIBLE for r in sel) / n, 3) if n else None}
        resultat[run] = {
            "images": len(preds), "classe_x_appareil": tableau, f"images_non_{CIBLE}_predites_{CIBLE}": taux,
            "yellow_rust_nikon": agr(lambda r: r["classe_vraie"] == "yellow_rust" and r["appareil"] == "Nikon D3200"),
            "yellow_rust_autres": agr(lambda r: r["classe_vraie"] == "yellow_rust" and r["appareil"] != "Nikon D3200"),
            "septoria_nikon": agr(lambda r: r["classe_vraie"] == CIBLE and r["appareil"] == "Nikon D3200"),
            "septoria_autres": agr(lambda r: r["classe_vraie"] == CIBLE and r["appareil"] != "Nikon D3200"),
        }
        # tests exacts de Fisher (bilateraux) : Nikon contre autres appareils, a classe vraie fixee
        from scipy.stats import fisher_exact
        tests = {}
        for cl, k in (("yellow_rust", "exactitude"), ("yellow_rust", f"taux_predites_{CIBLE}"), (CIBLE, "exactitude")):
            g, d = resultat[run][f"{cl}_nikon"], resultat[run][f"{cl}_autres"]
            x1, x2 = round(g[k] * g["n"]), round(d[k] * d["n"])
            tests[f"{cl}:{k}"] = {"nikon": f"{x1}/{g['n']}", "autres": f"{x2}/{d['n']}",
                                  "p_fisher": float(fisher_exact([[x1, g["n"] - x1], [x2, d["n"] - x2]])[1])}
        resultat[run]["tests_fisher_nikon_vs_autres"] = tests
        print(f"\n=== {run} ({len(preds)} images val + test)")
        for t in tableau:
            if t["n"] >= a.min_n: print(f"  {t['classe']:15s} {t['appareil']:24s} n={t['n']:3d}  exactitude={t['exactitude']:.2f}")
        for k in ("yellow_rust_nikon", "yellow_rust_autres", "septoria_nikon", "septoria_autres"):
            print(f"  {k:20s} {resultat[run][k]}")
        for k, v in tests.items():
            print(f"  Fisher {k:32s} Nikon {v['nikon']:>6s} vs autres {v['autres']:>6s}  p={v['p_fisher']:.4f}")
    (out / "par_appareil.json").write_text(json.dumps(resultat, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    with open(out / "par_appareil.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes_csv[0])); w.writeheader(); w.writerows(lignes_csv)


if __name__ == "__main__":
    main()
