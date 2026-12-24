package ma.emsi.wheatscan.ui.screens

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.Preview
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.outlined.PhotoCamera
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButtonDefaults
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import java.io.File
import android.util.Size as TailleAndroid

private fun cameraAutorisee(context: Context) =
    ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

@Composable
fun CameraScreen(onPhoto: (Uri) -> Unit, onRetour: () -> Unit) {
    val context = LocalContext.current
    var autorisee by remember { mutableStateOf(cameraAutorisee(context)) }
    var refusDefinitif by remember { mutableStateOf(false) }
    val demande = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        autorisee = ok
        // Refus sans possibilite de redemander (« Ne plus demander ») : il faut passer par les parametres.
        refusDefinitif = !ok && (context as? Activity)?.let {
            !ActivityCompat.shouldShowRequestPermissionRationale(it, Manifest.permission.CAMERA)
        } == true
    }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        if (autorisee) {
            ApercuCamera(onPhoto)
        } else {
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
        FilledIconButton(
            onClick = onRetour,
            modifier = Modifier.safeDrawingPadding().padding(12.dp).align(Alignment.TopStart),
            colors = IconButtonDefaults.filledIconButtonColors(containerColor = Color.Black.copy(alpha = 0.45f), contentColor = Color.White),
        ) {
            Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour")
        }
    }
}

/** Ecran explicatif affiche AVANT la demande systeme (premier usage) et apres un refus. */
@Composable
private fun ExplicationPermission(refusDefinitif: Boolean, onAutoriser: () -> Unit, onParametres: () -> Unit, onRetour: () -> Unit) {
    Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        Column(
            Modifier.fillMaxSize().safeDrawingPadding().padding(28.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Icon(Icons.Outlined.PhotoCamera, contentDescription = null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(56.dp))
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
                modifier = Modifier.fillMaxWidth().height(52.dp), shape = MaterialTheme.shapes.medium,
            ) { Text(if (refusDefinitif) "Ouvrir les paramètres" else "Autoriser l'appareil photo") }
            Spacer(Modifier.height(10.dp))
            OutlinedButton(onClick = onRetour, modifier = Modifier.fillMaxWidth().height(52.dp), shape = MaterialTheme.shapes.medium) {
                Text("Retour")
            }
        }
    }
}

@Composable
private fun ApercuCamera(onPhoto: (Uri) -> Unit) {
    val context = LocalContext.current
    val cycleDeVie = LocalLifecycleOwner.current
    var enCours by remember { mutableStateOf(false) }
    var erreur by remember { mutableStateOf<String?>(null) }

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
        val futur = ProcessCameraProvider.getInstance(context)
        futur.addListener({
            val fournisseur = futur.get()
            val apercu = Preview.Builder().build().also { it.setSurfaceProvider(vue.surfaceProvider) }
            runCatching {
                fournisseur.unbindAll()
                fournisseur.bindToLifecycle(cycleDeVie, CameraSelector.DEFAULT_BACK_CAMERA, apercu, capture)
            }.onFailure { erreur = "Caméra indisponible : ${it.message}" }
        }, ContextCompat.getMainExecutor(context))
        onDispose { runCatching { futur.get().unbindAll() } }
    }

    Box(Modifier.fillMaxSize()) {
        AndroidView(factory = { vue }, modifier = Modifier.fillMaxSize())

        // Cadre vert centre, 70 % de la largeur, pour aider au cadrage
        Column(
            Modifier.fillMaxSize().safeDrawingPadding(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            Box(
                Modifier.fillMaxWidth(0.7f).aspectRatio(1f)
                    .border(BorderStroke(3.dp, MaterialTheme.colorScheme.primary), RoundedCornerShape(16.dp))
            )
            Spacer(Modifier.height(16.dp))
            Text(
                erreur ?: "Centrez la feuille dans le cadre",
                color = Color.White, style = MaterialTheme.typography.titleMedium,
                modifier = Modifier.background(Color.Black.copy(alpha = 0.45f), RoundedCornerShape(12.dp)).padding(horizontal = 14.dp, vertical = 8.dp),
            )
        }

        // Declencheur rond
        Box(
            Modifier.align(Alignment.BottomCenter).safeDrawingPadding().padding(bottom = 36.dp).size(78.dp)
                .border(4.dp, Color.White, CircleShape).padding(7.dp),
            contentAlignment = Alignment.Center,
        ) {
            if (enCours) {
                CircularProgressIndicator(color = Color.White, modifier = Modifier.size(40.dp))
            } else {
                FilledIconButton(
                    onClick = {
                        enCours = true
                        // Une seule photo gardee en cache : les precedentes sont effacees.
                        context.cacheDir.listFiles { f -> f.name.startsWith("photo_") }?.forEach { it.delete() }
                        val fichier = File(context.cacheDir, "photo_${System.currentTimeMillis()}.jpg")
                        capture.takePicture(
                            ImageCapture.OutputFileOptions.Builder(fichier).build(),
                            ContextCompat.getMainExecutor(context),
                            object : ImageCapture.OnImageSavedCallback {
                                override fun onImageSaved(r: ImageCapture.OutputFileResults) { onPhoto(Uri.fromFile(fichier)) }
                                override fun onError(e: ImageCaptureException) { enCours = false; erreur = "Échec de la photo : ${e.message}" }
                            },
                        )
                    },
                    modifier = Modifier.fillMaxSize(),
                    shape = CircleShape,
                    colors = IconButtonDefaults.filledIconButtonColors(containerColor = Color.White, contentColor = MaterialTheme.colorScheme.primary),
                ) {
                    Icon(Icons.Outlined.PhotoCamera, contentDescription = "Prendre la photo", modifier = Modifier.size(30.dp))
                }
            }
        }
    }
}
