package ma.emsi.wheatscan.ml

/** Une classe et sa probabilite calibree : softmax(logits / temperature). */
data class Prediction(
    val classe: String,      // identifiant du modele, ex. "brown_rust"
    val nomFr: String,       // nom affiche, ex. "Rouille brune"
    val probabilite: Float,  // entre 0 et 1
)

/** Raison de ne pas afficher de diagnostic. */
data class Alerte(val titre: String, val message: String) {
    companion object {
        val PAS_DE_BLE = Alerte(
            "Aucune feuille de blé reconnue",
            "WheatScan n'analyse que le blé. Placez une seule feuille, bien éclairée, au centre du cadre, puis reprenez la photo.",
        )
    }
}

/** Resultat complet d'une analyse : predictions triees par probabilite decroissante, et mesures. */
data class Diagnostic(
    val predictions: List<Prediction>,
    val latenceInferenceMs: Double,     // interpreter.run seul (System.nanoTime)
    val latencePretraitementMs: Double, // decodage + orientation EXIF + redimensionnement + tenseur
    val largeurImage: Int,
    val hauteurImage: Int,
    val modele: String,
    val threads: Int,
    val seuilAbstention: Double,        // t gele (H5)
    val alerte: Alerte? = null,         // photo inutilisable ou sans ble : pas de diagnostic
) {
    val meilleure: Prediction get() = predictions.first()

    /** Regle H5 : le modele repond si sa probabilite maximale calibree est >= t ; sinon il s'abstient. */
    val accepte: Boolean get() = meilleure.probabilite >= seuilAbstention
}
