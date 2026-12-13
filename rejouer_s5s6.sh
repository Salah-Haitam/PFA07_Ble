#!/usr/bin/env bash
# Rejeu des entrainements de la campagne S5-S6 (expertise S8, recommandation 4), dans le conteneur GPU du 22/11 :
#   docker run --rm --gpus all -v "<chemin>/projet:/work" -v "<chemin>/projet/.keras_cache:/root/.keras" -w /work \
#       pfa07-gpu:2026-11-22 bash rejouer_s5s6.sh
# Memes commandes que lancer_s5s6.sh, sorties dans out/s8/rejeu_s5s6/ (les resultats d'origine ne sont pas touches).
# Un entrainement deja rejoue est saute. Comparaison ensuite : python comparer_rejeu.py
set -u
SPL=out/long2023_seances60; OUT=out/s8/rejeu_s5s6; ROOT=data/long2023
GRAINES="${GRAINES:-42 43 44 45 46}"
mkdir -p $OUT
journal() { echo "[$(date -u '+%F %T') UTC] $*" | tee -a $OUT/rejeu.log; }
journal "debut rejeu | commit ${GIT_COMMIT:-inconnu} | graines $GRAINES"
for s in $GRAINES; do
  d=$OUT/e0/seed_$s
  if [ -f $d/metriques_internes.json ]; then journal "E0 seed $s deja rejoue"; else
    mkdir -p $d; python train_cnn_e0.py --root $ROOT --splits $SPL --out $d --seed $s > $d/entrainement.log 2>&1
    journal "E0 seed $s code=$?"; fi
  for arch in mobilenetv3 efficientnetb0; do
    [ $arch = mobilenetv3 ] && nom=e1_mobilenetv3 || nom=e2_efficientnetb0
    d=$OUT/$nom/seed_$s
    if [ -f $d/resume.json ]; then journal "$nom seed $s deja rejoue"; else
      mkdir -p $d; python train_transfert.py --arch $arch --root $ROOT --splits $SPL --out $d --seed $s > $d/entrainement.log 2>&1
      journal "$nom seed $s code=$?"; fi
  done
done
journal "fin rejeu"
