#!/usr/bin/env python3
"""R9 : compare les sorties du Samsung A52 (sortie_XX.bin) aux references calculees sur PC (reference.json).

Lit out/r9_android/entrees/reference.json et out/r9_android/telephone/{sortie_XX.bin, latence_*t.txt, log_XX.txt}.
Ecrit out/r9_android/resultat.json et resultat.md : ecart des logits telephone / LiteRT PC et telephone / Keras,
accord des classes, latences et memoire mesurees sur le telephone.
Usage: python comparer_android.py --dir out/r9_android
Dependances: numpy.
"""
import argparse, json, re
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]


def latence(txt):
    if not txt.is_file(): return None
    s = txt.read_text(errors="replace"); r = {}
    m = re.findall(r"count=(\d+)[^\n]*?min=([\d.]+)[^\n]*?max=([\d.]+)[^\n]*?avg=([\d.]+)[^\n]*?std=([\d.]+)", s)
    if m:
        c, mn, mx, av, sd = m[-1]
        r.update({"mesures": int(c), "min_ms": float(mn) / 1000, "max_ms": float(mx) / 1000, "moyenne_ms": float(av) / 1000, "ecart_type_ms": float(sd) / 1000})
    for cle, motif in (("mediane_ms", r"median=([\d.]+)"), ("p95_ms", r"p95=([\d.]+)")):
        mm = re.findall(motif, s)
        if mm: r[cle] = float(mm[-1]) / 1000   # derniere ligne = les 100 mesures (la premiere = prechauffage)
    mm = re.search(r"[Pp]eak memory footprint \(MB\)[^\n]*?overall=([\d.]+)", s) or re.search(r"[Oo]verall peak memory[^\d]*([\d.]+)", s)
    if mm: r["memoire_pic_mo"] = float(mm.group(1))
    return r or {"brut": s[-600:]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default="out/r9_android"); a = ap.parse_args()
    D = Path(a.dir); ref = json.loads((D / "entrees" / "reference.json").read_text(encoding="utf-8")); T = D / "telephone"
    lignes, dmax_pc, dmax_k, accords = [], 0.0, 0.0, 0
    for im in ref["images"]:
        f = T / im["fichier"].replace("entree", "sortie")
        if not f.is_file() or f.stat().st_size != 4 * len(CLASSES):
            lignes.append({**im, "statut": "sortie absente ou de mauvaise taille"}); continue
        lt = np.fromfile(f, dtype="<f4"); pc = np.array(im["logits_litert_pc"]); dk = None
        d = float(np.abs(lt - pc).max()); dmax_pc = max(dmax_pc, d)
        if im.get("logits_keras"): dk = float(np.abs(lt - np.array(im["logits_keras"])).max()); dmax_k = max(dmax_k, dk)
        ct = CLASSES[int(lt.argmax())]; ok = ct == im["classe_litert_pc"]; accords += ok
        lignes.append({"fichier": im["fichier"], "classe_vraie": im["classe_vraie"], "classe_pc": im["classe_litert_pc"], "classe_telephone": ct,
                       "accord": ok, "ecart_max_logits_vs_pc": d, "ecart_max_logits_vs_keras": dk, "logits_telephone": [round(float(v), 6) for v in lt]})
    n = sum("classe_telephone" in l for l in lignes)
    res = {"appareil": "Samsung Galaxy A52 (SM-A525F), Android 14, Snapdragon 720G", "modele": ref["modele"], "sha256_modele": ref["sha256_modele"],
           "images_comparees": n, "accord_classes_telephone_vs_pc": f"{accords}/{n}", "ecart_max_logits_vs_litert_pc": dmax_pc,
           "ecart_max_logits_vs_keras": dmax_k, "latence": {"4_threads": latence(T / "latence_4t.txt"), "1_thread": latence(T / "latence_1t.txt")},
           "images": lignes, "limite": "tenseurs d'entree prepares sur PC : la chaine moteur est validee, pas encore le pretraitement d'une application Android"}
    (D / "resultat.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    L = [f"# R9 : premier essai FP32 sur le Samsung A52", "", f"Accord des classes téléphone / PC : **{accords}/{n}** · écart max des logits "
         f"téléphone / LiteRT PC : **{dmax_pc:.2e}** · téléphone / Keras : {dmax_k:.2e}", "",
         "| Image | Vraie classe | Classe PC | Classe téléphone | Écart max logits |", "|---|---|---|---|---|"]
    for l in lignes:
        if "classe_telephone" in l: L.append(f"| {l['fichier']} | {l['classe_vraie']} | {l['classe_pc']} | {l['classe_telephone']} | {l['ecart_max_logits_vs_pc']:.2e} |")
        else: L.append(f"| {l['fichier']} | {l['classe_vraie']} | — | — | {l['statut']} |")
    L += ["", "Latence (100 mesures) :", "```", json.dumps(res["latence"], indent=1, ensure_ascii=False), "```"]
    (D / "resultat.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
