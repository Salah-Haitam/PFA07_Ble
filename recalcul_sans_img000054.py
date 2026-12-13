#!/usr/bin/env python3
"""Consequence de R3 : macro-F1 de VALIDATION S5-S6 recalcule sans l'image img000054 (paire P081, MP retenue par prudence).

Decide a l'avance dans docs/methode_R3_inspection.md § 5 et docs/protocole_S8.md § 5 ; demande par l'expertise S8
(§ 5.1, recommandation 5). Analyse **descriptive** : la partition (D14) et le choix du modele (D12) ne changent pas,
quel que soit le resultat. L'image est en validation ; le test interne et Getachew ne sont pas lus.

Usage: python recalcul_sans_img000054.py [--exclure img000054] [--out out/s8/sans_img000054]
"""
import argparse, json
from pathlib import Path
import numpy as np

from comparer_modeles import CLASSES, VARIANTES, f1_par_classe, lire


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="out/s5s6")
    ap.add_argument("--exclure", nargs="+", default=["img000054"])
    ap.add_argument("--out", default="out/s8/sans_img000054")
    a = ap.parse_args()
    D, exclues = Path(a.dir), set(a.exclure)

    res = {"images_exclues": sorted(exclues), "jeu": "validation", "variantes": {}}
    for nom, dossier, sous in VARIANTES:
        par_graine = {}
        for sd in sorted((D / dossier).glob("seed_*")):
            f = (sd / sous if sous else sd) / "predictions_val.csv"
            if not f.is_file():
                continue
            ids, y, p = lire(f)
            absentes = exclues - set(ids)
            if absentes:
                raise SystemExit(f"ERREUR: {sorted(absentes)} absente(s) de {f}")
            garde = np.array([i not in exclues for i in ids])
            f1_av, f1_ap = f1_par_classe(y, p), f1_par_classe(y[garde], p[garde])
            par_graine[sd.name.split("_")[1]] = {
                "n_avant": int(len(ids)), "n_apres": int(garde.sum()),
                "macro_f1_avant": round(float(f1_av.mean()), 4), "macro_f1_apres": round(float(f1_ap.mean()), 4),
                "f1_par_classe_avant": dict(zip(CLASSES, np.round(f1_av, 4).tolist())),
                "f1_par_classe_apres": dict(zip(CLASSES, np.round(f1_ap, 4).tolist())),
                "prediction_img_exclue": {i: CLASSES[int(p[k])] for k, i in enumerate(ids) if i in exclues},
            }
        av = np.array([g["macro_f1_avant"] for g in par_graine.values()])
        ap_ = np.array([g["macro_f1_apres"] for g in par_graine.values()])
        res["variantes"][nom] = {"graines": par_graine, "moyenne_avant": round(float(av.mean()), 4),
                                 "moyenne_apres": round(float(ap_.mean()), 4),
                                 "ecart_type_avant": round(float(av.std(ddof=1)), 4),
                                 "ecart_type_apres": round(float(ap_.std(ddof=1)), 4),
                                 "difference": round(float(ap_.mean() - av.mean()), 4)}
    v = res["variantes"]
    meilleur_avant = max(v, key=lambda n: v[n]["moyenne_avant"] if n != "E0" else -1)
    meilleur_apres = max(v, key=lambda n: v[n]["moyenne_apres"] if n != "E0" else -1)
    res["meilleure_variante_avant"], res["meilleure_variante_apres"] = meilleur_avant, meilleur_apres

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fr = lambda x: f"{x:.3f}".replace(".", ",")
    L = ["# Macro-F1 de validation S5-S6 sans l'image img000054 (consequence de R3, paire P081)", "",
         f"Image retiree : **{', '.join(sorted(exclues))}** (validation, rouille brune ; paire P081 jugee MP par prudence). "
         f"Validation : {next(iter(next(iter(v.values()))['graines'].values()))['n_avant']} images avant, "
         f"{next(iter(next(iter(v.values()))['graines'].values()))['n_apres']} apres. Script : `recalcul_sans_img000054.py`.", "",
         "**Analyse descriptive, decidee avant de la calculer.** La partition (D14) et le modele principal (D12) ne changent pas, "
         "quel que soit le resultat. Le test interne et Getachew ne sont pas lus.", "",
         "| Variante | Macro-F1 val. d'origine (5 graines) | Sans img000054 | Difference |", "|---|---|---|---|"]
    for nom, r in v.items():
        L.append(f"| {nom} | {fr(r['moyenne_avant'])} ± {fr(r['ecart_type_avant'])} | {fr(r['moyenne_apres'])} ± "
                 f"{fr(r['ecart_type_apres'])} | {r['difference']:+.3f} |".replace(".", ","))
    L += ["", "Par graine (E1 dégel, modele principal) :", "", "| Graine | Avant | Apres | Prediction pour img000054 |", "|---|---|---|---|"]
    for s, g in v["E1 degel"]["graines"].items():
        L.append(f"| {s} | {fr(g['macro_f1_avant'])} | {fr(g['macro_f1_apres'])} | {', '.join(g['prediction_img_exclue'].values())} |")
    L += ["", f"Meilleure variante pre-entrainee en validation : **{meilleur_avant}** avant, **{meilleur_apres}** apres. "
          + ("Le classement est **inchange**." if meilleur_avant == meilleur_apres else
             "Le classement change, mais le choix D12 **n'est pas modifie** (regle fixee a l'avance)."), "",
          "Limite : ce controle ne retire que la fuite trouvee dans l'echantillon de 60 paires ; il ne corrige pas d'eventuelles "
          "autres fuites et ne constitue pas une nouvelle validation independante (expertise S8, § 5.1)."]
    out.with_suffix(".md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
