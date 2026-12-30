package ma.emsi.wheatscan.partage

import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import androidx.core.content.FileProvider
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ui.contenu.AVERTISSEMENT
import ma.emsi.wheatscan.ui.contenu.formaterScore
import java.io.File

fun textePartage(d: Diagnostic): String =
    "WheatScan : ${d.meilleure.nomFr}\nScore du modèle : ${formaterScore(d.meilleure.probabilite)}\n\n$AVERTISSEMENT"

/** Copie la photo dans cache/partage, seul dossier expose. L'image est recompressee : ni position GPS ni autre EXIF. */
fun preparerPhoto(context: Context, photo: Bitmap): File {
    val dossier = File(context.cacheDir, "partage").apply { mkdirs() }
    return File(dossier, "wheatscan.jpg").apply { outputStream().use { photo.compress(Bitmap.CompressFormat.JPEG, 90, it) } }
}

/** Feuille de partage d'Android : l'utilisateur choisit l'application, WheatScan n'envoie rien elle-meme. */
fun partager(context: Context, d: Diagnostic, photo: File) {
    val uri = FileProvider.getUriForFile(context, "${context.packageName}.partage", photo)
    val envoi = Intent(Intent.ACTION_SEND).apply {
        type = "image/jpeg"
        putExtra(Intent.EXTRA_STREAM, uri)
        putExtra(Intent.EXTRA_TEXT, textePartage(d))
        clipData = ClipData.newRawUri(null, uri)
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    context.startActivity(Intent.createChooser(envoi, "Partager le résultat"))
}
