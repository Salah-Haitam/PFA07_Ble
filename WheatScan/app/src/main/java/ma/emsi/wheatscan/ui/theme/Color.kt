package ma.emsi.wheatscan.ui.theme

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** Variables CSS de la maquette (docs/maquette_finale.html), une instance par theme. */
@Immutable
data class Couleurs(
    val sombre: Boolean,
    val fond: Color,           // --bg
    val surface: Color,        // --surface
    val papier: Color,         // --paper
    val encre: Color,          // --ink
    val encreDouce: Color,     // --ink-soft
    val ligne: Color,          // --line
    val accent: Color,         // --accent
    val accentProfond: Color,  // --accent-deep
    val accentFonce: Color,    // --accent-dark
    val accentDoux: Color,     // --accent-soft
    val or: Color,             // --gold
    val orClair: Color,        // --gold-light
    val orDoux: Color,         // --gold-soft
    // Absents de la maquette
    val surAccent: Color,      // texte pose sur accentProfond (blanc illisible sur le vert clair du theme sombre)
    val orange: Color,         // score moyen : texte et debut de barre
    val orangeClair: Color,    // score moyen : fin de barre
    val alerte: Color,         // photo inutilisable, diagnostic incertain, suppression
)

val CouleursClaires = Couleurs(
    sombre = false,
    fond = Color(0xFFF4EDE1), surface = Color(0xFFFFFBF1), papier = Color(0xFFF7EEDA),
    encre = Color(0xFF241F17), encreDouce = Color(0xFF6F6552), ligne = Color(0xFFDFD4B8),
    accent = Color(0xFF6F8E3B), accentProfond = Color(0xFF4C6929), accentFonce = Color(0xFF2D5520),
    accentDoux = Color(0xFFE6EBD3), or = Color(0xFFC49245), orClair = Color(0xFFE6C766), orDoux = Color(0xFFF3E2C3),
    surAccent = Color.White, orange = Color(0xFFA85A12), orangeClair = Color(0xFFD98A35), alerte = Color(0xFFA93A22),
)

val CouleursSombres = Couleurs(
    sombre = true,
    fond = Color(0xFF15130D), surface = Color(0xFF231F17), papier = Color(0xFF201D15),
    encre = Color(0xFFEFE5CD), encreDouce = Color(0xFFA8A085), ligne = Color(0xFF38321F),
    accent = Color(0xFFA2C475), accentProfond = Color(0xFFC1DC98), accentFonce = Color(0xFF4C6929),
    accentDoux = Color(0xFF2E3B1D), or = Color(0xFFE2B974), orClair = Color(0xFFF0D888), orDoux = Color(0xFF3A2D16),
    surAccent = Color(0xFF1E2A10), orange = Color(0xFFF0A860), orangeClair = Color(0xFFD98A35), alerte = Color(0xFFF08A70),
)

val LocalCouleurs = staticCompositionLocalOf { CouleursClaires }

// Accueil et camera : couleurs fixes de la maquette, identiques en clair et en sombre
val VertNuit = Color(0xFF1E3A1E)
val VertForet = Color(0xFF2D5A35)
val VertFeuille = Color(0xFF5D8C3B)
val VertOr = Color(0xFF9DB558)
val OrBle = Color(0xFFD6B85A)
val OrLumiere = Color(0xFFE6C766)
val Ivoire = Color(0xFFF5F3EE)
val OrTitre = Color(0xFFFFE9A6)
val VertPret = Color(0xFF9BFFB0)
val NoirCamera = Color(0xFF1A1A1A)
