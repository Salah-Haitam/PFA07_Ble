package ma.emsi.wheatscan.donnees

import org.json.JSONArray
import java.io.File

/**
 * Fiches dans le stockage prive de l'application : index.json et une photo reduite <id>.jpg par fiche.
 * Rien n'est envoye. Au-dela de [LIMITE] fiches, les plus anciennes sont effacees avec leur photo.
 */
class DepotFiches(private val dossier: File) {

    private val index = File(dossier, "index.json")

    /** Vrai des la premiere analyse terminee, meme sans fiche (diagnostic incertain) ou apres suppression des fiches. */
    val dejaUtilise: Boolean get() = dossier.exists()

    fun marquerUtilise() { dossier.mkdirs() }

    fun photo(id: String) = File(dossier, "$id.jpg")

    /** Fiches, la plus recente en premier. Une entree illisible est ignoree, sans perdre les autres. */
    @Synchronized
    fun lire(): List<Fiche> {
        if (!index.exists()) return emptyList()
        val a = runCatching { JSONArray(index.readText()) }.getOrElse { return emptyList() }
        return (0 until a.length()).mapNotNull { i -> runCatching { Fiche.depuisJson(a.getJSONObject(i)) }.getOrNull() }
            .sortedByDescending { it.dateMs }
    }

    /** Ajoute une fiche ([ecrirePhoto] ecrit sa photo) et renvoie la liste a jour. */
    @Synchronized
    fun ajouter(fiche: Fiche, ecrirePhoto: (File) -> Unit): List<Fiche> {
        dossier.mkdirs()
        ecrirePhoto(photo(fiche.id))
        val toutes = (listOf(fiche) + lire()).sortedByDescending { it.dateMs }
        return ecrire(toutes.take(LIMITE)).also { toutes.drop(LIMITE).forEach { photo(it.id).delete() } }
    }

    @Synchronized
    fun supprimer(id: String): List<Fiche> = ecrire(lire().filter { it.id != id }).also { photo(id).delete() }

    /** Ecriture par renommage : un arret brutal ne laisse jamais un index a moitie ecrit. */
    private fun ecrire(fiches: List<Fiche>): List<Fiche> {
        val tmp = File(dossier, "index.tmp")
        tmp.writeText(JSONArray().apply { fiches.forEach { put(it.versJson()) } }.toString())
        if (!tmp.renameTo(index)) { tmp.copyTo(index, overwrite = true); tmp.delete() }
        return fiches
    }

    companion object { const val LIMITE = 100 }
}
