package ma.emsi.wheatscan

import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import ma.emsi.wheatscan.ml.Alerte
import ma.emsi.wheatscan.ml.FiltreBle
import ma.emsi.wheatscan.ml.Pretraitement
import ma.emsi.wheatscan.ml.TFLiteClassifier
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import kotlin.math.abs

/** Filtre D27 sur le telephone : memes scores et memes decisions que sur PC (assets de test filtre/, non versionnes). */
@RunWith(AndroidJUnit4::class)
class FiltreTest {
    @Test
    fun memesDecisionsQueSurPc() {
        val inst = InstrumentationRegistry.getInstrumentation(); val app = inst.targetContext
        val attendus = JSONObject(inst.context.assets.open("filtre/attendus.json").bufferedReader().use { it.readText() })
        val filtre = FiltreBle(app); val classifieur = TFLiteClassifier.obtenir(app)
        var ecart = 0.0; var ms = 0.0; var differents = 0
        for (nom in attendus.keys()) {
            val f = File(app.cacheDir, nom)
            inst.context.assets.open("filtre/$nom").use { e -> f.outputStream().use { e.copyTo(it) } }
            val tenseur = Pretraitement.redimensionner(Pretraitement.charger(app, Uri.fromFile(f)), 224)
            val t = System.nanoTime(); val s = filtre.score(tenseur); ms += (System.nanoTime() - t) / 1e6
            val pc = attendus.getJSONObject(nom)
            ecart = maxOf(ecart, abs(s - pc.getDouble("score")))
            val refuse = classifieur.analyser(app, Uri.fromFile(f)).first.alerte == Alerte.PAS_DE_BLE
            if (refuse == pc.getBoolean("ble")) differents++
            f.delete()
        }
        File(app.filesDir, "filtre_test.txt").writeText("${attendus.length()} images ; decisions differentes : $differents ; ecart max du score : $ecart ; duree moyenne : ${ms / attendus.length()} ms\n")
        filtre.close()
        assertEquals(0, differents)
    }
}
