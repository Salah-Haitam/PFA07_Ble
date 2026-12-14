#!/usr/bin/env python3
"""R3 : revue humaine des 60 paires (decision D21, docs/methode_R3_revue_humaine.md ; expertise S8, § 5.1 et rec. 2).

Deux membres de l'equipe jugent **separement** les memes paires, a pleine resolution, **a l'aveugle** :
ni partition, ni verdict de l'assistant IA, ni score SIFT, ni identifiant P0xx, ni ecart de temps, ni appareil.
Le troisieme membre arbitre les divergences ; les deux jugements initiaux sont conserves.
Des temoins sont melanges aux 60 paires sans etre signales :
  - 10 temoins negatifs : meme classe, appareils differents et jours differents (plantes differentes) ;
  - 10 temoins positifs probables : photos consecutives du meme appareil a moins de 10 s (meme sujet probable).

Sous-commandes :
  preparer  : cle de correspondance, page de revue par lecteur (ordre et cote gauche/droite propres a chacun)
  comparer  : lit grille_lecteur_1.csv et grille_lecteur_2.csv, produit arbitrage.csv et la page de l'arbitre
  synthese  : lit arbitrage.csv rempli, produit verdicts_revue.csv, accord entre lecteurs, temoins, comparaison avec D20

Usage: python revue_r3_humaine.py preparer
       python revue_r3_humaine.py comparer
       python revue_r3_humaine.py synthese
"""
import argparse, csv, datetime as dt, html, json, os, random, subprocess, sys
from collections import Counter
from pathlib import Path

from inspection_r3 import echantillon, lire_paires

GRAINE = 20261213                 # fixee avant la preparation ; sert aux temoins et a l'ordre de presentation
N_TEMOINS = 10
CODES = ("MF", "MP", "PD", "IN")
DEST = Path("out/r3/revue_humaine")
CLE = "cle_revue.csv"             # a NE PAS ouvrir par les lecteurs avant la fin de leur grille


def ecrire_csv(chemin, lignes, champs, sep=";"):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=sep)
        w.writeheader(); w.writerows(lignes)


def lire_csv(chemin):
    txt = Path(chemin).read_text(encoding="utf-8-sig")
    sep = ";" if txt.splitlines()[0].count(";") >= txt.splitlines()[0].count(",") else ","
    return list(csv.DictReader(txt.splitlines(), delimiter=sep))


def temoins(seances, deja, rng):
    """Temoins negatifs (appareils et jours differents, meme classe) et positifs probables (meme appareil, < 10 s)."""
    r = [x for x in seances if x["date_prise"] and x["appareil"]]
    t = {x["id"]: dt.datetime.fromisoformat(x["date_prise"]) for x in r}
    pos = []
    s = sorted(r, key=lambda x: (x["appareil"], x["date_prise"]))
    for a, b in zip(s, s[1:]):
        if a["appareil"] == b["appareil"] and 0 < (t[b["id"]] - t[a["id"]]).total_seconds() <= 10 \
                and a["classe"] == b["classe"] and not {a["id"], b["id"]} & deja:
            pos.append((a, b))
    neg = []
    par_classe = {}
    for x in r:
        par_classe.setdefault(x["classe"], []).append(x)
    classes = sorted(par_classe)
    while len(neg) < N_TEMOINS:
        c = classes[len(neg) % len(classes)]
        a, b = rng.sample(par_classe[c], 2)
        if a["appareil"] != b["appareil"] and t[a["id"]].date() != t[b["id"]].date() \
                and not {a["id"], b["id"]} & deja and all({a["id"], b["id"]} != {u["id"], v["id"]} for u, v in neg):
            neg.append((a, b))
    return rng.sample(pos, N_TEMOINS), neg


PAGE = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>R3 - revue humaine - {qui}</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#1d1d1b;background:#fff}}
h1{{font-size:22px;margin:0 0 6px}} .note{{max-width:1100px;line-height:1.45}}
.crit td,.crit th{{border:1px solid #bbb;padding:4px 8px;text-align:left;vertical-align:top}} .crit{{border-collapse:collapse;margin:8px 0 18px}}
.paire{{border:1px solid #ccc;border-radius:8px;padding:12px;margin:18px 0;page-break-inside:avoid}}
.paire.ok{{border-color:#3b6e3b;background:#f4f8f2}}
.imgs{{display:flex;gap:12px;flex-wrap:wrap}} .imgs figure{{margin:0;flex:1 1 420px}}
.imgs img{{width:100%;height:auto;max-height:78vh;object-fit:contain;background:#eee;cursor:zoom-in}}
.imgs figcaption{{font-size:13px;color:#555}}
.rep{{margin-top:10px;display:flex;gap:22px;flex-wrap:wrap;align-items:center}}
.rep textarea{{width:420px;height:38px}} .barre{{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #ddd;z-index:2}}
button{{font-size:15px;padding:6px 14px}} .compte{{margin-left:12px;font-weight:600}}
.init{{font-size:14px;background:#fff6e0;padding:6px 8px;border-radius:6px;margin-top:6px}}
@media print{{.barre,button{{display:none}} .imgs img{{max-height:none}}}}
</style></head><body>
<h1>R3 : revue humaine des paires - {qui}</h1>
<div class="note">
<p><b>Lecteur :</b> <input id="nom" size="28" placeholder="nom et prenom"> &nbsp; <b>Date de debut :</b> <input id="date" size="12"></p>
<p>{consigne}</p>
<table class="crit"><tr><th>Code</th><th>Verdict</th><th>Critere (au moins un indice net, et aucun indice contraire)</th></tr>
<tr><td>MF</td><td>meme feuille</td><td>forme, dechirure, pliure ou disposition des lesions identiques, meme sous un autre angle</td></tr>
<tr><td>MP</td><td>meme plante, autre feuille</td><td>meme tige, meme epi ou meme agencement des feuilles voisines</td></tr>
<tr><td>PD</td><td>plante differente</td><td>aucun element commun identifiable ; un fond, une lumiere ou une parcelle semblables ne suffisent pas pour MF ou MP</td></tr>
<tr><td>IN</td><td>indetermine</td><td>impossible de trancher (resolution, flou, cadrage) : <b>ne pas forcer</b> un verdict</td></tr></table>
<p>Hesitation entre deux codes : prendre le plus prudent (MF plutot que MP, MP plutot que PD), ou IN si aucun indice ne permet de choisir.
Cliquer sur une image l'ouvre a pleine resolution. Les reponses sont gardees dans ce navigateur ; a la fin, cliquer sur
<b>Telecharger ma grille</b> et deposer le fichier dans <code>out/r3/revue_humaine/</code>.</p>
</div>
<div class="barre"><button onclick="exporter()">Telecharger ma grille</button><span class="compte" id="compte"></span></div>
{paires}
<script>
const CLE="r3_revue_{fichier}", IDS={ids};
const etat=JSON.parse(localStorage.getItem(CLE)||"{{}}");
function sauver(){{localStorage.setItem(CLE,JSON.stringify(etat));compter();}}
function compter(){{let n=IDS.filter(i=>etat[i]&&etat[i].verdict).length;
 document.getElementById("compte").textContent=n+" / "+IDS.length+" paires jugees";
 IDS.forEach(i=>document.getElementById("p_"+i).classList.toggle("ok",!!(etat[i]&&etat[i].verdict)));}}
document.querySelectorAll("input[type=radio],textarea").forEach(e=>{{
 const i=e.dataset.id,k=e.dataset.k; etat[i]=etat[i]||{{}};
 if(e.type=="radio"){{ if(etat[i][k]==e.value) e.checked=true; e.addEventListener("change",()=>{{etat[i][k]=e.value;sauver();}}); }}
 else {{ e.value=etat[i][k]||""; e.addEventListener("input",()=>{{etat[i][k]=e.value;sauver();}}); }} }});
["nom","date"].forEach(k=>{{const e=document.getElementById(k);e.value=etat["_"+k]||(k=="date"?new Date().toISOString().slice(0,10):"");
 e.addEventListener("input",()=>{{etat["_"+k]=e.value;sauver();}});}});
function exporter(){{
 const manque=IDS.filter(i=>!(etat[i]&&etat[i].verdict));
 if(manque.length&&!confirm(manque.length+" paire(s) sans verdict. Telecharger quand meme ?"))return;
 const q=s=>'"'+String(s||"").replace(/"/g,'""')+'"';
 let t="id_revue;verdict;contexte_identique;commentaire;lecteur;date\\n";
 IDS.forEach(i=>{{const r=etat[i]||{{}};t+=[i,r.verdict||"",r.contexte||"",q(r.commentaire),q(etat._nom),etat._date||""].join(";")+"\\n";}});
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\\ufeff"+t],{{type:"text/csv"}}));
 a.download="{fichier}.csv";a.click();}}
compter();
</script></body></html>"""


def bloc_paire(i, ga, gb, extra=""):
    radios = " ".join(f'<label><input type="radio" name="v_{i}" value="{c}" data-id="{i}" data-k="verdict"> {c}</label>' for c in CODES)
    ctx = " ".join(f'<label><input type="radio" name="c_{i}" value="{c}" data-id="{i}" data-k="contexte"> {c}</label>' for c in ("oui", "non"))
    return (f'<div class="paire" id="p_{i}"><b>{i}</b>{extra}<div class="imgs">'
            f'<figure><a href="{html.escape(ga)}" target="_blank"><img src="{html.escape(ga)}" loading="lazy"></a><figcaption>image 1</figcaption></figure>'
            f'<figure><a href="{html.escape(gb)}" target="_blank"><img src="{html.escape(gb)}" loading="lazy"></a><figcaption>image 2</figcaption></figure></div>'
            f'<div class="rep"><span><b>Verdict :</b> {radios}</span><span><b>Meme contexte</b> (parcelle, jour, lumiere, fond) : {ctx}</span>'
            f'<textarea data-id="{i}" data-k="commentaire" placeholder="indice observe (obligatoire pour MF, MP ou IN)"></textarea></div></div>')


def page(qui, fichier, consigne, items, chemin):
    """items : liste (id_revue, chemin_image_1, chemin_image_2, texte_supplementaire)."""
    corps = "\n".join(bloc_paire(i, a, b, x) for i, a, b, x in items)
    chemin.write_text(PAGE.format(qui=qui, fichier=fichier, consigne=consigne, paires=corps,
                                  ids=json.dumps([i for i, *_ in items])), encoding="utf-8")


def preparer(a):
    DEST.mkdir(parents=True, exist_ok=True)
    if (DEST / CLE).exists():
        raise SystemExit(f"ERREUR: {DEST / CLE} existe deja ; preparation refusee (rien n'a ete ecrit).")
    rng = random.Random(GRAINE)
    paires, _ = echantillon(lire_paires(a.paires))
    with open(a.seances, newline="", encoding="utf-8") as f:
        seances = list(csv.DictReader(f))
    chemin = {x["id"]: x["path"] for x in seances}
    deja = {i for p in paires for i in (p["id_a"], p["id_b"])}
    pos, neg = temoins(seances, deja, rng)

    elems = [{"origine": p["id_paire"], "type": "paire R3", "id_a": p["id_a"], "id_b": p["id_b"]} for p in paires]
    elems += [{"origine": f"TP{k:02d}", "type": "temoin positif probable", "id_a": x["id"], "id_b": y["id"]} for k, (x, y) in enumerate(pos, 1)]
    elems += [{"origine": f"TN{k:02d}", "type": "temoin negatif", "id_a": x["id"], "id_b": y["id"]} for k, (x, y) in enumerate(neg, 1)]
    rng.shuffle(elems)
    for k, e in enumerate(elems, 1):
        e["id_revue"] = f"R{k:02d}"
    ecrire_csv(DEST / CLE, elems, ["id_revue", "origine", "type", "id_a", "id_b"])

    rel = os.path.relpath(Path(a.root), DEST).replace("\\", "/")
    consigne = ("Jugez <b>seul</b>, sans parler des paires avec les autres membres avant d'avoir telecharge votre grille. "
                "N'ouvrez pas <code>cle_revue.csv</code>, ni les fichiers de <code>out/r3/inspection/</code>. "
                "Certaines paires sont des temoins de controle : jugez-les comme les autres.")
    for lecteur in (1, 2):
        r2 = random.Random(GRAINE + lecteur)
        ordre = elems[:]; r2.shuffle(ordre)
        items = []
        for e in ordre:
            ga, gb = f"{rel}/{chemin[e['id_a']]}", f"{rel}/{chemin[e['id_b']]}"
            if r2.random() < 0.5:
                ga, gb = gb, ga
            items.append((e["id_revue"], ga, gb, ""))
        page(f"lecteur {lecteur}", f"grille_lecteur_{lecteur}", consigne, items, DEST / f"revue_lecteur_{lecteur}.html")
    print(f"{len(elems)} paires a juger (60 paires R3 + {len(pos)} temoins positifs probables + {len(neg)} temoins negatifs)")
    print(f"pages : {DEST}/revue_lecteur_1.html et revue_lecteur_2.html ; cle : {DEST / CLE} (a ne pas ouvrir)")


def lire_grille(n):
    f = DEST / f"grille_lecteur_{n}.csv"
    if not f.exists():
        raise SystemExit(f"ERREUR: {f} manquant (telecharger la grille depuis revue_lecteur_{n}.html)")
    g = {r["id_revue"]: r for r in lire_csv(f)}
    vides = [i for i, r in g.items() if r["verdict"].strip().upper() not in CODES]
    if vides:
        raise SystemExit(f"ERREUR: grille du lecteur {n} incomplete ou invalide : {vides}")
    return g


def comparer(a):
    cle = lire_csv(DEST / CLE)
    g1, g2 = lire_grille(1), lire_grille(2)
    if (DEST / "arbitrage.csv").exists():
        raise SystemExit("ERREUR: arbitrage.csv existe deja ; rien n'a ete ecrit.")
    with open(a.seances, newline="", encoding="utf-8") as f:
        chemin = {x["id"]: x["path"] for x in csv.DictReader(f)}
    rel = os.path.relpath(Path(a.root), DEST).replace("\\", "/")
    lignes, items = [], []
    for e in cle:
        i, r1, r2 = e["id_revue"], g1[e["id_revue"]], g2[e["id_revue"]]
        v1, v2 = r1["verdict"].strip().upper(), r2["verdict"].strip().upper()
        div = v1 != v2
        lignes.append({"id_revue": i, "verdict_1": v1, "verdict_2": v2, "contexte_1": r1["contexte_identique"],
                       "contexte_2": r2["contexte_identique"], "commentaire_1": r1["commentaire"], "commentaire_2": r2["commentaire"],
                       "divergence": "oui" if div else "non", "verdict_arbitre": "", "justification_arbitre": ""})
        if div:
            items.append((i, f"{rel}/{chemin[e['id_a']]}", f"{rel}/{chemin[e['id_b']]}",
                          f'<div class="init">Lecteur 1 : <b>{v1}</b> ({html.escape(r1["commentaire"])}) &nbsp;|&nbsp; '
                          f'Lecteur 2 : <b>{v2}</b> ({html.escape(r2["commentaire"])})</div>'))
    ecrire_csv(DEST / "arbitrage.csv", lignes, list(lignes[0]))
    consigne = ("Vous etes l'<b>arbitre</b> : vous n'avez pas fait de grille. Pour chaque divergence, les deux jugements initiaux "
                "sont affiches ; ils restent conserves tels quels. Choisissez le verdict final (regle de prudence ; IN si le doute persiste) "
                "et justifiez-le. Recopiez ensuite vos verdicts dans les colonnes <code>verdict_arbitre</code> et "
                "<code>justification_arbitre</code> de <code>arbitrage.csv</code>, ou deposez le fichier telecharge.")
    page("arbitre", "grille_arbitre", consigne, items, DEST / "revue_arbitre.html")
    print(f"{len(items)} divergence(s) sur {len(lignes)} ; arbitrage.csv et revue_arbitre.html ecrits dans {DEST}")


def kappa(a, b, codes=CODES):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in codes) / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po


def synthese(a):
    cle = {e["id_revue"]: e for e in lire_csv(DEST / CLE)}
    arb = lire_csv(DEST / "arbitrage.csv")
    f_arb = DEST / "grille_arbitre.csv"                  # grille telechargee depuis la page de l'arbitre, si utilisee
    depuis_page = {r["id_revue"]: r for r in lire_csv(f_arb)} if f_arb.exists() else {}
    finaux, manquants = {}, []
    for r in arb:
        if r["divergence"] == "non":
            finaux[r["id_revue"]] = (r["verdict_1"], "accord")
        else:
            v = (r["verdict_arbitre"] or depuis_page.get(r["id_revue"], {}).get("verdict", "")).strip().upper()
            if v not in CODES:
                manquants.append(r["id_revue"])
            finaux[r["id_revue"]] = (v, "arbitrage")
    if manquants:
        raise SystemExit(f"ERREUR: divergences non arbitrees : {manquants}")

    reels = [r for r in arb if cle[r["id_revue"]]["type"] == "paire R3"]
    k, po = kappa([r["verdict_1"] for r in reels], [r["verdict_2"] for r in reels])
    bin_ = lambda v: "fuite" if v in ("MF", "MP") else v
    kb, pob = kappa([bin_(r["verdict_1"]) for r in reels], [bin_(r["verdict_2"]) for r in reels], ("fuite", "PD", "IN"))

    with open("out/r3/inspection/verdicts_finaux.csv", newline="", encoding="utf-8") as f:
        d20 = {r["id_paire"]: r for r in csv.DictReader(f)}
    sortie = []
    for r in reels:
        o = cle[r["id_revue"]]["origine"]
        sortie.append({"id_paire": o, "id_revue": r["id_revue"], "verdict_lecteur_1": r["verdict_1"], "verdict_lecteur_2": r["verdict_2"],
                       "verdict_final": finaux[r["id_revue"]][0], "mode": finaux[r["id_revue"]][1],
                       "verdict_ia_D20": d20[o]["verdict_final"], "signal_sift": d20[o]["signal_automatique"]})
    sortie.sort(key=lambda x: x["id_paire"])
    ecrire_csv(DEST / "verdicts_revue.csv", sortie, list(sortie[0]), sep=",")

    tem = {}
    for typ in ("temoin negatif", "temoin positif probable"):
        ids = [i for i, e in cle.items() if e["type"] == typ]
        tem[typ] = {f"lecteur_{n}": Counter(next(r for r in arb if r["id_revue"] == i)[f"verdict_{n}"] for i in ids) for n in (1, 2)}
    rep = Counter(x["verdict_final"] for x in sortie)
    accord_d20 = sum(x["verdict_final"] == x["verdict_ia_D20"] for x in sortie)
    L = ["# R3 : synthese de la revue humaine (D21)", "",
         "Deux lecteurs separes, a l'aveugle de la partition, des verdicts de l'assistant IA et des scores SIFT ; arbitrage par le troisieme membre.", "",
         "| Mesure | Valeur |", "|---|---|",
         f"| Paires R3 jugees | {len(sortie)} / 60 |",
         f"| Accord brut entre lecteurs (4 codes) | {po:.1%} |",
         f"| Kappa de Cohen (4 codes) | {k:.2f} |",
         f"| Kappa de Cohen (fuite MF+MP / PD / IN) | {kb:.2f} |",
         f"| Divergences arbitrees | {sum(x['mode'] == 'arbitrage' for x in sortie)} |",
         f"| Repartition finale | {', '.join(f'{c} : {rep.get(c, 0)}' for c in CODES)} |",
         f"| Paires indeterminees (IN), gardees comme telles | {rep.get('IN', 0)} |",
         f"| Accord verdict final humain / verdict IA (D20) | {accord_d20} / {len(sortie)} |", "",
         "## Temoins (jugement des lecteurs avant arbitrage)", "",
         "| Temoins | Lecteur 1 | Lecteur 2 |", "|---|---|---|"]
    for typ, v in tem.items():
        L.append(f"| {typ} ({N_TEMOINS}) | {dict(v['lecteur_1'])} | {dict(v['lecteur_2'])} |")
    L += ["", "Specificite = part des temoins negatifs jugee PD ; les temoins positifs ne sont que **probables** "
          "(meme appareil, moins de 10 s) : leur taux de MF/MP est une indication de sensibilite, pas une mesure exacte.", "",
          "Estimation du taux de fuite : `out/r3/estimation_revue_humaine.md` (meme methode que `estimation_r3.py`)."]
    (DEST / "synthese_revue.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    subprocess.run([sys.executable, "estimation_r3.py", "--verdicts", str(DEST / "verdicts_revue.csv"),
                    "--out", "out/r3/estimation_revue_humaine"], check=True)


def etat(a):
    """Etat descriptif des grilles recues (avant arbitrage) : repartitions, temoins, accord. Ne decide rien."""
    cle = {e["id_revue"]: e for e in lire_csv(DEST / CLE)}
    g = {n: {r["id_revue"]: r for r in lire_csv(f)} for n, f in ((1, a.grille1), (2, a.grille2))}
    code = lambda n, i: g[n][i]["verdict"].strip().upper() or "vide"
    types = ("temoin negatif", "temoin positif probable", "paire R3")
    ids = {t: [i for i, e in cle.items() if e["type"] == t] for t in types}
    reels = ids["paire R3"]
    complets = [i for i in reels if code(1, i) in CODES and code(2, i) in CODES]
    k, po = kappa([code(1, i) for i in complets], [code(2, i) for i in complets])
    bin_ = lambda v: "fuite" if v in ("MF", "MP") else v
    kb, _ = kappa([bin_(code(1, i)) for i in complets], [bin_(code(2, i)) for i in complets], ("fuite", "PD", "IN"))
    rep = lambda n, t: Counter(code(n, i) for i in ids[t])
    fmt = lambda c: ", ".join(f"{x} : {c.get(x, 0)}" for x in CODES + ("vide",) if c.get(x, 0))
    spec = {n: rep(n, "temoin negatif").get("PD", 0) for n in (1, 2)}
    faux = {n: sum(rep(n, "temoin negatif").get(x, 0) for x in ("MF", "MP")) for n in (1, 2)}
    L = ["# R3 : etat de la revue humaine (D21) au " + a.date + ", avant arbitrage", "",
         "**Document descriptif.** Les grilles sont lues telles que recues (`out/r3/revue_humaine/recues/`). "
         "Aucun verdict n'est modifie, aucun arbitrage n'est fait, aucune estimation de fuite n'en est tiree.", "",
         "| | Lecteur 1 | Lecteur 2 |", "|---|---|---|",
         f"| 60 paires R3 | {fmt(rep(1, 'paire R3'))} | {fmt(rep(2, 'paire R3'))} |",
         f"| 10 temoins negatifs (reponse attendue : PD, ou IN) | {fmt(rep(1, 'temoin negatif'))} | {fmt(rep(2, 'temoin negatif'))} |",
         f"| 10 temoins positifs probables | {fmt(rep(1, 'temoin positif probable'))} | {fmt(rep(2, 'temoin positif probable'))} |",
         f"| Specificite sur les temoins negatifs (PD / 10) | {spec[1]} / 10 | {spec[2]} / 10 |",
         f"| Temoins negatifs juges MF ou MP (erreurs franches) | {faux[1]} / 10 | {faux[2]} / 10 |", "",
         f"Accord entre lecteurs sur les {len(complets)} paires R3 jugees par les deux : {round(po * len(complets))} / {len(complets)} "
         f"({po:.0%}) ; kappa de Cohen {k:.2f} (4 codes), {kb:.2f} (fuite / PD / IN).", ""]
    (DEST / f"etat_revue_{a.date}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["preparer", "comparer", "synthese", "etat"])
    ap.add_argument("--grille1", default=str(DEST / "grille_lecteur_1.csv"))
    ap.add_argument("--grille2", default=str(DEST / "grille_lecteur_2.csv"))
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--paires", default="out/r3/paires_frontiere.csv")
    ap.add_argument("--seances", default="out/r4/seances_long2023.csv")
    ap.add_argument("--root", default="data/long2023")
    a = ap.parse_args()
    {"preparer": preparer, "comparer": comparer, "synthese": synthese, "etat": etat}[a.action](a)


if __name__ == "__main__":
    main()
