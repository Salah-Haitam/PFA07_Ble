package ma.emsi.wheatscan.ui.camera

import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.LifecycleResumeEffect
import ma.emsi.wheatscan.ui.theme.CouleursClaires
import ma.emsi.wheatscan.ui.theme.OrTitre
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.sqrt

/** Inclinaison en x et y, de -1 a 1 : 0 = de niveau, 1 = 90 degres. */
data class Inclinaison(val x: Float, val y: Float) {
    val deNiveau: Boolean get() = hypot(x, y) < 0.09f   // environ 5 degres
}

/**
 * Le telephone peut photographier une feuille posee (a plat) ou sur pied (vertical) : on mesure l'ecart a la plus
 * proche de ces deux positions. gx, gy, gz : accelerometre au repos, dans le repere du telephone.
 */
fun inclinaison(gx: Float, gy: Float, gz: Float): Inclinaison {
    val g = sqrt(gx * gx + gy * gy + gz * gz)
    if (g < 1f) return Inclinaison(0f, 0f)   // chute libre ou capteur muet : pas de direction
    return if (abs(gz) >= abs(gy)) Inclinaison(gx / g, gy / g) else Inclinaison(gx / g, gz / g)
}

/** Niveau a bulle. L'accelerometre n'est ecoute que lorsque l'ecran est visible ; sans capteur, rien n'est affiche. */
@Composable
fun NiveauABulle(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val capteurs = remember { context.getSystemService(Context.SENSOR_SERVICE) as SensorManager }
    val accelerometre = remember { capteurs.getDefaultSensor(Sensor.TYPE_ACCELEROMETER) } ?: return
    var etat by remember { mutableStateOf(Inclinaison(0f, 0f)) }
    val deNiveau by remember { derivedStateOf { etat.deNiveau } }

    LifecycleResumeEffect(accelerometre) {
        val filtre = FloatArray(3); var premier = true
        val ecoute = object : SensorEventListener {
            override fun onSensorChanged(e: SensorEvent) {
                for (i in 0..2) filtre[i] = if (premier) e.values[i] else filtre[i] * 0.85f + e.values[i] * 0.15f   // tremblements
                premier = false
                etat = inclinaison(filtre[0], filtre[1], filtre[2])
            }
            override fun onAccuracyChanged(s: Sensor?, precision: Int) {}
        }
        capteurs.registerListener(ecoute, accelerometre, SensorManager.SENSOR_DELAY_UI)
        onPauseOrDispose { capteurs.unregisterListener(ecoute) }
    }

    Canvas(
        modifier.size(48.dp).background(Color.Black.copy(alpha = 0.45f), CircleShape)
            .semantics { contentDescription = if (deNiveau) "Téléphone de niveau" else "Téléphone incliné" }
    ) {
        val course = size.minDimension / 2 - 9.dp.toPx()
        // Sensible autour du niveau : la bulle touche le bord vers 25 degres
        var dx = etat.x / 0.42f; var dy = -etat.y / 0.42f
        val d = hypot(dx, dy); if (d > 1f) { dx /= d; dy /= d }
        val c = Offset(center.x + dx * course, center.y + dy * course)
        drawCircle(Color.White.copy(alpha = 0.35f), 8.dp.toPx(), center, style = androidx.compose.ui.graphics.drawscope.Stroke(1.dp.toPx()))
        drawCircle(Color.White, 7.dp.toPx(), c)
        drawCircle(if (etat.deNiveau) CouleursClaires.accent else OrTitre, 5.dp.toPx(), c)
    }
}
