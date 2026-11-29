#!/system/bin/sh
# R9 : premier essai FP32 sur le Samsung Galaxy A52 (execute SUR le telephone, dans /data/local/tmp/pfa07).
# 10 entrees fixes (validation) -> sorties binaires (logits), puis latence 4 threads et 1 thread (100 mesures).
cd /data/local/tmp/pfa07 || exit 1
B=./benchmark_model
M=modele_float32.tflite
IN='serving_default_image_0_255::0'   # le ':' du nom de tenseur s'echappe en '::' pour benchmark_model
echo "== appareil : $(getprop ro.product.model) | Android $(getprop ro.build.version.release) | $(getprop ro.soc.model)"
for i in 00 01 02 03 04 05 06 07 08 09; do
  $B --graph=$M --num_threads=4 --num_runs=1 --warmup_runs=1 \
     --input_layer='serving_default_image_0_255:0' --input_layer_shape=1,224,224,3 \
     --input_layer_value_files="$IN:entrees/entree_$i.bin" --output_filepath=sortie_$i.bin > log_$i.txt 2>&1
  echo "image $i : code $? | $(ls -l sortie_$i.bin 2>/dev/null | awk '{print $5}') octets"
done
[ "$1" = "images" ] && { echo "== fin (images seulement)"; exit 0; }
for t in 4 1; do
  $B --graph=$M --num_threads=$t --num_runs=100 --warmup_runs=10 --report_peak_memory_footprint=true > latence_${t}t.txt 2>&1
  echo "== latence $t thread(s) :"; grep -E "Inference timings|count=|[Pp]eak memory" latence_${t}t.txt
done
echo "== fin"
