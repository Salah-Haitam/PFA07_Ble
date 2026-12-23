#!/usr/bin/env python3
"""S8 / R5 (protocole S8 v3, § 2 a § 5) : reference, seuil d'adoption, variantes A, B, A+B, C, et decision.

Lit uniquement des predictions de VALIDATION :
  <dir>/reference/seed_<g>/degel/predictions_val.csv     E1 degele, reentraine sur la partition de travail
  <dir>/A|B|AB/seed_<g>/degel/predictions_val.csv        variantes (si elles existent)
  <dir>/C/seed_<g>/{budget_egal,convergence}/predictions_val.csv
Etapes :
  seuil     : a partir de la reference seule, calcule et ecrit <dir>/seuil.json AVANT tout essai de variante :
              seuil = moyenne des macro-F1 de la reference + max(ecart-type entre graines, 0,010), arrondi a 3 decimales ;
  decision  : applique la regle (macro-F1 moyen >= seuil ET aucun rappel moyen par classe en baisse de plus de 0,05 par
              rapport a la reference), le departage (macro-F1 moyen le plus eleve a 3 decimales, puis la plus simple, puis
              A avant B), et rapporte l'incertitude : bootstrap apparie par groupe jour x appareil (unite primaire),
              reechantillonne dans chaque classe, 2000 tirages, graine 20261206 ; meme tirage pour tous les modeles.
              C est rapporte a part : il ne peut jamais etre retenu.
Le test interne n'est pas lu.

Usage: python comparer_variantes.py seuil    --dir out/s9/campagne
       python comparer_variantes.py decision --dir out/s9/campagne --seances out/r4/seances_long2023.csv
Dependances: numpy.
"""
import argparse, csv, json
from collections import defaultdict
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
GRAINES = [42, 43, 44, 45, 46]
VARIANTES = [("A", "A", "degel", 1), ("B", "B", "degel", 1), ("A+B", "AB", "degel", 2)]
LECTURES_C = [("C budget égal (époques 1 à 50)", "budget_egal"), ("C convergence (≤ 150 époques)", "convergence")]
BAISSE_RAPPEL_MAX = 0.05
ECART_MIN = 0.010
TIRAGES, GRAINE_BOOT = 2000, 20261206


def lire(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        r = list(csv.DictReader(f))
    return [x["id"] for x in r], np.array([IDX[x["classe_vraie"]] for x in r]), np.array([IDX[x["classe_predite"]] for x in r])


def scores(y, p, poids=None):
    w = np.ones(len(y)) if poids is None else poids
    f1, rap = [], []
    for k in range(len(CLASSES)):
        tp = (w * ((y == k) & (p == k))).sum(); fp = (w * ((y != k) & (p == k))).sum(); fn = (w * ((y == k) & (p != k))).sum()
        f1.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
        rap.append(0.0 if tp + fn == 0 else tp / (tp + fn))
    return float(np.mean(f1)), np.array(rap)


def charger(d, sous):
    res = {}
    for g in GRAINES:
        f = d / f"seed_{g}" / sous / "predictions_val.csv"
        if f.is_file(): res[g] = lire(f)
    return res


def resume(preds):
    m = [scores(y, p)[0] for _, y, p in preds.values()]
    r = np.array([scores(y, p)[1] for _, y, p in preds.values()])
    return {"graines": sorted(preds), "macro_f1_par_graine": {g: round(v, 4) for g, v in zip(sorted(preds), m)},
            "macro_f1_moyen": float(np.mean(m)), "macro_f1_ecart_type": float(np.std(m, ddof=1)) if len(m) > 1 else None,
            "rappel_moyen": {c: float(v) for c, v in zip(CLASSES, r.mean(0))}}


def etape_seuil(a):
    D = Path(a.dir)
    ref = charger(D / "reference", "degel")
    if sorted(ref) != GRAINES: raise SystemExit(f"reference incomplete : graines {sorted(ref)}")
    R = resume(ref)
    seuil = round(R["macro_f1_moyen"] + max(R["macro_f1_ecart_type"], ECART_MIN), 3)
    out = {"reference": R, "regle": f"moyenne + max(ecart-type, {ECART_MIN}), arrondi a 3 decimales", "seuil_macro_f1": seuil,
           "baisse_rappel_max": BAISSE_RAPPEL_MAX}
    if (D / "seuil.json").exists() and not a.force:
        raise SystemExit("seuil.json existe deja : il est gele (utiliser --force seulement pour un controle sur donnees synthetiques)")
    (D / "seuil.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


def groupes_jour_appareil(ids, seances):
    with open(seances, newline="", encoding="utf-8") as f:
        S = {r["id"]: (r["date_prise"][:10], r["appareil"] or "inconnu") for r in csv.DictReader(f)}
    return [S[i] for i in ids]


def etape_decision(a):
    D = Path(a.dir)
    seuil = json.loads((D / "seuil.json").read_text(encoding="utf-8"))
    ref = charger(D / "reference", "degel")
    R = resume(ref)
    ids, y, _ = next(iter(ref.values()))
    lignes, adoptees = [], []
    modeles = {"référence E1 dégelé": ref}
    for nom, dossier, sous, nmod in VARIANTES:
        pr = charger(D / dossier, sous)
        if not pr: continue
        for g, (i2, y2, _) in pr.items():
            if i2 != ids: raise SystemExit(f"{nom} graine {g} : images de validation differentes de la reference")
        V = resume(pr)
        baisses = {c: R["rappel_moyen"][c] - V["rappel_moyen"][c] for c in CLASSES}
        ok_f1 = round(V["macro_f1_moyen"], 3) >= seuil["seuil_macro_f1"]
        ok_r = all(b <= BAISSE_RAPPEL_MAX + 1e-12 for b in baisses.values())
        complet = sorted(pr) == GRAINES
        adopt = ok_f1 and ok_r and complet
        if nom == "A+B" and not all(l["adoptee"] for l in lignes if l["variante"] in ("A", "B")):
            adopt = False      # A+B n'est prevue que si A et B sont adoptees toutes les deux (protocole § 3)
        lignes.append({"variante": nom, **V, "baisses_rappel": baisses, "critere_macro_f1": ok_f1, "critere_rappels": ok_r,
                       "graines_completes": complet, "adoptee": adopt, "modifications": nmod})
        modeles[nom] = pr
        if adopt: adoptees.append((round(V["macro_f1_moyen"], 3), -nmod, -[v[0] for v in VARIANTES].index(nom), nom))
    retenu = max(adoptees)[3] if adoptees else "référence E1 dégelé"
    lc = []
    for nom, sous in LECTURES_C:
        pr = charger(D / "C", sous)
        if pr:
            modeles[nom] = pr; lc.append({"lecture": nom, **resume(pr)})

    # bootstrap apparie : unite = (groupe jour x appareil, classe), reechantillonnee dans chaque classe
    G = groupes_jour_appareil(ids, a.seances)
    cellules = defaultdict(list)
    for k, (g, c) in enumerate(zip(G, y)): cellules[(g, int(c))].append(k)
    par_classe = defaultdict(list)
    for (g, c), v in cellules.items(): par_classe[c].append(np.array(v))
    rng = np.random.default_rng(GRAINE_BOOT)
    diffs = defaultdict(list)
    base_ref = {g: p for g, (_, _, p) in ref.items()}
    for _ in range(TIRAGES):
        w = np.zeros(len(y))
        for c, cel in par_classe.items():
            for j in rng.integers(0, len(cel), len(cel)): w[cel[j]] += 1
        mr = np.mean([scores(y, base_ref[g], w)[0] for g in base_ref])
        for nom, pr in modeles.items():
            if nom.startswith("référence"): continue
            gs = [g for g in pr if g in base_ref]
            diffs[nom].append(np.mean([scores(y, pr[g][2], w)[0] for g in gs]) - mr)
    ic = {n: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)] for n, v in diffs.items()}
    gpc = {CLASSES[c]: len(v) for c, v in sorted(par_classe.items())}
    fragile = [c for c, n in gpc.items() if n < 5]

    res = {"seuil": seuil, "reference": R, "variantes": lignes, "adoptees": [x[3] for x in sorted(adoptees, reverse=True)],
           "modele_retenu": retenu, "controle_C": lc, "bootstrap": {"unite": "groupe jour x appareil dans chaque classe",
           "tirages": TIRAGES, "graine": GRAINE_BOOT, "ic95_ecart_macro_f1_vs_reference": ic, "groupes_par_classe": gpc,
           "classes_a_moins_de_5_groupes": fragile}}
    (D / "decision.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    f = lambda v: f"{v:.3f}"
    L = ["# Décision S8 : variantes A, B, A+B et contrôle C (validation seulement)", "",
         f"Référence E1 dégelé : macro-F1 moyen **{f(R['macro_f1_moyen'])}** ± {R['macro_f1_ecart_type']:.3f} ; "
         f"seuil d'adoption gelé **{seuil['seuil_macro_f1']:.3f}** ({seuil['regle']}).", "",
         "| Variante | macro-F1 moyen ± é.-t. | IC 95 % écart vs réf. | plus forte baisse de rappel | critère F1 | critère rappels | adoptée |",
         "|---|---|---|---|---|---|---|"]
    for l in lignes:
        pire = max(l["baisses_rappel"].items(), key=lambda kv: kv[1])
        L.append(f"| {l['variante']} | {f(l['macro_f1_moyen'])} ± {l['macro_f1_ecart_type'] or 0:.3f} | {ic.get(l['variante'])} | "
                 f"{pire[1]:+.3f} ({pire[0]}) | {'oui' if l['critere_macro_f1'] else 'non'} | {'oui' if l['critere_rappels'] else 'non'} | "
                 f"**{'oui' if l['adoptee'] else 'non'}** |")
    L += ["", f"**Modèle retenu : {retenu}.**", "", "Contrôle sans ImageNet (jamais retenu) :", ""]
    for c in lc:
        L.append(f"- {c['lecture']} : macro-F1 moyen {f(c['macro_f1_moyen'])} ; IC 95 % écart vs référence {ic.get(c['lecture'])}")
    L += ["", f"Groupes jour × appareil par classe en validation : {gpc}." +
          (f" **IC fragiles** : moins de 5 groupes pour {', '.join(fragile)}." if fragile else ""),
          "Les 5 graines ne sont pas des échantillons indépendants ; l'IC décrit la variabilité des images, pas une garantie sur de nouvelles parcelles."]
    (D / "decision.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("seuil", "decision"))
    ap.add_argument("--dir", default="out/s9/campagne"); ap.add_argument("--seances", default="out/r4/seances_long2023.csv")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    etape_seuil(a) if a.etape == "seuil" else etape_decision(a)


if __name__ == "__main__":
    main()
