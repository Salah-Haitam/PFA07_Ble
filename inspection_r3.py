#!/usr/bin/env python3
"""R3 (cloture S7) : inspection a l'aveugle d'un echantillon aleatoire des 244 paires limites.
Methode : docs/methode_R3_inspection.md (ecart D19 du 05/12/2026).

Echantillon : 60 paires tirees au hasard (graine fixe), stratifiees par ecart de temps (60-120 s, 120-300 s).
Deux annotateurs anonymes jugent chacun seul les 60 paires ; leurs desaccords sont regles ensuite par consensus
entre eux deux, consigne dans consensus.csv.
Deux etapes :
  preparer  : echantillon, planches (8 paires par planche, SANS la partition), deux grilles vierges, grille de consensus.
  synthese  : controle des grilles, accord (kappa de Cohen), desaccords a regler, verdicts finaux
              et bilan des fuites residuelles.

Usage :
  python inspection_r3.py preparer --root data/long2023
  python inspection_r3.py synthese
Entree : out/r3/paires_frontiere.csv (produit par sensibilite_seances.py). Sorties : out/r3/inspection/.
La partition principale n'est jamais modifiee (docs/protocole_S7.md).
Dependances : pillow.
"""
import argparse, csv, json, random, sys
from collections import Counter
from pathlib import Path

CODES = ("MF", "MP", "PD", "IN")                      # meme feuille, meme plante, plante differente, incertain
ANNOTATEURS = ("annotateur_1", "annotateur_2")       # anonymes : la correspondance avec les membres n'est pas publiee
PAR_PLANCHE = 8
TAILLE_ECHANTILLON = 60                                # 0 fuite observee sur 60 -> taux < 5 % (regle de trois, 95 %)
GRAINE = 20261205                                      # fixee avant le tirage (docs/methode_R3_inspection.md)
STRATES = ((60, 120), (120, 300.01))                   # ecart de temps en secondes, bornes [min, max)
CHAMPS_GRILLE = ["id_paire", "planche", "ecart_s", "appareil", "classe_a", "chemin_a", "classe_b", "chemin_b",
                 "verdict", "contexte_identique", "commentaire"]


def lire_paires(fichier):
    with open(fichier, newline="", encoding="utf-8") as f:
        paires = list(csv.DictReader(f))
    if not paires:
        raise SystemExit(f"ERREUR: aucune paire dans {fichier}")
    paires.sort(key=lambda p: (float(p["ecart_s"]), p["id_a"], p["id_b"]))     # ordre stable -> P001..P244
    for i, p in enumerate(paires, 1):
        p["id_paire"] = f"P{i:03d}"
    return paires


def echantillon(paires):
    """Tirage stratifie proportionnel, reproductible. N'utilise que l'ecart de temps (jamais la partition)."""
    strates = [[p for p in paires if lo <= float(p["ecart_s"]) < hi] for lo, hi in STRATES]
    if sum(map(len, strates)) != len(paires):
        raise SystemExit("ERREUR: des paires sont hors des strates prevues")
    exact = [TAILLE_ECHANTILLON * len(s) / len(paires) for s in strates]
    n = [int(x) for x in exact]                                                # plus forts restes
    for i in sorted(range(len(strates)), key=lambda i: exact[i] - n[i], reverse=True)[:TAILLE_ECHANTILLON - sum(n)]:
        n[i] += 1
    rng = random.Random(GRAINE)
    choisies = [p for s, k in zip(strates, n) for p in rng.sample(s, k)]
    choisies.sort(key=lambda p: p["id_paire"])
    for i, p in enumerate(choisies):
        p["planche"] = f"{i // PAR_PLANCHE + 1:02d}"
    return choisies, n


def lire_csv_souple(fichier):
    """Lit une grille enregistree par Excel (separateur ; ou , ; UTF-8 avec ou sans BOM, ou Windows-1252)."""
    brut = Path(fichier).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            texte = brut.decode(enc); break
        except UnicodeDecodeError:
            continue
    sep = ";" if texte.splitlines()[0].count(";") > texte.splitlines()[0].count(",") else ","
    return list(csv.DictReader(texte.splitlines(), delimiter=sep))


def police(taille):
    from PIL import ImageFont
    for nom in ("arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            pass
    return ImageFont.load_default()


def preparer(a):
    from PIL import Image, ImageDraw, ImageOps
    root, dest = Path(a.root), Path(a.out)
    dest.mkdir(parents=True, exist_ok=True)
    toutes = lire_paires(a.paires)
    paires, n_strates = echantillon(toutes)

    # protection : ne jamais ecraser une grille deja commencee
    for nom in ANNOTATEURS:
        g = dest / f"grille_{nom}.csv"
        if g.exists() and any(l.get("verdict", "").strip() for l in lire_csv_souple(g)):
            raise SystemExit(f"ERREUR: {g} contient deja des verdicts ; preparation refusee (rien n'a ete ecrit).")

    for vieux in dest.glob("planche_*.jpg"):                               # planches d'une preparation precedente
        vieux.unlink()
    if (dest / "arbitrage.csv").exists():                                  # remplacee par consensus.csv (ecart D19)
        (dest / "arbitrage.csv").unlink()

    t, marge, haut_txt = 340, 30, 34
    f_titre, f_txt = police(22), police(17)
    larg_paire = 2 * t + 10
    n_pl = (len(paires) + PAR_PLANCHE - 1) // PAR_PLANCHE
    for k in range(n_pl):
        lot = paires[k * PAR_PLANCHE:(k + 1) * PAR_PLANCHE]
        W, H = 2 * larg_paire + 3 * marge, 60 + 4 * (t + 2 * haut_txt + marge)
        pl = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(pl)
        d.text((marge, 15), f"R3 - planche {k + 1:02d}/{n_pl} - verdict par paire : MF / MP / PD / IN "
                            f"(voir docs/methode_R3_inspection.md)", fill="black", font=f_titre)
        for i, p in enumerate(lot):
            x = marge + (i % 2) * (larg_paire + marge)
            y = 60 + (i // 2) * (t + 2 * haut_txt + marge)
            d.text((x, y), f"{p['id_paire']}   ecart {p['ecart_s']} s   {p['appareil'][:30]}", fill=(0, 0, 120), font=f_txt)
            for j, c in enumerate(("a", "b")):
                with Image.open(root / p[f"path_{c}"]) as im:
                    vign = ImageOps.pad(ImageOps.exif_transpose(im).convert("RGB"), (t, t), color=(235, 235, 235))
                pl.paste(vign, (x + j * (t + 10), y + haut_txt))
                d.text((x + j * (t + 10), y + haut_txt + t + 4), f"{c.upper()} : {p[f'classe_{c}']}", fill=(60, 60, 60), font=f_txt)
        pl.save(dest / f"planche_{k + 1:02d}.jpg", quality=90)

    # grilles vierges, lisibles par Excel en francais (separateur ;, UTF-8 avec BOM) ; aucune partition
    for nom in ANNOTATEURS:
        with open(dest / f"grille_{nom}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=CHAMPS_GRILLE, delimiter=";")
            w.writeheader()
            for p in paires:
                w.writerow({"id_paire": p["id_paire"], "planche": p["planche"], "ecart_s": p["ecart_s"], "appareil": p["appareil"],
                            "classe_a": p["classe_a"], "chemin_a": f"{a.root}/{p['path_a']}", "classe_b": p["classe_b"],
                            "chemin_b": f"{a.root}/{p['path_b']}", "verdict": "", "contexte_identique": "", "commentaire": ""})
    if not (dest / "consensus.csv").exists():
        with open(dest / "consensus.csv", "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerow(["id_paire", "verdict_final", "justification"])
    # liste de l'echantillon (sans partition), pour la tracabilite du tirage
    with open(dest / "echantillon.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["id_paire", "ecart_s", "appareil", "id_a", "id_b", "planche"])
        for p in paires:
            w.writerow([p["id_paire"], p["ecart_s"], p["appareil"], p["id_a"], p["id_b"], p["planche"]])
    print(f"echantillon : {len(paires)} paires sur {len(toutes)} (strate 60-120 s : {n_strates[0]}, "
          f"strate 120-300 s : {n_strates[1]}), graine {GRAINE}")
    print(f"{n_pl} planches et {len(ANNOTATEURS)} grilles vierges dans {dest}")


def kappa_cohen(x, y):
    n = len(x)
    po = sum(u == v for u, v in zip(x, y)) / n
    cx, cy = Counter(x), Counter(y)
    pe = sum(cx[c] * cy[c] for c in CODES) / (n * n)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def synthese(a):
    dest = Path(a.out)
    toutes = lire_paires(a.paires)
    paires = {p["id_paire"]: p for p in echantillon(toutes)[0]}
    erreurs, votes, contexte = [], {}, {}
    for nom in ANNOTATEURS:
        g = dest / f"grille_{nom}.csv"
        if not g.exists():
            erreurs.append(f"grille absente : {g}"); continue
        lignes = {l["id_paire"].strip(): l for l in lire_csv_souple(g)}
        if set(lignes) != set(paires):
            erreurs.append(f"{g.name} : identifiants de paires differents de l'echantillon officiel")
        for pid in paires:
            v = lignes.get(pid, {}).get("verdict", "").strip().upper()
            if v not in CODES:
                erreurs.append(f"{g.name} {pid} : verdict manquant ou invalide ({v!r})")
            votes.setdefault(pid, {})[nom] = v
            contexte.setdefault(pid, {})[nom] = lignes.get(pid, {}).get("contexte_identique", "").strip().lower()
    if erreurs:
        print("INCOMPLET : synthese impossible tant que les 2 grilles ne sont pas remplies.")
        print("\n".join(erreurs[:40]) + (f"\n... et {len(erreurs) - 40} autres" if len(erreurs) > 40 else ""))
        sys.exit(1)

    arb = {}
    if (dest / "consensus.csv").exists():
        for l in lire_csv_souple(dest / "consensus.csv"):
            if l.get("id_paire", "").strip():
                arb[l["id_paire"].strip()] = l

    finaux, desaccords, a_arbitrer = [], [], []
    for pid, p in paires.items():
        v1, v2 = (votes[pid][n] for n in ANNOTATEURS)
        if v1 == v2:
            final, mode = v1, "accord"
        else:                                          # desaccord : regle par consensus des deux annotateurs
            l = arb.get(pid)
            if not l or l.get("verdict_final", "").strip().upper() not in CODES:
                a_arbitrer.append(pid); final, mode = "", "a_regler"
            else:
                final, mode = l["verdict_final"].strip().upper(), "consensus"
            desaccords.append({"id_paire": pid, **{n: votes[pid][n] for n in ANNOTATEURS}, "verdict_final": final,
                               "justification": (l or {}).get("justification", "").strip()})
        ctx = "oui" if "oui" in contexte[pid].values() else "non"
        finaux.append({"id_paire": pid, "ecart_s": p["ecart_s"], "appareil": p["appareil"],
                       "id_a": p["id_a"], "classe_a": p["classe_a"], "partition_a": p["partition_a"],
                       "id_b": p["id_b"], "classe_b": p["classe_b"], "partition_b": p["partition_b"],
                       **{f"vote_{n}": votes[pid][n] for n in ANNOTATEURS},
                       "verdict_final": final, "mode": mode, "contexte_identique": ctx})

    def ecrire(nom, lignes):
        with open(dest / nom, "w", newline="", encoding="utf-8") as f:
            if lignes:
                w = csv.DictWriter(f, fieldnames=list(lignes[0])); w.writeheader(); w.writerows(lignes)
    ecrire("verdicts_finaux.csv", finaux); ecrire("desaccords.csv", desaccords)

    accord = {"kappa_cohen": kappa_cohen(*([votes[p][n] for p in paires] for n in ANNOTATEURS)),
              "paires_en_accord": sum(f["mode"] == "accord" for f in finaux)}
    fuites = [f for f in finaux if f["verdict_final"] in ("MF", "MP") and "train" in (f["partition_a"], f["partition_b"])]
    imgs_vt = sorted({f[f"id_{c}"] for f in fuites for c in "ab" if f[f"partition_{c}"] != "train"})
    complet = not a_arbitrer
    res = {"statut": "COMPLET" if complet else "INCOMPLET (desaccords a regler)", "paires": len(paires),
           "population": len(toutes), "graine": GRAINE,
           "verdicts_finaux": sum(bool(f["verdict_final"]) for f in finaux),
           "repartition_finale": dict(Counter(f["verdict_final"] or "a_regler" for f in finaux)),
           "accord": accord, "desaccords": len(desaccords), "a_regler": a_arbitrer,
           "pd_contexte_identique": sum(f["verdict_final"] == "PD" and f["contexte_identique"] == "oui" for f in finaux),
           "fuites_residuelles_train_val_test": len(fuites), "images_val_test_concernees": imgs_vt}
    (dest / "synthese_R3.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    L = ["# R3 : synthese de l'inspection des paires limites (echantillon aleatoire)", "",
         f"**Statut : {res['statut']}.** Methode : `docs/methode_R3_inspection.md`.", "",
         "| Mesure | Valeur |", "|---|---|",
         f"| Paires inspectees | {len(paires)} sur {len(toutes)}, tirees au hasard (graine {GRAINE}, strates par ecart de temps), "
         f"par 2 annotateurs independants, a l'aveugle de la partition |",
         f"| Verdicts finaux | {res['verdicts_finaux']} / {len(paires)} |",
         f"| Repartition finale | " + ", ".join(f"{k} : {v}" for k, v in sorted(res['repartition_finale'].items())) + " |",
         f"| Paires en accord | {accord['paires_en_accord']} / {len(paires)} |",
         f"| Kappa de Cohen | {accord['kappa_cohen']} |",
         f"| Desaccords regles par consensus | {len(desaccords)} (`desaccords.csv`) |",
         f"| Paires PD avec contexte identique | {res['pd_contexte_identique']} |",
         f"| **Fuites residuelles (MF/MP entre train et val/test)** | **{len(fuites)}** |",
         f"| Images de validation / test concernees | {len(imgs_vt)} : {', '.join(imgs_vt) if imgs_vt else 'aucune'} |",
         "", f"Lecture : {len(fuites)} fuite(s) sur {len(paires)} paires tirees au hasard. "
         + ("Sans fuite observee, le taux de fuite parmi les 244 paires est inferieur a 5 % environ (regle de trois, 95 %)."
            if not fuites else "Le taux observe est une estimation sur l'echantillon, a extrapoler avec prudence.")]
    if a_arbitrer:
        L += ["", f"**Desaccords a regler par consensus ({len(a_arbitrer)})**, a consigner dans `consensus.csv` : " + ", ".join(a_arbitrer)]
    (dest / "synthese_R3.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))
    sys.exit(0 if complet else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("preparer", "synthese"))
    ap.add_argument("--root", default="data/long2023")
    ap.add_argument("--paires", default="out/r3/paires_frontiere.csv")
    ap.add_argument("--out", default="out/r3/inspection")
    a = ap.parse_args()
    preparer(a) if a.etape == "preparer" else synthese(a)


if __name__ == "__main__":
    main()
