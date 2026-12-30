package ma.emsi.wheatscan.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import ma.emsi.wheatscan.R

// Polices embarquees dans l'APK (licence SIL OFL) : aucun telechargement, l'application reste hors ligne.
// Ce sont des polices variables : la graisse est appliquee par l'axe "wght".
@OptIn(ExperimentalTextApi::class)
private fun inter(poids: FontWeight) =
    Font(R.font.inter, poids, variationSettings = FontVariation.Settings(FontVariation.weight(poids.weight)))

/** Fraunces : taille optique adaptee aux titres, axes SOFT et WONK a zero (formes de Google Fonts par defaut). */
@OptIn(ExperimentalTextApi::class)
private fun fraunces(res: Int, poids: FontWeight, style: FontStyle) = Font(
    res, poids, style,
    variationSettings = FontVariation.Settings(
        FontVariation.weight(poids.weight), FontVariation.Setting("opsz", 28f),
        FontVariation.Setting("SOFT", 0f), FontVariation.Setting("WONK", 0f),
    ),
)

val Inter = FontFamily(
    inter(FontWeight.Normal), inter(FontWeight.Medium), inter(FontWeight.SemiBold), inter(FontWeight.Bold),
)
val Fraunces = FontFamily(
    listOf(FontWeight.Normal, FontWeight.Medium, FontWeight.SemiBold).flatMap {
        listOf(fraunces(R.font.fraunces, it, FontStyle.Normal), fraunces(R.font.fraunces_italic, it, FontStyle.Italic))
    }
)

/**
 * Tailles de la maquette multipliees par 1,2 environ : ses telephones font 316 px de large, un vrai telephone
 * environ 384 dp. Les proportions a l'ecran sont donc celles de la maquette.
 */
val Typographie = Typography(
    displaySmall = TextStyle(fontFamily = Fraunces, fontWeight = FontWeight.Medium, fontSize = 34.sp, lineHeight = 37.sp, letterSpacing = (-0.022).em),
    headlineMedium = TextStyle(fontFamily = Fraunces, fontWeight = FontWeight.SemiBold, fontSize = 34.sp, lineHeight = 37.sp, letterSpacing = (-0.02).em),
    headlineSmall = TextStyle(fontFamily = Fraunces, fontWeight = FontWeight.SemiBold, fontSize = 26.sp, lineHeight = 31.sp, letterSpacing = (-0.01).em),
    titleLarge = TextStyle(fontFamily = Fraunces, fontWeight = FontWeight.Medium, fontSize = 21.sp, lineHeight = 26.sp, letterSpacing = (-0.01).em),
    titleMedium = TextStyle(fontFamily = Inter, fontWeight = FontWeight.SemiBold, fontSize = 16.sp, lineHeight = 22.sp),
    titleSmall = TextStyle(fontFamily = Fraunces, fontWeight = FontWeight.Normal, fontStyle = FontStyle.Italic, fontSize = 16.sp, lineHeight = 21.sp),
    bodyLarge = TextStyle(fontFamily = Inter, fontWeight = FontWeight.Normal, fontSize = 16.sp, lineHeight = 24.sp),
    bodyMedium = TextStyle(fontFamily = Inter, fontWeight = FontWeight.Normal, fontSize = 15.sp, lineHeight = 22.sp),
    bodySmall = TextStyle(fontFamily = Inter, fontWeight = FontWeight.Normal, fontSize = 13.sp, lineHeight = 18.sp),
    labelLarge = TextStyle(fontFamily = Inter, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, lineHeight = 22.sp),
    labelMedium = TextStyle(fontFamily = Inter, fontWeight = FontWeight.Medium, fontSize = 13.sp, lineHeight = 17.sp),
    labelSmall = TextStyle(fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 12.sp, lineHeight = 16.sp, letterSpacing = 0.16.em),
)
