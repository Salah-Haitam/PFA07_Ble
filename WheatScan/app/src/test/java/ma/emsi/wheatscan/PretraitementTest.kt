package ma.emsi.wheatscan

import androidx.exifinterface.media.ExifInterface as E
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.ImageRgb
import ma.emsi.wheatscan.ml.Prediction
import ma.emsi.wheatscan.ml.Pretraitement
import ma.emsi.wheatscan.ml.TFLiteClassifier
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Tests sur la JVM (sans telephone) : orientations EXIF, bilineaire TensorFlow, softmax, calibration et abstention (H5). */
class PretraitementTest {

    // Image 3 x 2 :  1 2 3
    //                4 5 6
    private val im = ImageRgb(3, 2, intArrayOf(1, 2, 3, 4, 5, 6))

    private fun o(orientation: Int) = Pretraitement.orienter(im, orientation).let { Triple(it.largeur, it.hauteur, it.pixels.toList()) }

    @Test fun orientations() {
        assertEquals(Triple(3, 2, listOf(1, 2, 3, 4, 5, 6)), o(E.ORIENTATION_NORMAL))
        assertEquals(Triple(3, 2, listOf(3, 2, 1, 6, 5, 4)), o(E.ORIENTATION_FLIP_HORIZONTAL))
        assertEquals(Triple(3, 2, listOf(6, 5, 4, 3, 2, 1)), o(E.ORIENTATION_ROTATE_180))
        assertEquals(Triple(3, 2, listOf(4, 5, 6, 1, 2, 3)), o(E.ORIENTATION_FLIP_VERTICAL))
        assertEquals(Triple(2, 3, listOf(1, 4, 2, 5, 3, 6)), o(E.ORIENTATION_TRANSPOSE))
        assertEquals(Triple(2, 3, listOf(4, 1, 5, 2, 6, 3)), o(E.ORIENTATION_ROTATE_90))   // sens horaire
        assertEquals(Triple(2, 3, listOf(6, 3, 5, 2, 4, 1)), o(E.ORIENTATION_TRANSVERSE))
        assertEquals(Triple(2, 3, listOf(3, 6, 2, 5, 1, 4)), o(E.ORIENTATION_ROTATE_270))  // sens anti-horaire
    }

    private fun canalRouge(valeurs: IntArray, w: Int, h: Int, taille: Int) =
        Pretraitement.redimensionner(ImageRgb(w, h, valeurs.map { it shl 16 }.toIntArray()), taille)
            .filterIndexed { i, _ -> i % 3 == 0 }.toFloatArray()

    /** References calculees par tf.image.resize(method="bilinear", antialias=False) sur les memes images (TF 2.21). */
    @Test fun bilineaireCommeTensorFlow() {
        // reduction 4 x 2 -> 2 x 2
        assertArrayEquals(floatArrayOf(20f, 100f, 180f, 247.5f),
            canalRouge(intArrayOf(0, 40, 80, 120, 160, 200, 240, 255), 4, 2, 2), 0f)
        // reduction 7 x 5 -> 3 x 3 (pas fractionnaire : bords et demi-pixels)
        val tf = floatArrayOf(20.999998f, 37.333332f, 53.666664f, 102.666664f, 119.0f, 135.33333f, 184.33333f, 200.66666f, 216.99998f)
        assertArrayEquals(tf, canalRouge(IntArray(35) { it * 7 }, 7, 5, 3), 0f)
    }

    @Test fun softmaxNormalise() {
        val p = TFLiteClassifier.softmax(floatArrayOf(1f, 2f, 3f, 4f, 5f))
        assertEquals(1.0, p.sum().toDouble(), 1e-6)
        assertEquals(0.636409f, p[4], 1e-5f)   // e^4 / (e^0 + ... + e^4)
    }

    /** Temperature 2 : softmax(z / 2) ; reference calculee avec numpy. */
    @Test fun softmaxCalibre() {
        val p = TFLiteClassifier.softmax(floatArrayOf(1f, 2f, 3f, 4f, 5f), 2.0)
        assertEquals(1.0, p.sum().toDouble(), 1e-6)
        assertEquals(0.428656f, p[4], 1e-5f)
    }

    /** Regle H5 : reponse si probabilite maximale >= t, abstention sinon (egalite acceptee, comme h5_calibration.py). */
    @Test fun abstention() {
        fun d(p: Float, t: Double) = Diagnostic(listOf(Prediction("septoria", "Septoriose", p)), 0.0, 0.0, 1, 1, "test", 4, t)
        assertTrue(d(0.50f, 0.3617).accepte)
        assertTrue(d(0.50f, 0.50).accepte)
        assertFalse(d(0.36f, 0.3617).accepte)
    }

}
