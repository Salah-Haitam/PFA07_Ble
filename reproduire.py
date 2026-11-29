#!/usr/bin/env python3
"""R2 : rejoue TOUTE la chaine du projet et ecrit un journal d'execution verifiable.

Etapes (dans l'ordre) :
  1. environnement : versions exactes (pip freeze), commit Git, plateforme ;
  2. audit de Long avec partition (graine 42) puis controle que les manifestes sont identiques aux manifestes
     de reference (out/long2023/SHA256SUMS) ;
  3. audit de Getachew (externe) et manifeste externe final ;
  4. R4 : analyse des seances photo et partition alternative regroupee par seance (out/long2023_seances60) ;
  5. R5 : planches d'inspection visuelle ;
  6. E0 : entrainement (sauf --sans-entrainement), export LiteRT et benchmark PC (1 et 4 threads).
Le journal out/journal_execution.txt est ecrit MEME EN CAS D'ECHEC, avec l'etape fautive. Il liste les empreintes
SHA-256 des seuls fichiers produits ou modifies pendant CETTE execution.

Usage (depuis le dossier projet/) :
  python reproduire.py                      # interpreteur courant (doit avoir requirements.txt installe)
  python reproduire.py --venv-neuf          # cree .venv_repro et y installe requirements.txt (versions figees)
  python reproduire.py --sans-entrainement  # etapes 1 a 5 seulement (pas besoin de TensorFlow)
"""
import argparse, datetime, hashlib, os, platform, subprocess, sys, time, venv
from pathlib import Path

CLASSES_LONG = "brown_rust,healthy,powdery_mildew,septoria,yellow_rust"
CLASSES_GETACHEW = "Healthy,septoria,stripe_rust"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data"); ap.add_argument("--out", default="out"); ap.add_argument("--seed", default="42")
    ap.add_argument("--venv-neuf", action="store_true", help="cree .venv_repro et installe requirements.txt")
    ap.add_argument("--sans-entrainement", action="store_true", help="s'arrete apres l'audit, R4 et R5")
    a = ap.parse_args()
    root, out = Path(".").resolve(), Path(a.out); out.mkdir(exist_ok=True)
    debut = time.time()
    log = [f"Journal d'execution PFA 07 | {datetime.datetime.now().isoformat(timespec='seconds')}",
           f"Python {sys.version.split()[0]} | {platform.platform()} | graine {a.seed}", ""]
    etape = "initialisation"

    def run(cmd, nom):
        nonlocal etape
        etape = nom
        log.append(f"## {nom}"); log.append("$ " + " ".join(str(c) for c in cmd))
        p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
        lignes = [l for l in (p.stdout + p.stderr).splitlines()
                  if not any(x in l for x in ("oneDNN", "absl::InitializeLog", "cpu_feature_guard", "To enable the following"))]
        sortie = "\n".join(lignes).strip()
        if sortie: log.append(sortie)
        if p.returncode != 0:
            raise RuntimeError(f"etape '{nom}' en echec (code {p.returncode})")
        return sortie

    statut = "SUCCES"
    try:
        py = Path(sys.executable)
        if a.venv_neuf:
            env = root / ".venv_repro"
            if not env.exists(): venv.create(env, with_pip=True)
            py = env / ("Scripts/python.exe" if platform.system() == "Windows" else "bin/python")
            run([py, "-m", "pip", "install", "--quiet", "-r", "requirements.txt"], "installation des versions figees")
        freeze = run([py, "-m", "pip", "freeze"], "versions installees")
        (out / "requirements_execution.txt").write_text(freeze + "\n")
        try:
            commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            sale = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
            log.append(f"commit Git : {commit or 'inconnu'}{' (modifications non commitees presentes)' if sale else ''}")
        except OSError:  # par exemple dans le conteneur Docker, sans git : commit transmis par variable d'environnement
            log.append(f"commit Git : {os.environ.get('GIT_COMMIT', 'git indisponible')} (transmis par GIT_COMMIT)")

        run([py, "audit_split.py", "--root", f"{a.data}/long2023", "--out", f"{a.out}/long2023", "--seed", a.seed,
             "--classes", CLASSES_LONG], "audit Long + partition")
        ref = out / "long2023" / "SHA256SUMS"
        if ref.exists():
            etape = "controle des manifestes de reference"
            for ligne in ref.read_text().splitlines():
                h, nom = ligne.split(maxsplit=1)
                if sha256(out / "long2023" / nom) != h:
                    raise RuntimeError(f"le manifeste {nom} differe de la reference : la partition E0 n'est plus la meme")
            log.append("## controle des manifestes de reference\nOK : split_train/val/test identiques a la reference")
        run([py, "audit_split.py", "--root", f"{a.data}/getachew", "--out", f"{a.out}/getachew", "--external",
             "--classes", CLASSES_GETACHEW], "audit Getachew (externe)")
        run([py, "manifest_externe.py", "--dir", f"{a.out}/getachew"], "manifeste externe final")
        run([py, "analyse_independance.py", "--root", f"{a.data}/long2023", "--splits", f"{a.out}/long2023",
             "--out", f"{a.out}/r4"], "R4 : seances photo sur la partition E0")
        run([py, "audit_split.py", "--root", f"{a.data}/long2023", "--out", f"{a.out}/long2023_seances60", "--seed", a.seed,
             "--classes", CLASSES_LONG, "--session-gap", "60"], "R4 : partition alternative regroupee par seance")
        run([py, "inspection_visuelle.py", "--long", f"{a.data}/long2023", "--getachew", f"{a.data}/getachew",
             "--dir-getachew", f"{a.out}/getachew", "--out", f"{a.out}/r5"], "R5 : planches d'inspection")
        run([py, "sensibilite_seances.py", "--root", f"{a.data}/long2023", "--splits", f"{a.out}/long2023_seances60",
             "--out", f"{a.out}/r3"], "R3 (S7) : sensibilite du seuil de seance")
        if (out / "s5s6" / "e0").is_dir():
            run([py, "incertitude_par_seance.py", "--dir", f"{a.out}/s5s6", "--metadata", f"{a.out}/long2023_seances60/metadata.csv",
                 "--out", f"{a.out}/r4_incertitude"], "R4 (S7) : ecarts par graine et bootstrap par seance")
        if not a.sans_entrainement:
            run([py, "train_cnn_e0.py", "--root", f"{a.data}/long2023", "--splits", f"{a.out}/long2023",
                 "--out", f"{a.out}/e0", "--seed", a.seed], "E0 : entrainement")
            run([py, "export_tflite.py", "--root", f"{a.data}/long2023", "--splits", f"{a.out}/long2023",
                 "--out", f"{a.out}/e0"], "E0 : export LiteRT et parite")
            run([py, "analyse_par_appareil.py", "--runs", f"{a.out}/e0", "--appareils", f"{a.out}/r4/seances_long2023.csv",
                 "--out", f"{a.out}/r4"], "R4 : performances par appareil photo")
            for t in ("1", "4"):
                run([py, "benchmark_pc.py", "--model", f"{a.out}/e0/cnn_e0_float32.tflite", "--threads", t],
                    f"E0 : benchmark PC {t} thread(s)")
    except Exception as e:  # le journal est ecrit dans tous les cas
        statut = f"ECHEC a l'etape '{etape}' : {e}"
    finally:
        log += ["", f"STATUT : {statut}", f"duree : {time.time() - debut:.0f} s", "",
                "Empreintes sha256 des fichiers produits ou modifies pendant cette execution :"]
        for p in sorted(out.rglob("*")):
            if p.is_file() and p.name != "journal_execution.txt" and p.stat().st_mtime >= debut - 1:
                log.append(f"{sha256(p)}  {p.as_posix()}")
        (out / "journal_execution.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
        print("\n".join(log)); print("\nJournal ecrit dans", out / "journal_execution.txt")
    sys.exit(0 if statut == "SUCCES" else 1)


if __name__ == "__main__":
    main()
