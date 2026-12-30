package ma.emsi.wheatscan.ml

import android.content.Context
import android.net.Uri
import org.json.JSONObject
import org.tensorflow.lite.Interpreter
import java.io.Closeable
import java.io.FileInputStream
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel
import kotlin.math.exp

/**
 * Classifieur local (LiteRT / TensorFlow Lite), sans reseau.
 *
 * Le modele et son contrat sont decrits dans assets/modele.json (fichier, normalisation, ordre des classes) :
 * changer de modele (E0 : normalisation "div255") ne demande que de changer ce fichier. Il porte aussi la regle H5
 * gelee : probabilites = softmax(logits / temperature) ; abstention si la plus grande est < seuil_abstention.
 * Une seule instance (singleton) : le modele est projete en memoire et l'interpreteur cree une fois ;
 * close() le libere (appele par le ViewModel dans onCleared).
 */
class TFLiteClassifier private constructor(context: Context) : Closeable {

    private val config = JSONObject(context.assets.open("modele.json").bufferedReader().use { it.readText() })
    val nomModele: String = config.getString("nom")
    val taille: Int = config.getInt("taille_entree")
    private val diviserPar255 = config.getString("normalisation") == "div255"
    private val classes = config.getJSONArray("classes").let { a -> List(a.length()) { a.getString(it) } }
    private val nomsFr = config.getJSONArray("noms_fr").let { a -> List(a.length()) { a.getString(it) } }
    val temperature = config.getDouble("temperature")
    val seuilAbstention = config.getDouble("seuil_abstention")
    val threads = 4

    private val interpreteur: Interpreter = Interpreter(
        chargerModele(context, config.getString("fichier")),
        Interpreter.Options().setNumThreads(threads).setUseXNNPACK(true),
    )
    private val sortie = Array(1) { FloatArray(classes.size) }
    private val filtre = FiltreBle(context)

    init {
        val entree = interpreteur.getInputTensor(0).shape()
        require(entree.contentEquals(intArrayOf(1, taille, taille, 3))) { "Entree du modele inattendue : ${entree.toList()}" }
        require(interpreteur.getOutputTensor(0).shape().last() == classes.size) { "Nombre de sorties different du nombre de classes" }
    }

    /** Analyse complete d'une image : chargement, pretraitement, inference, softmax, tri. */
    fun analyser(context: Context, uri: Uri): Pair<Diagnostic, ImageRgb> {
        val t0 = System.nanoTime()
        val image = Pretraitement.charger(context, uri)
        val tenseur = Pretraitement.redimensionner(image, taille)
        val t1 = System.nanoTime()
        val (logits, latence) = inferer(tenseur)
        val pretraitement = (t1 - t0) / 1e6
        val qualite = Pretraitement.controlerQualite(image)
        val alerte = when {
            qualite != null -> Alerte("Photo inutilisable", qualite)
            !filtre.estDuBle(tenseur) -> Alerte.PAS_DE_BLE
            else -> null
        }
        return Diagnostic(trier(logits), latence, pretraitement, image.largeur, image.hauteur, nomModele, threads,
            seuilAbstention, alerte) to image
    }

    /** Inference sur un tenseur deja pretraite (pixels [0, 255], NHWC) ; renvoie les logits et la latence (ms). */
    @Synchronized
    fun inferer(tenseur: FloatArray): Pair<FloatArray, Double> {
        val entree = Pretraitement.versTenseur(tenseur, diviserPar255)
        val t = System.nanoTime()
        interpreteur.run(entree, sortie)
        val latence = (System.nanoTime() - t) / 1e6
        return sortie[0].copyOf() to latence
    }

    fun trier(logits: FloatArray): List<Prediction> =
        softmax(logits, temperature).mapIndexed { i, p -> Prediction(classes[i], nomsFr[i], p) }.sortedByDescending { it.probabilite }

    override fun close() {
        synchronized(Companion) {
            interpreteur.close()
            filtre.close()
            if (instance === this) instance = null
        }
    }

    companion object {
        @Volatile private var instance: TFLiteClassifier? = null

        /** Renvoie l'instance unique (creee au premier appel). */
        fun obtenir(context: Context): TFLiteClassifier =
            instance ?: synchronized(this) { instance ?: TFLiteClassifier(context.applicationContext).also { instance = it } }

        /** softmax(logits / temperature) ; temperature = 1 : softmax ordinaire. */
        fun softmax(logits: FloatArray, temperature: Double = 1.0): FloatArray {
            val m = logits.max()
            val e = DoubleArray(logits.size) { exp((logits[it] - m) / temperature) }
            val s = e.sum()
            return FloatArray(logits.size) { (e[it] / s).toFloat() }
        }

    }
}

/** Modele des assets projete en memoire. */
internal fun chargerModele(context: Context, fichier: String): MappedByteBuffer =
    context.assets.openFd(fichier).use { fd ->
        FileInputStream(fd.fileDescriptor).channel.use { ch ->
            ch.map(FileChannel.MapMode.READ_ONLY, fd.startOffset, fd.declaredLength)
        }
    }
