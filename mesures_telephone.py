#!/usr/bin/env python3
"""Mesures exploratoires sur le telephone : Galaxy A52 (avenant D23 : docs/avenant_S8_v3_telephone.md, par defaut)
puis Galaxy A35 (avenant D24 : docs/avenant_D24_telephone_A35.md, avec --out out/s9/telephone_a35 --appareil ... --avenant ...) ;
modele final S8 sur le A35 (avenant D26, avec --modele-final --format-app fp16 --out out/s9/telephone_final_a35).

Etapes :
  preparer (conteneur, TensorFlow) :
    - lot de parite : 50 images de VALIDATION, 10 par classe, graine 20261206 -> <out>/lot_parite.csv
      (id, path, classe, sha256 de l'image, sha256 du tenseur) et <out>/entrees/entree_XX.bin
      (float32 little-endian 1x224x224x3, pixels bruts [0, 255], contrat de android_contrat.json) ;
    - calibration INT8 : 240 images du TRAIN de la partition du modele (quantifier.py manifeste) -> <out>/calibration_int8.csv ;
    - modeles : FP32 = fichier .tflite existant (copie, SHA-256 verifie) ; FP16 et INT8 convertis depuis le .keras
      avec les reglages de quantifier.py -> <out>/modeles/modele_{fp32,fp16,int8}.tflite ;
    - references PC : logits LiteRT de chaque format sur les 50 tenseurs -> <out>/reference.json ;
    - script telephone : <out>/essai_telephone.sh (noms des tenseurs lus dans les modeles).
  comparer (numpy seul) : lit <out>/telephone/session_S/ et ecrit <out>/resultat.json et resultat.md.

Usage :
  docker exec pfa python mesures_telephone.py preparer
  (envoi et execution : voir lancer_telephone.sh)
  python mesures_telephone.py comparer
  python mesures_telephone.py comparer-app   (parite de l'application WheatScan : voir WheatScan/README.md)
"""
import argparse, csv, hashlib, json, random, re, shutil, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
GRAINE, PAR_CLASSE, FORMATS = 20261206, 10, ("fp32", "fp16", "int8")
TOL_PROBA = {"fp32": 1e-3, "fp16": 1e-3, "int8": 1e-2}
DOSSIER_TEL = "/data/local/tmp/pfa07_s9"


def sha(b): return hashlib.sha256(b).hexdigest()


def softmax(L):
    z = np.asarray(L, dtype=np.float64); z = z - z.max(-1, keepdims=True); e = np.exp(z); return e / e.sum(-1, keepdims=True)


def preparer(a):
    import tensorflow as tf
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import quantifier
    out = Path(a.out); (out / "entrees").mkdir(parents=True, exist_ok=True); (out / "modeles").mkdir(exist_ok=True)

    # 1. lot de parite
    par = defaultdict(list)
    with open(Path(a.splits) / "split_val.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f): par[r["classe"]].append(r)
    rng = random.Random(GRAINE)
    lot = [r for c in CLASSES for r in sorted(rng.sample(sorted(par[c], key=lambda r: r["id"]), PAR_CLASSE), key=lambda r: r["id"])]
    X, lignes = [], []
    for k, r in enumerate(lot):
        brut = (Path(a.root) / r["path"]).read_bytes()
        im = tf.io.decode_image(brut, channels=3, expand_animations=False)
        x = tf.cast(tf.image.resize(im, (a.img, a.img)), tf.float32).numpy()[None].astype("<f4")
        (out / "entrees" / f"entree_{k:02d}.bin").write_bytes(x.tobytes()); X.append(x)
        lignes.append({"n": f"{k:02d}", "id": r["id"], "path": r["path"], "classe": r["classe"],
                       "sha256_image": sha(brut), "sha256_tenseur": sha(x.tobytes())})
    with open(out / "lot_parite.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0])); w.writeheader(); w.writerows(lignes)

    # 2. calibration INT8 (train de la partition du modele)
    quantifier.manifeste(argparse.Namespace(root=a.root, splits=a.splits, seances=a.seances, out=str(out)))
    with open(out / "calibration_int8.csv", newline="", encoding="utf-8") as f:
        Xc = quantifier.charger(a.root, list(csv.DictReader(f)), a.img)

    # 3. modeles
    fp32 = Path(a.tflite).read_bytes()
    if a.sha_fp32 and sha(fp32) != a.sha_fp32:
        sys.exit(f"ERREUR : SHA-256 du FP32 {sha(fp32)} different de {a.sha_fp32}")
    fichiers = {"fp32": fp32}
    m = tf.keras.models.load_model(a.keras)
    for fmt in ("fp16", "int8"):
        conv = tf.lite.TFLiteConverter.from_keras_model(m)
        conv.optimizations = [tf.lite.Optimize.DEFAULT]
        if fmt == "fp16":
            conv.target_spec.supported_types = [tf.float16]
        else:
            conv.representative_dataset = lambda: ([x[None]] for x in Xc)
            conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        fichiers[fmt] = conv.convert()
    for fmt, b in fichiers.items(): (out / "modeles" / f"modele_{fmt}.tflite").write_bytes(b)

    # 4. references PC
    ref = {"modele_keras": a.keras, "graine_lot": GRAINE, "jeu": "validation (test interne non lu)",
           "tensorflow": tf.__version__, "formats": {}}
    Xv = np.concatenate(X)
    for fmt in FORMATS:
        p = out / "modeles" / f"modele_{fmt}.tflite"
        L, moteur = quantifier.executer(p, Xv)
        it = tf.lite.Interpreter(model_path=str(p), experimental_op_resolver_type=tf.lite.experimental.OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
        it.allocate_tensors()
        e, s = it.get_input_details()[0], it.get_output_details()[0]
        ref["formats"][fmt] = {"fichier": p.name, "sha256": sha(p.read_bytes()), "taille_octets": p.stat().st_size,
                               "moteur_pc": moteur, "entree": e["name"], "entree_type": np.dtype(e["dtype"]).name,
                               "sortie": s["name"], "sortie_type": np.dtype(s["dtype"]).name,
                               "logits_pc": [[round(float(v), 7) for v in l] for l in L]}
        print(fmt, p.stat().st_size, "octets", moteur, "| entree", e["name"], np.dtype(e["dtype"]).name,
              "| accuracy PC sur le lot", float(np.mean(L.argmax(1) == [CLASSES.index(r["classe"]) for r in lot])))
    ref["images"] = lignes
    (out / "reference.json").write_text(json.dumps(ref, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")

    # 5. script telephone
    noms = {fmt: ref["formats"][fmt]["entree"] for fmt in FORMATS}
    sh = ["#!/system/bin/sh",
          "# Mesures exploratoires A52 (avenant S8 v3). Execute SUR le telephone : sh essai_telephone.sh <session>",
          f"cd {DOSSIER_TEL} || exit 1", "S=$1; D=session_$S; mkdir -p $D", "B=./benchmark_model",
          "etat() { echo \"$1 $(date +%Y-%m-%dT%H:%M:%S) $(dumpsys battery | grep -E ' level:| temperature:' | tr -d ' ' | tr '\\n' ' ')"
          "avion=$(settings get global airplane_mode_on) $(dumpsys power | grep -m1 mWakefulness= | tr -d ' ')\" >> $D/etat.txt; }",
          "etat debut",
          "echo \"$(getprop ro.product.model) | Android $(getprop ro.build.version.release) | $(getprop ro.soc.model) | $(getprop ro.build.fingerprint)\" > $D/appareil.txt"]
    for fmt in FORMATS:
        nom = noms[fmt]; esc = nom.replace(":", "::")
        sh += [f"# --- {fmt}",
               f"X=true; $B --graph=modele_{fmt}.tflite --num_threads=4 --num_runs=1 --warmup_runs=0 > $D/essai_{fmt}.txt 2>&1 || X=false",
               f"echo \"{fmt} xnnpack=$X\" >> $D/delegue.txt",
               f"for i in $(seq -w 0 {len(lot) - 1}); do",
               f"  $B --graph=modele_{fmt}.tflite --use_xnnpack=$X --num_threads=4 --num_runs=1 --warmup_runs=1 "
               f"--input_layer='{nom}' --input_layer_shape=1,{a.img},{a.img},3 "
               f"--input_layer_value_files=\"{esc}:entrees/entree_$i.bin\" --output_filepath=$D/sortie_{fmt}_$i.bin > $D/log_{fmt}_$i.txt 2>&1 "
               f"|| echo \"{fmt} image $i : code $?\" >> $D/erreurs.txt",
               "done",
               "for t in 4 1; do",
               f"  $B --graph=modele_{fmt}.tflite --use_xnnpack=$X --num_threads=$t --num_runs=100 --warmup_runs=10 "
               f"--report_peak_memory_footprint=true > $D/latence_{fmt}_${{t}}t.txt 2>&1",
               "done",
               f"echo \"{fmt} fait\""]
    sh += ["etat fin", "echo \"session $S finie\""]
    (out / "essai_telephone.sh").write_text("\n".join(sh) + "\n", encoding="utf-8", newline="\n")
    print("pret :", out)


def latence(txt):
    if not txt.is_file(): return None
    s = txt.read_text(errors="replace"); r = {}
    m = re.findall(r"count=(\d+)[^\n]*?min=([\d.]+)[^\n]*?max=([\d.]+)[^\n]*?avg=([\d.]+)[^\n]*?std=([\d.]+)", s)
    if m:
        c, mn, mx, av, sd = m[-1]
        r.update({"mesures": int(c), "min_ms": float(mn) / 1000, "max_ms": float(mx) / 1000, "moyenne_ms": float(av) / 1000})
    for cle, motif in (("mediane_ms", r"median=([\d.]+)"), ("p95_ms", r"p95=([\d.]+)")):
        mm = re.findall(motif, s)
        if mm: r[cle] = float(mm[-1]) / 1000   # derniere ligne = les 100 mesures
    mm = re.search(r"[Pp]eak memory footprint \(MB\)[^\n]*?overall=([\d.]+)", s) or re.search(r"[Oo]verall peak memory[^\d]*([\d.]+)", s)
    if mm: r["memoire_pic_mo"] = float(mm.group(1))
    return r or {"brut": s[-400:]}


def etat(f):
    if not f.is_file(): return None
    r = {}
    for l in f.read_text(errors="replace").splitlines():
        p = l.split(); kv = dict(x.split("=", 1) if "=" in x else x.split(":", 1) for x in p[2:] if ("=" in x or ":" in x))
        r[p[0]] = {"heure": p[1], "niveau_batterie": kv.get("level"),
                   "temperature_batterie_C": int(kv["temperature"]) / 10 if kv.get("temperature", "").isdigit() else None,
                   "mode_avion": kv.get("avion"), "ecran": kv.get("mWakefulness")}
    return r


def comparer(a):
    out = Path(a.out); ref = json.loads((out / "reference.json").read_text(encoding="utf-8"))
    imgs = ref["images"]; y = [r["classe"] for r in imgs]
    sessions = sorted((out / "telephone").glob("session_*"), key=lambda p: p.name)
    res = {"avenant": a.avenant, "statut": "exploratoire (modele retenu par la campagne S8)" if a.modele_final else "exploratoire (modele de reference actuel, pas le modele final)",
           "modele_keras": ref["modele_keras"], "lot": f"{len(imgs)} images de validation, 10 par classe, graine {ref['graine_lot']}",
           "tolerances_proba": TOL_PROBA, "formats": {f: {k: ref["formats"][f][k] for k in ("sha256", "taille_octets", "moteur_pc")} for f in FORMATS},
           "sessions": {}}
    tel = {}
    for S in sessions:
        D = S; rs = {"appareil": (D / "appareil.txt").read_text(errors="replace").strip() if (D / "appareil.txt").is_file() else None,
                     "etat": etat(D / "etat.txt"), "delegue": (D / "delegue.txt").read_text().split("\n") if (D / "delegue.txt").is_file() else None,
                     "erreurs": (D / "erreurs.txt").read_text() if (D / "erreurs.txt").is_file() else None, "formats": {}}
        for fmt in FORMATS:
            Lpc = np.array(ref["formats"][fmt]["logits_pc"]); Ppc = softmax(Lpc)
            Lt = np.full_like(Lpc, np.nan)
            for i in range(len(imgs)):
                f = D / f"sortie_{fmt}_{i:02d}.bin"
                if f.is_file() and f.stat().st_size == 4 * len(CLASSES): Lt[i] = np.fromfile(f, dtype="<f4")
            ok = ~np.isnan(Lt).any(1); Pt = softmax(np.nan_to_num(Lt))
            tel.setdefault(fmt, {})[S.name] = (Lt, ok)
            dp = np.abs(Pt - Ppc).max(1); acc = Pt.argmax(1) == Ppc.argmax(1)
            par = {}
            for c in CLASSES:
                k = np.array([v == c for v in y]) & ok
                par[c] = {"images": int(k.sum()), "classes_identiques": int(acc[k].sum()), "ecart_proba_max": float(dp[k].max()) if k.any() else None,
                          "justes_telephone": int((Pt.argmax(1)[k] == CLASSES.index(c)).sum())}
            rs["formats"][fmt] = {"images_lues": int(ok.sum()), "classes_identiques_pc": f"{int(acc[ok].sum())}/{int(ok.sum())}",
                                  "ecart_proba_max": float(dp[ok].max()) if ok.any() else None,
                                  "ecart_logits_max": float(np.abs(Lt[ok] - Lpc[ok]).max()) if ok.any() else None,
                                  "parite_ok": bool(ok.all() and acc.all() and dp.max() <= TOL_PROBA[fmt]),
                                  "par_classe": par,
                                  "latence": {"4_threads": latence(D / f"latence_{fmt}_4t.txt"), "1_thread": latence(D / f"latence_{fmt}_1t.txt")}}
        res["sessions"][S.name] = rs
    # stabilite entre sessions et ecart des formats sur le telephone
    stab, ecart_fmt = {}, {}
    for fmt, d in tel.items():
        L = [v[0] for v in d.values()]
        stab[fmt] = float(max(np.nanmax(np.abs(l - L[0])) for l in L)) if L else None
    if tel:
        s0 = sorted(tel["fp32"])[0]; P32 = softmax(np.nan_to_num(tel["fp32"][s0][0]))
        for fmt in ("fp16", "int8"):
            P = softmax(np.nan_to_num(tel[fmt][s0][0]))
            ecart_fmt[fmt] = {"concordance_classes_vs_fp32": float((P.argmax(1) == P32.argmax(1)).mean()),
                              "ecart_proba_max_vs_fp32": float(np.abs(P - P32).max()),
                              "justes": int((P.argmax(1) == [CLASSES.index(c) for c in y]).sum())}
        ecart_fmt["fp32"] = {"justes": int((P32.argmax(1) == [CLASSES.index(c) for c in y]).sum())}
    res["ecart_logits_max_entre_sessions"] = stab; res["formats_sur_telephone"] = ecart_fmt
    (out / "resultat.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")

    lib = "avenant au protocole S8 v3" if a.avenant == "docs/avenant_S8_v3_telephone.md" else f"avenant `{a.avenant}`"
    L = [f"# Mesures exploratoires sur le {a.appareil} ({lib})", "",
         f"Modèle : E1 MobileNetV3 dégelé, graine 42 ({'**modèle retenu par la campagne S8**, partition D22' if a.modele_final else 'référence actuelle, **pas le modèle final**'}). Lot : {res['lot']}. "
         "Tenseurs d'entrée préparés sur le PC : la parité porte sur le moteur, pas sur le prétraitement.", ""]
    s1 = next(iter(res["sessions"].values()), None)
    if s1: L += [f"Appareil : {s1['appareil']}", ""]
    L += ["## Parité téléphone / PC (même fichier .tflite)", "",
          "| Session | Format | Délégué | Images | Classes identiques | Écart proba max | Tolérance | Parité |", "|---|---|---|---|---|---|---|---|"]
    for sn, rs in res["sessions"].items():
        dl = {l.split()[0]: l.split()[1] for l in (rs["delegue"] or []) if l.strip()}
        for fmt, r in rs["formats"].items():
            L.append(f"| {sn[-1]} | {fmt.upper()} | {'XNNPACK' if dl.get(fmt) == 'xnnpack=true' else 'noyaux LiteRT'} | {r['images_lues']} | "
                     f"{r['classes_identiques_pc']} | {r['ecart_proba_max']:.2e} | {TOL_PROBA[fmt]:.0e} | {'oui' if r['parite_ok'] else '**non**'} |")
    L += ["", "Écart maximal des logits entre les 3 sessions : " + ", ".join(f"{k.upper()} {v:.1e}" for k, v in stab.items()), "",
          "## Parité par classe (session 1)", "", "| Classe | " + " | ".join(f"{f.upper()} : identiques / écart proba" for f in FORMATS) + " |",
          "|---|" + "---|" * len(FORMATS)]
    if s1:
        for c in CLASSES:
            L.append(f"| {c} | " + " | ".join(f"{s1['formats'][f]['par_classe'][c]['classes_identiques']}/{s1['formats'][f]['par_classe'][c]['images']} · "
                                              f"{s1['formats'][f]['par_classe'][c]['ecart_proba_max']:.1e}" for f in FORMATS) + " |")
    L += ["", "## Formats sur le téléphone (descriptif, 50 images)", "", "| Format | Taille (Mo) | Justes / 50 | Classes identiques à FP32 | Écart proba max à FP32 |", "|---|---|---|---|---|"]
    for fmt in FORMATS:
        e = ecart_fmt.get(fmt, {})
        L.append(f"| {fmt.upper()} | {res['formats'][fmt]['taille_octets'] / 1e6:.2f} | {e.get('justes', '—')} | "
                 f"{'—' if fmt == 'fp32' else format(e['concordance_classes_vs_fp32'], '.0%')} | {'—' if fmt == 'fp32' else format(e['ecart_proba_max_vs_fp32'], '.3f')} |")
    L += ["", "## Latence du moteur (benchmark_model, 10 échauffements + 100 mesures)", "",
          "| Session | Format | Threads | Médiane (ms) | P95 (ms) | Mémoire max (Mo) |", "|---|---|---|---|---|---|"]
    for sn, rs in res["sessions"].items():
        for fmt, r in rs["formats"].items():
            for t, k in (("4", "4_threads"), ("1", "1_thread")):
                v = r["latence"][k] or {}
                L.append(f"| {sn[-1]} | {fmt.upper()} | {t} | {v.get('mediane_ms', float('nan')):.2f} | {v.get('p95_ms', float('nan')):.2f} | {v.get('memoire_pic_mo', float('nan')):.1f} |")
    L += ["", "## Conditions", "", "| Session | Début | Fin |", "|---|---|---|"]
    for sn, rs in res["sessions"].items():
        f = lambda e: f"{e['heure'][11:16]} · batterie {e['niveau_batterie']} % · {e['temperature_batterie_C']} °C · avion {e['mode_avion']} · écran {e['ecran']}" if e else "—"
        L.append(f"| {sn[-1]} | {f((rs['etat'] or {}).get('debut'))} | {f((rs['etat'] or {}).get('fin'))} |")
    (out / "resultat.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


def comparer_app(a):
    """Parite de bout en bout de l'application WheatScan (test instrumente PariteTest) : tenseur, probabilites, classes."""
    out = Path(a.out); ref = json.loads((out / "reference.json").read_text(encoding="utf-8")); A = out / "app" / "parite"
    imgs = ref["images"]; Lpc = np.array(ref["formats"][a.format_app]["logits_pc"])
    lignes, stable = [], True
    for i, r in enumerate(imgs):
        n = r["n"]
        ta = np.fromfile(A / f"tenseur_{n}.bin", dtype="<f4"); tp = np.fromfile(out / "entrees" / f"entree_{n}.bin", dtype="<f4")
        la = np.fromfile(A / f"logits_{n}.bin", dtype="<f4")
        for k in (2, 3):
            f = A / f"logits_{n}_p{k}.bin"
            stable &= f.is_file() and np.array_equal(np.fromfile(f, dtype="<f4"), la)
        pa, pp = softmax(la), softmax(Lpc[i])
        lignes.append({"n": n, "id": r["id"], "classe": r["classe"], "ecart_tenseur_max": float(np.abs(ta - tp).max()),
                       "pixels_differents": int((ta != tp).sum()), "ecart_proba_max": float(np.abs(pa - pp).max()),
                       "classe_app": CLASSES[int(pa.argmax())], "classe_pc": CLASSES[int(pp.argmax())]})
    with open(A / "chaine.csv", newline="", encoding="utf-8") as f:
        ch = list(csv.DictReader(f))
    def stats(col, passages):
        v = np.array([float(c[col]) for c in ch if int(c["passage"]) in passages])
        return {"mediane_ms": float(np.median(v)), "p95_ms": float(np.percentile(v, 95)), "n": int(v.size)}
    tens = max(l["ecart_tenseur_max"] for l in lignes); prob = max(l["ecart_proba_max"] for l in lignes)
    acc = sum(l["classe_app"] == l["classe_pc"] for l in lignes)
    res = {"avenant": a.avenant, "statut": f"exploratoire (modele retenu par la campagne S8, {a.format_app.upper()})" if a.modele_final else "exploratoire (modele de reference actuel E1 FP32)",
           "appareil": (A / "appareil.txt").read_text(encoding="utf-8").strip(),
           "tolerances": {"tenseur_niveaux": 2, "proba": TOL_PROBA["fp32"], "classes": "100 %"},
           "ecart_tenseur_max": tens, "ecart_proba_max": prob, "classes_identiques": f"{acc}/{len(lignes)}",
           "sorties_identiques_sur_3_passages": bool(stable),
           "parite_ok": bool(tens <= 2 and prob <= TOL_PROBA["fp32"] and acc == len(lignes)),
           "chaine_passages_2_3": {k: stats(c, (2, 3)) for k, c in (("totale", "total_ms"), ("pretraitement", "pretraitement_ms"), ("inference", "inference_ms"))},
           "par_classe": {c: {"images": sum(l["classe"] == c for l in lignes),
                              "classes_identiques": sum(l["classe"] == c and l["classe_app"] == l["classe_pc"] for l in lignes),
                              "ecart_tenseur_max": max(l["ecart_tenseur_max"] for l in lignes if l["classe"] == c),
                              "ecart_proba_max": max(l["ecart_proba_max"] for l in lignes if l["classe"] == c)} for c in CLASSES},
           "images": lignes}
    (out / "resultat_app.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    ch23 = res["chaine_passages_2_3"]
    L = [f"# Parité de bout en bout de l'application WheatScan sur le {a.appareil.replace('Samsung ', '')}", "",
         f"{res['appareil']}. Lot : les 50 images de validation de `lot_parite.csv`, passées par le **vrai pipeline Kotlin** "
         f"de l'application (décodage PNG, orientation EXIF, redimensionnement bilinéaire, inférence LiteRT {a.format_app.upper()}, 4 threads), "
         "comparé à TensorFlow sur le PC (`entrees/entree_NN.bin`, `reference.json`).", "",
         "| Critère (§ 9 v2) | Mesure | Tolérance | Respecté |", "|---|---|---|---|",
         f"| Tenseur d'entrée, écart max | {tens:.2e} niveau sur 255 | ≤ 2 niveaux | {'oui' if tens <= 2 else '**non**'} |",
         f"| Probabilités, écart max | {prob:.2e} | ≤ 1e-3 | {'oui' if prob <= 1e-3 else '**non**'} |",
         f"| Classes prédites | {acc}/{len(lignes)} | 100 % | {'oui' if acc == len(lignes) else '**non**'} |",
         f"| Sorties identiques sur 3 passages | {'oui' if stable else 'non'} | — | — |", "",
         "| Classe | Images | Classes identiques | Écart tenseur max | Écart proba max |", "|---|---|---|---|---|"]
    for c, v in res["par_classe"].items():
        L.append(f"| {c} | {v['images']} | {v['classes_identiques']} | {v['ecart_tenseur_max']:.1e} | {v['ecart_proba_max']:.1e} |")
    L += ["", "**Chaîne complète dans l'application** (fichier PNG → logits ; passages 2 et 3, 100 mesures) :", "",
          "| Étape | Médiane (ms) | P95 (ms) |", "|---|---|---|"]
    for k, nom in (("totale", "Totale"), ("pretraitement", "Décodage + EXIF + redimensionnement"), ("inference", "Inférence")):
        L.append(f"| {nom} | {ch23[k]['mediane_ms']:.1f} | {ch23[k]['p95_ms']:.1f} |")
    L += ["", "L'affichage (Compose) n'est pas inclus dans ces durées. Les photos de l'appareil photo (JPEG) ne sont pas "
          "comparables au PC : leur décodeur JPEG diffère ; la parité mesurée ici est celle des PNG de validation."]
    (out / "resultat_app.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("preparer", "comparer", "comparer-app"))
    ap.add_argument("--keras", default="out/s5s6/e1_mobilenetv3/seed_42/degel/modele.keras")
    ap.add_argument("--tflite", default="out/s5s6/e1_mobilenetv3/seed_42/degel/modele_float32.tflite")
    ap.add_argument("--sha-fp32", default="cfe6d4f82ffd691575040d71a94fbebc07429a16c4bf1035bcee197f772213b8")
    ap.add_argument("--root", default="data/long2023"); ap.add_argument("--splits", default="out/long2023_seances60")
    ap.add_argument("--seances", default="out/r4/seances_long2023.csv"); ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--out", default="out/s9/telephone")
    ap.add_argument("--appareil", default="Samsung Galaxy A52", help="nom du telephone dans les titres des resultats")
    ap.add_argument("--avenant", default="docs/avenant_S8_v3_telephone.md", help="avenant qui encadre la mesure")
    ap.add_argument("--modele-final", action="store_true", help="libelles : modele retenu par la campagne S8 (D26)")
    ap.add_argument("--format-app", default="fp32", choices=("fp32", "fp16"), help="format embarque par l'application (comparer-app)")
    a = ap.parse_args()
    {"preparer": preparer, "comparer": comparer, "comparer-app": comparer_app}[a.etape](a)


if __name__ == "__main__":
    main()
