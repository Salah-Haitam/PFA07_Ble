#!/usr/bin/env python3
"""S10 : evaluation externe UNIQUE sur Getachew (protocole S8 v2, § 10 ; v3, § 10 ; fiche de gel S10).

Modele retenu (decision S8) : reference E1 degelee, 5 graines, format FP16 (quantification S8), temperature T et seuil
d'abstention t geles (out/s9/h5/calibration_gelee.json), appliques sans reajustement.

Pretraitement fixe dans la fiche de gel, avant tout calcul : decodage JPEG par TensorFlow (meme decodeur que la
validation), orientation EXIF appliquee (tags 3, 6, 8 ; les tags miroirs sont refuses), redimensionnement bilineaire
en 224 x 224 sans recadrage (comme la validation), aucune autre correction (R7).

Evaluation stricte (D05) : modele a 5 sorties ; une prediction brune ou oidium compte comme erreur. Rapporte, par
graine puis en moyenne : exactitude, rappel / precision / F1 des 3 classes communes, macro-F1 sur ces 3 classes, part
des predictions hors des 3 classes, matrice 3 x 5, couverture et risque avec abstention ; sur toutes les images, sans
les images deja vues, et par strate (J / A / I) ; IC 95 % par bootstrap sur les groupes du manifeste.
Robustesse H2 (protocole v2, § 6 : « la meme grille [...] puis a Getachew en S10 ») : les 14 perturbations de
h2_robustesse.py (fonction perturber, inchangee), appliquees apres l'orientation EXIF, sur le meme modele FP16 ;
exactitude, macro-F1 sur les classes presentes et rappels des 3 classes ; statut tolere / sensible avec les seuils
fixes d'avance (baisse de macro-F1 <= 0,05, aucune baisse de rappel > 0,10).

Gardes (mode reel) : variable ACCORD_S10=oui ; empreintes SHA-256 de tous les fichiers geles egales a celles de
out/getachew/gel_s10.json ; refus si le dossier de sortie contient deja des resultats (une seule execution).

Usage :
  ACCORD_S10=oui python evaluer_getachew.py            evaluation unique (apres accord sur la fiche S10)
  python evaluer_getachew.py --test-synthetique DIR     test du script sur des images et des modeles synthetiques
"""
import argparse, csv, glob, hashlib, json, os, re, sys
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
COMMUNES = ["healthy", "septoria", "yellow_rust"]
DICO = {"Healthy": "healthy", "septoria": "septoria", "stripe_rust": "yellow_rust"}   # dossier Getachew -> classe
ROT = {1: 0, 3: 2, 6: 3, 8: 1}   # tag EXIF Orientation -> nombre de quarts de tour (np.rot90, sens antihoraire)
STRATES = ["J", "A", "I"]


def sha(p):
    """SHA-256 ; fins de ligne ramenees a LF pour les fichiers texte (comme verifier_gel.py), octets bruts sinon."""
    b = Path(p).read_bytes()
    if Path(p).suffix.lower() in (".csv", ".json", ".py", ".md", ".txt"): b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def lire_csv(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))


def orientation(p):
    from PIL import Image
    o = Image.open(p).getexif().get(274, 1) or 1
    if o not in ROT: raise ValueError(f"{p} : orientation EXIF {o} (miroir) non prevue par la fiche de gel")
    return o


def brute(chemin):
    """Image decodee par TensorFlow (uint8, H x W x 3), orientation EXIF appliquee."""
    import tensorflow as tf
    x = tf.io.decode_image(tf.io.read_file(str(chemin)), channels=3, expand_animations=False).numpy()
    return np.ascontiguousarray(np.rot90(x, k=ROT[orientation(chemin)]))


def pretraiter(chemins, img):
    """Image intacte (float32) et les 14 perturbations H2, une image a la fois (les originaux 6000 x 4000 ne tiennent
    pas tous en memoire). perturber(b, None) est exactement tf.image.resize bilineaire, comme la validation."""
    import h2_robustesse as H2
    n = len(chemins); X = np.empty((n, img, img, 3), np.float32)
    XP = {nom: np.empty((n, img, img, 3), np.float32 if c[0] == "recadrage" else np.uint8) for nom, c in H2.CONDITIONS if c}
    for i, ch in enumerate(chemins):
        b = brute(ch); X[i] = H2.perturber(b, None, i, img)
        for nom, c in H2.CONDITIONS:
            if not c: continue
            v = H2.perturber(b, c, i, img)
            if XP[nom].dtype == np.uint8: assert (v == np.round(v)).all() and v.min() >= 0 and v.max() <= 255
            XP[nom][i] = v
    return X, XP, Path(H2.__file__).resolve()


def executer(chemin, X):
    import tensorflow as tf
    it = tf.lite.Interpreter(model_path=str(chemin), num_threads=4); it.allocate_tensors()
    e, s = it.get_input_details()[0], it.get_output_details()[0]
    out = []
    for x in X:
        it.set_tensor(e["index"], x[None].astype(e["dtype"])); it.invoke(); out.append(it.get_tensor(s["index"])[0].astype(np.float64))
    return np.array(out)


def softmax(L, T=1.0):
    z = L / T; z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)


def mesures(y, p, acc):
    """y, p : indices dans CLASSES (y toujours dans COMMUNES) ; acc : booleens (image acceptee par l'abstention)."""
    n = len(y); r = {"n": int(n)}
    if n == 0: return r
    r["exactitude"] = float((p == y).mean())
    r["hors_classes_communes"] = float(np.isin(p, [IDX["brown_rust"], IDX["powdery_mildew"]]).mean())
    f1 = []
    for c in COMMUNES:
        k = IDX[c]; tp = int(((y == k) & (p == k)).sum()); nv = int((y == k).sum()); npred = int((p == k).sum())
        d = {"n": nv, "rappel": tp / nv if nv else None, "precision": tp / npred if npred else None}
        d["f1"] = (2 * tp / (nv + npred)) if (nv + npred) else None
        r[c] = d
        if nv: f1.append(d["f1"])
    r["macro_f1_classes_presentes"] = float(np.mean(f1)) if f1 else None
    r["confusion"] = {c: {q: int(((y == IDX[c]) & (p == IDX[q])).sum()) for q in CLASSES} for c in COMMUNES if (y == IDX[c]).any()}
    na = int(acc.sum())
    r["abstention"] = {"acceptees": na, "couverture": na / n,
                       "risque": float((p[acc] != y[acc]).mean()) if na else None}
    return r


def bootstrap(groupes, y, P, masque, n_boot, graine):
    """IC 95 % (percentiles) de la moyenne sur les graines de l'exactitude et du macro-F1, en tirant les groupes."""
    idx = np.where(masque)[0]
    if len(idx) == 0: return None
    g = np.array([groupes[i] for i in idx]); ug = np.unique(g); membres = {u: idx[g == u] for u in ug}
    rng = np.random.default_rng(graine); ex, mf = [], []
    for _ in range(n_boot):
        tire = np.concatenate([membres[u] for u in rng.choice(ug, len(ug), replace=True)])
        m = [mesures(y[tire], p[tire], np.ones(len(tire), bool)) for p in P]
        ex.append(np.mean([v["exactitude"] for v in m]))
        mf.append(np.mean([v["macro_f1_classes_presentes"] for v in m if v["macro_f1_classes_presentes"] is not None]))
    q = lambda a: [round(float(np.percentile(a, 2.5)), 4), round(float(np.percentile(a, 97.5)), 4)]
    return {"exactitude": q(ex), "macro_f1_classes_presentes": q(mf), "n_boot": n_boot, "unite": "groupe du manifeste"}


def verifier_gel(gel, base):
    ecarts = []
    for rel, attendu in gel["empreintes"].items():
        p = base / rel
        if not p.exists(): ecarts.append(f"absent : {rel}")
        elif sha(p) != attendu: ecarts.append(f"empreinte differente : {rel}")
    return ecarts


def evaluer(a):
    base = Path(a.base); gel = json.loads((base / a.gel).read_text(encoding="utf-8"))
    out = base / gel["sortie"]
    if not a.synthetique and os.environ.get("ACCORD_S10") != "oui":
        sys.exit("refus : ACCORD_S10=oui absent (l'evaluation unique exige l'accord de l'encadrant sur la fiche S10)")
    if (out / "resultats.json").exists():
        sys.exit(f"refus : {out / 'resultats.json'} existe deja (une seule execution)")
    ecarts = verifier_gel(gel, base)
    if ecarts: sys.exit("refus : fichiers geles modifies :\n  " + "\n  ".join(ecarts))

    man = lire_csv(base / gel["manifeste"])
    codes = {r["id"]: r["code"] for r in lire_csv(base / gel["strate"])}
    vues = {r["id"] for r in lire_csv(base / gel["vues"])}
    cal = json.loads((base / gel["calibration"]).read_text(encoding="utf-8"))
    assert len(man) == gel["n_images"] and set(codes) == {r["id"] for r in man} and vues <= set(codes)
    for r in man: assert DICO[r["path"].split("/")[0]] == r["classe_harmonisee"], r["id"]

    y = np.array([IDX[r["classe_harmonisee"]] for r in man]); groupes = [r["groupe"] for r in man]
    strate = np.array([codes[r["id"]] for r in man]); vue = np.array([r["id"] in vues for r in man])
    X, XP, fichier_h2 = pretraiter([base / gel["racine_images"] / r["path"] for r in man], gel["taille_entree"])
    if "h2_robustesse.py" in gel["empreintes"]:
        assert fichier_h2 == (base / "h2_robustesse.py").resolve(), "h2_robustesse.py importe n'est pas le fichier gele"
    out.mkdir(parents=True, exist_ok=True)

    sous = {"toutes": np.ones(len(man), bool), "sans_images_vues": ~vue}
    sous.update({f"strate_{s}": strate == s for s in STRATES})
    sous.update({f"strate_{s}_sans_images_vues": (strate == s) & ~vue for s in STRATES})
    res = {"fiche_de_gel": gel["fiche"], "evaluation": "stricte a 5 sorties (D05)", "n_images": len(man),
           "n_images_vues": int(vue.sum()), "effectifs_strate": {s: int((strate == s).sum()) for s in STRATES},
           "par_graine": {}, "moyenne": {}, "ic95": {}}
    P_toutes = []
    for g, rel in sorted(gel["modeles"].items()):
        T, t = cal[g]["temperature"], cal[g]["seuil_abstention"]
        L = executer(base / rel, X); P = softmax(L, T); p = P.argmax(1); conf = P.max(1); acc = conf >= t
        P_toutes.append(p)
        with open(out / f"predictions_seed_{g}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "path", "classe", "strate", "deja_vue", "prediction", "proba_max_calibree", "acceptee"] + [f"p_{c}" for c in CLASSES])
            for i, r in enumerate(man):
                w.writerow([r["id"], r["path"], r["classe_harmonisee"], strate[i], int(vue[i]), CLASSES[p[i]], f"{conf[i]:.6f}",
                            int(acc[i])] + [f"{v:.6f}" for v in P[i]])
        res["par_graine"][g] = {"modele": rel, "temperature": T, "seuil_abstention": t,
                                **{k: mesures(y[m], p[m], acc[m]) for k, m in sous.items()}}
    G = list(res["par_graine"].values())
    for k in sous:
        def moy(f):
            v = [f(r[k]) for r in G]; v = [x for x in v if x is not None]
            return [round(float(np.mean(v)), 4), round(float(np.std(v)), 4)] if v else None
        m = {"n": G[0][k]["n"]}
        if m["n"]:
            m.update({x: moy(lambda r, x=x: r[x]) for x in ("exactitude", "macro_f1_classes_presentes", "hors_classes_communes")})
            m.update({c: {x: moy(lambda r, c=c, x=x: r[c][x]) for x in ("rappel", "precision", "f1")} for c in COMMUNES})
            m["couverture"] = moy(lambda r: r["abstention"]["couverture"]); m["risque"] = moy(lambda r: r["abstention"]["risque"])
        res["moyenne"][k] = m
    # H2 : memes modeles, argmax (la temperature ne change pas la classe predite)
    tout = np.ones(len(man), bool); h2 = {}
    for g, rel in sorted(gel["modeles"].items()):
        h2[g] = {}
        for nom, Xc in [("intacte", X)] + list(XP.items()):
            p = executer(base / rel, Xc).argmax(1); m = mesures(y, p, tout)
            h2[g][nom] = {"exactitude": m["exactitude"], "macro_f1": m["macro_f1_classes_presentes"],
                          "rappels": {c: m[c]["rappel"] for c in COMMUNES}}
    synth = {}
    for nom in h2[next(iter(h2))]:
        synth[nom] = {x: float(np.mean([h2[g][nom][x] for g in h2])) for x in ("exactitude", "macro_f1")}
        synth[nom]["rappels"] = {c: float(np.mean([h2[g][nom]["rappels"][c] for g in h2])) for c in COMMUNES}
    ref = synth["intacte"]
    for nom, s_ in synth.items():
        s_["baisse_macro_f1"] = ref["macro_f1"] - s_["macro_f1"]
        s_["baisses_rappel"] = {c: ref["rappels"][c] - s_["rappels"][c] for c in COMMUNES}
        s_["statut"] = "reference" if nom == "intacte" else ("toleree" if s_["baisse_macro_f1"] <= 0.05 + 1e-12 and
                                                            max(s_["baisses_rappel"].values()) <= 0.10 + 1e-12 else "sensible")
    res["h2"] = {"par_graine": h2, "synthese": synth, "seuils": {"baisse_macro_f1": 0.05, "baisse_rappel": 0.10}}
    for k in ("toutes", "sans_images_vues"):
        res["ic95"][k] = bootstrap(groupes, y, P_toutes, sous[k], gel["bootstrap"]["n"], gel["bootstrap"]["graine"])
    (out / "resultats.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "resultats.md").write_text(rapport(res), encoding="utf-8")
    print(rapport(res))
    return res


def rapport(res):
    f = lambda v: "—" if v is None else f"{v[0]:.3f} ± {v[1]:.3f}"
    L = ["# Getachew : evaluation externe unique (S10)", "",
         f"{res['n_images']} images, dont {res['n_images_vues']} deja vues ; evaluation {res['evaluation']}. "
         f"Moyenne ± ecart-type sur les {len(res['par_graine'])} graines.", "",
         "| Sous-ensemble | n | exactitude | macro-F1 (classes presentes) | hors classes communes | rappel saine | rappel septoriose | rappel rouille jaune | couverture | risque |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k, m in res["moyenne"].items():
        if not m["n"]: L.append(f"| {k} | 0 | | | | | | | | |"); continue
        L.append(f"| {k} | {m['n']} | {f(m['exactitude'])} | {f(m['macro_f1_classes_presentes'])} | {f(m['hors_classes_communes'])} | "
                 + " | ".join(f(m[c]["rappel"]) for c in COMMUNES) + f" | {f(m['couverture'])} | {f(m['risque'])} |")
    L += ["", "IC 95 % (bootstrap sur les groupes, moyenne des graines) :", ""]
    for k, v in res["ic95"].items():
        if v: L.append(f"- {k} : exactitude {v['exactitude']}, macro-F1 {v['macro_f1_classes_presentes']}")
    L += ["", "Matrices de confusion (toutes les images, lignes = classe vraie, colonnes = prediction) :", ""]
    for g, r in res["par_graine"].items():
        L += [f"Graine {g}", "", "| vraie \\ predite | " + " | ".join(CLASSES) + " |", "|---" * (len(CLASSES) + 1) + "|"]
        for c, ligne in r["toutes"]["confusion"].items(): L.append(f"| {c} | " + " | ".join(str(ligne[q]) for q in CLASSES) + " |")
        L.append("")
    if "h2" in res:
        L += [f"Robustesse H2 ({res['n_images']} images, moyenne des graines ; macro-F1 sur les classes presentes) :", "",
              "| Condition | exactitude | macro-F1 | baisse | plus forte baisse de rappel | statut |", "|---|---|---|---|---|---|"]
        for nom, s_ in res["h2"]["synthese"].items():
            pire = max(s_["baisses_rappel"].items(), key=lambda kv: kv[1])
            L.append(f"| {nom} | {s_['exactitude']:.3f} | {s_['macro_f1']:.3f} | {s_['baisse_macro_f1']:+.3f} | {pire[1]:+.3f} ({pire[0]}) | {s_['statut']} |")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- test synthetique (aucune image de Getachew)
def test_synthetique(d):
    import tensorflow as tf
    from PIL import Image
    d = Path(d); (d / "img").mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    # 1. orientation : une image asymetrique avec le tag 6 doit donner le meme tableau que PIL.exif_transpose
    from PIL import ImageOps
    a = np.zeros((40, 60, 3), np.uint8); a[:10, :20] = 255
    for o in (3, 6, 8):
        ex = Image.Exif(); ex[274] = o; p = d / f"o{o}.jpg"; Image.fromarray(a).save(p, exif=ex, quality=100)
        brut = np.asarray(Image.open(p).convert("RGB")); ref = np.asarray(ImageOps.exif_transpose(Image.open(p)).convert("RGB"))
        assert np.array_equal(np.rot90(brut, k=ROT[orientation(p)]), ref), f"orientation {o}"   # meme pixels : egalite exacte
        x = np.rot90(tf.io.decode_image(tf.io.read_file(str(p)), channels=3).numpy(), k=ROT[orientation(p)])
        assert x.shape == ref.shape and np.abs(x.astype(int) - ref.astype(int)).mean() < 3, f"decodage TF {o}"
    # 2. donnees : 36 images, 3 dossiers, quelques tags EXIF, groupes, strates, images vues
    man, codes = [], []
    for i in range(36):
        dossier = list(DICO)[i % 3]; (d / "img" / dossier).mkdir(exist_ok=True)
        rel = f"{dossier}/s{i}.jpg"; ex = Image.Exif(); ex[274] = [1, 6, 8, 3][i % 4]
        Image.fromarray(rng.integers(0, 255, (300, 450, 3), dtype=np.uint8)).save(d / "img" / rel, exif=ex)
        man.append({"id": f"img{i:06d}", "path": rel, "classe_source": dossier, "classe_harmonisee": DICO[dossier],
                    "groupe": f"g{i // 2:06d}", "sha256": sha(d / "img" / rel)})
        codes.append({"id": f"img{i:06d}", "code": STRATES[i % 3]})
    def ecrire(p, lignes):
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(lignes[0]), lineterminator="\n"); w.writeheader(); w.writerows(lignes)
    ecrire(d / "manifeste.csv", man); ecrire(d / "codes.csv", codes)
    ecrire(d / "vues.csv", [{"id": "img000000", "motif": "test"}, {"id": "img000005", "motif": "test"}])
    # 3. deux modeles minuscules a 5 sorties, convertis en FP16 comme le modele retenu
    modeles, cal = {}, {}
    for g in ("1", "2"):
        tf.keras.utils.set_random_seed(int(g))
        m = tf.keras.Sequential([tf.keras.Input((224, 224, 3)), tf.keras.layers.Rescaling(1 / 255.),
                                 tf.keras.layers.Conv2D(4, 3, strides=4), tf.keras.layers.GlobalAveragePooling2D(), tf.keras.layers.Dense(5)])
        c = tf.lite.TFLiteConverter.from_keras_model(m); c.optimizations = [tf.lite.Optimize.DEFAULT]; c.target_spec.supported_types = [tf.float16]
        (d / f"seed_{g}").mkdir(exist_ok=True); (d / f"seed_{g}" / "modele_fp16.tflite").write_bytes(c.convert())
        modeles[g] = f"seed_{g}/modele_fp16.tflite"; cal[g] = {"temperature": 1.5, "seuil_abstention": 0.21}
    (d / "cal.json").write_text(json.dumps(cal), encoding="utf-8")
    fich = ["manifeste.csv", "codes.csv", "vues.csv", "cal.json", *modeles.values()]
    gel = {"fiche": "test", "manifeste": "manifeste.csv", "strate": "codes.csv", "vues": "vues.csv", "calibration": "cal.json",
           "racine_images": "img", "taille_entree": 224, "n_images": 36, "modeles": modeles, "sortie": "sortie",
           "bootstrap": {"n": 50, "graine": 1}, "empreintes": {f: sha(d / f) for f in fich}}
    (d / "gel.json").write_text(json.dumps(gel, indent=1), encoding="utf-8")
    ns = argparse.Namespace(base=str(d), gel="gel.json", synthetique=True)
    # 3 bis. pretraitement H2 : l'image intacte est le redimensionnement de l'image orientee ; chaque perturbation la modifie
    ch = [d / "img" / man[i]["path"] for i in (1, 2)]
    X, XP, _ = pretraiter(ch, 224)
    for j, c in enumerate(ch):
        assert np.array_equal(X[j], tf.image.resize(brute(c), (224, 224)).numpy().astype(np.float32))
    assert len(XP) == 14 and all(np.abs(v.astype(np.float32) - X).mean() > 0.1 for v in XP.values()), "perturbation sans effet"
    # 4. garde d'accord (mode reel sans ACCORD_S10) -> refus
    os.environ.pop("ACCORD_S10", None)
    try: evaluer(argparse.Namespace(base=str(d), gel="gel.json", synthetique=False)); raise AssertionError("garde accord")
    except SystemExit as e: assert "ACCORD_S10" in str(e)
    # 5. garde d'empreinte : un fichier gele modifie -> refus
    orig = (d / "vues.csv").read_bytes(); (d / "vues.csv").write_bytes(orig + b"img000001,ajout\n")
    try: evaluer(ns); raise AssertionError("garde empreinte")
    except SystemExit as e: assert "vues.csv" in str(e)
    (d / "vues.csv").write_bytes(orig)
    # 6. execution, puis verification independante des mesures a partir des predictions ecrites
    res = evaluer(ns)
    for g in modeles:
        pr = lire_csv(d / "sortie" / f"predictions_seed_{g}.csv"); assert len(pr) == 36
        yy = np.array([IDX[r["classe"]] for r in pr]); pp = np.array([IDX[r["prediction"]] for r in pr])
        assert abs(res["par_graine"][g]["toutes"]["exactitude"] - (yy == pp).mean()) < 1e-12
        s = [r for r in pr if r["deja_vue"] == "0"]; assert res["par_graine"][g]["sans_images_vues"]["n"] == len(s) == 34
        conf = res["par_graine"][g]["toutes"]["confusion"]; assert sum(sum(v.values()) for v in conf.values()) == 36
        acc = np.array([r["acceptee"] == "1" for r in pr]); pm = np.array([float(r["proba_max_calibree"]) for r in pr])
        assert ((pm >= 0.21) == acc).all()
        hors = np.isin(pp, [0, 2]).mean(); assert abs(res["par_graine"][g]["toutes"]["hors_classes_communes"] - hors) < 1e-12
    assert sum(res["effectifs_strate"].values()) == 36
    h = res["h2"]["synthese"]; assert len(h) == 15 and h["intacte"]["baisse_macro_f1"] == 0
    assert abs(h["intacte"]["exactitude"] - np.mean([res["par_graine"][g]["toutes"]["exactitude"] for g in modeles])) < 1e-12
    # 7. seconde execution -> refus
    try: evaluer(ns); raise AssertionError("garde execution unique")
    except SystemExit as e: assert "une seule execution" in str(e)
    print("TEST SYNTHETIQUE : OK (orientation EXIF, gardes accord / empreintes / execution unique, mesures recalculees, H2)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="."); ap.add_argument("--gel", default="out/getachew/gel_s10.json")
    ap.add_argument("--test-synthetique", metavar="DIR")
    a = ap.parse_args()
    if a.test_synthetique: test_synthetique(a.test_synthetique)
    else: a.synthetique = False; evaluer(a)
