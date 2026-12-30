package ma.emsi.wheatscan.ui.screens

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.Preview
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.animation.core.LinearOutSlowInEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LifecycleResumeEffect
import ma.emsi.wheatscan.ui.camera.AnalyseurLumiere
import ma.emsi.wheatscan.ui.camera.Lumiere
import ma.emsi.wheatscan.ui.camera.NiveauABulle
import ma.emsi.wheatscan.ui.composants.BarresSysteme
import ma.emsi.wheatscan.ui.composants.Icones
import ma.emsi.wheatscan.ui.composants.animationsActives
import ma.emsi.wheatscan.ui.theme.CouleursClaires
import ma.emsi.wheatscan.ui.theme.LocalCouleurs
import ma.emsi.wheatscan.ui.theme.NoirCamera
import java.io.File
import java.util.concurrent.Executors
import android.util.Size as TailleAndroid

private fun cameraAutorisee(context: Context) =
    ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

@Composable
fun CameraScreen(onPhoto: (Uri) -> Unit, onRetour: () -> Unit) {
    val context = LocalContext.current
    var autorisee by remember { mutableStateOf(cameraAutorisee(context)) }
    var refusDefinitif by remember { mutableStateOf(false) }
    // Retour des parametres d'Android : l'autorisation a pu changer
    LifecycleResumeEffect(Unit) {
        autorisee = cameraAutorisee(context)
        onPauseOrDispose { }
    }
    val demande = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        autorisee = ok
        // Refus sans possibilite de redemander (« Ne plus demander ») : il faut passer par les parametres.
        refusDefinitif = !ok && (context as? Activity)?.let {
            !ActivityCompat.shouldShowRequestPermissionRationale(it, Manifest.permission.CAMERA)
        } == true
    }

    if (autorisee) {
        BarresSysteme(etatIconesFoncees = false, navigationIconesFoncees = false)
        PriseDeVue(onPhoto, onRetour)
    } else {
        val clair = !LocalCouleurs.current.sombre
        BarresSysteme(etatIconesFoncees = clair, navigationIconesFoncees = clair)
        ExplicationPermission(
            refusDefinitif = refusDefinitif,
            onAutoriser = { demande.launch(Manifest.permission.CAMERA) },
            onParametres = {
                context.startActivity(
                    Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null))
                )
            },
            onRetour = onRetour,
        )
    }
}

/** Ecran explicatif affiche AVANT la demande systeme (premier usage) et apres un refus. */
@Composable
private fun ExplicationPermission(refusDefinitif: Boolean, onAutoriser: () -> Unit, onParametres: () -> Unit, onRetour: () -> Unit) {
    Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).safeDrawingPadding().padding(28.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Icon(Icones.Appareil, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(56.dp))
            Spacer(Modifier.height(20.dp))
            Text("Accès à l'appareil photo", style = MaterialTheme.typography.headlineSmall, textAlign = TextAlign.Center)
            Spacer(Modifier.height(12.dp))
            Text(
                "WheatScan utilise l'appareil photo uniquement pour photographier la feuille à analyser. " +
                    "La photo est analysée sur votre téléphone et n'est jamais envoyée.",
                style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center,
            )
            if (refusDefinitif) {
                Spacer(Modifier.height(8.dp))
                Text(
                    "L'accès a été refusé. Activez-le dans les paramètres de l'application.",
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.error, textAlign = TextAlign.Center,
                )
            }
            Spacer(Modifier.height(28.dp))
            Button(
                onClick = if (refusDefinitif) onParametres else onAutoriser,
                modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp), shape = MaterialTheme.shapes.medium,
            ) { Text(if (refusDefinitif) "Ouvrir les paramètres" else "Autoriser l'appareil photo") }
            Spacer(Modifier.height(10.dp))
            OutlinedButton(onClick = onRetour, modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp), shape = MaterialTheme.shapes.medium) {
                Text("Retour")
            }
        }
    }
}

@Composable
private fun PriseDeVue(onPhoto: (Uri) -> Unit, onRetour: () -> Unit) {
    val context = LocalContext.current
    val cycleDeVie = LocalLifecycleOwner.current
    var enCours by remember { mutableStateOf(false) }
    var erreur by remember { mutableStateOf<String?>(null) }
    var lumiere by remember { mutableStateOf<Lumiere?>(null) }
    var flash by remember { mutableStateOf(false) }
    var flashPresent by remember { mutableStateOf(false) }
    val galerie = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri -> if (uri != null) onPhoto(uri) }

    // Resolution proche des images d'entrainement (environ 700 x 950) : 1280 x 960 ou la taille inferieure la plus
    // proche (evite de decoder et de pivoter des photos de 5 a 12 Mpx).
    val capture = remember {
        ImageCapture.Builder()
            .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
            .setResolutionSelector(
                ResolutionSelector.Builder().setResolutionStrategy(
                    ResolutionStrategy(TailleAndroid(1280, 960), ResolutionStrategy.FALLBACK_RULE_CLOSEST_LOWER_THEN_HIGHER)
                ).build()
            )
            .build()
    }
    val vue = remember { PreviewView(context).apply { scaleType = PreviewView.ScaleType.FILL_CENTER } }

    DisposableEffect(cycleDeVie) {
        val principal = ContextCompat.getMainExecutor(context)
        val fil = Executors.newSingleThreadExecutor()
        var quitte = false
        val mesure = ImageAnalysis.Builder().setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).build()
            .also { it.setAnalyzer(fil, AnalyseurLumiere { l -> principal.execute { lumiere = l } }) }
        val futur = ProcessCameraProvider.getInstance(context)
        futur.addListener({
            if (quitte) return@addListener
            val apercu = Preview.Builder().build().also { it.setSurfaceProvider(vue.surfaceProvider) }
            val arriere = CameraSelector.DEFAULT_BACK_CAMERA
            runCatching {
                val fournisseur = futur.get()
                fournisseur.unbindAll()
                // Un appareil ancien peut refuser trois flux a la fois : on garde alors la photo, sans la pastille.
                runCatching { fournisseur.bindToLifecycle(cycleDeVie, arriere, apercu, capture, mesure) }
                    .getOrElse { fournisseur.bindToLifecycle(cycleDeVie, arriere, apercu, capture) }
            }.onSuccess { flashPresent = it.cameraInfo.hasFlashUnit() }
                .onFailure { erreur = "Caméra indisponible : ${it.message}" }
        }, principal)
        onDispose {
            quitte = true
            if (futur.isDone) runCatching { futur.get().unbindAll() }
            mesure.clearAnalyzer(); fil.shutdown()
        }
    }

    fun photographier() {
        enCours = true; erreur = null
        // Une seule photo gardee en cache : les precedentes sont effacees.
        context.cacheDir.listFiles { f -> f.name.startsWith("photo_") }?.forEach { it.delete() }
        val fichier = File(context.cacheDir, "photo_${System.currentTimeMillis()}.jpg")
        capture.flashMode = if (flash) ImageCapture.FLASH_MODE_ON else ImageCapture.FLASH_MODE_OFF
        capture.takePicture(
            ImageCapture.OutputFileOptions.Builder(fichier).build(),
            ContextCompat.getMainExecutor(context),
            object : ImageCapture.OnImageSavedCallback {
                override fun onImageSaved(r: ImageCapture.OutputFileResults) { onPhoto(Uri.fromFile(fichier)) }
                override fun onError(e: ImageCaptureException) { enCours = false; erreur = "Échec de la photo : ${e.message}" }
            },
        )
    }

    Column(Modifier.fillMaxSize().background(NoirCamera).safeDrawingPadding()) {
        Box(Modifier.weight(1f).fillMaxWidth().clipToBounds()) {
            AndroidView(factory = { vue }, modifier = Modifier.fillMaxSize())
            CadreDeVisee(Modifier.align(Alignment.Center), lumiere)
            Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                Row(
                    Modifier.clip(CircleShape).background(Color.Black.copy(alpha = 0.5f)).clickable(role = Role.Button, onClick = onRetour)
                        .heightIn(min = 48.dp).padding(start = 12.dp, end = 18.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icones.Retour, contentDescription = null, tint = Color.White, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("Retour", style = MaterialTheme.typography.bodyMedium, color = Color.White)
                }
                Row(
                    Modifier.align(Alignment.CenterHorizontally).clip(RoundedCornerShape(20.dp)).background(Color.Black.copy(alpha = 0.6f))
                        .padding(horizontal = 17.dp, vertical = 9.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icones.Alerte, contentDescription = null, tint = Color.White, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(7.dp))
                    Text(erreur ?: "Centrez la feuille dans le cadre", style = MaterialTheme.typography.bodySmall, color = Color.White)
                }
            }
            NiveauABulle(Modifier.align(Alignment.BottomEnd).padding(20.dp))
        }
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 26.dp, vertical = 24.dp),
            horizontalArrangement = Arrangement.SpaceAround, verticalAlignment = Alignment.CenterVertically,
        ) {
            BoutonCamera(Icones.Galerie, "Choisir une photo dans la galerie") {
                galerie.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
            }
            Declencheur(enCours, ::photographier)
            BoutonCamera(
                if (flash) Icones.Eclair else Icones.EclairBarre,
                when { !flashPresent -> "Flash indisponible"; flash -> "Flash activé"; else -> "Flash désactivé" },
                actif = flash, possible = flashPresent,
            ) { flash = !flash }
        }
    }
}

/** Cadre de 72 % de la largeur, avec l'onde verte de la maquette et la pastille de lumiere sur le bord bas. */
@Composable
private fun CadreDeVisee(modifier: Modifier, lumiere: Lumiere?) {
    val vert = CouleursClaires.accent
    val onde = if (animationsActives()) {
        rememberInfiniteTransition(label = "cadre").animateFloat(0f, 1f, infiniteRepeatable(tween(2000, easing = LinearOutSlowInEasing)), label = "onde")
    } else null
    Box(modifier.fillMaxWidth(0.72f).aspectRatio(1f)) {
        Canvas(Modifier.fillMaxSize()) {
            val rayon = 17.dp.toPx(); val epais = 3.dp.toPx()
            onde?.value?.let { t ->
                val e = 15.dp.toPx() * t
                drawRoundRect(
                    vert.copy(alpha = 0.55f * (1 - t)), Offset(-e / 2, -e / 2), Size(size.width + e, size.height + e),
                    CornerRadius(rayon + e / 2), style = Stroke(e.coerceAtLeast(0.1f)),
                )
            }
            drawRoundRect(vert, cornerRadius = CornerRadius(rayon), style = Stroke(epais))
            val coin = 29.dp.toPx(); val blanc = Stroke(3.6.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
            drawPath(Path().apply { moveTo(0f, coin); lineTo(0f, rayon); quadraticTo(0f, 0f, rayon, 0f); lineTo(coin, 0f) }, Color.White, style = blanc)
            drawPath(Path().apply {
                moveTo(size.width, size.height - coin); lineTo(size.width, size.height - rayon)
                quadraticTo(size.width, size.height, size.width - rayon, size.height); lineTo(size.width - coin, size.height)
            }, Color.White, style = blanc)
        }
        if (lumiere != null) {
            val bonne = lumiere == Lumiere.CORRECTE
            Row(
                Modifier.align(Alignment.BottomCenter).padding(bottom = 14.dp).clip(CircleShape)
                    .background(if (bonne) CouleursClaires.accentProfond else CouleursClaires.orange)
                    .semantics { liveRegion = LiveRegionMode.Polite }.padding(horizontal = 13.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(if (bonne) Icones.Coche else Icones.Alerte, contentDescription = null, tint = Color.White, modifier = Modifier.size(14.dp))
                Spacer(Modifier.width(6.dp))
                Text(lumiere.libelle, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.SemiBold, color = Color.White)
            }
        }
    }
}

@Composable
private fun BoutonCamera(icone: ImageVector, description: String, actif: Boolean = false, possible: Boolean = true, onClick: () -> Unit) {
    Box(
        Modifier.size(56.dp).clip(RoundedCornerShape(17.dp)).background(if (actif) Color.White else Color.White.copy(alpha = 0.14f))
            .clickable(enabled = possible, role = Role.Button, onClick = onClick).semantics { contentDescription = description },
        contentAlignment = Alignment.Center,
    ) {
        val teinte = if (actif) NoirCamera else Color.White
        Icon(icone, contentDescription = null, tint = teinte.copy(alpha = if (possible) 1f else 0.4f), modifier = Modifier.size(26.dp))
    }
}

@Composable
private fun Declencheur(enCours: Boolean, onClick: () -> Unit) {
    Box(
        Modifier.size(86.dp).border(5.dp, Color.White.copy(alpha = 0.3f), CircleShape).padding(5.dp).clip(CircleShape).background(Color.White)
            .clickable(enabled = !enCours, role = Role.Button, onClick = onClick)
            .semantics { contentDescription = if (enCours) "Photo en cours" else "Prendre la photo" },
        contentAlignment = Alignment.Center,
    ) {
        if (enCours) CircularProgressIndicator(color = CouleursClaires.accentProfond, modifier = Modifier.size(40.dp))
    }
}
