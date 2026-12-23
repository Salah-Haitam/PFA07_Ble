#!/usr/bin/env bash
# Campagne S8 (docs/protocole_S8_v3.md, § 11), dans le conteneur GPU, depuis le dossier projet :
#   docker run --rm --gpus all -e ACCORD_ENCADRANT=<date du courriel d'accord> -e GIT_COMMIT=$(git rev-parse HEAD) \
#       -v "<chemin>/projet:/work" -v "<chemin>/projet/.keras_cache:/root/.keras" -w /work pfa07-gpu:2026-11-22 bash lancer_s8.sh
# VERROU : la campagne ne demarre pas sans ACCORD_ENCADRANT (expertise S9, Q3 : accord sur les documents, decision D22
# et adoption du protocole v3 sont des conditions prealables). Reprise possible : un entrainement fait est saute.
# Le test interne n'est lu qu'a l'etape 6, pour le seul modele retenu ; Getachew n'est jamais lu ici.
set -u
if [ -z "${ACCORD_ENCADRANT:-}" ]; then
  echo "REFUS : ACCORD_ENCADRANT n'est pas renseigne. Voir docs/protocole_S8_v3.md (conditions prealables)."; exit 2; fi
SPL=out/long2023_composantes300; ROOT=data/long2023; OUT=out/s9/campagne
GRAINES="42 43 44 45 46"
mkdir -p $OUT
journal() { echo "[$(date -u '+%F %T') UTC] $*" | tee -a $OUT/campagne.log; }
(cd $SPL && sha256sum -c --quiet SHA256SUMS) || { journal "manifestes D22 modifies : arret"; exit 3; }
journal "debut | commit ${GIT_COMMIT:-inconnu} | accord encadrant ${ACCORD_ENCADRANT} | partition $SPL"

entrainer() {   # $1 = dossier de la variante, $2.. = options
  local nom=$1; shift
  for s in $GRAINES; do
    d=$OUT/$nom/seed_$s
    if [ -f $d/resume.json ]; then journal "$nom seed $s deja fait"; continue; fi
    mkdir -p $d
    python train_transfert.py --arch mobilenetv3 --root $ROOT --splits $SPL --out $d --seed $s --sans-test "$@" > $d/entrainement.log 2>&1
    code=$?
    if [ $code -ne 0 ] && [ ! -f $d/relance ]; then            # une seule relance apres panne, consignee
      journal "$nom seed $s PANNE code=$code : relance unique"; mv $d/entrainement.log $d/panne_1.log; touch $d/relance
      python train_transfert.py --arch mobilenetv3 --root $ROOT --splits $SPL --out $d --seed $s --sans-test "$@" > $d/entrainement.log 2>&1
      code=$?
    fi
    journal "$nom seed $s code=$code $(grep RESUME $d/entrainement.log)"
  done
}

# 2. reference et seuil (gele avant toute variante)
entrainer reference
[ -f $OUT/seuil.json ] || python comparer_variantes.py seuil --dir $OUT | tee -a $OUT/campagne.log
journal "seuil gele : $(python -c "import json;print(json.load(open('$OUT/seuil.json'))['seuil_macro_f1'])")"

# 3. variantes A, B ; A+B seulement si A et B sont adoptees ; C
entrainer A --ponderation
entrainer B --augmentation
python comparer_variantes.py decision --dir $OUT --seances out/r4/seances_long2023.csv > /dev/null
if python -c "import json,sys;d=json.load(open('$OUT/decision.json'));a={l['variante']:l['adoptee'] for l in d['variantes']};sys.exit(0 if a.get('A') and a.get('B') else 1)"; then
  entrainer AB --ponderation --augmentation
else journal "A+B non lancee (A et B ne sont pas adoptees toutes les deux)"; fi
entrainer C --sans-imagenet

# 4. decision
python comparer_variantes.py decision --dir $OUT --seances out/r4/seances_long2023.csv > $OUT/decision_console.txt
RET=$(python -c "import json;print(json.load(open('$OUT/decision.json'))['modele_retenu'])")
case "$RET" in "A") DR=A;; "B") DR=B;; "A+B") DR=AB;; *) DR=reference;; esac
journal "modele retenu : $RET ($OUT/$DR)"

# 5. H5 (ajustement et gel), H2, quantification : validation seulement
[ -f out/s9/h5/calibration_gelee.json ] || python h5_calibration.py ajuster --preds "$OUT/$DR/seed_*/degel/predictions_val.csv" --metadata $SPL/metadata.csv --out out/s9/h5 > /dev/null; journal "H5 code=$?"
[ -f out/s9/h2/h2.json ] || python h2_robustesse.py --modeles "$OUT/$DR/seed_*/degel/modele.keras" --root $ROOT --splits $SPL --partition val --out out/s9/h2 > /dev/null; journal "H2 code=$?"
[ -f out/s9/quantification/calibration_int8.csv ] || python quantifier.py manifeste --root $ROOT --splits $SPL --seances out/r4/seances_long2023.csv --out out/s9/quantification
[ -f out/s9/quantification/quantification.json ] || python quantifier.py exporter --modeles "$OUT/$DR/seed_*/degel/modele.keras" --root $ROOT --splits $SPL \
  --manifeste out/s9/quantification/calibration_int8.csv --calibration-h5 out/s9/h5/calibration_gelee.json --out out/s9/quantification > /dev/null
journal "quantification code=$?"
journal "ARRET AVANT LE TEST : commiter decision.json, calibration_gelee.json, h2, quantification, puis lancer l'etape 6 :"
journal "  ETAPE=test bash lancer_s8.sh"

# 6. lecture unique du test interne (modele retenu), seulement sur demande explicite apres le commit
if [ "${ETAPE:-}" = "test" ]; then
  for s in $GRAINES; do
    python evaluer_modele.py --modele $OUT/$DR/seed_$s/degel/modele.keras --root $ROOT --splits $SPL --partition test
  done
  python h5_calibration.py appliquer --preds "$OUT/$DR/seed_*/degel/predictions_test.csv" --gelee out/s9/h5/calibration_gelee.json --out out/s9/h5_test > /dev/null
  python h2_robustesse.py --modeles "$OUT/$DR/seed_*/degel/modele.keras" --root $ROOT --splits $SPL --partition test --out out/s9/h2_test > /dev/null
  journal "test interne lu (descriptif) : ajouter la ligne au journal docs/journal_consultations_test.md"
fi
journal "fin"
