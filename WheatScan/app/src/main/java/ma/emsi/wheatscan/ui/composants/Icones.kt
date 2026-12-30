package ma.emsi.wheatscan.ui.composants

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.unit.dp

/** Icones au trait : traces SVG de la maquette (24 x 24), completes dans le meme style (partage, eclair, corbeille). */
object Icones {
    private fun trait(nom: String, trace: String, epaisseur: Float = 2f) = ImageVector.Builder(nom, 24.dp, 24.dp, 24f, 24f)
        .addPath(
            addPathNodes(trace), stroke = SolidColor(Color.Black), strokeLineWidth = epaisseur,
            strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round,
        ).build()

    private fun cercle(cx: Float, cy: Float, r: Float) = "M${cx - r} ${cy}a$r $r 0 1 0 ${2 * r} 0a$r $r 0 1 0 ${-2 * r} 0"

    val Epi by lazy { trait("Epi", "M12 2v20M12 2c-4 0-6 4-6 7 2 0 4 2 6 4M12 2c4 0 6 4 6 7-2 0-4 2-6 4") }
    val ChevronDroit by lazy { trait("ChevronDroit", "M9 6l6 6-6 6") }
    val ChevronBas by lazy { trait("ChevronBas", "M6 9l6 6 6-6", 2.5f) }
    val Appareil by lazy {
        trait("Appareil", "M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" + cercle(12f, 13f, 4f))
    }
    val Galerie by lazy {
        trait("Galerie", "M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" + cercle(8.5f, 8.5f, 1.5f) + "M21 15l-5-5L5 21")
    }
    val Fiche by lazy { trait("Fiche", "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M16 13H8M16 17H8M10 9H8") }
    val Retour by lazy { trait("Retour", "M19 12H5M12 19l-7-7 7-7") }
    val Info by lazy { trait("Info", cercle(12f, 12f, 10f) + "M12 16v-4M12 8h.01") }
    val Alerte by lazy { trait("Alerte", cercle(12f, 12f, 10f) + "M12 8v4M12 16h.01") }
    val Coche by lazy { trait("Coche", "M20 6L9 17l-5-5", 3f) }
    val Horloge by lazy { trait("Horloge", cercle(12f, 12f, 10f) + "M12 6v6l4 2") }
    val Fermer by lazy { trait("Fermer", "M18 6L6 18M6 6l12 12") }
    val Nouvelle by lazy {
        trait("Nouvelle", "M23 4v6h-6M1 20v-6h6M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15")
    }
    val Partager by lazy {
        trait("Partager", cercle(18f, 5f, 3f) + cercle(6f, 12f, 3f) + cercle(18f, 19f, 3f) + "M8.59 13.51l6.83 3.98M15.41 6.51l-6.82 3.98")
    }
    val Eclair by lazy { trait("Eclair", "M13 2L3 14h9l-1 8 10-12h-9z") }
    val EclairBarre by lazy {
        trait("EclairBarre", "M12.41 6.75L13 2l-2.43 2.92M18.57 12.91L21 10h-5.34M8 8l-5 6h9l-1 8 5-6M1 1l22 22")
    }
    val Corbeille by lazy {
        trait("Corbeille", "M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M10 11v6M14 11v6")
    }
}
