#!/usr/bin/env python3
"""Compare le rejeu des entrainements S5-S6 (out/s8/rejeu_s5s6) aux resultats d'origine (out/s5s6).

Pour chaque entrainement : empreinte des poids (SHA-256 de tous les tenseurs), epoque retenue, et fichiers
historique.csv, predictions_val.csv, predictions_test.csv compares octet par octet (fins de ligne ramenees a LF).
Le fichier .keras n'est pas compare : il contient la date d'enregistrement.

Usage: python comparer_rejeu.py [--orig out/s5s6] [--rejeu out/s8/rejeu_s5s6]
"""
import argparse, hashlib, json
from pathlib import Path

FICHIERS = ("historique.csv", "predictions_val.csv", "predictions_test.csv")
RUNS = [("E0", "e0", None, "metriques_internes.json")] + [
    (f"{n} {v}", d, v, "metriques.json") for n, d in (("E1", "e1_mobilenetv3"), ("E2", "e2_efficientnetb0")) for v in ("gel", "degel")]


def h(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", default="out/s5s6"); ap.add_argument("--rejeu", default="out/s8/rejeu_s5s6")
    ap.add_argument("--out", default="out/s8/rejeu_s5s6/comparaison")
    a = ap.parse_args()
    O, R = Path(a.orig), Path(a.rejeu)
    lignes, n_ok, n_tot = [], 0, 0
    for nom, dossier, sous, fm in RUNS:
        for s in range(42, 47):
            o = O / dossier / f"seed_{s}" / (sous or "")
            r = R / dossier / f"seed_{s}" / (sous or "")
            if not (r / fm).is_file():
                if nom in ("E1 gel", "E1 degel") and a.rejeu == "out/s8/rejeu_s5s6":   # graine 42 d'E1 : rejouee a part le 13/12
                    alt = Path("out/s8/rejeu_e1_seed42") / sous
                    if s == 42 and (alt / fm).is_file():
                        r = alt
                if not (r / fm).is_file():
                    lignes.append({"run": nom, "graine": s, "statut": "non rejoue"}); continue
            mo, mr = json.loads((o / fm).read_text()), json.loads((r / fm).read_text())
            poids = mo["modele"]["sha256_poids"] == mr["modele"]["sha256_poids"]
            ep = mo["selection"]["epoque_retenue"] == mr["selection"]["epoque_retenue"]
            fich = {f: h(o / f) == h(r / f) for f in FICHIERS}
            ok = poids and ep and all(fich.values())
            n_tot += 1; n_ok += ok
            lignes.append({"run": nom, "graine": s, "statut": "IDENTIQUE" if ok else "DIFFERENT", "poids": poids,
                           "epoque": ep, **fich, "sha256_poids": mr["modele"]["sha256_poids"],
                           "rejeu": str(r).replace("\\", "/")})
    # un entrainement = un modele x une graine (le gel et le degel d'E1/E2 viennent du meme entrainement)
    entr = {}
    for l in lignes:
        if l["statut"] != "non rejoue":
            k = (l["run"].split()[0], l["graine"]); entr[k] = entr.get(k, True) and l["statut"] == "IDENTIQUE"
    n_ok, n_tot = sum(entr.values()), len(entr)
    res = {"entrainements_identiques": n_ok, "entrainements_compares": n_tot, "lignes": lignes}
    Path(a.out).with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    oui = lambda b: "oui" if b else "**NON**"
    L = ["# Rejeu des entrainements S5-S6 : comparaison avec les resultats d'origine", "",
         f"**{n_ok} / {n_tot} entrainements identiques bit a bit** sur 15 prevus (poids, epoque retenue, historique, predictions de validation et de test).", "",
         "| Entrainement | Graine | Statut | Poids | Epoque retenue | Historique | Pred. validation | Pred. test |", "|---|---|---|---|---|---|---|---|"]
    for l in lignes:
        if l["statut"] == "non rejoue":
            L.append(f"| {l['run']} | {l['graine']} | non rejoue | | | | | |"); continue
        L.append(f"| {l['run']} | {l['graine']} | {l['statut']} | {oui(l['poids'])} | {oui(l['epoque'])} | "
                 f"{oui(l['historique.csv'])} | {oui(l['predictions_val.csv'])} | {oui(l['predictions_test.csv'])} |")
    L += ["", "Le gel et le degel d'E1 et d'E2 viennent du meme entrainement : 15 entrainements donnent 25 lignes.",
          "Le fichier `.keras` n'est pas compare : il contient la date d'enregistrement ; les poids qu'il contient le sont."]
    Path(a.out).with_suffix(".md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
