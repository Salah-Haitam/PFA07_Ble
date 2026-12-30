package ma.emsi.wheatscan.ui.screens

import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import ma.emsi.wheatscan.donnees.DepotFiches
import ma.emsi.wheatscan.donnees.Fiche
import ma.emsi.wheatscan.ui.composants.BarresSysteme
import ma.emsi.wheatscan.ui.composants.Icones
import ma.emsi.wheatscan.ui.contenu.formaterScore
import ma.emsi.wheatscan.ui.theme.LocalCouleurs
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

private fun dateLisible(ms: Long) = SimpleDateFormat("d MMM yyyy 'à' HH:mm", Locale.FRANCE).format(Date(ms))

/** @param fiches la plus recente en premier, null tant que le stockage n'est pas lu. */
@Composable
fun FichesScreen(
    fiches: List<Fiche>?,
    photo: (Fiche) -> File,
    onOuvrir: (Fiche) -> Unit,
    onSupprimer: (Fiche) -> Unit,
    onPremierePhoto: () -> Unit,
    onRetour: () -> Unit,
) {
    val c = LocalCouleurs.current
    BarresSysteme(etatIconesFoncees = !c.sombre, navigationIconesFoncees = !c.sombre)
    var aSupprimer by remember { mutableStateOf<Fiche?>(null) }

    Column(Modifier.fillMaxSize().background(c.fond).statusBarsPadding()) {
        Row(Modifier.fillMaxWidth().padding(start = 10.dp, end = 27.dp, top = 8.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onRetour, modifier = Modifier.size(48.dp)) {
                Icon(Icones.Retour, contentDescription = "Retour", tint = c.encre, modifier = Modifier.size(24.dp))
            }
            Spacer(Modifier.width(6.dp))
            Text("Mes fiches", style = MaterialTheme.typography.headlineSmall, color = c.encre, modifier = Modifier.semantics { heading() })
        }
        when {
            fiches == null -> {}
            fiches.isEmpty() -> EtatVide(onPremierePhoto)
            else -> LazyColumn(
                contentPadding = PaddingValues(
                    start = 20.dp, end = 20.dp, top = 6.dp,
                    bottom = 20.dp + WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding(),
                ),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                items(fiches, key = { it.id }) { f -> LigneFiche(f, photo(f), { onOuvrir(f) }, { aSupprimer = f }) }
                item {
                    Text(
                        "Fiches gardées sur ce téléphone seulement, limitées aux ${DepotFiches.LIMITE} dernières.",
                        style = MaterialTheme.typography.bodySmall, color = c.encreDouce, textAlign = TextAlign.Center,
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                    )
                }
            }
        }
    }

    aSupprimer?.let { f ->
        AlertDialog(
            onDismissRequest = { aSupprimer = null },
            title = { Text("Supprimer cette fiche ?", style = MaterialTheme.typography.titleLarge) },
            text = {
                Text("${f.diagnostic.meilleure.nomFr}, ${dateLisible(f.dateMs)}. La photo et le résultat seront effacés définitivement.",
                    style = MaterialTheme.typography.bodyMedium)
            },
            confirmButton = {
                TextButton(onClick = { onSupprimer(f); aSupprimer = null }) { Text("Supprimer", color = c.alerte, fontWeight = FontWeight.SemiBold) }
            },
            dismissButton = { TextButton(onClick = { aSupprimer = null }) { Text("Annuler") } },
            containerColor = c.surface,
        )
    }
}

@Composable
private fun LigneFiche(f: Fiche, photo: File, onOuvrir: () -> Unit, onSupprimer: () -> Unit) {
    val c = LocalCouleurs.current
    val forme = RoundedCornerShape(18.dp)
    val nom = f.diagnostic.meilleure.nomFr
    Row(
        Modifier.fillMaxWidth().clip(forme).background(c.surface).border(1.dp, c.ligne, forme)
            .clickable(onClickLabel = "Ouvrir la fiche", role = Role.Button, onClick = onOuvrir)
            .heightIn(min = 88.dp).padding(start = 12.dp, top = 12.dp, bottom = 12.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        val miniature by produceState<ImageBitmap?>(null, photo.path) { value = withContext(Dispatchers.IO) { lireMiniature(photo) } }
        Box(Modifier.size(64.dp).clip(RoundedCornerShape(12.dp)).background(c.papier)) {
            miniature?.let { Image(it, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize()) }
        }
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(nom, style = MaterialTheme.typography.titleLarge, color = c.encre)
            Text("Score du modèle : ${formaterScore(f.diagnostic.meilleure.probabilite)}", style = MaterialTheme.typography.bodySmall, color = c.encre)
            Text(dateLisible(f.dateMs), style = MaterialTheme.typography.bodySmall, color = c.encreDouce)
        }
        IconButton(onClick = onSupprimer, modifier = Modifier.size(48.dp)) {
            Icon(Icones.Corbeille, contentDescription = "Supprimer la fiche $nom", tint = c.encreDouce, modifier = Modifier.size(20.dp))
        }
    }
}

@Composable
private fun EtatVide(onPremierePhoto: () -> Unit) {
    val c = LocalCouleurs.current
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(32.dp),
        verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Icon(Icones.Fiche, contentDescription = null, tint = c.accentProfond, modifier = Modifier.size(52.dp))
        Spacer(Modifier.height(18.dp))
        Text("Aucune fiche. Prenez votre première photo.", style = MaterialTheme.typography.bodyLarge, color = c.encre, textAlign = TextAlign.Center)
        Spacer(Modifier.height(22.dp))
        Button(onClick = onPremierePhoto, modifier = Modifier.heightIn(min = 52.dp), shape = MaterialTheme.shapes.medium) {
            Icon(Icones.Appareil, contentDescription = null, modifier = Modifier.size(20.dp))
            Spacer(Modifier.width(10.dp))
            Text("Prendre une photo", style = MaterialTheme.typography.labelLarge)
        }
    }
}

/** Photo de 1024 px au plus, decodee au quart : assez pour 64 dp. */
private fun lireMiniature(photo: File): ImageBitmap? =
    BitmapFactory.decodeFile(photo.path, BitmapFactory.Options().apply { inSampleSize = 4 })?.asImageBitmap()
