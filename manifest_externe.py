#!/usr/bin/env python3
"""R3 : manifeste final du corpus externe (Getachew), a lancer apres audit_split.py --external.

Lit  out/getachew/metadata.csv
Ecrit dans le meme dossier :
  doublons_externe.csv          chaque groupe de plusieurs images : type (exact / quasi), image gardee, images retirees
  manifeste_externe_final.csv   images effectivement utilisees pour le test externe (avec classe harmonisee)
  effectifs_externe_final.csv   effectifs finaux par classe
Regle: dans chaque groupe, on garde l'image au plus petit chemin (ordre alphabetique), on retire les autres.
Usage: python manifest_externe.py --dir out/getachew
"""
import argparse, csv
from collections import defaultdict, Counter
from pathlib import Path

# correspondance des noms de dossiers vers les classes retenues (a verifier visuellement, R5)
HARMONISATION = {"Healthy": "healthy", "healthy": "healthy", "stripe_rust": "yellow_rust", "septoria": "septoria"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="dossier de sortie de l'audit externe (contient metadata.csv)")
    a = ap.parse_args()
    d = Path(a.dir)
    rows = list(csv.DictReader(open(d / "metadata.csv", newline="")))
    ok = [r for r in rows if r["statut"] == "ok"]
    inconnues = sorted({r["classe"] for r in ok} - set(HARMONISATION))
    if inconnues:
        raise SystemExit(f"Classes sans correspondance dans HARMONISATION: {inconnues}. Completer le dictionnaire.")

    groupes = defaultdict(list)
    for r in ok: groupes[r["groupe"]].append(r)

    retirees, journal = set(), []
    for g, membres in sorted(groupes.items()):
        if len(membres) < 2: continue
        membres = sorted(membres, key=lambda r: r["path"])
        garde, autres = membres[0], membres[1:]
        shas = Counter(r["sha256"] for r in membres)
        type_ = "exact" if len(shas) == 1 else ("mixte" if max(shas.values()) > 1 else "quasi")
        for r in autres: retirees.add(r["id"])
        journal.append([g, type_, len(membres), garde["path"], " | ".join(r["path"] for r in autres), len({r["classe"] for r in membres})])

    with open(d / "doublons_externe.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["groupe", "type", "nb_images", "image_gardee", "images_retirees", "nb_classes_du_groupe"]); w.writerows(journal)
    finales = [r for r in ok if r["id"] not in retirees]
    with open(d / "manifeste_externe_final.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe_source", "classe_harmonisee", "groupe", "sha256"])
        for r in finales: w.writerow([r["id"], r["path"], r["classe"], HARMONISATION[r["classe"]], r["groupe"], r["sha256"]])
    avant, apres = Counter(r["classe"] for r in ok), Counter(r["classe"] for r in finales)
    with open(d / "effectifs_externe_final.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["classe_source", "classe_harmonisee", "avant_retrait", "apres_retrait"])
        for c in sorted(avant): w.writerow([c, HARMONISATION[c], avant[c], apres[c]])

    types = Counter(j[1] for j in journal)
    print(f"images retenues par l'audit: {len(ok)} | groupes de plusieurs images: {len(journal)} {dict(types)}")
    print(f"images retirees: {len(retirees)} | effectif final du test externe: {len(finales)}")
    if any(j[5] > 1 for j in journal): print("ATTENTION: un groupe contient des images de plusieurs classes, a inspecter.")
    print("effectifs finaux:", dict(apres))

if __name__ == "__main__":
    main()