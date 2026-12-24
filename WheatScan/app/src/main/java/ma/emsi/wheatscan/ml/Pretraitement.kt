package ma.emsi.wheatscan.ml

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.exifinterface.media.ExifInterface
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/** Image RGB 8 bits, un pixel par entier 0x00RRGGBB, ligne par ligne. */
class ImageRgb(val largeur: Int, val hauteur: Int, val pixels: IntArray)

/**
 * Pretraitement identique a celui de l'entrainement (TensorFlow, contrat android_contrat.json) :
 *  1. decodage en RGB 8 bits, canal alpha ignore (comme tf.io.decode_image(channels=3)), sans conversion de couleurs ;
 *  2. orientation EXIF appliquee (photos de l'appareil photo) ;
 *  3. redimensionnement bilineaire de l'image ENTIERE en 224 x 224, sans antialias ni recadrage, avec la convention
 *     des demi-pixels de tf.image.resize (half_pixel_centers) : meme formule que le noyau ResizeBilinear de TensorFlow ;
 *  4. tenseur float32 NHWC, ordre RGB, pixels bruts [0, 255] (E1 : normalisation integree au modele) ou / 255 (E0).
 */
object Pretraitement {

    private val DECALAGES = intArrayOf(16, 8, 0)   // R, G, B dans 0x00RRGGBB

    fun charger(context: Context, uri: Uri): ImageRgb {
        val options = BitmapFactory.Options().apply {
            inPreferredConfig = Bitmap.Config.ARGB_8888
            inPremultiplied = false   // valeurs RGB brutes meme si le PNG a un canal alpha
        }
        val bitmap = context.contentResolver.openInputStream(uri).use { BitmapFactory.decodeStream(it, null, options) }
            ?: throw IllegalArgumentException("Image illisible")
        val orientation = runCatching {
            context.contentResolver.openInputStream(uri).use { ExifInterface(it!!) }
                .getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)
        }.getOrDefault(ExifInterface.ORIENTATION_NORMAL)
        return orienter(depuisBitmap(bitmap).also { bitmap.recycle() }, orientation)
    }

    /** Lit les octets bruts du bitmap (copyPixelsToBuffer : ni conversion de couleurs, ni premultiplication). */
    fun depuisBitmap(bitmap: Bitmap): ImageRgb {
        val w = bitmap.width; val h = bitmap.height
        val octets = ByteBuffer.allocate(bitmap.rowBytes * h)
        bitmap.copyPixelsToBuffer(octets)
        val b = octets.array(); val px = IntArray(w * h)
        for (y in 0 until h) {
            var o = y * bitmap.rowBytes
            for (x in 0 until w) {   // ARGB_8888 en memoire : R, G, B, A
                px[y * w + x] = ((b[o].toInt() and 0xFF) shl 16) or ((b[o + 1].toInt() and 0xFF) shl 8) or (b[o + 2].toInt() and 0xFF)
                o += 4
            }
        }
        return ImageRgb(w, h, px)
    }

    /** Applique l'orientation EXIF (rotations et miroirs) sur les pixels. */
    fun orienter(im: ImageRgb, orientation: Int): ImageRgb {
        val w = im.largeur; val h = im.hauteur
        val (nw, nh) = when (orientation) {
            ExifInterface.ORIENTATION_ROTATE_90, ExifInterface.ORIENTATION_ROTATE_270,
            ExifInterface.ORIENTATION_TRANSPOSE, ExifInterface.ORIENTATION_TRANSVERSE -> h to w
            else -> w to h
        }
        if (orientation == ExifInterface.ORIENTATION_NORMAL || orientation == ExifInterface.ORIENTATION_UNDEFINED) return im
        val out = IntArray(nw * nh); val p = im.pixels
        // Indice du pixel source pour chaque pixel de sortie (x, y) : calcul entier, aucune allocation par pixel.
        for (y in 0 until nh) {
            val base = y * nw
            for (x in 0 until nw) {
                out[base + x] = p[when (orientation) {
                    ExifInterface.ORIENTATION_FLIP_HORIZONTAL -> y * w + (w - 1 - x)
                    ExifInterface.ORIENTATION_ROTATE_180 -> (h - 1 - y) * w + (w - 1 - x)
                    ExifInterface.ORIENTATION_FLIP_VERTICAL -> (h - 1 - y) * w + x
                    ExifInterface.ORIENTATION_TRANSPOSE -> x * w + y
                    ExifInterface.ORIENTATION_ROTATE_90 -> (h - 1 - x) * w + y
                    ExifInterface.ORIENTATION_TRANSVERSE -> (h - 1 - x) * w + (w - 1 - y)
                    ExifInterface.ORIENTATION_ROTATE_270 -> x * w + (w - 1 - y)
                    else -> y * w + x
                }]
            }
        }
        return ImageRgb(nw, nh, out)
    }

    /**
     * Bilineaire de tf.image.resize (antialias=False, half_pixel_centers=True), calcule en float32 dans le meme ordre
     * que TensorFlow : in = (out + 0,5) * echelle - 0,5 ; bas = max(floor(in), 0) ; haut = min(ceil(in), taille - 1).
     */
    fun redimensionner(im: ImageRgb, taille: Int): FloatArray {
        val w = im.largeur; val h = im.hauteur
        val ex = w.toFloat() / taille; val ey = h.toFloat() / taille
        val x0 = IntArray(taille); val x1 = IntArray(taille); val lx = FloatArray(taille)
        for (x in 0 until taille) {
            val v = (x.toFloat() + 0.5f) * ex - 0.5f
            x0[x] = max(floor(v).toInt(), 0); x1[x] = min(ceil(v).toInt(), w - 1); lx[x] = v - floor(v)
        }
        val out = FloatArray(taille * taille * 3)
        val p = im.pixels
        for (y in 0 until taille) {
            val v = (y.toFloat() + 0.5f) * ey - 0.5f
            val y0 = max(floor(v).toInt(), 0); val y1 = min(ceil(v).toInt(), h - 1); val ly = v - floor(v)
            for (x in 0 until taille) {
                val a = p[y0 * w + x0[x]]; val b = p[y0 * w + x1[x]]; val c = p[y1 * w + x0[x]]; val d = p[y1 * w + x1[x]]
                var o = (y * taille + x) * 3
                for (dec in DECALAGES) {
                    val tl = ((a shr dec) and 0xFF).toFloat(); val tr = ((b shr dec) and 0xFF).toFloat()
                    val bl = ((c shr dec) and 0xFF).toFloat(); val br = ((d shr dec) and 0xFF).toFloat()
                    val top = tl + (tr - tl) * lx[x]
                    val bottom = bl + (br - bl) * lx[x]
                    out[o++] = top + (bottom - top) * ly
                }
            }
        }
        return out
    }

    /** Tenseur d'entree 1 x taille x taille x 3, float32, ordre natif (ce qu'attend l'interpreteur). */
    fun versTenseur(valeurs: FloatArray, diviserPar255: Boolean): ByteBuffer {
        val buf = ByteBuffer.allocateDirect(valeurs.size * 4).order(ByteOrder.nativeOrder())
        val fb = buf.asFloatBuffer()
        if (diviserPar255) for (v in valeurs) fb.put(v / 255f) else fb.put(valeurs)
        buf.rewind()
        return buf
    }

    /**
     * Controle de qualite AVANT le diagnostic (le modele, non calibre, donne une classe tres confiante meme pour une
     * image noire). Luminance Y = 0,299 R + 0,587 G + 0,114 B sur un pixel sur 4 en x et en y. Seuils fixes sur les
     * 999 images de Long 2023 (moyenne 49 a 175, ecart-type >= 17) : aucune n'est rejetee.
     * Renvoie un message si la photo est inutilisable, sinon null.
     */
    fun controlerQualite(im: ImageRgb): String? {
        var s = 0.0; var s2 = 0.0; var n = 0
        for (y in 0 until im.hauteur step 4) for (x in 0 until im.largeur step 4) {
            val p = im.pixels[y * im.largeur + x]
            val l = 0.299 * ((p shr 16) and 0xFF) + 0.587 * ((p shr 8) and 0xFF) + 0.114 * (p and 0xFF)
            s += l; s2 += l * l; n++
        }
        val moyenne = s / n; val ecart = kotlin.math.sqrt(maxOf(s2 / n - moyenne * moyenne, 0.0))
        return when {
            moyenne < 25 -> "Photo trop sombre : l'objectif est peut-être couvert. Reprenez la photo à la lumière."
            moyenne > 235 -> "Photo trop claire (surexposée). Évitez le soleil direct sur la feuille."
            ecart < 10 -> "Image trop uniforme : aucune feuille n'est visible. Centrez la feuille dans le cadre."
            else -> null
        }
    }

    /** Apercu affichable (premultiplie, cote max 1024 px) construit depuis les pixels deja orientes. */
    fun apercu(im: ImageRgb, coteMax: Int = 1024): Bitmap {
        val opaque = IntArray(im.pixels.size) { im.pixels[it] or (0xFF shl 24) }
        val bmp = Bitmap.createBitmap(opaque, im.largeur, im.hauteur, Bitmap.Config.ARGB_8888)
        val r = coteMax.toFloat() / max(im.largeur, im.hauteur)
        return if (r >= 1f) bmp else Bitmap.createScaledBitmap(bmp, (im.largeur * r).toInt(), (im.hauteur * r).toInt(), true)
            .also { bmp.recycle() }
    }
}
