package ma.emsi.wheatscan.donnees

import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.Prediction
import org.json.JSONArray
import org.json.JSONObject
import java.time.DayOfWeek
import java.time.Instant
import java.time.ZoneId
import java.time.temporal.TemporalAdjusters

/** Une analyse conservee sur le telephone. Seuls les diagnostics affiches deviennent des fiches. */
data class Fiche(val id: String, val dateMs: Long, val diagnostic: Diagnostic) {

    fun versJson(): JSONObject = JSONObject()
        .put("id", id).put("date", dateMs)
        .put("predictions", JSONArray().apply {
            diagnostic.predictions.forEach {
                put(JSONObject().put("classe", it.classe).put("nom", it.nomFr).put("p", it.probabilite.toDouble()))
            }
        })
        .put("inference_ms", diagnostic.latenceInferenceMs).put("pretraitement_ms", diagnostic.latencePretraitementMs)
        .put("largeur", diagnostic.largeurImage).put("hauteur", diagnostic.hauteurImage)
        .put("modele", diagnostic.modele).put("threads", diagnostic.threads).put("seuil", diagnostic.seuilAbstention)

    companion object {
        fun depuisJson(o: JSONObject): Fiche {
            val p = o.getJSONArray("predictions")
            return Fiche(
                o.getString("id"), o.getLong("date"),
                Diagnostic(
                    List(p.length()) { i ->
                        p.getJSONObject(i).let { Prediction(it.getString("classe"), it.getString("nom"), it.getDouble("p").toFloat()) }
                    },
                    o.getDouble("inference_ms"), o.getDouble("pretraitement_ms"), o.getInt("largeur"), o.getInt("hauteur"),
                    o.getString("modele"), o.getInt("threads"), o.getDouble("seuil"),
                ),
            )
        }
    }
}

/** Un diagnostic devient une fiche s'il est affiche : photo utilisable, qui montre du ble, et modele qui ne s'abstient pas. */
val Diagnostic.estEnregistrable: Boolean get() = alerte == null && accepte

/** Nombre d'analyses depuis lundi 0 h (heure du telephone). */
fun analysesDeLaSemaine(dates: List<Long>, maintenant: Long, zone: ZoneId = ZoneId.systemDefault()): Int {
    val lundi = Instant.ofEpochMilli(maintenant).atZone(zone).toLocalDate()
        .with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).atStartOfDay(zone).toInstant().toEpochMilli()
    return dates.count { it in lundi..maintenant }
}
