package ma.emsi.wheatscan.ui.composants

import android.animation.ValueAnimator
import android.app.Activity
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat

/** Faux si les animations sont desactivees dans Android : chaque ecran affiche alors directement l'etat final. */
@Composable
fun animationsActives(): Boolean = remember { ValueAnimator.areAnimatorsEnabled() }

/** Couleur des icones systeme : foncees sur un fond clair, blanches sur un fond sombre. */
@Composable
fun BarresSysteme(etatIconesFoncees: Boolean, navigationIconesFoncees: Boolean) {
    val vue = LocalView.current
    SideEffect {
        val fenetre = (vue.context as? Activity)?.window ?: return@SideEffect
        WindowCompat.getInsetsController(fenetre, vue).apply {
            isAppearanceLightStatusBars = etatIconesFoncees
            isAppearanceLightNavigationBars = navigationIconesFoncees
        }
    }
}
