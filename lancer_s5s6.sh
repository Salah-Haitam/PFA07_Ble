#!/usr/bin/env bash
# Campagne S5-S6 (docs/protocole_S5_S6.md) : E0, E1 MobileNetV3, E2 EfficientNet-B0 x 5 graines, puis comparaison,
# export LiteRT et benchmark (graine 42). A lancer dans le conteneur Docker, depuis le dossier projet :
#   docker run --rm -v "<chemin>/projet:/work" -v "<chemin>/projet/.keras_cache:/root/.keras" pfa07 bash lancer_s5s6.sh
# Reprise possible : un entrainement dont les sorties existent deja est saute.
set -u
SPL=out/long2023_seances60; OUT=out/s5s6; ROOT=data/long2023
GRAINES="${GRAINES:-42 43 44 45 46}"
mkdir -p $OUT
journal() { echo "[$(date '+%F %T')] $*" | tee -a $OUT/campagne.log; }
journal "debut campagne | commit ${GIT_COMMIT:-inconnu} | graines $GRAINES"
for s in $GRAINES; do
  d=$OUT/e0/seed_$s
  if [ -f $d/metriques_internes.json ]; then journal "E0 seed $s deja fait"; else
    mkdir -p $d; python train_cnn_e0.py --root $ROOT --splits $SPL --out $d --seed $s > $d/entrainement.log 2>&1
    journal "E0 seed $s code=$? $(grep -E '^macro-F1 test ' $d/entrainement.log)"; fi
  for arch in mobilenetv3 efficientnetb0; do
    [ $arch = mobilenetv3 ] && nom=e1_mobilenetv3 || nom=e2_efficientnetb0
    d=$OUT/$nom/seed_$s
    if [ -f $d/resume.json ]; then journal "$nom seed $s deja fait"; else
      mkdir -p $d; python train_transfert.py --arch $arch --root $ROOT --splits $SPL --out $d --seed $s > $d/entrainement.log 2>&1
      journal "$nom seed $s code=$? $(grep RESUME $d/entrainement.log)"; fi
  done
  python comparer_modeles.py --dir $OUT > /dev/null 2>&1 && journal "comparaison partielle mise a jour (graines jusqu'a $s)"
done
python comparer_modeles.py --dir $OUT > $OUT/comparaison_console.txt 2>&1; journal "comparaison finale code=$?"
python incertitude_par_seance.py --dir $OUT --metadata $SPL/metadata.csv --out out/r4_incertitude > /dev/null 2>&1; journal "R4 (S7) ecarts par graine et bootstrap par seance code=$?"
# export LiteRT + parite + benchmark (graine 42) : la taille et la latence ne dependent que de l'architecture
mkdir -p $OUT/export
for cfg in "e0/seed_42 cnn_e0_best.keras div255" "e1_mobilenetv3/seed_42/gel modele.keras brut" "e2_efficientnetb0/seed_42/gel modele.keras brut"; do
  set -- $cfg; d=$OUT/$1
  python export_tflite.py --root $ROOT --splits $SPL --out $d --modele $2 --normalisation $3 > $d/export.log 2>&1
  t=$(ls $d/*_float32.tflite | head -1)
  python benchmark_pc.py --model $t --threads 4 --runs 100 --repetitions 3 > $d/benchmark.log 2>&1
  journal "export+benchmark $1 code=$? $(grep -E 'mediane|P95' $d/benchmark.log | tr -s ' ' | tr '\n' ' ')"
done
journal "fin campagne"
