#!/usr/bin/env python3
"""Audit d'un corpus d'images (un dossier par classe) et partition reproductible par groupes.

Usage:
  python audit_split.py --root data/long2023 --out out/long2023 --seed 42
  python audit_split.py --root data/getachew --out out/getachew --external   # audit seul, pas de partition

Sorties (dans --out):
  metadata.csv         une ligne par image: id, chemin, classe, taille, format, sha256, dhash, groupe, statut, partition
  exclusions.csv       journal des images exclues et du motif
  effectifs.csv        effectifs par classe avant / apres nettoyage (et par partition)
  split_train/val/test.csv   manifestes (identifiants) des partitions
  rapport_fuites.txt   controle des chevauchements entre partitions
Controles bloquants (code de sortie non nul, message explicite) :
  - racine absente, vide ou sans image lisible ;
  - classes attendues (--classes) absentes, ou classes inattendues presentes ;
  - partition vide, ou classe absente d'une partition ;
  - fuite detectee entre partitions (le rapport est ecrit, puis le script echoue).
Dependances: pillow, numpy.
"""
import argparse, csv, hashlib, random, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

def dhash(img, size=8):
    g = img.convert("L").resize((size + 1, size), Image.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)

RX_XMP = {k: re.compile(rf'{k}(?:="([^"]*)"|>([^<]*)<)') for k in ("tiff:Make", "tiff:Model", "xmp:CreateDate")}

def meta_seance(img):
    """(appareil, datetime de prise de vue) lus dans le XMP de l'image ; (None, None) si absent."""
    from datetime import datetime
    x = img.info.get("XML:com.adobe.xmp") or img.info.get("xmp") or b""
    if isinstance(x, bytes): x = x.decode("utf8", "ignore")
    v = {}
    for k, rx in RX_XMP.items():
        m = rx.search(x); v[k] = (m.group(1) or m.group(2)).strip() if m else ""
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try: return f'{v["tiff:Make"]} {v["tiff:Model"]}'.strip(), datetime.strptime(v["xmp:CreateDate"][:26].split("+")[0], fmt)
        except ValueError: pass
    return None, None

def hamming(a, b):
    return bin(a ^ b).count("1")

class UF:
    def __init__(self, n): self.p = list(range(n))
    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b): self.p[self.find(a)] = self.find(b)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--val", type=float, default=0.15)
    ap.add_argument("--test", type=float, default=0.15)
    ap.add_argument("--near-dup", type=int, default=4, help="distance de Hamming (dHash 64 bits) <= seuil => quasi-doublon")
    ap.add_argument("--min-side", type=int, default=64, help="cote minimal accepte (pixels)")
    ap.add_argument("--group-regex", default=None, help="regex dont le 1er groupe identifie la plante/serie dans le nom de fichier")
    ap.add_argument("--external", action="store_true", help="audit seul: pas de partition (corpus de test externe)")
    ap.add_argument("--classes", default=None, help="liste attendue des dossiers de classes, separes par des virgules (controle bloquant)")
    ap.add_argument("--session-gap", type=float, default=None,
                    help="R4 : regroupe aussi les images d'une meme seance photo (meme appareil, ecart <= N s, lu dans le XMP). "
                         "Absent = comportement d'origine (partition E0 publiee).")
    a = ap.parse_args()

    root, out = Path(a.root), Path(a.out)
    if not root.is_dir():
        echec(f"la racine '{root}' n'existe pas ou n'est pas un dossier")
    # ordre et chemins independants du systeme (Windows / Linux) : chemins relatifs au format POSIX ("/")
    files = sorted((p for p in root.rglob("*") if p.suffix.lower() in EXT), key=lambda p: p.relative_to(root).as_posix())
    if not files:
        echec(f"aucune image ({', '.join(sorted(EXT))}) trouvee sous '{root}'")
    out.mkdir(parents=True, exist_ok=True)
    rows, excl = [], []
    for i, p in enumerate(files):
        cls = p.relative_to(root).parts[0] if len(p.relative_to(root).parts) > 1 else "_sans_classe"
        r = dict(id=f"img{i:06d}", path=p.relative_to(root).as_posix(), cls=cls, w=0, h=0, fmt="", sha="", dh=0, group="", status="ok", split="")
        try:
            r["sha"] = hashlib.sha256(p.read_bytes()).hexdigest()
            with Image.open(p) as im:
                im.load(); r["w"], r["h"], r["fmt"] = im.width, im.height, im.format
                r["dh"] = dhash(im)
                if a.session_gap is not None: r["app"], r["t"] = meta_seance(im)
            if min(r["w"], r["h"]) < a.min_side:
                r["status"] = "exclu:trop_petite"
        except Exception as e:
            r["status"] = f"exclu:corrompue({type(e).__name__})"
        rows.append(r)

    # controle des classes presentes (avant tout calcul de groupes ou de partition)
    good = [k for k, r in enumerate(rows) if r["status"] == "ok"]
    if not good:
        echec("aucune image valide apres controle (toutes corrompues ou trop petites)")
    trouvees = {rows[k]["cls"] for k in good}
    if "_sans_classe" in trouvees:
        echec("des images sont posees directement a la racine, hors d'un dossier de classe")
    if a.classes:
        attendues = {c.strip() for c in a.classes.split(",") if c.strip()}
        manquantes, en_trop = sorted(attendues - trouvees), sorted(trouvees - attendues)
        if manquantes or en_trop:
            echec(f"classes manquantes: {manquantes or 'aucune'} | classes inattendues: {en_trop or 'aucune'}")

    # groupes: doublons exacts + quasi-doublons (+ identifiant de serie dans le nom si fourni)
    uf = UF(len(rows))
    by_sha = defaultdict(list)
    for k in good: by_sha[rows[k]["sha"]].append(k)
    for ks in by_sha.values():
        for k in ks[1:]: uf.union(ks[0], k)
    # quasi-doublons: indexation par 8 blocs de 8 bits (distance <= 7 => au moins un bloc identique)
    buckets = defaultdict(list)
    for k in good:
        for b in range(8):
            buckets[(b, (rows[k]["dh"] >> (8 * b)) & 0xFF)].append(k)
    for ks in buckets.values():
        if len(ks) > 2000: continue  # bloc degenere (images quasi uniformes): a inspecter a part
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                if uf.find(ks[x]) != uf.find(ks[y]) and hamming(rows[ks[x]]["dh"], rows[ks[y]]["dh"]) <= a.near_dup:
                    uf.union(ks[x], ks[y])
    if a.group_regex:
        rx, by_key = re.compile(a.group_regex), {}
        for k in good:
            m = rx.search(Path(rows[k]["path"]).name)
            if m:
                key = (rows[k]["cls"], m.group(1))
                if key in by_key: uf.union(by_key[key], k)
                else: by_key[key] = k
    # conflits d'etiquette: meme groupe de DOUBLONS (exacts, quasi, regex) present dans plusieurs classes
    cls_dup = defaultdict(set)
    for k in good: cls_dup[uf.find(k)].add(rows[k]["cls"])
    conflit = {k for k in good if len(cls_dup[uf.find(k)]) > 1}
    if a.session_gap is not None:
        par_app = defaultdict(list)
        for k in good:
            if rows[k].get("t") is not None: par_app[rows[k]["app"]].append((rows[k]["t"], k))
        n_sans = sum(1 for k in good if rows[k].get("t") is None)
        for lst in par_app.values():
            lst.sort()
            for (t0, k0), (t1, k1) in zip(lst, lst[1:]):
                if (t1 - t0).total_seconds() <= a.session_gap: uf.union(k0, k1)
        print(f"regroupement par seance (ecart <= {a.session_gap:g} s) : {n_sans} image(s) sans date de prise de vue, laissees seules")
    for k in good: rows[k]["group"] = f"g{uf.find(k):06d}"
    # une seance peut legitimement contenir plusieurs classes (deux plantes photographiees dans la meme minute) :
    # ce n'est pas un conflit d'etiquette ; ses images restent groupees et partent dans la meme partition.
    for k in conflit: rows[k]["status"] = "exclu:conflit_etiquette"

    # partition stratifiee par groupes (par classe)
    if not a.external:
        rng = random.Random(a.seed)
        groups = defaultdict(lambda: defaultdict(list))
        for k, r in enumerate(rows):
            if r["status"] == "ok": groups[r["cls"]][r["group"]].append(k)
        deja = {}  # groupe -> partition, pour un groupe present dans plusieurs classes (seance multi-classes)
        for cls, gs in groups.items():
            ids = sorted(gs); rng.shuffle(ids)
            n = sum(len(v) for v in gs.values()); tgt = {"test": a.test * n, "val": a.val * n}
            cnt = {"test": 0, "val": 0, "train": 0}
            for g in ids:
                s = deja.get(g) or ("test" if cnt["test"] < tgt["test"] else "val" if cnt["val"] < tgt["val"] else "train")
                deja[g] = s
                for k in gs[g]: rows[k]["split"] = s
                cnt[s] += len(gs[g])
        for s in ("train", "val", "test"):
            cls_s = {r["cls"] for r in rows if r["split"] == s}
            if not cls_s:
                echec(f"la partition '{s}' est vide")
            absentes = sorted(set(groups) - cls_s)
            if absentes:
                echec(f"classe(s) absente(s) de la partition '{s}': {absentes} (effectifs trop faibles ?)")

    with open(out / "metadata.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe", "largeur", "hauteur", "format", "sha256", "dhash", "groupe", "statut", "partition"])
        for r in rows: w.writerow([r["id"], r["path"], r["cls"], r["w"], r["h"], r["fmt"], r["sha"], f'{r["dh"]:016x}', r["group"], r["status"], r["split"]])
    with open(out / "exclusions.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "path", "classe", "motif"])
        for r in rows:
            if r["status"] != "ok": w.writerow([r["id"], r["path"], r["cls"], r["status"]])
    dup_extra = sum(len(v) - 1 for v in by_sha.values())
    with open(out / "effectifs.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["classe", "avant_nettoyage", "apres_nettoyage", "train", "val", "test"])
        for c in sorted({r["cls"] for r in rows}):
            rc = [r for r in rows if r["cls"] == c]
            w.writerow([c, len(rc), sum(r["status"] == "ok" for r in rc)] + [sum(r["split"] == s for r in rc) for s in ("train", "val", "test")])
    if not a.external:
        for s in ("train", "val", "test"):
            with open(out / f"split_{s}.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["id", "path", "classe"])
                for r in rows:
                    if r["split"] == s: w.writerow([r["id"], r["path"], r["cls"]])
        gsplit, ssplit = defaultdict(set), defaultdict(set)
        for r in rows:
            if r["split"]: gsplit[r["group"]].add(r["split"]); ssplit[r["sha"]].add(r["split"])
        bad_g = [g for g, s in gsplit.items() if len(s) > 1]; bad_s = [h for h, s in ssplit.items() if len(s) > 1]
        with open(out / "rapport_fuites.txt", "w", newline="\n") as f:
            f.write(f"graine={a.seed}  seuil_quasi_doublon={a.near_dup}\n")
            f.write(f"groupes partages entre partitions: {len(bad_g)}\nhashes identiques entre partitions: {len(bad_s)}\n")
            f.write("RESULTAT: " + ("OK, aucun chevauchement" if not bad_g and not bad_s else "ECHEC, chevauchement detecte") + "\n")
    n_ok = sum(r["status"] == "ok" for r in rows)
    print(f"{len(rows)} fichiers | {n_ok} retenus | {len(rows)-n_ok} exclus | doublons exacts supprimables: {dup_extra} | groupes: {len({r['group'] for r in rows if r['group']})}")
    if not a.external and (bad_g or bad_s):
        echec(f"fuite detectee ({len(bad_g)} groupe(s), {len(bad_s)} empreinte(s) partages), voir rapport_fuites.txt", code=1)

def echec(msg, code=2):
    print(f"ERREUR audit_split: {msg}", file=sys.stderr)
    sys.exit(code)

if __name__ == "__main__":
    main()
