package ma.emsi.wheatscan.ui.contenu

import kotlin.math.roundToInt

/** Couleur de la barre. Sous le seuil d'abstention du modele (modele.json), aucun score n'est affiche. */
enum class NiveauScore { ELEVE, MOYEN, INCERTAIN }

const val SEUIL_SCORE_ELEVE = 0.70f

fun niveauScore(p: Float, seuilAbstention: Double) = when {
    p < seuilAbstention -> NiveauScore.INCERTAIN
    p > SEUIL_SCORE_ELEVE -> NiveauScore.ELEVE
    else -> NiveauScore.MOYEN
}

/** Pourcentage entier ; jamais « 0 % » ni « 100 % » pour un score qui ne l'est pas exactement. */
fun formaterScore(p: Float): String {
    val n = (p * 100).roundToInt()
    return when {
        n == 0 && p > 0f -> "< 1\u00A0%"
        n == 100 && p < 1f -> "> 99\u00A0%"
        else -> "$n\u00A0%"
    }
}

const val AVERTISSEMENT = "Aide à l'observation. Ne remplace pas l'avis d'un agronome. Modèle expérimental : il se trompe souvent."
