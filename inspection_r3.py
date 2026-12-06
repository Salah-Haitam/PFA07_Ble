#!/usr/bin/env python3
"""R3 (cloture S7) : inspection a l'aveugle d'un echantillon aleatoire des 244 paires limites.
Methode : docs/methode_R3_inspection.md (ecarts D19 du 05/12/2026 et D20 du 06/12/2026).

Echantillon : 60 paires tirees au hasard (graine fixe), stratifiees par ecart de temps (60-120 s, 120-300 s).
Deux jugements independants par paire (ecart D20, declare) :
  1. verdict visuel d'un assistant IA, consigne dans grille_ia.csv ;
  2. controle automatique : correspondance de points-cles SIFT entre les deux images (OpenCV), regle fixee a l'avance.
Les desaccords entre les deux sont reexamines a pleine resolution ; le verdict et sa justification vont dans reexamen.csv.

Etapes :
  preparer  : echantillon, planches (8 paires par planche, SANS la partition), grille vierge, grille de reexamen.
  controle  : correspondance de points-cles pour chaque paire de l'echantillon (necessite opencv-python-headless).
  synthese  : controle des fichiers, concordance, desaccords a reexaminer, verdicts finaux, bilan des fuites.

Usage :
  python inspection_r3.py preparer --root data/long2023
  python inspection_r3.py controle --root data/long2023
  python inspection_r3.py synthese
Entree : out/r3/paires_frontiere.csv (produit par sensibilite_seances.py). Sorties : out/r3/inspection/.
La partition principale n'est jamais modifiee (docs/protocole_S7.md).
Dependances : pillow ; opencv-python-headless (etape controle seulement).
"""
import argparse, csv, json, random, sys
from collections import Counter
from pathlib import Path

CODES = ("MF", "MP", "PD", "IN")                      # meme feuille, meme plante, plante differente, incertain
PAR_PLANCHE = 8
TAILLE_ECHANTILLON = 60                                # 0 fuite observee sur 60 -> taux < 5 % (regle de trois, 95 %)
GRAINE = 20261205                                      # fixee avant le tirage (docs/methode_R3_inspection.md)
STRATES = ((60, 120), (120, 300.01))                   # ecart de temps en secondes, bornes [min, max)
GRILLE, CONTROLE, REEXAMEN = "grille_ia.csv", "controle_automatique.csv", "reexamen.csv"
CHAMPS_GRILLE = ["id_paire", "planche", "ecart_s", "appareil", "classe_a", "chemin_a", "classe_b", "chemin_b",
                 "verdict", "contexte_identique", "commentaire"]

# Controle automatique : regle fixee le 06/12/2026 AVANT tout calcul (docs/methode_R3_inspection.md, section 4).
COTE_MAX = 1024          # plus grand cote de l'image avant extraction des points-cles
RATIO_LOWE = 0.75        # test du ratio de Lowe
SEUIL_INLIERS = 40       # inliers RANSAC (matrice fondamentale) a partir desquels la paire est signalee
SEUIL_PROPORTION = 0.30  # ... et proportion minimale d'inliers parmi les correspondances retenues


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

    g = dest / GRILLE                                                       # ne jamais ecraser une grille commencee
    if g.exists() and any(l.get("verdict", "").strip() for l in lire_csv_souple(g)):
        raise SystemExit(f"ERREUR: {g} contient deja des verdicts ; preparation refusee (rien n'a ete ecrit).")
    for vieux in dest.glob("planche_*.jpg"):
        vieux.unlink()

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

    with open(g, "w", newline="", encoding="utf-8-sig") as f:              # aucune partition dans la grille
        w = csv.DictWriter(f, fieldnames=CHAMPS_GRILLE, delimiter=";")
        w.writeheader()
        for p in paires:
            w.writerow({"id_paire": p["id_paire"], "planche": p["planche"], "ecart_s": p["ecart_s"], "appareil": p["appareil"],
                        "classe_a": p["classe_a"], "chemin_a": f"{a.root}/{p['path_a']}", "classe_b": p["classe_b"],
                        "chemin_b": f"{a.root}/{p['path_b']}", "verdict": "", "contexte_identique": "", "commentaire": ""})
    if not (dest / REEXAMEN).exists():
        with open(dest / REEXAMEN, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerow(["id_paire", "verdict_final", "justification"])
    with open(dest / "echantillon.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["id_paire", "ecart_s", "appareil", "id_a", "id_b", "planche"])
        for p in paires:
            w.writerow([p["id_paire"], p["ecart_s"], p["appareil"], p["id_a"], p["id_b"], p["planche"]])
    print(f"echantillon : {len(paires)} paires sur {len(toutes)} (strate 60-120 s : {n_strates[0]}, "
          f"strate 120-300 s : {n_strates[1]}), graine {GRAINE}")
    print(f"{n_pl} planches, grille vierge et grille de reexamen dans {dest}")


def controle(a):
    """Correspondance de points-cles SIFT + RANSAC (matrice fondamentale) pour chaque paire de l'echantillon."""
    import cv2
    import numpy as np
    from PIL import Image, ImageOps
    root, dest = Path(a.root), Path(a.out)
    paires = echantillon(lire_paires(a.paires))[0]
    cv2.setRNGSeed(GRAINE)
    sift = cv2.SIFT_create()
    bf = cv2.BFMatcher(cv2.NORM_L2)

    def gris(chemin):
        with Image.open(chemin) as im:
            im = ImageOps.exif_transpose(im).convert("L")
            im.thumbnail((COTE_MAX, COTE_MAX))
            return np.asarray(im)

    def apparier(ga, gb):
        ka, da = sift.detectAndCompute(ga, None)
        kb, db = sift.detectAndCompute(gb, None)
        bons = []
        if da is not None and db is not None and len(ka) >= 2 and len(kb) >= 2:
            for m in bf.knnMatch(da, db, k=2):
                if len(m) == 2 and m[0].distance < RATIO_LOWE * m[1].distance:
                    bons.append(m[0])
        inliers = 0
        if len(bons) >= 8:
            pa = np.float32([ka[m.queryIdx].pt for m in bons]); pb = np.float32([kb[m.trainIdx].pt for m in bons])
            _, masque = cv2.findFundamentalMat(pa, pb, cv2.FM_RANSAC, 3.0, 0.99)
            inliers = int(masque.sum()) if masque is not None else 0
        prop = inliers / len(bons) if bons else 0.0
        return ka, kb, bons, inliers, prop, inliers >= SEUIL_INLIERS and prop >= SEUIL_PROPORTION

    lignes = []
    for p in paires:
        ka, kb, bons, inliers, prop, sig = apparier(gris(root / p["path_a"]), gris(root / p["path_b"]))
        signal = "oui" if sig else "non"
        lignes.append({"id_paire": p["id_paire"], "points_a": len(ka), "points_b": len(kb), "correspondances": len(bons),
                       "inliers": inliers, "proportion": f"{prop:.3f}", "signal": signal})
        print(f"{p['id_paire']} correspondances {len(bons):4d} inliers {inliers:4d} proportion {prop:.2f} signal {signal}")
    with open(dest / CONTROLE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0])); w.writeheader(); w.writerows(lignes)
    print(f"{sum(l['signal'] == 'oui' for l in lignes)} paire(s) signalee(s) sur {len(lignes)} -> {dest / CONTROLE}")

    # Controle positif (descriptif, ne modifie pas la regle) : chaque image A contre une copie d'elle-meme
    # recadree a 80 % et tournee de 10 degres. Verifie que la methode reconnait bien une meme scene.
    reconnues = 0
    for p in paires:
        with Image.open(root / p["path_a"]) as im:
            im = ImageOps.exif_transpose(im).convert("L")
            w, h = im.size
            b = im.crop((int(.1 * w), int(.1 * h), int(.9 * w), int(.9 * h))).rotate(10, expand=False)
            im.thumbnail((COTE_MAX, COTE_MAX)); b.thumbnail((COTE_MAX, COTE_MAX))
            reconnues += apparier(np.asarray(im), np.asarray(b))[5]
    resume = {"paires_signalees": sum(l["signal"] == "oui" for l in lignes), "paires": len(lignes),
              "inliers_max": max(l["inliers"] for l in lignes),
              "controle_positif": f"{reconnues}/{len(paires)} images reconnues (recadrage 80 % + rotation 10 deg)"}
    (dest / "controle_automatique_resume.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    print(f"controle positif : {resume['controle_positif']}")


def synthese(a):
    dest = Path(a.out)
    toutes = lire_paires(a.paires)
    paires = {p["id_paire"]: p for p in echantillon(toutes)[0]}
    erreurs = []
    grille = {}
    if not (dest / GRILLE).exists():
        erreurs.append(f"grille absente : {dest / GRILLE}")
    else:
        grille = {l["id_paire"].strip(): l for l in lire_csv_souple(dest / GRILLE)}
        if set(grille) != set(paires):
            erreurs.append(f"{GRILLE} : identifiants differents de l'echantillon officiel")
        for pid in paires:
            v = grille.get(pid, {}).get("verdict", "").strip().upper()
            if v not in CODES:
                erreurs.append(f"{GRILLE} {pid} : verdict manquant ou invalide ({v!r})")
    ctrl = {}
    if not (dest / CONTROLE).exists():
        erreurs.append("controle automatique absent : lancer 'python inspection_r3.py controle'")
    else:
        ctrl = {l["id_paire"]: l for l in lire_csv_souple(dest / CONTROLE)}
        if set(ctrl) != set(paires):
            erreurs.append(f"{CONTROLE} : identifiants differents de l'echantillon officiel")
    if erreurs:
        print("INCOMPLET : synthese impossible.")
        print("\n".join(erreurs[:40]) + (f"\n... et {len(erreurs) - 40} autres" if len(erreurs) > 40 else ""))
        sys.exit(1)

    reex = {}
    if (dest / REEXAMEN).exists():
        reex = {l["id_paire"].strip(): l for l in lire_csv_souple(dest / REEXAMEN) if l.get("id_paire", "").strip()}

    finaux, desaccords, a_regler = [], [], []
    for pid, p in paires.items():
        v = grille[pid]["verdict"].strip().upper()
        sig = ctrl[pid]["signal"].strip().lower() == "oui"
        # desaccord : l'IA dit "plante differente" mais l'algorithme retrouve la meme scene, ou l'inverse ; IN toujours reexamine
        desaccord = (v == "PD" and sig) or (v in ("MF", "MP") and not sig) or v == "IN"
        l = reex.get(pid)
        if not desaccord:
            final, mode = v, "concordance"
        elif not l or l.get("verdict_final", "").strip().upper() not in CODES:
            a_regler.append(pid); final, mode = "", "a_reexaminer"
        else:
            final, mode = l["verdict_final"].strip().upper(), "reexamen"
        if desaccord:
            desaccords.append({"id_paire": pid, "verdict_ia": v, "signal_automatique": ctrl[pid]["signal"],
                               "inliers": ctrl[pid]["inliers"], "proportion": ctrl[pid]["proportion"],
                               "verdict_final": final, "justification": (l or {}).get("justification", "").strip()})
        finaux.append({"id_paire": pid, "ecart_s": p["ecart_s"], "appareil": p["appareil"],
                       "id_a": p["id_a"], "classe_a": p["classe_a"], "partition_a": p["partition_a"],
                       "id_b": p["id_b"], "classe_b": p["classe_b"], "partition_b": p["partition_b"],
                       "verdict_ia": v, "signal_automatique": ctrl[pid]["signal"], "inliers": ctrl[pid]["inliers"],
                       "verdict_final": final, "mode": mode,
                       "contexte_identique": grille[pid].get("contexte_identique", "").strip().lower()})

    def ecrire(nom, lignes, champs):
        with open(dest / nom, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=champs); w.writeheader(); w.writerows(lignes)
    ecrire("verdicts_finaux.csv", finaux, list(finaux[0]))
    ecrire("desaccords.csv", desaccords, ["id_paire", "verdict_ia", "signal_automatique", "inliers", "proportion",
                                          "verdict_final", "justification"])

    n = len(paires)
    fuites = [f for f in finaux if f["verdict_final"] in ("MF", "MP") and "train" in (f["partition_a"], f["partition_b"])]
    imgs_vt = sorted({f[f"id_{c}"] for f in fuites for c in "ab" if f[f"partition_{c}"] != "train"})
    complet = not a_regler
    res = {"statut": "COMPLET" if complet else "INCOMPLET (desaccords a reexaminer)", "paires": n,
           "population": len(toutes), "graine": GRAINE,
           "jugements": "verdict visuel d'un assistant IA + controle automatique SIFT/RANSAC (ecart D20)",
           "verdicts_finaux": sum(bool(f["verdict_final"]) for f in finaux),
           "repartition_ia": dict(Counter(f["verdict_ia"] for f in finaux)),
           "repartition_finale": dict(Counter(f["verdict_final"] or "a_reexaminer" for f in finaux)),
           "paires_signalees_automatiquement": sum(f["signal_automatique"] == "oui" for f in finaux),
           "concordance": sum(f["mode"] == "concordance" for f in finaux), "desaccords": len(desaccords),
           "a_reexaminer": a_regler,
           "pd_contexte_identique": sum(f["verdict_final"] == "PD" and f["contexte_identique"] == "oui" for f in finaux),
           "fuites_residuelles_train_val_test": len(fuites), "images_val_test_concernees": imgs_vt}
    if (dest / "controle_automatique_resume.json").exists():
        r = json.loads((dest / "controle_automatique_resume.json").read_text(encoding="utf-8"))
        res["controle_positif"] = r["controle_positif"]; res["inliers_max_echantillon"] = r["inliers_max"]
    (dest / "synthese_R3.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    L = ["# R3 : synthese de l'inspection des paires limites (echantillon aleatoire)", "",
         f"**Statut : {res['statut']}.** Methode : `docs/methode_R3_inspection.md` (ecarts D19 et D20).", "",
         "> **Qui a juge.** Les verdicts visuels sont ceux d'un **assistant IA**, et non de membres de l'equipe. "
         "Ils sont croises avec un controle automatique independant (correspondance de points-cles SIFT, regle fixee avant calcul). "
         "Il appartient a l'encadrant de juger si ce mode d'inspection repond a la recommandation 2.", "",
         "| Mesure | Valeur |", "|---|---|",
         f"| Paires inspectees | {n} sur {len(toutes)}, tirees au hasard (graine {GRAINE}, strates par ecart de temps), a l'aveugle de la partition |",
         "| Repartition des verdicts IA | " + ", ".join(f"{k} : {v}" for k, v in sorted(res['repartition_ia'].items())) + " |",
         f"| Paires signalees par le controle automatique | {res['paires_signalees_automatiquement']} / {n} |",
         f"| Concordance IA / controle automatique | {res['concordance']} / {n} |",
         f"| Controle positif de la methode automatique | {res.get('controle_positif', 'non calcule')} |",
         f"| Desaccords reexamines | {len(desaccords)} (`desaccords.csv`) |",
         f"| Verdicts finaux | {res['verdicts_finaux']} / {n} |",
         "| Repartition finale | " + ", ".join(f"{k} : {v}" for k, v in sorted(res['repartition_finale'].items())) + " |",
         f"| Paires PD avec contexte identique | {res['pd_contexte_identique']} |",
         f"| **Fuites residuelles (MF/MP entre train et val/test)** | **{len(fuites)}** |",
         f"| Images de validation / test concernees | {len(imgs_vt)} : {', '.join(imgs_vt) if imgs_vt else 'aucune'} |",
         "", f"Lecture : {len(fuites)} paire(s) MF/MP sur {n} paires tirees au hasard. "
         + ("Sans fuite observee, le taux de fuite parmi les 244 paires est inferieur a 5 % environ (regle de trois, 95 %)."
            if not fuites else f"Proportion observee {len(fuites)}/{n} ; c'est une estimation sur l'echantillon, a extrapoler avec prudence. "
            "Les verdicts MP retenus par prudence (hesitation) sont comptes comme fuites.")]
    if a_regler:
        L += ["", f"**Desaccords a reexaminer ({len(a_regler)})**, a consigner dans `{REEXAMEN}` : " + ", ".join(a_regler)]
    (dest / "synthese_R3.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))
    sys.exit(0 if complet else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("preparer", "controle", "synthese"))
    ap.add_argument("--root", default="data/long2023")
    ap.add_argument("--paires", default="out/r3/paires_frontiere.csv")
    ap.add_argument("--out", default="out/r3/inspection")
    a = ap.parse_args()
    {"preparer": preparer, "controle": controle, "synthese": synthese}[a.etape](a)


if __name__ == "__main__":
    main()
