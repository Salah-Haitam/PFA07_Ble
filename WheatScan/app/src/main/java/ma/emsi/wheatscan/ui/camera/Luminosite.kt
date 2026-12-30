package ma.emsi.wheatscan.ui.camera

import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import java.nio.ByteBuffer

enum class Lumiere(val libelle: String) {
    CORRECTE("Lumière correcte"), SOMBRE("Trop sombre"), CLAIRE("Trop clair");

    companion object {
        /** Memes limites que Pretraitement.controlerQualite : la pastille annonce ce que l'analyse refusera. */
        fun depuis(moyenne: Double) = when {
            moyenne < 25 -> SOMBRE
            moyenne > 235 -> CLAIRE
            else -> CORRECTE
        }
    }
}

/** Luminance moyenne (0 a 255) du plan Y, un pixel sur 8 dans chaque sens. */
fun luminanceMoyenne(y: ByteBuffer, largeur: Int, hauteur: Int, pasLigne: Int, pasPixel: Int): Double {
    var somme = 0L; var n = 0
    for (l in 0 until hauteur step 8) for (c in 0 until largeur step 8) {
        somme += y.get(l * pasLigne + c * pasPixel).toInt() and 0xFF; n++
    }
    return if (n == 0) 0.0 else somme.toDouble() / n
}

/** Mesure la lumiere de l'apercu, au plus 4 fois par seconde. */
class AnalyseurLumiere(private val surMesure: (Lumiere) -> Unit) : ImageAnalysis.Analyzer {
    private var derniere = 0L

    override fun analyze(image: ImageProxy) = image.use {
        val t = System.nanoTime()
        if (derniere != 0L && t - derniere < 250_000_000L) return@use
        derniere = t
        val plan = it.planes[0]
        surMesure(Lumiere.depuis(luminanceMoyenne(plan.buffer, it.width, it.height, plan.rowStride, plan.pixelStride)))
    }
}
