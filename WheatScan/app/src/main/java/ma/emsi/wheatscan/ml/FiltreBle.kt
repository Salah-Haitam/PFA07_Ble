package ma.emsi.wheatscan.ml

import android.content.Context
import android.util.Base64
import org.json.JSONObject
import org.tensorflow.lite.Interpreter
import java.io.Closeable
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Filtre d'entree (avenant D27) : la photo montre-t-elle du ble ? Le modele de diagnostic ne connait que 5 classes de
 * ble et classerait aussi une voiture. Extracteur MobileNetV3 small (MediaPipe) puis regression logistique, decrits
 * dans assets/filtre.json. Il ne change pas le diagnostic : il decide seulement si on l'affiche.
 */
class FiltreBle(context: Context) : Closeable {

    private val config = JSONObject(context.assets.open("filtre.json").bufferedReader().use { it.readText() })
    private val poids = ByteBuffer.wrap(Base64.decode(config.getString("poids_float32_base64"), Base64.DEFAULT))
        .order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer().let { b -> FloatArray(b.remaining()).also(b::get) }
    private val biais = config.getDouble("biais")
    private val seuil = config.getDouble("seuil")
    private val interpreteur = Interpreter(
        chargerModele(context, config.getString("fichier")), Interpreter.Options().setNumThreads(4).setUseXNNPACK(true),
    )
    private val sortie = Array(1) { FloatArray(poids.size) }

    init { require(interpreteur.getOutputTensor(0).shape().last() == poids.size) { "Filtre : tailles differentes" } }

    /** Score lineaire ; [tenseur] : pixels [0, 255] en 224 x 224, le meme que pour le diagnostic. */
    @Synchronized
    fun score(tenseur: FloatArray): Double {
        interpreteur.run(Pretraitement.versTenseur(tenseur, diviserPar255 = true), sortie)
        var s = biais
        for (i in poids.indices) s += poids[i].toDouble() * sortie[0][i]
        return s
    }

    fun estDuBle(tenseur: FloatArray): Boolean = score(tenseur) >= seuil

    override fun close() = interpreteur.close()
}
