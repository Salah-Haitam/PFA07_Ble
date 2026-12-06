#!/usr/bin/env python3
"""Rejoue les executions les plus importantes du projet et les ecrit dans UN fichier : out/executions_principales.txt

Chaque etape est relancee dans un dossier temporaire (les resultats officiels ne sont jamais touches), puis ses sorties
sont comparees, par empreinte SHA-256 (fins de ligne ramenees a LF), aux fichiers officiels commites.

Etapes relancees (CPU, quelques minutes au total) :
  1. partition principale par seance photo de 60 s (D09)          audit_split.py --session-gap 60
  2. R4 : analyse des seances photo                              analyse_independance.py
  3. R3 : sensibilite du seuil de seance et paires limites        sensibilite_seances.py
  4. S5-S6 : comparaison E0 / E1 / E2 a partir des predictions    comparer_modeles.py
  5. R4 (S7) : incertitude par seance (bootstrap)                 incertitude_par_seance.py
  6. R9 : parite Python / Galaxy A52                              comparer_android.py
  7. R3 (S7) : inspection de l'echantillon                        inspection_r3.py preparer / controle / synthese
  8. controle du gel S7                                           verifier_gel.py
Etape reprise de son journal d'origine (non relancee : entrainements GPU, environ 35 min) :
  campagne S5-S6, 15 entrainements (E0, E1, E2 x 5 graines)    out/s5s6/campagne.log

Usage (depuis projet/) : python executions_principales.py
L'etape 7 demande OpenCV (pip install opencv-python) ; sans lui, elle est signalee comme non executee.
"""
import datetime, hashlib, os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path

SORTIE = Path("out/executions_principales.txt")
CLASSES_LONG = "brown_rust,healthy,powdery_mildew,septoria,yellow_rust"


def empreinte(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="pfa07_"))
    lignes, bilan = [], []
    env = dict(os.environ, PYTHONIOENCODING="utf-8")

    def masquer(texte):
        for forme in (str(tmp), str(tmp).replace("\\", "/")):
            texte = texte.replace(forme + "\\", "<tmp>/").replace(forme, "<tmp>")
        for forme in (str(Path.cwd()), str(Path.cwd()).replace("\\", "/")):
            texte = texte.replace(forme + "\\", "").replace(forme + "/", "").replace(forme, ".")
        return texte

    def titre(t, detail=""):
        lignes.extend(["", "=" * 78, t] + ([detail] if detail else []) + ["=" * 78])

    def lancer(args):
        lignes.append("$ python " + " ".join(masquer(str(x)) for x in args))
        r = subprocess.run([sys.executable] + [str(x) for x in args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env)
        sortie = masquer((r.stdout + r.stderr).rstrip())
        lignes.extend(("  " + l) if l else "" for l in sortie.splitlines())
        lignes.append(f"  [code de retour {r.returncode}]")
        return r.returncode

    def comparer(etape, paires):
        lignes.append("")
        lignes.append("Comparaison avec les fichiers officiels :")
        ok = True
        for officiel, rejoue in paires:
            same = Path(rejoue).is_file() and empreinte(officiel) == empreinte(rejoue)
            ok &= same
            lignes.append(f"  {'IDENTIQUE ' if same else 'DIFFERENT '} {officiel}")
        bilan.append((etape, "reproduit a l'identique" if ok else "DIFFERENCE"))

    def copier_sans_modeles(src, dst):
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.keras", "*.tflite", "*.png", "*.h5"))

    # ------------------------------------------------------------------ en-tete
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    lignes += ["PFA 07 - Detection des maladies du ble sur smartphone",
               "Executions principales du projet (S1 a S7), relancees et verifiees",
               "",
               f"Date            : {datetime.datetime.now():%d/%m/%Y %H:%M}",
               f"Commit          : {commit}",
               f"Python          : {platform.python_version()} ({platform.system()} {platform.release()})"]
    for mod in ("numpy", "PIL", "cv2"):
        try:
            m = __import__(mod); lignes.append(f"{mod:<16}: {m.__version__}")
        except ImportError:
            lignes.append(f"{mod:<16}: non installe")
    lignes += ["",
               "Chaque etape est relancee dans un dossier temporaire (<tmp>) ; ses sorties sont comparees aux fichiers",
               "officiels commites (SHA-256, fins de ligne LF). IDENTIQUE = le resultat du projet se reproduit exactement."]

    # ------------------------------------------------------------------ 1. partition
    titre("1. PARTITION PRINCIPALE PAR SEANCE PHOTO (D09) : 681 / 161 / 157",
          "Regroupe les photos prises par le meme appareil a moins de 60 s ; une seance n'est jamais coupee.")
    lancer(["audit_split.py", "--root", "data/long2023", "--out", tmp / "seances60", "--seed", "42",
            "--classes", CLASSES_LONG, "--session-gap", "60"])
    comparer("1. Partition 60 s", [(f"out/long2023_seances60/{f}", tmp / "seances60" / f)
                                   for f in ("split_train.csv", "split_val.csv", "split_test.csv", "effectifs.csv")])

    # ------------------------------------------------------------------ 2. R4
    titre("2. R4 : ANALYSE DES SEANCES PHOTO (independance train / test)",
          "Mesure combien de seances la partition aleatoire d'origine coupait entre train et test.")
    lancer(["analyse_independance.py", "--root", "data/long2023", "--splits", "out/long2023", "--out", tmp / "r4"])
    comparer("2. R4 seances", [(f"out/r4/{f}", tmp / "r4" / f) for f in ("r4_resume.json", "r4_seuils.csv", "seances_long2023.csv")])

    # ------------------------------------------------------------------ 3. R3 sensibilite
    titre("3. R3 : SENSIBILITE DU SEUIL DE SEANCE ET PAIRES LIMITES",
          "Seuils 30 / 60 / 120 / 300 s ; liste des 244 paires a 60-300 s de part et d'autre de la frontiere.")
    lancer(["sensibilite_seances.py", "--root", "data/long2023", "--splits", "out/long2023_seances60", "--out", tmp / "r3"])
    comparer("3. R3 sensibilite", [(f"out/r3/{f}", tmp / "r3" / f) for f in ("sensibilite.json", "paires_frontiere.csv")])

    # ------------------------------------------------------------------ 4. campagne S5-S6 (journal)
    titre("4. CAMPAGNE D'ENTRAINEMENT S5-S6 (journal d'origine, NON relance)",
          "15 entrainements sur GPU le 22/11/2026 : E0 (CNN), E1 (MobileNetV3Large), E2 (EfficientNetB0), graines 42-46.")
    lignes += ["  " + l for l in Path("out/s5s6/campagne.log").read_text(encoding="utf-8").strip().splitlines()]
    bilan.append(("4. Entrainements S5-S6", "journal d'origine (GPU, non relance)"))

    # ------------------------------------------------------------------ 5. comparaison
    titre("5. S5-S6 : COMPARAISON DES MODELES ET CHOIX SUR LA VALIDATION (D12)",
          "Recalcule a partir des predictions sauvegardees ; bootstrap apparie de 2 000 tirages.")
    copier_sans_modeles("out/s5s6", tmp / "s5s6")
    for f in ("comparaison.json", "comparaison.md"):
        (tmp / "s5s6" / f).unlink(missing_ok=True)
    lancer(["comparer_modeles.py", "--dir", tmp / "s5s6", "--appareils", "out/r4/seances_long2023.csv"])
    comparer("5. Comparaison S5-S6", [(f"out/s5s6/{f}", tmp / "s5s6" / f) for f in ("comparaison.json", "comparaison.md")])

    # ------------------------------------------------------------------ 6. incertitude
    titre("6. R4 (S7) : INCERTITUDE PAR SEANCE",
          "Ecarts entre graines et bootstrap par seance photo (les images d'une seance sont tirees ensemble).")
    lancer(["incertitude_par_seance.py", "--dir", tmp / "s5s6", "--metadata", "out/long2023_seances60/metadata.csv",
            "--out", tmp / "r4_incertitude"])
    comparer("6. Incertitude", [(f"out/r4_incertitude/{f}", tmp / "r4_incertitude" / f) for f in ("incertitude.json", "incertitude.md")])

    # ------------------------------------------------------------------ 7. R9
    titre("7. R9 : PARITE PYTHON / SAMSUNG GALAXY A52",
          "Compare les sorties du modele LiteRT sur le telephone (journaux adb) a celles de Python, et la latence.")
    copier_sans_modeles("out/r9_android", tmp / "r9")
    for f in ("resultat.json", "resultat.md"):
        (tmp / "r9" / f).unlink(missing_ok=True)
    lancer(["comparer_android.py", "--dir", tmp / "r9"])
    comparer("7. R9 Android", [(f"out/r9_android/{f}", tmp / "r9" / f) for f in ("resultat.json", "resultat.md")])

    # ------------------------------------------------------------------ 8. R3 inspection
    titre("8. R3 (S7) : INSPECTION DE L'ECHANTILLON DE 60 PAIRES (D19, D20)",
          "Verdicts visuels (grille_ia.csv) et reexamen = entrees ; tirage, controle automatique et synthese relances.")
    try:
        import cv2  # noqa: F401
        prep, insp = tmp / "r3_prep", tmp / "r3_insp"
        insp.mkdir()
        for f in ("grille_ia.csv", "reexamen.csv"):
            shutil.copy(f"out/r3/inspection/{f}", insp / f)
        lancer(["inspection_r3.py", "preparer", "--out", prep])
        lancer(["inspection_r3.py", "controle", "--out", insp])
        lancer(["inspection_r3.py", "synthese", "--out", insp])
        comparer("8. R3 inspection", [("out/r3/inspection/echantillon.csv", prep / "echantillon.csv")] +
                 [(f"out/r3/inspection/{f}", insp / f) for f in ("controle_automatique.csv", "controle_automatique_resume.json",
                                                               "desaccords.csv", "verdicts_finaux.csv", "synthese_R3.json")])
    except ImportError:
        lignes.append("  OpenCV absent : etape non executee (pip install opencv-python).")
        bilan.append(("8. R3 inspection", "NON EXECUTEE (OpenCV absent)"))

    # ------------------------------------------------------------------ 9. gel
    titre("9. CONTROLE DU GEL S7", "Les documents a signer n'ont pas change depuis leur empreinte.")
    code = lancer(["verifier_gel.py"])
    bilan.append(("9. Gel S7", "documents intacts" if code == 0 else "DOCUMENT MODIFIE"))

    # ------------------------------------------------------------------ bilan
    titre("BILAN")
    lignes += [f"  {e:<28} {r}" for e, r in bilan]
    SORTIE.write_text(masquer("\n".join(lignes)) + "\n", encoding="utf-8", newline="\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print("\n".join(f"{e:<28} {r}" for e, r in bilan))
    print(f"-> {SORTIE}")


if __name__ == "__main__":
    main()
