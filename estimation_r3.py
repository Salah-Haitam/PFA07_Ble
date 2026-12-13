#!/usr/bin/env python3
"""R3 : estimation du taux de fuite adaptee au plan de sondage (reponse a l'expertise S8, § 5.1).

Le tirage R3 est stratifie et sans remise (27 paires sur 110 de 60 a 120 s, 33 sur 134 de 120 a 300 s).
L'estimation 1/60 avec un intervalle binomial simple ne respecte pas ce plan. Ce script calcule :
  - l'estimateur stratifie  p = somme_h (N_h / N) * (x_h / n_h) ;
  - sa variance avec correction de population finie ;
  - un intervalle de Korn-Graubard (Clopper-Pearson sur la taille d'echantillon effective) ;
  - des bornes exactes hypergeometriques par strate (nombre de paires concernees dans la population) ;
  - le meme calcul restreint aux paires entre le train et la validation ou le test (domaine) ;
  - la dependance entre paires (images presentes dans plusieurs paires).

Il ne lit que les verdicts finaux existants ; il ne change aucun verdict. Quand la revue humaine (D21) sera
terminee, relancer avec --verdicts out/r3/revue_humaine/verdicts_revue.csv --colonne verdict_final.

Usage: python estimation_r3.py
       python estimation_r3.py --verdicts out/r3/inspection/verdicts_finaux.csv --out out/r3/estimation_stratifiee
"""
import argparse, csv, json
from collections import Counter
from pathlib import Path
import numpy as np
from scipy import stats

from inspection_r3 import STRATES, lire_paires

FUITE = {"MF", "MP"}


def clopper_pearson(x, n, alpha=0.05):
    """Intervalle exact (x et n peuvent etre non entiers : version Korn-Graubard)."""
    bas = 0.0 if x <= 0 else float(stats.beta.ppf(alpha / 2, x, n - x + 1))
    haut = 1.0 if x >= n else float(stats.beta.ppf(1 - alpha / 2, x + 1, n - x))
    return bas, haut


def borne_hypergeometrique(x, n, N, alpha=0.05):
    """Plus petit et plus grand nombre K de paires concernees dans la strate (taille N) compatibles,
    au niveau bilateral alpha, avec x paires concernees parmi n tirees sans remise."""
    ks = range(0, N + 1)
    ok = [K for K in ks
          if stats.hypergeom.cdf(x, N, K, n) > alpha / 2 and stats.hypergeom.sf(x - 1, N, K, n) > alpha / 2]
    return (min(ok), max(ok)) if ok else (None, None)


def estimer(strates, alpha=0.05):
    """strates : liste de dicts {N, n, x}. Renvoie estimateur stratifie, variance, IC."""
    N = sum(s["N"] for s in strates)
    p = sum(s["N"] / N * s["x"] / s["n"] for s in strates)
    var = 0.0
    for s in strates:
        ph = s["x"] / s["n"]
        if s["n"] > 1:
            var += (s["N"] / N) ** 2 * (1 - s["n"] / s["N"]) * ph * (1 - ph) / (s["n"] - 1)
    n_tot = sum(s["n"] for s in strates)
    # Korn-Graubard : taille effective ; si la variance estimee est nulle (aucun cas), on garde n
    n_eff = p * (1 - p) / var if var > 0 else n_tot
    n_eff = min(n_eff, n_tot)
    bas, haut = clopper_pearson(p * n_eff, n_eff, alpha)
    return {"N": N, "n": n_tot, "x": sum(s["x"] for s in strates), "estimation": p,
            "erreur_type": var ** 0.5, "n_effectif": n_eff, "ic95": [bas, haut]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paires", default="out/r3/paires_frontiere.csv")
    ap.add_argument("--verdicts", default="out/r3/inspection/verdicts_finaux.csv")
    ap.add_argument("--colonne", default="verdict_final")
    ap.add_argument("--out", default="out/r3/estimation_stratifiee")
    a = ap.parse_args()

    pop = lire_paires(a.paires)
    with open(a.verdicts, newline="", encoding="utf-8-sig") as f:
        lus = list(csv.DictReader(f))
    verdicts = {r["id_paire"]: r[a.colonne].strip().upper() for r in lus}
    if len(verdicts) != len(lus):
        raise SystemExit("ERREUR: identifiants de paires en double dans les verdicts")
    par_id = {p["id_paire"]: p for p in pop}
    inconnues = set(verdicts) - set(par_id)
    if inconnues:
        raise SystemExit(f"ERREUR: paires inconnues : {sorted(inconnues)}")

    def train(p):
        return "train" in (p["partition_a"], p["partition_b"])

    def strate(p):
        e = float(p["ecart_s"])
        for i, (lo, hi) in enumerate(STRATES):
            if lo <= e < hi:
                return i
        raise SystemExit(f"ERREUR: {p['id_paire']} hors strates")

    res = {"verdicts": a.verdicts, "colonne": a.colonne, "strates": [], "populations": {}}
    # nature de la population
    res["population"] = {
        "paires": len(pop),
        "toutes_inter_partitions": all(p["partition_a"] != p["partition_b"] for p in pop),
        "train_vs_val_ou_test": sum(train(p) for p in pop),
        "val_vs_test": sum(not train(p) for p in pop),
        "meme_classe": sum(p["classe_a"] == p["classe_b"] for p in pop),
    }
    rep = Counter(verdicts.values())
    res["repartition_verdicts"] = dict(sorted(rep.items()))
    res["indetermines_IN"] = rep.get("IN", 0)

    for nom, filtre in (("toutes les paires inter-partitions", lambda p: True),
                        ("paires train vs validation/test", train)):
        strs = []
        for h, (lo, hi) in enumerate(STRATES):
            P = [p for p in pop if strate(p) == h and filtre(p)]
            S = [p for p in P if p["id_paire"] in verdicts]
            x = sum(verdicts[p["id_paire"]] in FUITE for p in S)
            # analyse prudente : IN compte comme fuite
            x_prudent = sum(verdicts[p["id_paire"]] in FUITE | {"IN"} for p in S)
            kb, kh = borne_hypergeometrique(x, len(S), len(P))
            strs.append({"strate": f"{lo:g}-{min(hi, 300):g} s", "N": len(P), "n": len(S), "x": x, "x_avec_IN": x_prudent,
                         "ids_signales": [p["id_paire"] for p in S if verdicts[p["id_paire"]] in FUITE],
                         "paires_concernees_dans_la_strate_ic95": [kb, kh]})
        est = estimer(strs)
        est_prudent = estimer([dict(s, x=s["x_avec_IN"]) for s in strs])
        naif = clopper_pearson(est["x"], est["n"])
        res["populations"][nom] = {"strates": strs, "stratifie": est, "stratifie_IN_compte_comme_fuite": est_prudent,
                                   "binomial_simple_indicatif": {"proportion": est["x"] / est["n"], "ic95": list(naif)}}

    # dependance : images presentes dans plusieurs paires tirees
    ech = [par_id[i] for i in verdicts]
    imgs = Counter(i for p in ech for i in (p["id_a"], p["id_b"]))
    res["dependance"] = {"images_distinctes": len(imgs), "images_dans_plusieurs_paires": sum(c > 1 for c in imgs.values()),
                         "seances_ou_chaines": "paires consecutives : une image peut appartenir a deux paires voisines"}
    res["regle_de_trois"] = {"borne_unilaterale_0_sur_60": 1 - 0.05 ** (1 / 60),
                             "remarque": "valable seulement si aucun cas n'est observe ; ne s'applique pas a 1/60"}

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    pc = lambda v: f"{100 * v:.2f} %"
    L = ["# R3 : estimation du taux de fuite selon le plan de sondage stratifie", "",
         f"Verdicts lus : `{a.verdicts}` (colonne `{a.colonne}`). Une paire compte comme fuite si son verdict est MF ou MP.",
         "Script : `estimation_r3.py`. Aucun verdict n'est modifie.", "",
         "## Population", "",
         f"- {res['population']['paires']} paires, **toutes entre deux partitions differentes** : "
         f"{res['population']['train_vs_val_ou_test']} entre le train et la validation ou le test, "
         f"{res['population']['val_vs_test']} entre la validation et le test.",
         "- Ce sont des paires **candidates** : images consecutives du meme appareil, a 60-300 s d'ecart. "
         "Elles ne couvrent pas les photos eloignees dans le temps ou non consecutives.",
         f"- Repartition des verdicts lus : {', '.join(f'{k} : {v}' for k, v in res['repartition_verdicts'].items())}.", ""]
    for nom, r in res["populations"].items():
        L += [f"## {nom[0].upper() + nom[1:]}", "",
              "| Strate | N_h (population) | n_h (tirees) | x_h (MF/MP) | paires MF/MP | Paires concernees dans la strate, IC 95 % exact (hypergeometrique) |",
              "|---|---|---|---|---|---|"]
        for s in r["strates"]:
            L.append(f"| {s['strate']} | {s['N']} | {s['n']} | {s['x']} | {', '.join(s['ids_signales']) or '-'} | "
                     f"{s['paires_concernees_dans_la_strate_ic95'][0]} a {s['paires_concernees_dans_la_strate_ic95'][1]} |")
        e, ep, nv = r["stratifie"], r["stratifie_IN_compte_comme_fuite"], r["binomial_simple_indicatif"]
        L += ["", "| Estimateur | Estimation | IC 95 % |", "|---|---|---|",
              f"| **Stratifie** (poids N_h/N, correction de population finie, IC de Korn-Graubard, n effectif {e['n_effectif']:.1f}, plafonne a n) | "
              f"**{pc(e['estimation'])}** | **{pc(e['ic95'][0])} a {pc(e['ic95'][1])}** |",
              f"| Stratifie, IN compte comme fuite (analyse prudente) | {pc(ep['estimation'])} | {pc(ep['ic95'][0])} a {pc(ep['ic95'][1])} |",
              f"| Binomial simple x/n (indicatif, ne respecte pas le plan) | {pc(nv['proportion'])} | {pc(nv['ic95'][0])} a {pc(nv['ic95'][1])} |", "",
              "Le tirage etant **proportionnel** aux strates, l'estimateur stratifie est presque identique a x/n ; "
              "l'ecart ne vient que des arrondis d'allocation. La correction de population finie reduit la variance.", ""]
    d = res["dependance"]
    L += ["## Limites", "",
          f"- **Dependance entre paires** : {d['images_dans_plusieurs_paires']} image(s) sur {d['images_distinctes']} "
          "apparaissent dans plusieurs paires tirees ; les paires ne sont donc pas tout a fait independantes. "
          "Les intervalles ci-dessus sont des ordres de grandeur, pas une inference exacte.",
          "- **Unite** : le taux porte sur les **paires candidates**, pas sur les images ni sur l'ensemble des photos du corpus.",
          "- **Fiabilite des verdicts** : l'estimation suppose des verdicts justes. Elle ne mesure ni la sensibilite "
          "ni la specificite du jugement (voir la revue humaine D21 et ses temoins).",
          f"- **Correction** : la regle de trois invoquee pour D19 (borne de {pc(res['regle_de_trois']['borne_unilaterale_0_sur_60'])} "
          "en exact) ne vaut que si **aucun** cas n'est observe ; elle ne s'applique pas au resultat observe (1 paire).", ""]
    out.with_suffix(".md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
