package ma.emsi.wheatscan.ui.screens

import android.content.ActivityNotFoundException
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import ma.emsi.wheatscan.donnees.estEnregistrable
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.partage.partager
import ma.emsi.wheatscan.partage.preparerPhoto
import ma.emsi.wheatscan.ui.EtatAnalyse
import ma.emsi.wheatscan.ui.composants.BarresSysteme
import ma.emsi.wheatscan.ui.composants.Icones
import ma.emsi.wheatscan.ui.composants.animationsActives
import ma.emsi.wheatscan.ui.contenu.AVERTISSEMENT
import ma.emsi.wheatscan.ui.contenu.InfoClasse
import ma.emsi.wheatscan.ui.contenu.NiveauScore
import ma.emsi.wheatscan.ui.contenu.formaterScore
import ma.emsi.wheatscan.ui.contenu.infoClasse
import ma.emsi.wheatscan.ui.contenu.niveauScore
import ma.emsi.wheatscan.ui.theme.LocalCouleurs
import ma.emsi.wheatscan.ui.theme.VertNuit
import java.util.Locale
import kotlin.math.roundToInt

@Composable
fun ResultScreen(etat: EtatAnalyse, onNouvellePhoto: () -> Unit, onRetour: () -> Unit) {
    BackHandler(onBack = onRetour)
    val c = LocalCouleurs.current
    BarresSysteme(etatIconesFoncees = !c.sombre, navigationIconesFoncees = !c.sombre)
    BoxWithConstraints(Modifier.fillMaxSize().background(c.surface).statusBarsPadding()) {
        val hauteurPhoto = (maxHeight * 0.25f).coerceIn(140.dp, 230.dp)
        Column(Modifier.fillMaxSize()) {
            when (etat) {
                is EtatAnalyse.Termine -> Resultat(etat, hauteurPhoto, onNouvellePhoto, onRetour)
                is EtatAnalyse.Erreur -> {
                    BandeauSansPhoto(onRetour)
                    Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(27.dp)) {
                        Avertissement("Analyse impossible", "Impossible d'analyser cette image : ${etat.message}")
                    }
                    Actions { BoutonAction("Nouvelle photo", Icones.Appareil, true, Modifier.weight(1f), onNouvellePhoto) }
                }
                else -> {
                    BandeauSansPhoto(onRetour)
                    Column(Modifier.weight(1f).fillMaxWidth(), Arrangement.Center, Alignment.CenterHorizontally) {
                        CircularProgressIndicator(color = c.accentProfond)
                        Spacer(Modifier.height(14.dp))
                        Text("Analyse en cours…", style = MaterialTheme.typography.bodyLarge, color = c.encre)
                    }
                }
            }
        }
    }
}

@Composable
private fun ColumnScope.Resultat(
    etat: EtatAnalyse.Termine, hauteurPhoto: Dp, onNouvellePhoto: () -> Unit, onRetour: () -> Unit,
) {
    val d = etat.diagnostic
    val affichable = d.estEnregistrable   // sinon : photo rejetee, ou abstention du modele (regle H5)
    val context = LocalContext.current
    val portee = rememberCoroutineScope()

    Box(Modifier.fillMaxWidth().height(hauteurPhoto).clipToBounds()) {
        val image = remember(etat.apercu) { etat.apercu.asImageBitmap() }
        Image(image, contentDescription = "Photo analysée", contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
        Box(Modifier.align(Alignment.BottomCenter).fillMaxWidth().fillMaxHeight(0.5f)
            .background(Brush.verticalGradient(listOf(Color.Transparent, VertNuit.copy(alpha = 0.5f)))))
        if (affichable) PastilleLatence(d.latenceInferenceMs, Modifier.align(Alignment.TopStart).padding(17.dp))
        BoutonFermer(onRetour, Modifier.align(Alignment.TopEnd).padding(11.dp))
    }
    Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(start = 27.dp, end = 27.dp, top = 22.dp, bottom = 16.dp)) {
        when {
            d.alerteQualite != null -> Avertissement("Photo inutilisable", d.alerteQualite)
            !d.accepte -> Avertissement(
                "Diagnostic incertain",
                "Le modèle n'est pas assez sûr pour répondre. Essayez une autre photo, plus nette ou mieux éclairée.",
            )
            else -> Contenu(d)
        }
    }
    Actions {
        if (affichable) {
            BoutonAction("Nouvelle", Icones.Nouvelle, true, Modifier.weight(1f), onNouvellePhoto)
            BoutonAction("Partager", Icones.Partager, false, Modifier.weight(1f)) {
                portee.launch {
                    val photo = withContext(Dispatchers.IO) { runCatching { preparerPhoto(context, etat.apercu) }.getOrNull() }
                    if (photo != null) try { partager(context, d, photo) } catch (_: ActivityNotFoundException) { }
                }
            }
        } else {
            BoutonAction("Nouvelle photo", Icones.Appareil, true, Modifier.weight(1f), onNouvellePhoto)
        }
    }
}

@Composable
private fun Contenu(d: Diagnostic) {
    val c = LocalCouleurs.current
    val info = infoClasse(d.meilleure.classe, d.meilleure.nomFr)
    var details by rememberSaveable { mutableStateOf(false) }

    Text("DIAGNOSTIC", style = MaterialTheme.typography.labelSmall, color = c.encreDouce)
    Spacer(Modifier.height(6.dp))
    Text(
        buildAnnotatedString {
            if (info.article.isNotEmpty()) append(info.article + " ")
            withStyle(SpanStyle(color = c.accentProfond, fontStyle = FontStyle.Italic, fontWeight = FontWeight.Medium)) { append(info.nomTitre) }
        },
        style = MaterialTheme.typography.headlineMedium, color = c.encre, modifier = Modifier.semantics { heading() },
    )
    if (info.latin != null) {
        Spacer(Modifier.height(4.dp))
        Text(info.latin, style = MaterialTheme.typography.titleSmall, color = c.encreDouce)
    }
    Spacer(Modifier.height(16.dp))
    Score(d)
    Spacer(Modifier.height(10.dp))
    Text(AVERTISSEMENT, style = MaterialTheme.typography.bodySmall, color = c.encreDouce)
    Spacer(Modifier.height(18.dp))
    if (info.description.isNotEmpty()) {
        FicheMaladie(info)
        Spacer(Modifier.height(18.dp))
    }

    Text(
        "AUTRES POSSIBILITÉS", style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.SemiBold, color = c.encreDouce,
        modifier = Modifier.semantics { heading() },
    )
    Spacer(Modifier.height(4.dp))
    d.predictions.drop(1).take(2).forEachIndexed { i, p ->
        if (i > 0) HorizontalDivider(color = c.ligne)
        LigneValeur(p.nomFr, formaterScore(p.probabilite), Modifier.padding(vertical = 10.dp))
    }
    Spacer(Modifier.height(6.dp))
    EnTeteDepliable("Détails techniques", null, details, c.encreDouce) { details = !details }
    Depliable(details) { DetailsTechniques(d) }
}

/** Barre animee en 1 s jusqu'au score reel : verte au-dessus de 70 %, orange en dessous. */
@Composable
private fun Score(d: Diagnostic) {
    val c = LocalCouleurs.current
    val p = d.meilleure.probabilite
    val eleve = niveauScore(p, d.seuilAbstention) == NiveauScore.ELEVE
    val anime = animationsActives()
    // rememberSaveable : la barre ne repart pas de zero apres une rotation ou un retour du partage
    var montree by rememberSaveable(p) { mutableStateOf(!anime) }
    val part = remember(p) { Animatable(if (montree) p else 0f) }
    LaunchedEffect(p) {
        if (!montree) { part.animateTo(p, tween(1000, delayMillis = 300, easing = LinearOutSlowInEasing)); montree = true }
    }
    Column(Modifier.clearAndSetSemantics { contentDescription = "Score du modèle : ${formaterScore(p)}" }) {
        Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween) {
            Text("Score du modèle", style = MaterialTheme.typography.bodyMedium, color = c.encreDouce, modifier = Modifier.alignByBaseline())
            Text(formaterScore(p), style = MaterialTheme.typography.headlineSmall, color = if (eleve) c.accentProfond else c.orange,
                modifier = Modifier.alignByBaseline())
        }
        Spacer(Modifier.height(7.dp))
        val couleurs = if (eleve) listOf(c.accentProfond, c.accent) else listOf(c.orange, c.orangeClair)
        Box(Modifier.fillMaxWidth().height(12.dp).drawBehind {
            val r = CornerRadius(size.height / 2)
            drawRoundRect(c.ligne, cornerRadius = r)
            val l = size.width * part.value
            if (l > 0f) drawRoundRect(Brush.horizontalGradient(couleurs, endX = l), size = Size(l.coerceAtLeast(size.height), size.height), cornerRadius = r)
        })
    }
}

@Composable
private fun FicheMaladie(info: InfoClasse) {
    val c = LocalCouleurs.current
    var ouverte by rememberSaveable { mutableStateOf(true) }
    val forme = RoundedCornerShape(19.dp)
    Column(Modifier.fillMaxWidth().clip(forme).background(c.accentDoux).border(1.dp, c.accent, forme)) {
        EnTeteDepliable(info.titreFiche, Icones.Info, ouverte, c.accentProfond, Modifier.padding(horizontal = 18.dp)) { ouverte = !ouverte }
        Depliable(ouverte) {
            Column(Modifier.padding(start = 18.dp, end = 18.dp, bottom = 16.dp)) {
                Text(info.description, style = MaterialTheme.typography.bodyMedium, color = c.encre)
                if (info.source != null) {
                    Spacer(Modifier.height(10.dp))
                    Text("Source à vérifier : ${info.source}\n${info.adresse}", style = MaterialTheme.typography.bodySmall, color = c.encreDouce)
                }
            }
        }
    }
}

@Composable
private fun EnTeteDepliable(titre: String, icone: ImageVector?, ouvert: Boolean, couleur: Color, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(onClickLabel = if (ouvert) "Replier" else "Déplier", role = Role.Button, onClick = onClick)
            .semantics { stateDescription = if (ouvert) "Déplié" else "Replié" }.heightIn(min = 50.dp).then(modifier),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icone != null) {
            Icon(icone, contentDescription = null, tint = couleur, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(titre, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold, color = couleur, modifier = Modifier.weight(1f))
        Icon(Icones.ChevronBas, contentDescription = null, tint = couleur, modifier = Modifier.size(18.dp).rotate(if (ouvert) 180f else 0f))
    }
}

@Composable
private fun Depliable(ouvert: Boolean, contenu: @Composable () -> Unit) {
    val anime = animationsActives()
    AnimatedVisibility(
        ouvert,
        enter = if (anime) fadeIn() + expandVertically() else EnterTransition.None,
        exit = if (anime) fadeOut() + shrinkVertically() else ExitTransition.None,
    ) { contenu() }
}

@Composable
private fun LigneValeur(nom: String, valeur: String, modifier: Modifier = Modifier) {
    val c = LocalCouleurs.current
    Row(modifier.fillMaxWidth().semantics(mergeDescendants = true) {}, verticalAlignment = Alignment.CenterVertically) {
        Text(nom, style = MaterialTheme.typography.bodyMedium, color = c.encre, modifier = Modifier.weight(1f))
        Spacer(Modifier.width(12.dp))
        Text(valeur, style = MaterialTheme.typography.bodyMedium, color = c.encreDouce, textAlign = TextAlign.End)
    }
}

@Composable
private fun DetailsTechniques(d: Diagnostic) {
    val c = LocalCouleurs.current
    fun f(format: String, v: Any) = String.format(Locale.FRANCE, format, v)
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(19.dp)).background(c.papier).padding(18.dp), Arrangement.spacedBy(8.dp)) {
        Text("Les ${d.predictions.size} classes", style = MaterialTheme.typography.titleMedium, color = c.encre)
        d.predictions.forEach { LigneValeur(it.nomFr, f("%.1f %%", it.probabilite * 100)) }
        HorizontalDivider(Modifier.padding(vertical = 4.dp), color = c.ligne)
        LigneValeur("Durée du modèle", f("%.1f ms", d.latenceInferenceMs))
        LigneValeur("Préparation de l'image", f("%.0f ms", d.latencePretraitementMs))
        LigneValeur("Image source", "${d.largeurImage} × ${d.hauteurImage} px")
        LigneValeur("Seuil de réponse", f("%.1f %%", d.seuilAbstention * 100))
        LigneValeur("Threads CPU", "${d.threads}")
        Text("Modèle : ${d.modele}", style = MaterialTheme.typography.bodySmall, color = c.encreDouce)
        Text(
            "Scores ajustés par une température fixée sur la validation. Sur d'autres photos, cet ajustement peut être faux : " +
                "un score élevé n'est pas une garantie. Analyse faite sur le téléphone, sans connexion.",
            style = MaterialTheme.typography.bodySmall, color = c.encreDouce,
        )
    }
}

@Composable
private fun PastilleLatence(ms: Double, modifier: Modifier) {
    Row(
        modifier.clip(CircleShape).background(Color.Black.copy(alpha = 0.55f)).padding(horizontal = 11.dp, vertical = 6.dp)
            .clearAndSetSemantics { contentDescription = "Durée du modèle : ${ms.roundToInt()} millisecondes" },
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icones.Horloge, contentDescription = null, tint = Color.White, modifier = Modifier.size(14.dp))
        Spacer(Modifier.width(6.dp))
        Text("${ms.roundToInt()} ms", style = MaterialTheme.typography.labelMedium, color = Color.White)
    }
}

/** Disque de 36 dp comme sur la maquette, dans une zone tactile de 48 dp. */
@Composable
private fun BoutonFermer(onClick: () -> Unit, modifier: Modifier) {
    Box(modifier.size(48.dp).clip(CircleShape).clickable(role = Role.Button, onClick = onClick), contentAlignment = Alignment.Center) {
        Box(Modifier.size(36.dp).background(Color.Black.copy(alpha = 0.55f), CircleShape), contentAlignment = Alignment.Center) {
            Icon(Icones.Fermer, contentDescription = "Fermer", tint = Color.White, modifier = Modifier.size(17.dp))
        }
    }
}

@Composable
private fun BandeauSansPhoto(onRetour: () -> Unit) {
    Box(Modifier.fillMaxWidth().padding(11.dp)) { BoutonFermer(onRetour, Modifier.align(Alignment.TopEnd)) }
}

@Composable
private fun Avertissement(titre: String, texte: String) {
    val c = LocalCouleurs.current
    Row(verticalAlignment = Alignment.CenterVertically) {
        Icon(Icones.Alerte, contentDescription = null, tint = c.alerte, modifier = Modifier.size(28.dp))
        Spacer(Modifier.width(12.dp))
        Text(titre, style = MaterialTheme.typography.headlineSmall, color = c.alerte, modifier = Modifier.semantics { heading() })
    }
    Spacer(Modifier.height(14.dp))
    Text(texte, style = MaterialTheme.typography.bodyLarge, color = c.encre)
}

@Composable
private fun Actions(contenu: @Composable RowScope.() -> Unit) {
    Row(
        Modifier.fillMaxWidth().background(LocalCouleurs.current.papier).windowInsetsPadding(WindowInsets.navigationBars)
            .padding(start = 27.dp, end = 27.dp, top = 14.dp, bottom = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp), content = contenu,
    )
}

@Composable
private fun BoutonAction(texte: String, icone: ImageVector, principal: Boolean, modifier: Modifier, onClick: () -> Unit) {
    val c = LocalCouleurs.current
    val forme = RoundedCornerShape(17.dp)
    val encre = if (principal) c.surAccent else c.accentProfond
    Row(
        modifier.clip(forme).background(if (principal) c.accentProfond else c.accentDoux)
            .then(if (principal) Modifier else Modifier.border(1.dp, c.accent, forme))
            .clickable(role = Role.Button, onClick = onClick).heightIn(min = 52.dp).padding(horizontal = 10.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icone, contentDescription = null, tint = encre, modifier = Modifier.size(18.dp))
        Spacer(Modifier.width(8.dp))
        Text(texte, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold, color = encre)
    }
}
