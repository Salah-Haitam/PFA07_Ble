#!/usr/bin/env bash
# Mesures exploratoires sur le telephone, depuis le PC : Galaxy A52 (D23, par defaut) ; Galaxy A35 (D24) : O=out/s9/telephone_a35 bash lancer_telephone.sh
# Prealable : python mesures_telephone.py preparer (dans le conteneur) ; telephone branche, debogage USB autorise.
# Envoie benchmark_model, les modeles et les 50 tenseurs ; lance 3 sessions separees de 5 minutes de repos ;
# garde l'ecran allume pendant la mesure puis retablit le reglage ; recupere les sorties dans $O/telephone/.
set -euo pipefail
cd "$(dirname "$0")"
ADB=${ADB:-./.outils_android/platform-tools/adb.exe}
O=${O:-out/s9/telephone}; T=/data/local/tmp/pfa07_s9; REPOS=${REPOS:-300}
export MSYS_NO_PATHCONV=1

$ADB get-state >/dev/null
$ADB shell "rm -rf $T && mkdir -p $T/entrees"
$ADB push .outils_android/benchmark_model $T/ >/dev/null
$ADB push $O/modeles/. $T/ >/dev/null
$ADB push $O/entrees/. $T/entrees/ >/dev/null
$ADB push $O/essai_telephone.sh $T/ >/dev/null
$ADB shell "chmod 755 $T/benchmark_model; ls $T/entrees | wc -l; ls -l $T"

AVANT=$($ADB shell settings get global stay_on_while_plugged_in | tr -d '\r')
trap '$ADB shell settings put global stay_on_while_plugged_in "${AVANT:-0}" >/dev/null 2>&1 || true' EXIT
$ADB shell svc power stayon usb
$ADB shell input keyevent KEYCODE_WAKEUP

for S in 1 2 3; do
  echo "== session $S : $(date +%H:%M:%S)"
  $ADB shell "sh $T/essai_telephone.sh $S"
  [ "$S" -lt 3 ] && { echo "== repos ${REPOS} s"; sleep "$REPOS"; }
done

rm -rf $O/telephone && mkdir -p $O/telephone
for S in 1 2 3; do $ADB pull $T/session_$S $O/telephone/ >/dev/null; done
echo "== recupere : $(ls $O/telephone)"
