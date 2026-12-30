package ma.emsi.wheatscan.ui.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import ma.emsi.wheatscan.ui.composants.BarresSysteme
import ma.emsi.wheatscan.ui.composants.FeuilleBle
import ma.emsi.wheatscan.ui.composants.Icones
import ma.emsi.wheatscan.ui.composants.animationsActives
import ma.emsi.wheatscan.ui.composants.verre
import ma.emsi.wheatscan.ui.theme.Ivoire
import ma.emsi.wheatscan.ui.theme.OrBle
import ma.emsi.wheatscan.ui.theme.OrLumiere
import ma.emsi.wheatscan.ui.theme.OrTitre
import ma.emsi.wheatscan.ui.theme.VertForet
import ma.emsi.wheatscan.ui.theme.VertNuit
import ma.emsi.wheatscan.ui.theme.VertOr
import ma.emsi.wheatscan.ui.theme.VertPret

/** @param analysesSemaine nombre reel de fiches de la semaine, null tant que le stockage n'est pas lu. */
@Composable
fun HomeScreen(
    analysesSemaine: Int?,
    modelePret: Boolean,
    onPrendrePhoto: () -> Unit,
    onImageChoisie: (Uri) -> Unit,
    onFiches: () -> Unit,
) {
    // Selecteur de photos Android : aucune permission de stockage n'est necessaire (retroporte jusqu'a Android 8).
    val galerie = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) onImageChoisie(uri)
    }
    BarresSysteme(etatIconesFoncees = false, navigationIconesFoncees = true)

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val hauteur = maxHeight
        // Le fond defile avec le contenu : le texte reste toujours sur la partie verte, meme a 130 % de police.
        Box(Modifier.fillMaxSize().background(OrLumiere).verticalScroll(rememberScrollState())) {
            Column(
                Modifier.fillMaxWidth().heightIn(min = hauteur).drawBehind { fond() }
                    .safeDrawingPadding().padding(start = 28.dp, end = 28.dp, top = 16.dp, bottom = 20.dp),
                verticalArrangement = Arrangement.SpaceBetween,
            ) {
                Column {
                    Logo()
                    Spacer(Modifier.height(18.dp))
                    CarteSemaine(analysesSemaine, onFiches)
                    // La feuille retrecit sur un petit ecran pour laisser les boutons visibles
                    FeuilleBle(Modifier.fillMaxWidth().height((hauteur * 0.265f).coerceIn(150.dp, 250.dp)).padding(vertical = 4.dp))
                    Titre()
                    Spacer(Modifier.height(10.dp))
                    Text(
                        "Quatre maladies et la feuille saine, reconnues directement sur votre téléphone.",
                        style = MaterialTheme.typography.bodyMedium, color = Ivoire.copy(alpha = 0.92f),
                        modifier = Modifier.widthIn(max = 330.dp),
                    )
                    Spacer(Modifier.height(14.dp))
                    // Place reservee : l'ecran ne saute pas quand le modele devient pret
                    Box(Modifier.heightIn(min = 36.dp)) { PastilleModele(modelePret) }
                }
                Column(Modifier.padding(top = 16.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
                    BoutonPrincipal("Diagnostiquer", Icones.Appareil, onPrendrePhoto)
                    Row(horizontalArrangement = Arrangement.spacedBy(11.dp)) {
                        BoutonVerre("Galerie", Icones.Galerie, Modifier.weight(1f)) {
                            galerie.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                        }
                        BoutonVerre("Mes fiches", Icones.Fiche, Modifier.weight(1f), onFiches)
                    }
                }
            }
        }
    }
}

/**
 * Degrade a 170 degres, vert fonce -> vert -> or. Par rapport a la maquette, le vert descend plus bas et l'or commence
 * sous le texte : l'ivoire sur #9DB558 n'aurait qu'un contraste de 2:1 (4,5:1 demande).
 */
private fun DrawScope.fond() {
    val decalage = size.height * 0.088f   // tan(10 degres) / 2
    drawRect(
        Brush.linearGradient(
            0f to VertNuit, 0.22f to VertForet, 0.50f to Color(0xFF3B6531), 0.76f to Color(0xFF406A2F),
            0.88f to VertOr, 0.96f to OrBle, 1f to OrLumiere,
            start = Offset(size.width / 2 - decalage, 0f), end = Offset(size.width / 2 + decalage, size.height),
        )
    )
    val rHaut = size.width * 0.75f; val haut = Offset(size.width * 0.95f, size.height * 0.22f)
    drawCircle(Brush.radialGradient(listOf(OrLumiere.copy(alpha = 0.20f), Color.Transparent), haut, rHaut), rHaut, haut)
    val rBas = size.width * 0.7f; val bas = Offset(size.width * 0.1f, size.height * 0.86f)
    drawCircle(Brush.radialGradient(listOf(VertForet.copy(alpha = 0.5f), Color.Transparent), bas, rBas), rBas, bas)
}

@Composable
private fun Logo() {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(42.dp).verre(RoundedCornerShape(13.dp)), contentAlignment = Alignment.Center) {
            Icon(Icones.Epi, contentDescription = null, tint = Ivoire, modifier = Modifier.size(23.dp))
        }
        Spacer(Modifier.width(12.dp))
        Text("WheatScan", style = MaterialTheme.typography.titleLarge, color = Ivoire)
    }
}

@Composable
private fun CarteSemaine(n: Int?, onFiches: () -> Unit) {
    Row(
        // Voile plus leger que les 14 % de la maquette : contraste du texte d'au moins 4,5:1
        Modifier.fillMaxWidth().verre(RoundedCornerShape(18.dp), fond = Color.White.copy(alpha = 0.07f))
            .clickable(onClickLabel = "Ouvrir mes fiches", role = Role.Button, onClick = onFiches)
            .heightIn(min = 64.dp).padding(horizontal = 17.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (n != null && n > 0) {
            Text("$n", style = MaterialTheme.typography.headlineMedium, color = OrTitre)
            Spacer(Modifier.width(14.dp))
        }
        Column(Modifier.weight(1f)) {
            when (n) {
                null -> {}
                0 -> Text("Aucune analyse cette semaine", style = MaterialTheme.typography.bodyMedium, color = Ivoire)
                else -> {
                    Text(
                        if (n == 1) "feuille analysée" else "feuilles analysées",
                        style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold, color = Ivoire,
                    )
                    Text("cette semaine", style = MaterialTheme.typography.bodySmall, color = Ivoire)
                }
            }
        }
        Icon(Icones.ChevronDroit, contentDescription = null, tint = Ivoire.copy(alpha = 0.8f), modifier = Modifier.size(20.dp))
    }
}

@Composable
private fun Titre() {
    Text(
        buildAnnotatedString {
            append("Diagnostiquer les maladies du ")
            withStyle(SpanStyle(color = OrTitre, fontStyle = FontStyle.Italic)) { append("blé") }
            append(", en une photo.")
        },
        style = MaterialTheme.typography.displaySmall, color = Ivoire, modifier = Modifier.semantics { heading() },
    )
}

@Composable
private fun PastilleModele(pret: Boolean) {
    val anime = animationsActives()
    AnimatedVisibility(pret, enter = if (anime) fadeIn() else EnterTransition.None, exit = ExitTransition.None) {
        Row(
            Modifier.verre(CircleShape, fond = Color.White.copy(alpha = 0.04f)).padding(horizontal = 16.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            val pulsation = if (anime) {
                rememberInfiniteTransition(label = "point").animateFloat(1f, 0.6f, infiniteRepeatable(tween(1000), RepeatMode.Reverse), label = "point")
            } else null
            Box(
                Modifier.size(9.dp).graphicsLayer {
                    val a = pulsation?.value ?: 1f
                    alpha = a; scaleX = 1.5f - a / 2; scaleY = scaleX
                }.background(VertPret, CircleShape)
            )
            Spacer(Modifier.width(10.dp))
            Text("Modèle prêt · hors ligne", style = MaterialTheme.typography.labelMedium, color = Ivoire)
        }
    }
}

@Composable
private fun BoutonPrincipal(texte: String, icone: ImageVector, onClick: () -> Unit) {
    val forme = RoundedCornerShape(18.dp)
    Row(
        Modifier.fillMaxWidth().shadow(10.dp, forme).background(Ivoire, forme).clickable(role = Role.Button, onClick = onClick)
            .heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 12.dp),
        horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icone, contentDescription = null, tint = VertNuit, modifier = Modifier.size(22.dp))
        Spacer(Modifier.width(12.dp))
        Text(texte, style = MaterialTheme.typography.labelLarge, color = VertNuit)
    }
}

/** Bouton translucide pose sur l'or : verre teinte de vert fonce, pour la lisibilite du texte ivoire. */
@Composable
private fun BoutonVerre(texte: String, icone: ImageVector, modifier: Modifier, onClick: () -> Unit) {
    Row(
        modifier.verre(RoundedCornerShape(18.dp), fond = VertNuit.copy(alpha = 0.72f), bordure = Color.White.copy(alpha = 0.3f))
            .clickable(role = Role.Button, onClick = onClick).heightIn(min = 52.dp).padding(horizontal = 10.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icone, contentDescription = null, tint = Ivoire, modifier = Modifier.size(18.dp))
        Spacer(Modifier.width(8.dp))
        Text(texte, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium, color = Ivoire, textAlign = TextAlign.Center)
    }
}
