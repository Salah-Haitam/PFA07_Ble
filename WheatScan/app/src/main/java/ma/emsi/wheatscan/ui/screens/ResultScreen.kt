package ma.emsi.wheatscan.ui.screens

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.outlined.ExpandLess
import androidx.compose.material.icons.outlined.ExpandMore
import androidx.compose.material.icons.outlined.PhotoCamera
import androidx.compose.material.icons.outlined.WarningAmber
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.Prediction
import ma.emsi.wheatscan.ui.EtatAnalyse
import java.util.Locale

private fun pourcent(p: Float) = String.format(Locale.FRANCE, "%.1f %%", p * 100)

@Composable
fun ResultScreen(etat: EtatAnalyse, onNouvellePhoto: () -> Unit, onRetour: () -> Unit) {
    BackHandler(onBack = onRetour)
    Column(Modifier.fillMaxSize().safeDrawingPadding()) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onRetour) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour") }
            Text("Diagnostic", style = MaterialTheme.typography.titleLarge)
        }
        when (etat) {
            is EtatAnalyse.Termine -> Resultat(etat, onNouvellePhoto)
            is EtatAnalyse.Erreur -> Message("Impossible d'analyser cette image : ${etat.message}", onNouvellePhoto)
            else -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    CircularProgressIndicator()
                    Spacer(Modifier.height(12.dp))
                    Text("Analyse en cours…", style = MaterialTheme.typography.bodyLarge)
                }
            }
        }
    }
}

@Composable
private fun Resultat(etat: EtatAnalyse.Termine, onNouvellePhoto: () -> Unit) {
    val d = etat.diagnostic
    val meilleure = d.meilleure
    val alerte = d.alerteQualite
    val sansDiagnostic = alerte != null || !d.accepte   // photo rejetee, ou abstention du modele (regle H5)
    var details by rememberSaveable { mutableStateOf(false) }
    val c = MaterialTheme.colorScheme

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        // Photo, format carre
        Image(
            bitmap = etat.apercu.asImageBitmap(),
            contentDescription = "Photo analysée",
            contentScale = ContentScale.Crop,
            modifier = Modifier.fillMaxWidth(0.72f).aspectRatio(1f).align(Alignment.CenterHorizontally).clip(RoundedCornerShape(16.dp)),
        )

        Card(
            colors = CardDefaults.cardColors(containerColor = c.surface),
            elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
            modifier = Modifier.fillMaxWidth(),
        ) {
            Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (alerte != null) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.WarningAmber, contentDescription = null, tint = MaterialTheme.colorScheme.error, modifier = Modifier.size(28.dp))
                        Spacer(Modifier.width(10.dp))
                        Text("Photo inutilisable", style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.error)
                    }
                    Text(alerte, style = MaterialTheme.typography.bodyLarge, color = c.onSurfaceVariant)
                } else if (sansDiagnostic) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.WarningAmber, contentDescription = null, tint = MaterialTheme.colorScheme.error, modifier = Modifier.size(28.dp))
                        Spacer(Modifier.width(10.dp))
                        Text("Diagnostic incertain", style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.error)
                    }
                    Text(
                        "Le modèle n'est pas assez sûr pour répondre. Essayez une autre photo, plus nette ou mieux éclairée.",
                        style = MaterialTheme.typography.bodyLarge, color = c.onSurfaceVariant,
                    )
                } else {
                    Text("Résultat", style = MaterialTheme.typography.labelMedium, color = c.onSurfaceVariant)
                    Text(meilleure.nomFr, style = MaterialTheme.typography.headlineMedium, color = c.onSurface)
                    BarreConfiance(meilleure.probabilite, "Probabilité estimée")
                    Text(
                        "Estimation d'un modèle expérimental, qui se trompe souvent : ce n'est pas un diagnostic agronomique.",
                        style = MaterialTheme.typography.bodySmall, color = c.onSurfaceVariant,
                    )
                }
            }
        }

        if (!sansDiagnostic) {
            Card(colors = CardDefaults.cardColors(containerColor = c.surfaceVariant), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Autres possibilités", style = MaterialTheme.typography.titleMedium)
                    d.predictions.drop(1).take(2).forEach { LignePrediction(it) }
                }
            }
        }

        Button(
            onClick = onNouvellePhoto,
            modifier = Modifier.fillMaxWidth().height(54.dp),
            shape = MaterialTheme.shapes.medium,
        ) {
            Icon(Icons.Outlined.PhotoCamera, contentDescription = null)
            Spacer(Modifier.width(10.dp))
            Text("Nouvelle photo", style = MaterialTheme.typography.labelLarge)
        }

        // Photo rejetee ou abstention : aucun detail, pour ne laisser entendre aucune maladie.
        if (!sansDiagnostic) {
            TextButton(onClick = { details = !details }, modifier = Modifier.align(Alignment.CenterHorizontally)) {
                Text("Détails techniques")
                Spacer(Modifier.width(4.dp))
                Icon(if (details) Icons.Outlined.ExpandLess else Icons.Outlined.ExpandMore, contentDescription = null)
            }
            AnimatedVisibility(visible = details) { DetailsTechniques(d) }
        }
        Spacer(Modifier.height(8.dp))
    }
}

@Composable
private fun BarreConfiance(p: Float, libelle: String) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(libelle, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(pourcent(p), style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
        }
        LinearProgressIndicator(
            progress = { p },
            modifier = Modifier.fillMaxWidth().height(12.dp).clip(RoundedCornerShape(6.dp)),
            color = MaterialTheme.colorScheme.primary,
            trackColor = MaterialTheme.colorScheme.surfaceVariant,
            strokeCap = StrokeCap.Round,
            gapSize = 0.dp,
            drawStopIndicator = {},
        )
    }
}

@Composable
private fun LignePrediction(p: Prediction) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(p.nomFr, style = MaterialTheme.typography.bodyLarge)
            Text(pourcent(p.probabilite), style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.SemiBold)
        }
        LinearProgressIndicator(
            progress = { p.probabilite },
            modifier = Modifier.fillMaxWidth().height(6.dp).clip(RoundedCornerShape(3.dp)),
            color = MaterialTheme.colorScheme.primary.copy(alpha = 0.7f),
            trackColor = MaterialTheme.colorScheme.background,
            strokeCap = StrokeCap.Round,
            gapSize = 0.dp,
            drawStopIndicator = {},
        )
    }
}

@Composable
private fun DetailsTechniques(d: Diagnostic) {
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Les 5 classes", style = MaterialTheme.typography.titleMedium)
            d.predictions.forEach { p ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("${p.nomFr} (${p.classe})", style = MaterialTheme.typography.bodyMedium)
                    Text(pourcent(p.probabilite), style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                }
            }
            HorizontalDivider(Modifier.padding(vertical = 6.dp))
            Ligne("Latence de l'inférence", String.format(Locale.FRANCE, "%.1f ms", d.latenceInferenceMs))
            Ligne("Prétraitement (décodage, EXIF, 224 × 224)", String.format(Locale.FRANCE, "%.0f ms", d.latencePretraitementMs))
            Ligne("Image source", "${d.largeurImage} × ${d.hauteurImage} px")
            Ligne("Threads CPU", "${d.threads} (XNNPACK)")
            Text("Modèle : ${d.modele}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(
                "Pourcentages calibrés par une température fixée sur la validation. Sur d'autres photos, cette calibration peut " +
                    "être fausse : ce n'est pas une garantie. Inférence 100 % locale, sans connexion.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun Ligne(nom: String, valeur: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(nom, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
        Text(valeur, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun Message(texte: String, onNouvellePhoto: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(Icons.Outlined.WarningAmber, contentDescription = null, tint = MaterialTheme.colorScheme.error, modifier = Modifier.size(48.dp))
        Spacer(Modifier.height(12.dp))
        Text(texte, style = MaterialTheme.typography.bodyLarge)
        Spacer(Modifier.height(20.dp))
        Button(onClick = onNouvellePhoto, shape = MaterialTheme.shapes.medium) { Text("Nouvelle photo") }
    }
}
