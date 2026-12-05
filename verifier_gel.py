#!/usr/bin/env python3
"""Verifie que les documents signes n'ont pas change depuis leur gel (docs/fiche_gel_S7.md).

L'empreinte est le SHA-256 du fichier, fins de ligne ramenees a LF : elle est donc identique sous Windows
(git autocrlf) et sous Linux.

Usage :
  python verifier_gel.py                          verifie toutes les lignes de la fiche
  python verifier_gel.py --calculer FICHIER ...   affiche l'empreinte de fichiers (pour remplir une fiche)
  python verifier_gel.py --fiche docs/autre.md    verifie une autre fiche
Code de sortie : 0 si tout concorde, 1 sinon.
"""
import argparse, hashlib, re, sys
from pathlib import Path

LIGNE = re.compile(r"^\|\s*\S+\s*\|\s*`([^`]+)`[^|]*\|\s*`([0-9a-f]{64})`\s*\|")


def empreinte(chemin):
    return hashlib.sha256(Path(chemin).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fiche", default="docs/fiche_gel_S7.md")
    ap.add_argument("--calculer", nargs="+")
    a = ap.parse_args()
    if a.calculer:
        for f in a.calculer:
            print(f"{empreinte(f)}  {f}")
        return 0
    lignes = [m.groups() for l in Path(a.fiche).read_text(encoding="utf-8").splitlines() if (m := LIGNE.match(l))]
    if not lignes:
        print(f"ERREUR: aucune empreinte trouvee dans {a.fiche}"); return 1
    ok = True
    for chemin, attendu in lignes:
        if not Path(chemin).exists():
            print(f"ABSENT     {chemin}"); ok = False; continue
        r = empreinte(chemin) == attendu
        ok &= r
        print(f"{'OK        ' if r else 'MODIFIE   '} {chemin}")
    print("Tous les documents geles sont intacts." if ok else "ATTENTION : au moins un document gele a change.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
