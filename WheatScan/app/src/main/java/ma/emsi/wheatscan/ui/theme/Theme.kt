package ma.emsi.wheatscan.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp

private val Clair = lightColorScheme(
    primary = VertBle, onPrimary = Creme,
    primaryContainer = VertBleConteneur, onPrimaryContainer = Anthracite,
    secondary = VertBle, onSecondary = Creme,
    background = Creme, onBackground = Anthracite,
    surface = CremeSurface, onSurface = Anthracite,
    surfaceVariant = CremeVariante, onSurfaceVariant = TexteSecondaire,
    surfaceContainer = CremeSurface, surfaceContainerHigh = CremeVariante,
    outline = TexteSecondaire, outlineVariant = CremeVariante,
    error = ConfianceBasse,
)

private val Sombre = darkColorScheme(
    primary = VertBleClair, onPrimary = Anthracite,
    primaryContainer = VertBleConteneurSombre, onPrimaryContainer = Creme,
    secondary = VertBleClair, onSecondary = Anthracite,
    background = FondSombre, onBackground = Creme,
    surface = SurfaceSombre, onSurface = Creme,
    surfaceVariant = SurfaceSombreVariante, onSurfaceVariant = TexteSecondaireSombre,
    surfaceContainer = SurfaceSombre, surfaceContainerHigh = SurfaceSombreVariante,
    outline = TexteSecondaireSombre, outlineVariant = SurfaceSombreVariante,
    error = ConfianceBasse,
)

// Coins arrondis de 16 dp (cahier des charges)
val Formes = Shapes(
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(16.dp),
)

@Composable
fun WheatScanTheme(sombre: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (sombre) Sombre else Clair, typography = Typographie, shapes = Formes, content = content)
}
