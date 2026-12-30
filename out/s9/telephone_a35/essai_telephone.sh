#!/system/bin/sh
# Mesures exploratoires A52 (avenant S8 v3). Execute SUR le telephone : sh essai_telephone.sh <session>
cd /data/local/tmp/pfa07_s9 || exit 1
S=$1; D=session_$S; mkdir -p $D
B=./benchmark_model
etat() { echo "$1 $(date +%Y-%m-%dT%H:%M:%S) $(dumpsys battery | grep -E ' level:| temperature:' | tr -d ' ' | tr '\n' ' ')avion=$(settings get global airplane_mode_on) $(dumpsys power | grep -m1 mWakefulness= | tr -d ' ')" >> $D/etat.txt; }
etat debut
echo "$(getprop ro.product.model) | Android $(getprop ro.build.version.release) | $(getprop ro.soc.model) | $(getprop ro.build.fingerprint)" > $D/appareil.txt
# --- fp32
X=true; $B --graph=modele_fp32.tflite --num_threads=4 --num_runs=1 --warmup_runs=0 > $D/essai_fp32.txt 2>&1 || X=false
echo "fp32 xnnpack=$X" >> $D/delegue.txt
for i in $(seq -w 0 49); do
  $B --graph=modele_fp32.tflite --use_xnnpack=$X --num_threads=4 --num_runs=1 --warmup_runs=1 --input_layer='serving_default_image_0_255:0' --input_layer_shape=1,224,224,3 --input_layer_value_files="serving_default_image_0_255::0:entrees/entree_$i.bin" --output_filepath=$D/sortie_fp32_$i.bin > $D/log_fp32_$i.txt 2>&1 || echo "fp32 image $i : code $?" >> $D/erreurs.txt
done
for t in 4 1; do
  $B --graph=modele_fp32.tflite --use_xnnpack=$X --num_threads=$t --num_runs=100 --warmup_runs=10 --report_peak_memory_footprint=true > $D/latence_fp32_${t}t.txt 2>&1
done
echo "fp32 fait"
# --- fp16
X=true; $B --graph=modele_fp16.tflite --num_threads=4 --num_runs=1 --warmup_runs=0 > $D/essai_fp16.txt 2>&1 || X=false
echo "fp16 xnnpack=$X" >> $D/delegue.txt
for i in $(seq -w 0 49); do
  $B --graph=modele_fp16.tflite --use_xnnpack=$X --num_threads=4 --num_runs=1 --warmup_runs=1 --input_layer='serving_default_image_0_255:0' --input_layer_shape=1,224,224,3 --input_layer_value_files="serving_default_image_0_255::0:entrees/entree_$i.bin" --output_filepath=$D/sortie_fp16_$i.bin > $D/log_fp16_$i.txt 2>&1 || echo "fp16 image $i : code $?" >> $D/erreurs.txt
done
for t in 4 1; do
  $B --graph=modele_fp16.tflite --use_xnnpack=$X --num_threads=$t --num_runs=100 --warmup_runs=10 --report_peak_memory_footprint=true > $D/latence_fp16_${t}t.txt 2>&1
done
echo "fp16 fait"
# --- int8
X=true; $B --graph=modele_int8.tflite --num_threads=4 --num_runs=1 --warmup_runs=0 > $D/essai_int8.txt 2>&1 || X=false
echo "int8 xnnpack=$X" >> $D/delegue.txt
for i in $(seq -w 0 49); do
  $B --graph=modele_int8.tflite --use_xnnpack=$X --num_threads=4 --num_runs=1 --warmup_runs=1 --input_layer='serving_default_image_0_255:0' --input_layer_shape=1,224,224,3 --input_layer_value_files="serving_default_image_0_255::0:entrees/entree_$i.bin" --output_filepath=$D/sortie_int8_$i.bin > $D/log_int8_$i.txt 2>&1 || echo "int8 image $i : code $?" >> $D/erreurs.txt
done
for t in 4 1; do
  $B --graph=modele_int8.tflite --use_xnnpack=$X --num_threads=$t --num_runs=100 --warmup_runs=10 --report_peak_memory_footprint=true > $D/latence_int8_${t}t.txt 2>&1
done
echo "int8 fait"
etat fin
echo "session $S finie"
