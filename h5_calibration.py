#!/usr/bin/env python3
"""H5 (protocole S8 v3, § 7) : calibration par temperature et abstention, a partir des logits deja ecrits.

Aucun modele n'est charge : on lit les fichiers predictions_*.csv (colonnes logit_<classe>).

Etape « ajuster » (validation, une ligne par graine) :
  - temperature T > 0 : minimise la log-vraisemblance negative de softmax(logits / T), recherche bornee sur [0,05 ; 10]
    (recherche par section doree sur log T, 200 iterations) ;
  - seuil d'abstention t : plus grande valeur qui garde au moins 90 % des images (probabilite maximale calibree >= t) ;
  - estimation HORS PLI : les images de validation sont reparties en 5 plis par COMPOSANTE (colonne « groupe » du
    metadata de la partition, une composante n'est jamais coupee entre deux plis ; graine 20261206) ; T et t sont
    ajustes sur 4 plis et mesures sur le 5e ; les mesures hors pli sont les seules qui ne sont pas optimistes ;
  - T et t ajustes sur TOUTE la validation sont ensuite GELES dans <out>/calibration_gelee.json.
Etape « appliquer » (test interne ou Getachew, descriptif) : applique T et t geles, sans rien reajuster.

Mesures, par graine puis moyenne et ecart-type sur les graines :
  - ECE : confiance = probabilite maximale ; 15 TRANCHES DE CONFIANCE de largeur egale [0 ; 1/15[, ..., [14/15 ; 1] ;
    ECE = somme_b (n_b / n) |exactitude_b - confiance moyenne_b| ; tranches vides ignorees ; effectifs publies ;
    (ce ne sont pas des intervalles de confiance statistiques, et elles n'ont rien a voir avec les 5 classes) ;
  - Brier multiclasse, moyenne de somme_k (p_k - y_k)^2 (entre 0 et 2) ; log-loss (log-vraisemblance negative moyenne) ;
  - couverture c = acceptees / n et risque R = erreurs acceptees / acceptees, avec IC exacts de Clopper-Pearson a 95 % ;
  - rappel par classe AVEC les rejets au denominateur (VP acceptes / effectif de la classe), et rappel conditionnel
    (VP acceptes / images acceptees de la classe), presentes separement.

Usage: python h5_calibration.py ajuster   --preds out/s9/campagne/<modele>/seed_*/degel/predictions_val.csv \
                                          --metadata out/long2023_composantes300/metadata.csv --out out/s9/h5
       python h5_calibration.py appliquer --preds .../predictions_test.csv --gelee out/s9/h5/calibration_gelee.json \
                                          --out out/s9/h5_test
Dependances: numpy.
"""
import argparse, csv, glob, json, math, random, re
from collections import defaultdict
from pathlib import Path
import numpy as np

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
IDX = {c: i for i, c in enumerate(CLASSES)}
TRANCHES = 15
COUVERTURE_MIN = 0.90
PLIS = 5
GRAINE = 20261206


def lire(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        r = list(csv.DictReader(f))
    ids = [x["id"] for x in r]
    y = np.array([IDX[x["classe_vraie"]] for x in r])
    L = np.array([[float(x[f"logit_{c}"]) for c in CLASSES] for x in r])
    return ids, y, L


def softmax(L, T=1.0):
    z = L / T
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def nll(L, y, T):
    z = L / T
    z = z - z.max(1, keepdims=True)
    return float(np.mean(np.log(np.exp(z).sum(1)) - z[np.arange(len(y)), y]))


def ajuster_T(L, y, lo=0.05, hi=10.0, it=200):
    a, b = math.log(lo), math.log(hi)
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = nll(L, y, math.exp(c)), nll(L, y, math.exp(d))
    for _ in range(it):
        if fc < fd: b, d, fd = d, c, fc; c = b - g * (b - a); fc = nll(L, y, math.exp(c))
        else: a, c, fc = c, d, fd; d = a + g * (b - a); fd = nll(L, y, math.exp(d))
    return math.exp((a + b) / 2)


def seuil_abstention(P, cmin=COUVERTURE_MIN):
    conf = np.sort(P.max(1))[::-1]
    k = int(math.ceil(cmin * len(conf)))          # on garde au moins k images
    return float(conf[k - 1])


def clopper_pearson(x, n, a=0.05):
    if n == 0: return [None, None]
    from math import comb

    def cdf(k, p): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))

    def inv(f, cible, croissant):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = (lo + hi) / 2
            if (f(m) < cible) == croissant: lo = m
            else: hi = m
        return (lo + hi) / 2
    bas = 0.0 if x == 0 else inv(lambda p: 1 - cdf(x - 1, p), a / 2, True)
    haut = 1.0 if x == n else inv(lambda p: cdf(x, p), a / 2, False)
    return [round(bas, 4), round(haut, 4)]


def mesures(P, y, t=None):
    n = len(y)
    conf, pred = P.max(1), P.argmax(1)
    juste = pred == y
    bords = np.linspace(0, 1, TRANCHES + 1)
    b = np.minimum((conf * TRANCHES).astype(int), TRANCHES - 1)
    ece, tranches = 0.0, []
    for k in range(TRANCHES):
        m = b == k
        nb = int(m.sum())
        tranches.append({"tranche": f"[{bords[k]:.4f} ; {bords[k + 1]:.4f}{']' if k == TRANCHES - 1 else '['}", "n": nb,
                         "exactitude": round(float(juste[m].mean()), 4) if nb else None,
                         "confiance_moyenne": round(float(conf[m].mean()), 4) if nb else None})
        if nb: ece += nb / n * abs(juste[m].mean() - conf[m].mean())
    Y = np.eye(len(CLASSES))[y]
    res = {"n": n, "ece_15_tranches": round(float(ece), 4), "brier": round(float(((P - Y) ** 2).sum(1).mean()), 4),
           "log_loss": round(float(-np.log(np.clip(P[np.arange(n), y], 1e-12, 1)).mean()), 4),
           "exactitude": round(float(juste.mean()), 4), "tranches": tranches}
    if t is not None:
        acc = conf >= t
        na, ne = int(acc.sum()), int((acc & ~juste).sum())
        res["abstention"] = {
            "seuil": round(t, 6), "acceptees": na, "couverture": round(na / n, 4), "couverture_ic95": clopper_pearson(na, n),
            "erreurs_acceptees": ne, "risque": round(ne / na, 4) if na else None, "risque_ic95": clopper_pearson(ne, na),
            "par_classe": {c: {"n": int((y == k).sum()), "acceptees": int((acc & (y == k)).sum()),
                               "rappel_avec_rejets": round(float((acc & juste & (y == k)).sum() / max((y == k).sum(), 1)), 4),
                               "rappel_conditionnel": (round(float((acc & juste & (y == k)).sum() / (acc & (y == k)).sum()), 4)
                                                       if (acc & (y == k)).sum() else None)}
                           for k, c in enumerate(CLASSES)}}
    return res


def graine_de(chemin):
    m = re.search(r"seed_(\d+)", chemin.replace("\\", "/"))
    return m.group(1) if m else Path(chemin).parent.name


def plis_par_composante(ids, metadata):
    with open(metadata, newline="", encoding="utf-8") as f:
        g = {r["id"]: r["groupe"] for r in csv.DictReader(f)}
    comps = sorted({g[i] for i in ids})
    random.Random(GRAINE).shuffle(comps)
    pli = {c: k % PLIS for k, c in enumerate(comps)}
    return np.array([pli[g[i]] for i in ids])


def moy(v):
    v = [x for x in v if x is not None]
    return {"moyenne": round(float(np.mean(v)), 4), "ecart_type": round(float(np.std(v, ddof=1)), 4) if len(v) > 1 else None}


def ajuster(a):
    fichiers = sorted(f for p in a.preds for f in glob.glob(p))
    if not fichiers: raise SystemExit("aucun fichier de predictions")
    par_graine, gelee = {}, {}
    for f in fichiers:
        ids, y, L = lire(f)
        T = ajuster_T(L, y)
        P0, P1 = softmax(L), softmax(L, T)
        t = seuil_abstention(P1)
        # hors pli
        pli = plis_par_composante(ids, a.metadata)
        Php, thp = np.zeros_like(P1), np.zeros(len(y))
        T_plis = []
        for k in range(PLIS):
            app, ev = pli != k, pli == k
            Tk = ajuster_T(L[app], y[app]); T_plis.append(round(Tk, 4))
            tk = seuil_abstention(softmax(L[app], Tk))
            Php[ev] = softmax(L[ev], Tk); thp[ev] = tk
        hp = mesures(Php, y)
        conf = Php.max(1); acc = conf >= thp; juste = Php.argmax(1) == y
        hp["abstention"] = {"acceptees": int(acc.sum()), "couverture": round(float(acc.mean()), 4),
                            "couverture_ic95": clopper_pearson(int(acc.sum()), len(y)),
                            "risque": round(float((acc & ~juste).sum() / max(acc.sum(), 1)), 4),
                            "risque_ic95": clopper_pearson(int((acc & ~juste).sum()), int(acc.sum())),
                            "rappel_avec_rejets": {c: round(float((acc & juste & (y == k)).sum() / max((y == k).sum(), 1)), 4)
                                                   for k, c in enumerate(CLASSES)}}
        g = graine_de(f)
        par_graine[g] = {"fichier": f.replace("\\", "/"), "temperature": round(T, 4), "seuil_abstention": round(t, 6),
                         "avant_calibration": mesures(P0, y), "apres_calibration_meme_validation": mesures(P1, y, t),
                         "hors_pli": hp | {"temperatures_par_pli": T_plis}}
        gelee[g] = {"temperature": T, "seuil_abstention": t, "fichier_ajustement": f.replace("\\", "/")}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    G = list(par_graine.values())
    synth = {"temperature": moy([r["temperature"] for r in G]),
             "ece_avant": moy([r["avant_calibration"]["ece_15_tranches"] for r in G]),
             "ece_apres_meme_validation": moy([r["apres_calibration_meme_validation"]["ece_15_tranches"] for r in G]),
             "ece_hors_pli": moy([r["hors_pli"]["ece_15_tranches"] for r in G]),
             "brier_avant": moy([r["avant_calibration"]["brier"] for r in G]),
             "brier_hors_pli": moy([r["hors_pli"]["brier"] for r in G]),
             "log_loss_avant": moy([r["avant_calibration"]["log_loss"] for r in G]),
             "log_loss_hors_pli": moy([r["hors_pli"]["log_loss"] for r in G]),
             "couverture_hors_pli": moy([r["hors_pli"]["abstention"]["couverture"] for r in G]),
             "risque_hors_pli": moy([r["hors_pli"]["abstention"]["risque"] for r in G])}
    (out / "h5_validation.json").write_text(json.dumps({"synthese": synth, "par_graine": par_graine}, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "calibration_gelee.json").write_text(json.dumps(gelee, indent=2), encoding="utf-8")
    L = ["# H5 : calibration et abstention (validation)", "",
         "T et t sont ajustés sur la validation : les colonnes « même validation » sont optimistes. Les colonnes **hors pli**",
         f"(5 plis par composante, graine {GRAINE}) sont l'estimation honnête. ECE sur 15 tranches de confiance de largeur égale.", "",
         "| Graine | T | t | ECE avant | ECE après (même val.) | ECE hors pli | Brier avant | Brier hors pli | log-loss avant | log-loss hors pli | couverture hors pli | risque hors pli [IC 95 %] |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, r in par_graine.items():
        av, ap, hp = r["avant_calibration"], r["apres_calibration_meme_validation"], r["hors_pli"]
        L.append(f"| {g} | {r['temperature']:.3f} | {r['seuil_abstention']:.4f} | {av['ece_15_tranches']} | {ap['ece_15_tranches']} | "
                 f"{hp['ece_15_tranches']} | {av['brier']} | {hp['brier']} | {av['log_loss']} | {hp['log_loss']} | "
                 f"{hp['abstention']['couverture']} | {hp['abstention']['risque']} {hp['abstention']['risque_ic95']} |")
    L += ["", "Moyenne ± écart-type sur les graines : " + "; ".join(f"{k} {v['moyenne']} ± {v['ecart_type']}" for k, v in synth.items()), "",
          "Rappel par classe hors pli, **rejets comptés au dénominateur** :", "",
          "| Graine | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
    for g, r in par_graine.items():
        L.append(f"| {g} | " + " | ".join(str(r["hors_pli"]["abstention"]["rappel_avec_rejets"][c]) for c in CLASSES) + " |")
    L += ["", "Une couverture de 90 % ne démontre pas un faible risque : lire le risque avec son intervalle."]
    (out / "h5_validation.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def appliquer(a):
    gelee = json.loads(Path(a.gelee).read_text(encoding="utf-8"))
    res = {}
    for f in sorted(f for p in a.preds for f in glob.glob(p)):
        g = graine_de(f)
        if g not in gelee: raise SystemExit(f"pas de calibration gelee pour la graine {g}")
        ids, y, L = lire(f)
        res[g] = {"fichier": f.replace("\\", "/"), "temperature_gelee": gelee[g]["temperature"],
                  "avant_calibration": mesures(softmax(L), y),
                  "apres_calibration": mesures(softmax(L, gelee[g]["temperature"]), y, gelee[g]["seuil_abstention"])}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "h5_application.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    L = ["# H5 : calibration gelée appliquée (descriptif, rien n'est réajusté)", "",
         "| Graine | ECE avant | ECE après | Brier après | log-loss après | couverture [IC] | risque [IC] |", "|---|---|---|---|---|---|---|"]
    for g, r in res.items():
        ap = r["apres_calibration"]; ab = ap["abstention"]
        L.append(f"| {g} | {r['avant_calibration']['ece_15_tranches']} | {ap['ece_15_tranches']} | {ap['brier']} | {ap['log_loss']} | "
                 f"{ab['couverture']} {ab['couverture_ic95']} | {ab['risque']} {ab['risque_ic95']} |")
    (out / "h5_application.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("ajuster", "appliquer"))
    ap.add_argument("--preds", nargs="+", required=True, help="fichiers ou motifs glob, une graine par fichier")
    ap.add_argument("--metadata", default="out/long2023_composantes300/metadata.csv")
    ap.add_argument("--gelee"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ajuster(a) if a.etape == "ajuster" else appliquer(a)


if __name__ == "__main__":
    main()
