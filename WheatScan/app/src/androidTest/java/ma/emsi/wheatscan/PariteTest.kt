package ma.emsi.wheatscan

import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import ma.emsi.wheatscan.ml.Pretraitement
import ma.emsi.wheatscan.ml.TFLiteClassifier
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Parite de bout en bout (avenant au protocole S8 v3) : les 50 PNG du lot de parite (out/s9/telephone/lot_parite.csv,
 * copies dans les assets de test par preparer_parite_app.py) passent par le VRAI pipeline de l'application
 * (decodage, orientation EXIF, redimensionnement, inference). Pour chaque image, le test ecrit dans files/parite/ :
 *   tenseur_NN.bin (float32 little-endian, 224 x 224 x 3, avant normalisation) et logits_NN.bin (5 float32),
 * et chaine.csv : les durees de la chaine complete (fichier -> logits) sur 3 passages.
 * La comparaison avec le PC est faite par mesures_telephone.py comparer-app : ce test ne juge rien.
 */
@RunWith(AndroidJUnit4::class)
class PariteTest {

    @Test
    fun pipelineSurLotDeParite() {
        val inst = InstrumentationRegistry.getInstrumentation()
        val app = inst.targetContext
        val assetsTest = inst.context.assets
        val noms = assetsTest.list("parite")!!.filter { it.endsWith(".png") }.sorted()
        assertTrue("lot de parite absent : lancer preparer_parite_app.py", noms.isNotEmpty())

        val sortie = File(app.filesDir, "parite").apply { deleteRecursively(); mkdirs() }
        val classifieur = TFLiteClassifier.obtenir(app)
        val chaine = StringBuilder("passage,image,total_ms,pretraitement_ms,inference_ms\n")

        for (passage in 1..3) {
            for (nom in noms) {
                val n = nom.removeSuffix(".png")
                val fichier = File(app.cacheDir, "parite_$nom")
                assetsTest.open("parite/$nom").use { e -> fichier.outputStream().use { e.copyTo(it) } }
                val t0 = System.nanoTime()
                val image = Pretraitement.charger(app, Uri.fromFile(fichier))
                val tenseur = Pretraitement.redimensionner(image, classifieur.taille)
                val t1 = System.nanoTime()
                val (logits, inference) = classifieur.inferer(tenseur)
                val t2 = System.nanoTime()
                fichier.delete()
                chaine.append("$passage,$n,${(t2 - t0) / 1e6},${(t1 - t0) / 1e6},$inference\n")
                if (passage == 1) {
                    ecrire(File(sortie, "tenseur_$n.bin"), tenseur)
                    ecrire(File(sortie, "logits_$n.bin"), logits)
                } else {
                    // les sorties doivent etre identiques d'un passage a l'autre
                    ecrire(File(sortie, "logits_${n}_p$passage.bin"), logits)
                }
            }
        }
        File(sortie, "chaine.csv").writeText(chaine.toString())
        File(sortie, "appareil.txt").writeText("${android.os.Build.MODEL} | Android ${android.os.Build.VERSION.RELEASE} | ${classifieur.nomModele}\n")
    }

    private fun ecrire(f: File, v: FloatArray) {
        val b = ByteBuffer.allocate(v.size * 4).order(ByteOrder.LITTLE_ENDIAN)
        b.asFloatBuffer().put(v)
        f.writeBytes(b.array())
    }
}
