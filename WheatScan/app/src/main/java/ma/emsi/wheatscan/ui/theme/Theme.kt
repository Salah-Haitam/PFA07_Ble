package ma.emsi.wheatscan.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.unit.dp

/** Couleurs de la maquette vues par les composants Material (dialogues, boutons, indicateurs). */
private fun schema(c: Couleurs) = (if (c.sombre) darkColorScheme() else lightColorScheme()).copy(
    primary = c.accentProfond, onPrimary = c.surAccent,
    primaryContainer = c.accentDoux, onPrimaryContainer = c.accentProfond,
    secondary = c.accent, onSecondary = c.surAccent,
    background = c.surface, onBackground = c.encre,
    surface = c.surface, onSurface = c.encre,
    surfaceVariant = c.papier, onSurfaceVariant = c.encreDouce,
    surfaceContainer = c.papier, surfaceContainerHigh = c.papier,
    outline = c.encreDouce, outlineVariant = c.ligne,
    error = c.alerte, onError = c.surAccent,
)

val Formes = Shapes(
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(20.dp),
)

@Composable
fun WheatScanTheme(sombre: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    val c = if (sombre) CouleursSombres else CouleursClaires
    CompositionLocalProvider(LocalCouleurs provides c) {
        MaterialTheme(colorScheme = schema(c), typography = Typographie, shapes = Formes, content = content)
    }
}
