package ma.emsi.wheatscan.ui.contenu

/**
 * Textes d'une classe. [article] et [nomTitre] forment le titre (« Une » + « rouille brune » en italique).
 * Les descriptions resument la source citee, sans chiffre, ni gravite, ni perte de rendement.
 */
data class InfoClasse(
    val article: String,
    val nomTitre: String,
    val latin: String?,
    val titreFiche: String,
    val description: String,
    val source: String?,
    val adresse: String?,
)

private const val A_PROPOS = "À propos de cette maladie"

private val INFOS = mapOf(
    "brown_rust" to InfoClasse(
        "Une", "rouille brune", "Puccinia triticina", A_PROPOS,
        "De petites pustules brun-orangé, rondes et dispersées, apparaissent surtout sur la face supérieure des feuilles. " +
            "La maladie est favorisée par un temps doux et humide, quand l'eau reste plusieurs heures sur les feuilles. " +
            "Le vent transporte les spores d'une plante à l'autre.",
        "University of Nebraska–Lincoln Extension, publication G2180 (rouille brune du blé)",
        "extensionpubs.unl.edu/publication/g2180",
    ),
    "yellow_rust" to InfoClasse(
        "Une", "rouille jaune", "Puccinia striiformis", A_PROPOS,
        "Des pustules jaunes s'alignent en stries dans le sens de la feuille, contrairement à celles de la rouille brune. " +
            "Au début, le tissu peut seulement jaunir, sans pustule visible. " +
            "Un hiver doux et un printemps frais et humide favorisent la maladie.",
        "Utah State University Extension, « Wheat Stripe Rust »",
        "extension.usu.edu/crops/research/wheat-stripe-rust",
    ),
    "septoria" to InfoClasse(
        "Une", "septoriose", "Zymoseptoria tritici", A_PROPOS,
        "Des taches jaunâtres, puis brunes à centre grisâtre, débutent le plus souvent sur les feuilles du bas. " +
            "De minuscules points noirs dans ces taches sont le signe le plus fiable. " +
            "Un temps frais, pluvieux et venteux, qui garde les feuilles mouillées, favorise la maladie.",
        "Ohio State University Extension, fiche PLPATH-CER-07 (taches foliaires du blé)",
        "ohioline.osu.edu/factsheet/plpath-cer-07",
    ),
    "powdery_mildew" to InfoClasse(
        "Un", "oïdium", "Blumeria graminis", A_PROPOS,
        "Un feutrage poudreux, blanc puis gris-brun, couvre les feuilles, d'abord celles du bas, et parfois les tiges et les épis. " +
            "La maladie est favorisée par une température douce, un air très humide et un semis dense.",
        "Ohio State University Extension, fiche PLPATH-CER-11 (oïdium du blé)",
        "ohioline.osu.edu/factsheet/plpath-cer-11",
    ),
    "healthy" to InfoClasse(
        "Une", "feuille saine", null, "À propos de ce résultat",
        "Le modèle n'a retenu aucune des quatre maladies qu'il connaît. Cela ne prouve pas que la plante est saine : " +
            "une autre maladie, une carence ou un début d'infection peuvent lui échapper.",
        null, null,
    ),
)

/** Classe inconnue (modele remplace) : le nom du modele, sans texte invente. */
fun infoClasse(classe: String, nomFr: String): InfoClasse =
    INFOS[classe] ?: InfoClasse("", nomFr, null, "", "", null, null)
