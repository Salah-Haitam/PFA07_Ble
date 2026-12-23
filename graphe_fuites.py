#!/usr/bin/env python3
"""R3 / D14 (expertise S9, Q2 et recommandation R3) : graphe des liens possibles "meme plante", composantes connexes
et partition ou chaque composante reste dans UNE seule partition.

Graphe G = (V, E) : V = les 999 images de Long. Une arete relie deux images quand elles PEUVENT montrer la meme plante,
selon une regle explicite et prudente (fixee avant calcul, aucune prediction de modele n'est lue) :
  1. meme groupe dans la partition actuelle (meme seance 60 s ou doublon / quasi-doublon detecte par audit_split.py) ;
  2. meme appareil, meme jour, et moins de --seuil secondes d'ecart entre deux photos consecutives (chainage) ;
     les images sans appareil dans les metadonnees forment un appareil "inconnu" (prudent : elles sont reliees entre elles) ;
     --seuil jour : tout le groupe jour x appareil est relie.
Par transitivite, chaque composante connexe doit aller dans une seule partition : g(u) = g(v) pour toute arete (u, v).

Sous-commandes :
  audit      : pour plusieurs seuils, nombre de composantes, taille maximale, composantes coupees par la partition
               actuelle, images de validation / test concernees, composantes par classe -> <out>/audit_graphe.{json,md}
  partition  : pour un seuil, repartit les composantes entre train / val / test (proportions par classe proches de
               68 / 16 / 16, recherche locale a graine fixe), verifie qu'aucune composante n'est coupee et ecrit un
               dossier compatible avec train_cnn_e0.py / train_transfert.py (split_*.csv, metadata.csv, effectifs.csv,
               composantes.csv, rapport_partition.md, SHA256SUMS).

Limite (expertise S9) : un lien "jour x appareil" ou "moins de N secondes" est une approximation, pas une preuve
biologique ; une meme plante photographiee deux jours differents ou avec deux appareils n'est pas detectee.

Usage: python graphe_fuites.py audit
       python graphe_fuites.py partition --seuil 300 --out out/long2023_composantes300
Dependances: bibliotheque standard seulement.
"""
import argparse, csv, datetime as dt, hashlib, json, random
from collections import Counter, defaultdict
from pathlib import Path

CLASSES = ["brown_rust", "healthy", "powdery_mildew", "septoria", "yellow_rust"]
PARTS = ["train", "val", "test"]
PROPORTIONS = {"train": 0.68, "val": 0.16, "test": 0.16}
SEUILS_AUDIT = ["60", "120", "300", "600", "1800", "3600", "jour"]
GRAINE = 20261223


def lire(seances, metadata):
    meta = {r["id"]: r for r in csv.DictReader(open(metadata, encoding="utf-8"))}
    imgs = []
    for r in csv.DictReader(open(seances, encoding="utf-8")):
        m = meta[r["id"]]
        if m["statut"] != "ok":
            continue
        imgs.append({"id": r["id"], "path": m["path"], "classe": m["classe"], "partition": m["partition"],
                     "groupe": m["groupe"], "appareil": r["appareil"] or "inconnu",
                     "t": dt.datetime.fromisoformat(r["date_prise"]), "jour": r["date_prise"][:10]})
    return imgs


def composantes(imgs, seuil):
    """Union-find ; renvoie {id: id_composante} et la liste des aretes par regle (pour le rapport)."""
    parent = {i["id"]: i["id"] for i in imgs}

    def racine(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def unir(a, b):
        ra, rb = racine(a), racine(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    aretes = Counter()
    par_groupe = defaultdict(list)
    for i in imgs:
        par_groupe[i["groupe"]].append(i["id"])
    for ids in par_groupe.values():
        for a, b in zip(ids, ids[1:]):
            unir(a, b); aretes["groupe actuel"] += 1
    par_jour = defaultdict(list)
    for i in imgs:
        par_jour[(i["appareil"], i["jour"])].append(i)
    for v in par_jour.values():
        v.sort(key=lambda i: (i["t"], i["id"]))
        for a, b in zip(v, v[1:]):
            if seuil == "jour" or (b["t"] - a["t"]).total_seconds() <= float(seuil):
                unir(a["id"], b["id"]); aretes["meme appareil, ecart <= seuil" if seuil != "jour" else "jour x appareil"] += 1
    comp = {i["id"]: racine(i["id"]) for i in imgs}
    noms = {r: f"c{k:04d}" for k, r in enumerate(sorted(set(comp.values())))}
    return {i: noms[r] for i, r in comp.items()}, dict(aretes)


def resume(imgs, comp, partition_col="partition"):
    C = defaultdict(list)
    for i in imgs:
        C[comp[i["id"]]].append(i)
    coupees = [c for c, v in C.items() if len({i[partition_col] for i in v}) > 1]
    touchees = sum(1 for c in coupees for i in C[c] if i[partition_col] != "train")
    par_classe = {k: len({comp[i["id"]] for i in imgs if i["classe"] == k}) for k in CLASSES}
    return {"composantes": len(C), "taille_max": max(len(v) for v in C.values()),
            "composantes_coupees": len(coupees),
            "images_val_test_avec_lien_vers_autre_partition": touchees,
            "images_val_test": sum(1 for i in imgs if i[partition_col] != "train"),
            "composantes_par_classe": par_classe}


def audit(a):
    imgs = lire(a.seances, a.metadata)
    res = {}
    for s in SEUILS_AUDIT:
        comp, aretes = composantes(imgs, s)
        res[s] = resume(imgs, comp) | {"aretes": aretes}
        # condition necessaire : au moins 5 composantes par classe (2 en val, 2 en test, 1 en train)
        res[s]["faisable"] = min(res[s]["composantes_par_classe"].values()) >= 5
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "audit_graphe.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    L = ["# Graphe des liens possibles « même plante » (R3 / D14)", "",
         f"Images : {len(imgs)}. Partition évaluée : `{a.metadata}` (partition actuelle, D14). Aucune prédiction n'est lue.", "",
         "| Seuil | Composantes | Taille max | Coupées par la partition actuelle | Images val/test reliées à une autre partition | "
         + " | ".join(f"comp. {k}" for k in CLASSES) + " | faisable |", "|---|---|---|---|---|" + "---|" * len(CLASSES) + "---|"]
    for s, r in res.items():
        L.append(f"| {s if s == 'jour' else s + ' s'} | {r['composantes']} | {r['taille_max']} | {r['composantes_coupees']} | "
                 f"{r['images_val_test_avec_lien_vers_autre_partition']} / {r['images_val_test']} | "
                 + " | ".join(str(r["composantes_par_classe"][k]) for k in CLASSES)
                 + f" | {'oui' if r['faisable'] else 'non'} |")
    L += ["", "Lecture : à 60 s, aucune composante n'est coupée (c'est la règle D14). Dès qu'on admet qu'une même plante",
          "peut être photographiée à plus de 60 s d'intervalle, presque toutes les images de validation et de test ont",
          "une image reliée dans une autre partition. « Reliée » veut dire « pourrait être la même plante », pas « est la même plante ».",
          "« Faisable » : condition nécessaire d'au moins 5 composantes par classe (2 en validation, 2 en test, 1 en entraînement)."]
    (out / "audit_graphe.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def cout(cnt, cible, ncomp):
    c = 0.0
    for k in CLASSES:
        for p in PARTS:
            c += ((cnt[p][k] - cible[p][k]) / max(cible[p][k], 1)) ** 2
        for p in ("val", "test"):
            if ncomp[p][k] < 2:            # au moins 2 composantes par classe en validation et en test
                c += 100.0
    return c


def repartir(imgs, comp, graine, iterations):
    C = defaultdict(lambda: Counter())
    for i in imgs:
        C[comp[i["id"]]][i["classe"]] += 1
    tot = Counter(i["classe"] for i in imgs)
    cible = {p: {k: tot[k] * PROPORTIONS[p] for k in CLASSES} for p in PARTS}
    ids = sorted(C, key=lambda c: (-sum(C[c].values()), c))
    aff = {}
    cnt = {p: Counter() for p in PARTS}
    ncomp = {p: Counter() for p in PARTS}

    def poser(c, p, s=1):
        for k, n in C[c].items():
            cnt[p][k] += s * n; ncomp[p][k] += s

    for c in ids:  # glouton : partition ou le deficit relatif pondere est le plus grand
        best = max(PARTS, key=lambda p: sum(n * (cible[p][k] - cnt[p][k]) / max(cible[p][k], 1) for k, n in C[c].items()))
        aff[c] = best; poser(c, best)
    rng = random.Random(graine)
    courant = cout(cnt, cible, ncomp)
    for _ in range(iterations):
        if rng.random() < 0.5:  # deplacement
            c = rng.choice(ids); p0 = aff[c]; p1 = rng.choice([p for p in PARTS if p != p0])
            poser(c, p0, -1); poser(c, p1)
            n = cout(cnt, cible, ncomp)
            if n <= courant: aff[c] = p1; courant = n
            else: poser(c, p1, -1); poser(c, p0)
        else:  # echange
            c1, c2 = rng.sample(ids, 2)
            if aff[c1] == aff[c2]: continue
            p1, p2 = aff[c1], aff[c2]
            poser(c1, p1, -1); poser(c2, p2, -1); poser(c1, p2); poser(c2, p1)
            n = cout(cnt, cible, ncomp)
            if n <= courant: aff[c1], aff[c2] = p2, p1; courant = n
            else: poser(c1, p2, -1); poser(c2, p1, -1); poser(c1, p1); poser(c2, p2)
    return aff, cnt, ncomp, courant


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def partition(a):
    imgs = lire(a.seances, a.metadata)
    comp, aretes = composantes(imgs, a.seuil)
    aff, cnt, ncomp, c = repartir(imgs, comp, a.graine, a.iterations)
    for i in imgs:
        i["nouvelle"] = aff[comp[i["id"]]]
    # controles bloquants
    par_c = defaultdict(set)
    for i in imgs:
        par_c[comp[i["id"]]].add(i["nouvelle"])
    assert all(len(v) == 1 for v in par_c.values()), "une composante est coupee"
    manque = [f"{k} : {ncomp[p][k]} composante(s) en {p}" for k in CLASSES for p in ("val", "test") if ncomp[p][k] < 2]
    manque += [f"{k} absente de train" for k in CLASSES if cnt["train"][k] == 0]
    if manque:
        raise SystemExit(f"partition infaisable au seuil {a.seuil} (il faut au moins 2 composantes par classe en val et en test) : "
                         + " ; ".join(manque))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    imgs.sort(key=lambda i: i["id"])
    meta = {r["id"]: r for r in csv.DictReader(open(a.metadata, encoding="utf-8"))}
    champs = list(next(iter(meta.values())).keys())
    with open(out / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=champs + ["groupe_d14", "partition_d14"]); w.writeheader()
        for i in imgs:
            r = dict(meta[i["id"]]); r["groupe_d14"] = r["groupe"]; r["partition_d14"] = r["partition"]
            r["groupe"] = comp[i["id"]]; r["partition"] = i["nouvelle"]; w.writerow(r)
    for p in PARTS:
        with open(out / f"split_{p}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["id", "path", "classe"])
            for i in imgs:
                if i["nouvelle"] == p: w.writerow([i["id"], i["path"], i["classe"]])
    with open(out / "effectifs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["classe", "train", "val", "test", "composantes_train", "composantes_val", "composantes_test",
                                       "jour_appareil_val", "jour_appareil_test"])
        ja = {p: {k: len({(i["appareil"], i["jour"]) for i in imgs if i["nouvelle"] == p and i["classe"] == k}) for k in CLASSES} for p in PARTS}
        for k in CLASSES:
            w.writerow([k] + [cnt[p][k] for p in PARTS] + [ncomp[p][k] for p in PARTS] + [ja["val"][k], ja["test"][k]])
    with open(out / "composantes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["composante", "id", "classe", "appareil", "date_prise", "partition_d14", "partition"])
        for i in sorted(imgs, key=lambda i: (comp[i["id"]], i["t"])):
            w.writerow([comp[i["id"]], i["id"], i["classe"], i["appareil"], i["t"].isoformat(), i["partition"], i["nouvelle"]])
    bouge = Counter((i["partition"], i["nouvelle"]) for i in imgs)
    ancien = resume(imgs, comp)
    nouveau = resume(imgs, comp, "nouvelle")
    L = [f"# Partition par composantes (seuil {a.seuil}{'' if a.seuil == 'jour' else ' s'})", "",
         f"Règle du graphe : voir `graphe_fuites.py`. Graine de répartition {a.graine}, {a.iterations} itérations, coût final {c:.4f}.",
         f"Arêtes : {aretes}.", "",
         f"- composantes : {nouveau['composantes']} (taille max {nouveau['taille_max']}) ;",
         f"- coupées par la partition actuelle D14 : {ancien['composantes_coupees']} ; par la nouvelle : **{nouveau['composantes_coupees']}** ;",
         f"- images de validation / test reliées à une autre partition : D14 {ancien['images_val_test_avec_lien_vers_autre_partition']}, nouvelle **{nouveau['images_val_test_avec_lien_vers_autre_partition']}**.", "",
         "| Classe | train | val | test | composantes val | composantes test | jour × appareil val | jour × appareil test |",
         "|---|---|---|---|---|---|---|---|"]
    for k in CLASSES:
        L.append(f"| {k} | {cnt['train'][k]} | {cnt['val'][k]} | {cnt['test'][k]} | {ncomp['val'][k]} | {ncomp['test'][k]} | {ja['val'][k]} | {ja['test'][k]} |")
    L.append(f"| **total** | {sum(cnt['train'].values())} | {sum(cnt['val'].values())} | {sum(cnt['test'].values())} | | | | |")
    L += ["", "Mouvements par rapport à D14 (ancienne → nouvelle) :", "",
          "| | " + " | ".join(PARTS) + " |", "|---|---|---|---|"]
    for p0 in PARTS:
        L.append(f"| {p0} | " + " | ".join(str(bouge[(p0, p1)]) for p1 in PARTS) + " |")
    L += ["", "Attention : le test de cette partition contient des images de l'ancien test interne, déjà consulté en S5–S6, et",
          "des images de l'ancien train. Il ne remplace pas une cohorte indépendante (Getachew, S10)."]
    (out / "rapport_partition.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with open(out / "SHA256SUMS", "w", encoding="utf-8", newline="\n") as f:
        for p in PARTS:
            f.write(f"{sha(out / f'split_{p}.csv')}  split_{p}.csv\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=("audit", "partition"))
    ap.add_argument("--seances", default="out/r4/seances_long2023.csv")
    ap.add_argument("--metadata", default="out/long2023_seances60/metadata.csv")
    ap.add_argument("--seuil", default="300", help="secondes, ou 'jour' pour jour x appareil")
    ap.add_argument("--graine", type=int, default=GRAINE)
    ap.add_argument("--iterations", type=int, default=200000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.etape == "audit":
        a.out = a.out or "out/r3/graphe"; audit(a)
    else:
        a.out = a.out or f"out/long2023_composantes{a.seuil}"; partition(a)


if __name__ == "__main__":
    main()
