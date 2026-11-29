#!/usr/bin/env python3
"""R4 (expertise S5-S6) : unite statistique des intervalles de confiance. Re-analyse DESCRIPTIVE des predictions
S5-S6 deja calculees (aucun modele n'est entraine, aucun choix n'est fait : docs/protocole_S7.md).

Pour chaque variante (E1 gel/degel, E2 gel/degel) comparee a E0, sur le test interne :
  1. les 5 ecarts de macro-F1 PAR GRAINE (meme graine pour les deux modeles), leur moyenne et leur ecart-type ;
  2. un IC 95 % par bootstrap PAR SEANCE : on tire des groupes (seances photo de out/long2023_seances60, colonne
     "groupe") avec remise, stratifies par classe majoritaire du groupe ; deux estimands :
       - "moyenne des graines" : ecart des macro-F1 moyennes sur les 5 graines (variabilite de l'echantillon seulement) ;
       - "par graine" : IC de l'ecart pour chaque graine prise seule ;
  3. pour comparaison, le meme bootstrap PAR IMAGE (celui du livrable S5-S6).
Limite : une seance n'est pas une plante (R3) ; l'IC ne vaut pas garantie pour de nouvelles plantes ou campagnes.

Usage: python incertitude_par_seance.py --dir out/s5s6 --metadata out/long2023_seances60/metadata.csv --out out/r4_incertitude
"""
import argparse, csv, json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from comparer_modeles import VARIANTES, lire, macro_f1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="out/s5s6"); ap.add_argument("--metadata", default="out/long2023_seances60/metadata.csv")
    ap.add_argument("--out", default="out/r4_incertitude"); ap.add_argument("--bootstrap", type=int, default=2000); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    D, out = Path(a.dir), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(a.metadata, newline="") as f:
        groupe = {r["id"]: r["groupe"] for r in csv.DictReader(f)}

    preds = {}   # variante -> {graine: (ids, y, p)} sur le test
    for nom, dossier, sous in VARIANTES:
        for sd in sorted((D / dossier).glob("seed_*")):
            d = sd / sous if sous else sd
            if (d / "predictions_test.csv").is_file():
                preds.setdefault(nom, {})[int(sd.name.split("_")[1])] = lire(d / "predictions_test.csv")
    ids, y = next(iter(preds["E0"].values()))[:2]
    graines = sorted(preds["E0"])
    for nom, rs in preds.items():
        if sorted(rs) != graines or any(r[0] != ids for r in rs.values()): raise SystemExit(f"ERREUR: {nom} incomplet ou jeu de test different")
    P = {n: np.stack([preds[n][g][2] for g in graines]) for n in preds}     # (graines, images)

    # groupes (seances) du test, strates = classe majoritaire du groupe
    g_img = defaultdict(list)
    for i, iid in enumerate(ids): g_img[groupe[iid]].append(i)
    gid = sorted(g_img)
    strate = {g: Counter(y[g_img[g]]).most_common(1)[0][0] for g in gid}
    strates = defaultdict(list)
    for g in gid: strates[strate[g]].append(g)
    taille = Counter(len(v) for v in g_img.values())

    def f1s(n, idx): return np.array([macro_f1(y[idx], P[n][k][idx]) for k in range(len(graines))])
    tout = np.arange(len(y))
    rng = np.random.default_rng(a.seed)
    tir_seance, tir_image = [], []
    par_classe_img = [np.where(y == k)[0] for k in range(5)]
    for _ in range(a.bootstrap):
        gs = [g for s in strates.values() for g in rng.choice(s, size=len(s), replace=True)]
        tir_seance.append(np.concatenate([g_img[g] for g in gs]))
        tir_image.append(np.concatenate([rng.choice(ix, size=len(ix), replace=True) for ix in par_classe_img]))

    res = {"test": {"images": int(len(y)), "seances": len(gid), "tailles_seances": dict(sorted(taille.items())),
                    "graines": graines, "bootstrap": a.bootstrap}, "comparaisons": {}}
    ic = lambda v: [round(float(x), 4) for x in np.percentile(v, [2.5, 97.5])]
    for n in [v for v in preds if v != "E0"]:
        ecarts = f1s(n, tout) - f1s("E0", tout)
        bs_s = np.array([f1s(n, ix) - f1s("E0", ix) for ix in tir_seance])     # (B, graines)
        bs_i = np.array([f1s(n, ix) - f1s("E0", ix) for ix in tir_image])
        res["comparaisons"][f"{n} - E0"] = {
            "ecarts_par_graine": {str(g): round(float(e), 4) for g, e in zip(graines, ecarts)},
            "ecart_moyen": round(float(ecarts.mean()), 4), "ecart_type_entre_graines": round(float(ecarts.std(ddof=1)), 4),
            "graines_positives": f"{int((ecarts > 0).sum())}/{len(graines)}",
            "ic95_moyenne_graines": {"bootstrap_par_seance": ic(bs_s.mean(1)), "bootstrap_par_image": ic(bs_i.mean(1))},
            "ic95_par_graine_bootstrap_par_seance": {str(g): ic(bs_s[:, k]) for k, g in enumerate(graines)},
            "largeur_ic_seance_sur_image": round(float(np.ptp(np.percentile(bs_s.mean(1), [2.5, 97.5])) / np.ptp(np.percentile(bs_i.mean(1), [2.5, 97.5]))), 2)}
    (out / "incertitude.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    fr = lambda x: f"{x:+.3f}".replace(".", ",")
    L = ["# R4 : écarts par graine et intervalles de confiance par séance (test interne, partition par séance)", "",
         f"{len(y)} images de test réparties en {len(gid)} séances (tailles : {dict(sorted(taille.items()))}). "
         f"Bootstrap : {a.bootstrap} tirages, stratifiés par classe (majoritaire de la séance).", "",
         "| Comparaison | Écarts par graine (" + ", ".join(map(str, graines)) + ") | Moyenne ± é.-t. | IC 95 % par séance | IC 95 % par image | Largeur séance / image |",
         "|---|---|---|---|---|---|"]
    for k, c in res["comparaisons"].items():
        e = c["ecarts_par_graine"].values(); s, i = c["ic95_moyenne_graines"]["bootstrap_par_seance"], c["ic95_moyenne_graines"]["bootstrap_par_image"]
        L.append(f"| {k} | {' ; '.join(fr(x) for x in e)} | {fr(c['ecart_moyen'])} ± {c['ecart_type_entre_graines']:.3f} | "
                 f"[{fr(s[0])} ; {fr(s[1])}] | [{fr(i[0])} ; {fr(i[1])}] | × {c['largeur_ic_seance_sur_image']} |")
    L += ["", "**Estimand :** l'IC porte sur l'écart des macro-F1 **moyennés sur les 5 graines**, pour une population d'images "
          "semblable au test interne. Il reflète la variabilité de l'échantillon de séances, pas celle de nouvelles plantes ou "
          "campagnes. Les IC par graine sont dans `incertitude.json`."]
    (out / "incertitude.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
