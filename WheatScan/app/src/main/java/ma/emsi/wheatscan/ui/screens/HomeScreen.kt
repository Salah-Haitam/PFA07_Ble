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
import androidx.compose.animation.core.animateFloatAsState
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
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import ma.emsi.wheatscan.ui.composants.BarresSysteme
import ma.emsi.wheatscan.ui.composants.FeuilleBle
import ma.emsi.wheatscan.ui.composants.Icones
import ma.emsi.wheatscan.ui.composants.animationsActives
import ma.emsi.wheatscan.ui.composants.verre
import ma.emsi.wheatscan.ui.theme.Ivoire
import ma.emsi.wheatscan.ui.theme.LocalCouleurs
import ma.emsi.wheatscan.ui.theme.OrLumiere
import ma.emsi.wheatscan.ui.theme.OrTitre
import ma.emsi.wheatscan.ui.theme.VertForet
import ma.emsi.wheatscan.ui.theme.VertNuit
import ma.emsi.wheatscan.ui.theme.VertPret
import ma.emsi.wheatscan.ui.theme.VieilOr

/**
 * Accueil qui defile sur un fond fixe : une premiere vue plein ecran, puis les boutons et la presentation.
 * @param analysesSemaine nombre reel de fiches de la semaine, null tant que le stockage n'est pas lu.
 * @param dejaUtilise vrai si une analyse a deja ete faite : l'accueil s'ouvre alors directement sur les boutons.
 */
@Composable
fun HomeScreen(
    analysesSemaine: Int?,
    modelePret: Boolean,
    dejaUtilise: Boolean,
    onPrendrePhoto: () -> Unit,
    onImageChoisie: (Uri) -> Unit,
    onFiches: () -> Unit,
) {
    // Selecteur de photos Android : aucune permission de stockage n'est necessaire (retroporte jusqu'a Android 8).
    val galerie = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) onImageChoisie(uri)
    }
    val anime = animationsActives()
    val portee = rememberCoroutineScope()
    val defilement = rememberScrollState()
    var hauteurEcran by remember { mutableIntStateOf(0) }
    var hauteurPremiereVue by remember { mutableIntStateOf(0) }
    var panneauEnBas by remember { mutableStateOf(false) }   // le panneau clair passe sous la barre de navigation
    // Une seule fois par ouverture : au retour d'un autre ecran, la position de defilement est conservee.
    var enPlace by rememberSaveable { mutableStateOf(!dejaUtilise) }
    LaunchedEffect(hauteurPremiereVue) {
        if (!enPlace && hauteurPremiereVue > 0) {
            defilement.scrollTo(hauteurPremiereVue)
            enPlace = true
        }
    }
    BarresSysteme(etatIconesFoncees = false, navigationIconesFoncees = panneauEnBas && !LocalCouleurs.current.sombre)

    Box(Modifier.fillMaxSize().drawBehind { fond() }.onSizeChanged { hauteurEcran = it.height }) {
        // La barre d'etat reste sur le degrade : le contenu passe dessous, jamais derriere ses icones.
        BoxWithConstraints(
            Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Top + WindowInsetsSides.Horizontal))
        ) {
            val hauteur = maxHeight
            Column(Modifier.fillMaxSize().graphicsLayer { alpha = if (enPlace) 1f else 0f }.verticalScroll(defilement)) {
                PremiereVue(
                    analysesSemaine, onFiches,
                    onDecouvrir = {
                        portee.launch {
                            if (anime) defilement.animateScrollTo(hauteurPremiereVue, tween(600)) else defilement.scrollTo(hauteurPremiereVue)
                        }
                    },
                    hauteur = hauteur,
                    modifier = Modifier.onSizeChanged { hauteurPremiereVue = it.height },
                )
                Apparition(hauteurEcran, Modifier.padding(start = 28.dp, end = 28.dp, top = 22.dp, bottom = 26.dp)) {
                    Column(verticalArrangement = Arrangement.spacedBy(11.dp)) {
                        // Place reservee : l'ecran ne saute pas quand le modele devient pret
                        Box(Modifier.heightIn(min = 42.dp)) { PastilleModele(modelePret) }
                        BoutonPrincipal("Diagnostiquer", Icones.Appareil, onPrendrePhoto)
                        Row(horizontalArrangement = Arrangement.spacedBy(11.dp)) {
                            BoutonVerre("Galerie", Icones.Galerie, Modifier.weight(1f)) {
                                galerie.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                            }
                            BoutonVerre("Mes fiches", Icones.Fiche, Modifier.weight(1f), onFiches)
                        }
                    }
                }
                PanneauPresentation(
                    hauteurEcran, onPrendrePhoto,
                    Modifier.onGloballyPositioned { panneauEnBas = it.positionInRoot().y < hauteurEcran - 1 },
                )
            }
        }
    }
}

@Composable
private fun PremiereVue(n: Int?, onFiches: () -> Unit, onDecouvrir: () -> Unit, hauteur: Dp, modifier: Modifier) {
    Column(
        modifier.fillMaxWidth().heightIn(min = hauteur).windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom))
            .padding(start = 28.dp, end = 28.dp, top = 16.dp, bottom = 8.dp),
        verticalArrangement = Arrangement.SpaceBetween,
    ) {
        Column {
            Logo()
            Spacer(Modifier.height(18.dp))
            CarteSemaine(n, onFiches)
        }
        // La feuille retrecit sur un petit ecran pour laisser voir le titre et "Decouvrir"
        FeuilleBle(Modifier.fillMaxWidth().height((hauteur * 0.36f).coerceIn(150.dp, 340.dp)).padding(vertical = 8.dp))
        Column {
            Titre()
            Spacer(Modifier.height(10.dp))
            Text(
                "Quatre maladies et la feuille saine, reconnues directement sur votre téléphone.",
                style = MaterialTheme.typography.bodyMedium, color = Ivoire, modifier = Modifier.widthIn(max = 330.dp),
            )
            Spacer(Modifier.height(8.dp))
            BoutonDecouvrir(onDecouvrir, Modifier.align(Alignment.CenterHorizontally))
        }
    }
}

@Composable
private fun BoutonDecouvrir(onClick: () -> Unit, modifier: Modifier) {
    val decalage = if (animationsActives()) {
        rememberInfiniteTransition(label = "fleche").animateFloat(0f, 1f, infiniteRepeatable(tween(900), RepeatMode.Reverse), label = "fleche")
    } else null
    Column(
        modifier.clip(RoundedCornerShape(16.dp)).clickable(role = Role.Button, onClick = onClick)
            .heightIn(min = 48.dp).padding(horizontal = 20.dp, vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Découvrir", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium, color = Ivoire)
        Icon(
            Icones.ChevronBas, contentDescription = null, tint = Ivoire,
            modifier = Modifier.size(22.dp).graphicsLayer { translationY = 4.dp.toPx() * (decalage?.value ?: 0f) },
        )
    }
}

/** Fondu joue une seule fois, quand le bloc entre dans l'ecran. Sans animations Android, le bloc est visible directement. */
@Composable
private fun Apparition(hauteurEcran: Int, modifier: Modifier = Modifier, contenu: @Composable () -> Unit) {
    val anime = animationsActives()
    var vu by rememberSaveable { mutableStateOf(!anime) }
    val t by animateFloatAsState(if (vu) 1f else 0f, tween(500), label = "apparition")
    val marge = with(LocalDensity.current) { 24.dp.toPx() }
    Box(
        modifier.onGloballyPositioned { if (!vu && hauteurEcran > 0 && it.positionInRoot().y < hauteurEcran - marge) vu = true }
            // Jamais tout a fait 0 : TalkBack ignore un bloc d'opacite nulle et ne pourrait pas y defiler.
            .graphicsLayer { alpha = 0.01f + 0.99f * t; translationY = 18.dp.toPx() * (1f - t) }
    ) { contenu() }
}

/** Presentation de l'application : textes de docs/maquette_finale.html. */
@Composable
private fun PanneauPresentation(hauteurEcran: Int, onDiagnostiquer: () -> Unit, modifier: Modifier) {
    val c = LocalCouleurs.current
    Column(
        modifier.fillMaxWidth().background(c.surface, RoundedCornerShape(topStart = 30.dp, topEnd = 30.dp))
            .windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom))
            .padding(start = 28.dp, end = 28.dp, top = 32.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(32.dp),
    ) {
        Apparition(hauteurEcran) {
            Section(buildAnnotatedString {
                append("Qu'est-ce que ")
                withStyle(SpanStyle(color = c.accentProfond, fontStyle = FontStyle.Italic, fontWeight = FontWeight.Medium)) { append("WheatScan") }
                append(" ?")
            }) {
                Paragraphe("Une application qui examine la photo d'une feuille de blé et indique la maladie qui lui ressemble le plus. " +
                    "L'analyse se fait dans le téléphone, sans internet.")
            }
        }
        Apparition(hauteurEcran) {
            Section(AnnotatedString("Son but")) {
                Paragraphe("Aider l'agriculteur ou le technicien à reconnaître une maladie au champ, même sans réseau, " +
                    "pour savoir plus vite quand demander l'avis d'un agronome.")
            }
        }
        Apparition(hauteurEcran) {
            Section(AnnotatedString("Comment ça marche")) {
                Column(Modifier.padding(top = 8.dp)) {
                    ETAPES.forEachIndexed { i, (titre, texte) -> Etape(i + 1, titre, texte, derniere = i == ETAPES.lastIndex) }
                }
            }
        }
        Apparition(hauteurEcran) {
            Section(AnnotatedString("Ce qu'elle reconnaît")) { Classes() }
        }
        Apparition(hauteurEcran) {
            Column {
                HorizontalDivider(color = c.ligne)
                Spacer(Modifier.height(18.dp))
                Paragraphe("WheatScan aide à l'observation. Elle peut se tromper et ne remplace pas l'avis d'un agronome.")
                Spacer(Modifier.height(20.dp))
                Box(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(c.accentProfond)
                        .clickable(role = Role.Button, onClick = onDiagnostiquer).heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 12.dp),
                    contentAlignment = Alignment.Center,
                ) { Text("Diagnostiquer une feuille", style = MaterialTheme.typography.labelLarge, color = c.surface, textAlign = TextAlign.Center) }
            }
        }
    }
}

private val ETAPES = listOf(
    "Photographiez une feuille" to "Une seule feuille, bien éclairée, au centre du cadre.",
    "Le modèle l'analyse" to "La photo reste dans votre téléphone.",
    "Lisez le résultat" to "Le nom, le score du modèle et les autres possibilités.",
    "Gardez ou partagez la fiche" to "Retrouvez-la dans « Mes fiches ».",
)

@Composable
private fun Section(titre: AnnotatedString, contenu: @Composable () -> Unit) {
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(titre, style = MaterialTheme.typography.headlineSmall, color = LocalCouleurs.current.encre, modifier = Modifier.semantics { heading() })
        contenu()
    }
}

@Composable
private fun Paragraphe(texte: String) = Text(texte, style = MaterialTheme.typography.bodyMedium, color = LocalCouleurs.current.encreDouce)

@Composable
private fun Etape(numero: Int, titre: String, texte: String, derniere: Boolean) {
    val c = LocalCouleurs.current
    Row(
        Modifier.fillMaxWidth().semantics(mergeDescendants = true) {}.drawBehind {
            if (!derniere) drawLine(c.ligne, Offset(18.dp.toPx(), 36.dp.toPx()), Offset(18.dp.toPx(), size.height), 1.5.dp.toPx())
        }.padding(bottom = if (derniere) 0.dp else 22.dp)
    ) {
        Box(Modifier.size(36.dp).background(c.accentDoux, CircleShape), contentAlignment = Alignment.Center) {
            Text("$numero", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold, color = c.accentProfond)
        }
        Spacer(Modifier.width(16.dp))
        Column(Modifier.weight(1f).padding(top = 5.dp)) {
            Text(titre, style = MaterialTheme.typography.titleMedium, color = c.encre)
            Paragraphe(texte)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Classes() {
    val c = LocalCouleurs.current
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for (nom in listOf("Rouille brune", "Rouille jaune", "Septoriose", "Oïdium", "Feuille saine")) {
            val saine = nom == "Feuille saine"
            Text(
                nom, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium, color = if (saine) c.accentProfond else c.encre,
                modifier = Modifier.background(if (saine) c.accentDoux else c.orDoux, CircleShape).padding(horizontal = 14.dp, vertical = 7.dp),
            )
        }
    }
}

/**
 * Degrade fixe a 170 degres, vert fonce -> vert -> or. Le texte ivoire defile par-dessus toute la hauteur : l'or de la
 * maquette (contraste de 1,5:1 avec l'ivoire) devient donc un vieil or, pour garder au moins 4,5:1 partout.
 */
private fun DrawScope.fond() {
    val decalage = size.height * 0.088f   // tan(10 degres) / 2
    drawRect(
        Brush.linearGradient(
            0f to VertNuit, 0.28f to VertForet, 0.62f to Color(0xFF406A2F), 0.82f to Color(0xFF5E682A), 1f to VieilOr,
            start = Offset(size.width / 2 - decalage, 0f), end = Offset(size.width / 2 + decalage, size.height),
        )
    )
    val rHaut = size.width * 0.75f; val haut = Offset(size.width * 0.95f, size.height * 0.22f)
    drawCircle(Brush.radialGradient(listOf(OrLumiere.copy(alpha = 0.12f), Color.Transparent), haut, rHaut), rHaut, haut)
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
