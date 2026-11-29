# R9 : premier essai FP32 sur le Samsung A52

Accord des classes téléphone / PC : **10/10** · écart max des logits téléphone / LiteRT PC : **1.94e-05** · téléphone / Keras : 1.72e-05

| Image | Vraie classe | Classe PC | Classe téléphone | Écart max logits |
|---|---|---|---|---|
| entree_00.bin | brown_rust | brown_rust | brown_rust | 8.52e-06 |
| entree_01.bin | brown_rust | yellow_rust | yellow_rust | 8.24e-06 |
| entree_02.bin | healthy | healthy | healthy | 3.98e-06 |
| entree_03.bin | healthy | healthy | healthy | 5.84e-06 |
| entree_04.bin | powdery_mildew | powdery_mildew | powdery_mildew | 8.78e-06 |
| entree_05.bin | powdery_mildew | powdery_mildew | powdery_mildew | 1.94e-05 |
| entree_06.bin | septoria | septoria | septoria | 1.49e-05 |
| entree_07.bin | septoria | septoria | septoria | 9.38e-06 |
| entree_08.bin | yellow_rust | yellow_rust | yellow_rust | 1.21e-05 |
| entree_09.bin | yellow_rust | powdery_mildew | powdery_mildew | 9.07e-06 |

Latence (100 mesures) :
```
{
 "4_threads": {
  "mesures": 100,
  "min_ms": 11.738,
  "max_ms": 13.516,
  "moyenne_ms": 12.5959,
  "ecart_type_ms": 0.498,
  "mediane_ms": 12.612,
  "p95_ms": 13.383,
  "memoire_pic_mo": 37.6641
 },
 "1_thread": {
  "mesures": 100,
  "min_ms": 25.168,
  "max_ms": 26.237,
  "moyenne_ms": 25.561400000000003,
  "ecart_type_ms": 0.235,
  "mediane_ms": 25.555,
  "p95_ms": 26.032,
  "memoire_pic_mo": 37.6211
 }
}
```
