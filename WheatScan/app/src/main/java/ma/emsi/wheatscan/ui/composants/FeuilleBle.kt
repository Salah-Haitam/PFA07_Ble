package ma.emsi.wheatscan.ui.composants

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.State
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.unit.dp
import ma.emsi.wheatscan.ui.theme.OrLumiere
import ma.emsi.wheatscan.ui.theme.VertNuit

// Traces SVG de la maquette, repere 300 x 300
private const val CONTOUR = "M150 280Q150 180 120 100Q100 50 150 30Q200 50 180 100Q150 180 150 280Z"
private const val NERVURES = "M150 240Q135 225 128 220M150 240Q165 225 172 220M150 200Q130 185 122 180M150 200Q170 185 178 180" +
    "M150 160Q128 145 118 140M150 160Q172 145 182 140M150 120Q130 108 123 102M150 120Q170 108 177 102" +
    "M150 80Q137 72 132 68M150 80Q163 72 168 68"
private val ROUILLE = Color(0xFFB58340)

/** Feuille de la maquette : flotte de 6 dp et tourne de -2 a +2 degres en 6 s. Purement decorative. */
@Composable
fun FeuilleBle(modifier: Modifier = Modifier) {
    val contour = remember { PathParser().parsePathString(CONTOUR).toPath() }
    val nervures = remember { PathParser().parsePathString(NERVURES).toPath() }
    val t = if (animationsActives()) flottement() else remember { mutableFloatStateOf(0.5f) }

    Box(modifier) {
        Canvas(Modifier.fillMaxSize()) { halo() }
        Canvas(Modifier.fillMaxSize().graphicsLayer {
            translationY = -6.dp.toPx() * t.value
            rotationZ = -2f + 4f * t.value
        }) {
            val echelle = size.minDimension / 300f
            withTransform({
                translate((size.width - 300 * echelle) / 2, (size.height - 300 * echelle) / 2)
                scale(echelle, echelle, Offset.Zero)
            }) { feuille(contour, nervures) }
        }
    }
}

/** 0 -> 1 -> 0 en 6 s. */
@Composable
private fun flottement(): State<Float> = rememberInfiniteTransition(label = "feuille").animateFloat(
    0f, 1f, infiniteRepeatable(tween(3000, easing = FastOutSlowInEasing), RepeatMode.Reverse), label = "flottement",
)

private fun DrawScope.halo() {
    val r = size.minDimension * 0.62f
    drawCircle(Brush.radialGradient(listOf(OrLumiere.copy(alpha = 0.42f), OrLumiere.copy(alpha = 0.14f), Color.Transparent), center, r), r)
}

private fun DrawScope.feuille(contour: Path, nervures: Path) {
    // Ombre portee douce, sans bibliotheque de flou : contours de plus en plus larges et transparents
    withTransform({ translate(0f, 12f) }) {
        for (i in 8 downTo 1) {
            drawPath(contour, VertNuit.copy(alpha = 0.045f), style = Stroke(i * 6f, join = StrokeJoin.Round, cap = StrokeCap.Round))
        }
        drawPath(contour, VertNuit.copy(alpha = 0.4f))
    }
    // Degrades SVG en objectBoundingBox : dessines dans un carre unite etire sur le cadre du contour
    val b = contour.getBounds()
    clipPath(contour) {
        withTransform({ translate(b.left, b.top); scale(b.width, b.height, Offset.Zero) }) {
            val fin = Offset(1f, 1f); val unite = Size(1f, 1f)
            drawRect(Brush.linearGradient(0f to Color(0xFF9FCC66), 0.5f to Color(0xFF5A8F32), 1f to Color(0xFF2D5520), start = Offset.Zero, end = fin), size = unite)
            drawRect(Brush.radialGradient(listOf(Color(0x80E8F5C4), Color(0x00E8F5C4)), Offset(0.35f, 0.30f), 0.35f), size = unite)
            drawRect(Brush.linearGradient(listOf(Color(0x3DF0E8A0), Color(0x00F0E8A0)), Offset.Zero, fin), size = unite)
        }
    }
    drawPath(contour, VertNuit, style = Stroke(1.5f))
    drawLine(VertNuit.copy(alpha = 0.6f), Offset(150f, 280f), Offset(150f, 32f), 1.8f)
    drawPath(nervures, VertNuit.copy(alpha = 0.5f), style = Stroke(1f))
    pustule(165f, 180f, 4f, 3f, 0.7f); pustule(138f, 165f, 3f, 2.5f, 0.6f); pustule(160f, 210f, 3f, 2f, 0.65f)
}

private fun DrawScope.pustule(cx: Float, cy: Float, rx: Float, ry: Float, alpha: Float) =
    drawOval(ROUILLE.copy(alpha = alpha), Offset(cx - rx, cy - ry), Size(2 * rx, 2 * ry))
