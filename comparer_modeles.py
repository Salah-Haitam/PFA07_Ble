#!/usr/bin/env python3
"""S5-S6 : comparaison multi-graines E0 / E1 / E2 selon docs/protocole_S5_S6.md.

Lit out/s5s6/ :
  e0/seed_<s>/predictions_{val,test}.csv
  e1_mobilenetv3/seed_<s>/{gel,degel}/predictions_{val,test}.csv
  e2_efficientnetb0/seed_<s>/{gel,degel}/predictions_{val,test}.csv
et produit comparaison.json et comparaison.md :
  - moyenne et ecart-type sur les graines : macro-F1 val et test, accuracy, R6 strict, F1 par classe ;
  - choix de la variante (gel / degel) et du modele recommande sur la moyenne du macro-F1 de VALIDATION ;
  - ecart de macro-F1 test avec E0 : IC 95 % par bootstrap apparie, stratifie par classe (2000 tirages ; chaque tirage
    moyenne les graines disponibles) ;
  - biais d'appareil (validation + test reunis) : exactitude Nikon / autres pour la septoriose et la rouille jaune,
    taux de rouilles jaunes Nikon predites septoriose, macro-F1 par appareil.
Fonctionne sur des resultats partiels (graines manquantes) : le nombre de graines est indique.

Usage: python comparer_modeles.py --dir out/s5s6 --appareils out/r4/seances_long2023.csv
"""
import argparse, csv, json
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
COM = [IDX[c] for c in ("healthy", "septoria", "yellow_rust")]
VARIANTES = [("E0", "e0", None), ("E1 gel", "e1_mobilenetv3", "gel"), ("E1 degel", "e1_mobilenetv3", "degel"),
             ("E2 gel", "e2_efficientnetb0", "gel"), ("E2 degel", "e2_efficientnetb0", "degel")]


def f1_par_classe(y, p, labels=range(5)):
    cm = np.bincount(y * 5 + p, minlength=25).reshape(5, 5)
    res = []
    for k in labels:
        tp = cm[k, k]; fp = cm[:, k].sum() - tp; fn = cm[k, :].sum() - tp
        res.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return np.array(res)


def macro_f1(y, p, labels=range(5)):
    return float(f1_par_classe(y, p, labels).mean())


def lire(chemin):
    with open(chemin, newline="") as f:
        r = list(csv.DictReader(f))
    return [x["id"] for x in r], np.array([IDX[x["classe_vraie"]] for x in r]), np.array([IDX[x["classe_predite"]] for x in r])


def ms(v):
    v = np.asarray(v, float)
    return {"moyenne": round(float(v.mean()), 4), "ecart_type": round(float(v.std(ddof=1)), 4) if len(v) > 1 else None,
            "min": round(float(v.min()), 4), "max": round(float(v.max()), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="out/s5s6"); ap.add_argument("--appareils", default="out/r4/seances_long2023.csv")
    ap.add_argument("--bootstrap", type=int, default=2000); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    D = Path(a.dir)
    with open(a.appareils, newline="") as f:
        app = {r["id"]: r["appareil"] for r in csv.DictReader(f)}
    NIKON = "NIKON CORPORATION NIKON D3200"

    runs = {}   # variante -> {graine: {"val": (ids,y,p), "test": (...)}}
    for nom, dossier, sous in VARIANTES:
        for sd in sorted((D / dossier).glob("seed_*")):
            d = sd / sous if sous else sd
            if (d / "predictions_test.csv").is_file() and (d / "predictions_val.csv").is_file():
                runs.setdefault(nom, {})[int(sd.name.split("_")[1])] = {p: lire(d / f"predictions_{p}.csv") for p in ("val", "test")}
    if "E0" not in runs: raise SystemExit("ERREUR: aucun resultat E0 dans " + str(D))

    ids_test, y_test = next(iter(runs["E0"].values()))["test"][:2]
    for nom, rs in runs.items():
        for s, r in rs.items():
            if r["test"][0] != ids_test: raise SystemExit(f"ERREUR: {nom} graine {s} n'a pas le meme jeu de test")

    res = {"graines": {n: sorted(rs) for n, rs in runs.items()}, "variantes": {}}
    for nom, rs in runs.items():
        v = {"val_macro_f1": [], "test_macro_f1": [], "val_accuracy": [], "test_accuracy": [], "test_r6_strict": [], "f1_test_par_classe": []}
        for s in sorted(rs):
            (_, yv, pv), (_, yt, pt) = rs[s]["val"], rs[s]["test"]
            v["val_macro_f1"].append(macro_f1(yv, pv)); v["test_macro_f1"].append(macro_f1(yt, pt))
            v["val_accuracy"].append(float((yv == pv).mean())); v["test_accuracy"].append(float((yt == pt).mean()))
            m = np.isin(yt, COM); v["test_r6_strict"].append(float(f1_par_classe(yt[m], pt[m], COM).mean()))
            v["f1_test_par_classe"].append(f1_par_classe(yt, pt).tolist())
        res["variantes"][nom] = {k: ms(x) for k, x in v.items() if k != "f1_test_par_classe"}
        res["variantes"][nom]["f1_test_par_classe_moyen"] = dict(zip(CLASSES, np.round(np.mean(v["f1_test_par_classe"], 0), 3).tolist()))
        res["variantes"][nom]["n_graines"] = len(rs)

    # choix sur la VALIDATION (regle du protocole)
    choix = {}
    for arch in ("E1", "E2"):
        cand = [n for n in runs if n.startswith(arch)]
        if cand: choix[arch] = max(cand, key=lambda n: res["variantes"][n]["val_macro_f1"]["moyenne"])
    tous = ["E0"] + list(choix.values())
    res["choix_sur_validation"] = {"variante_retenue_par_architecture": choix,
                                   "modele_recommande": max(tous, key=lambda n: res["variantes"][n]["val_macro_f1"]["moyenne"])}

    # bootstrap apparie stratifie (test) : ecart de macro-F1 moyen (sur les graines) avec E0
    rng = np.random.default_rng(a.seed)
    par_classe = [np.where(y_test == k)[0] for k in range(5)]
    preds = {n: np.stack([rs[s]["test"][2] for s in sorted(rs)]) for n, rs in runs.items()}
    def moyenne_f1(n, idx): return float(np.mean([macro_f1(y_test[idx], p[idx]) for p in preds[n]]))
    tirages = {n: [] for n in runs if n != "E0"}
    for _ in range(a.bootstrap):
        idx = np.concatenate([rng.choice(ix, size=len(ix), replace=True) for ix in par_classe])
        e0 = moyenne_f1("E0", idx)
        for n in tirages: tirages[n].append(moyenne_f1(n, idx) - e0)
    complet = np.arange(len(y_test))
    res["ecart_test_avec_E0"] = {}
    for n, t in tirages.items():
        t = np.array(t); est = moyenne_f1(n, complet) - moyenne_f1("E0", complet)
        lo, hi = np.percentile(t, [2.5, 97.5])
        res["ecart_test_avec_E0"][n] = {"ecart_macro_f1": round(est, 4), "ic95": [round(float(lo), 4), round(float(hi), 4)],
                                        "conclusion": "superieur a E0" if lo > 0 else ("inferieur a E0" if hi < 0 else "non concluant (IC contient 0)")}

    # biais d'appareil (val + test reunis)
    res["biais_appareil"] = {}
    for n, rs in runs.items():
        acc = {"septoria_nikon": [], "septoria_autres": [], "yellow_rust_nikon": [], "yellow_rust_autres": [],
               "yellow_rust_nikon_predites_septoria": [], "yellow_rust_autres_predites_septoria": [],
               "macro_f1_iphone7": [], "macro_f1_nikon_2_classes": []}
        for s in sorted(rs):
            ids = rs[s]["val"][0] + rs[s]["test"][0]
            y = np.concatenate([rs[s]["val"][1], rs[s]["test"][1]]); p = np.concatenate([rs[s]["val"][2], rs[s]["test"][2]])
            nk = np.array([app[i] == NIKON for i in ids]); ip7 = np.array([app[i] == "Apple iPhone 7" for i in ids])
            for cl in ("septoria", "yellow_rust"):
                k = IDX[cl]
                acc[f"{cl}_nikon"].append(float((p[(y == k) & nk] == k).mean()))
                acc[f"{cl}_autres"].append(float((p[(y == k) & ~nk] == k).mean()))
            yr = y == IDX["yellow_rust"]
            acc["yellow_rust_nikon_predites_septoria"].append(float((p[yr & nk] == IDX["septoria"]).mean()))
            acc["yellow_rust_autres_predites_septoria"].append(float((p[yr & ~nk] == IDX["septoria"]).mean()))
            acc["macro_f1_iphone7"].append(macro_f1(y[ip7], p[ip7]))
            lab = [IDX["septoria"], IDX["yellow_rust"]]
            acc["macro_f1_nikon_2_classes"].append(float(f1_par_classe(y[nk], p[nk], lab).mean()))
        res["biais_appareil"][n] = {k: round(float(np.mean(v)), 3) for k, v in acc.items()}

    (D / "comparaison.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    # rapport markdown
    f = lambda d: f"{d['moyenne']:.3f}" + (f" ± {d['ecart_type']:.3f}" if d["ecart_type"] is not None else "")
    L = ["# Comparaison S5–S6 (généré par comparer_modeles.py)", "",
         "Moyenne ± écart-type sur les graines. Partition par séance (157 images de test).", "",
         "| Variante | Graines | Macro-F1 val | Macro-F1 test | Accuracy test | R6 strict test |", "|---|---|---|---|---|---|"]
    for n in runs:
        v = res["variantes"][n]
        L.append(f"| {n} | {v['n_graines']} | {f(v['val_macro_f1'])} | {f(v['test_macro_f1'])} | {f(v['test_accuracy'])} | {f(v['test_r6_strict'])} |")
    L += ["", f"**Choix sur la validation :** {res['choix_sur_validation']}", "",
          "| Variante | Écart de macro-F1 test avec E0 | IC 95 % (bootstrap apparié stratifié) | Conclusion |", "|---|---|---|---|"]
    for n, e in res["ecart_test_avec_E0"].items():
        L.append(f"| {n} | {e['ecart_macro_f1']:+.3f} | [{e['ic95'][0]:+.3f} ; {e['ic95'][1]:+.3f}] | {e['conclusion']} |")
    L += ["", "| Variante | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * 5]
    for n in runs:
        L.append(f"| {n} | " + " | ".join(f"{x:.2f}" for x in res["variantes"][n]["f1_test_par_classe_moyen"].values()) + " |")
    L += ["", "Biais d'appareil (validation + test, moyenne sur les graines) :", "",
          "| Variante | Septoriose Nikon / autres | Rouille jaune Nikon / autres | Rouilles jaunes prédites septoriose : Nikon / autres | Macro-F1 iPhone 7 |", "|---|---|---|---|---|"]
    for n, b in res["biais_appareil"].items():
        L.append(f"| {n} | {b['septoria_nikon']:.2f} / {b['septoria_autres']:.2f} | {b['yellow_rust_nikon']:.2f} / {b['yellow_rust_autres']:.2f} | "
                 f"{b['yellow_rust_nikon_predites_septoria']:.2f} / {b['yellow_rust_autres_predites_septoria']:.2f} | {b['macro_f1_iphone7']:.3f} |")
    (D / "comparaison.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
