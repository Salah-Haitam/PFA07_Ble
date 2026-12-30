package ma.emsi.wheatscan

import ma.emsi.wheatscan.ml.ImageRgb
import ma.emsi.wheatscan.ml.Pretraitement
import ma.emsi.wheatscan.ui.camera.Lumiere
import ma.emsi.wheatscan.ui.camera.inclinaison
import ma.emsi.wheatscan.ui.camera.luminanceMoyenne
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer
import kotlin.math.cos
import kotlin.math.sin

class CameraTest {
    @Test fun limitesDeLumiere() {
        assertEquals(Lumiere.SOMBRE, Lumiere.depuis(24.9)); assertEquals(Lumiere.CORRECTE, Lumiere.depuis(25.0))
        assertEquals(Lumiere.CORRECTE, Lumiere.depuis(235.0)); assertEquals(Lumiere.CLAIRE, Lumiere.depuis(235.1))
    }

    /** La pastille et le controle de qualite de l'analyse refusent les memes gris. */
    @Test fun memesLimitesQueLeControleDeQualite() {
        for (gris in 0..255) {
            val message = Pretraitement.controlerQualite(ImageRgb(8, 8, IntArray(64) { gris * 0x010101 })).orEmpty()
            val attendu = when { "sombre" in message -> Lumiere.SOMBRE; "claire" in message -> Lumiere.CLAIRE; else -> Lumiere.CORRECTE }
            assertEquals("gris $gris", attendu, Lumiere.depuis(gris.toDouble()))
        }
    }

    /** Les octets de bourrage en fin de ligne (rowStride > largeur) ne comptent pas. */
    @Test fun luminanceSansBourrage() {
        val largeur = 16; val pas = 24
        val b = ByteBuffer.wrap(ByteArray(pas * 16) { if (it % pas < largeur) 200.toByte() else 0 })
        assertEquals(200.0, luminanceMoyenne(b, largeur, 16, pas, 1), 0.0)
    }

    @Test fun niveauAPlatEtVertical() {
        assertTrue(inclinaison(0f, 0f, 9.81f).deNiveau)    // pose a plat
        assertTrue(inclinaison(0f, 9.81f, 0f).deNiveau)    // tenu droit
        fun penche(degres: Double) = Math.toRadians(degres).let { inclinaison((9.81 * sin(it)).toFloat(), (9.81 * cos(it)).toFloat(), 0f) }
        assertTrue(penche(3.0).deNiveau); assertFalse(penche(10.0).deNiveau)
        assertTrue(inclinaison(0f, 0f, 0f).deNiveau)
    }
}
