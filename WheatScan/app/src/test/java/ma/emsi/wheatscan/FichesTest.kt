package ma.emsi.wheatscan

import ma.emsi.wheatscan.donnees.DepotFiches
import ma.emsi.wheatscan.donnees.Fiche
import ma.emsi.wheatscan.donnees.analysesDeLaSemaine
import ma.emsi.wheatscan.donnees.estEnregistrable
import ma.emsi.wheatscan.ml.Alerte
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.Prediction
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.time.LocalDateTime
import java.time.ZoneId

class FichesTest {
    @get:Rule val tmp = TemporaryFolder()

    private val zone = ZoneId.of("Africa/Casablanca")
    private fun ms(texte: String) = LocalDateTime.parse(texte).atZone(zone).toInstant().toEpochMilli()

    private fun diagnostic(p: Float = 0.62f, alerte: Alerte? = null) = Diagnostic(
        listOf(Prediction("brown_rust", "Rouille brune", p), Prediction("powdery_mildew", "Oïdium", 1 - p)),
        24.5, 36.0, 960, 1280, "modele", 4, 0.3617, alerte,
    )
    private fun fiche(i: Int) = Fiche("f$i", 1000L + i, diagnostic())

    /** L'accueil s'ouvre sur les boutons des la premiere analyse, meme sans fiche ou apres leur suppression. */
    @Test fun dejaUtilise() {
        val depot = DepotFiches(File(tmp.root, "neuf"))
        assertFalse(depot.dejaUtilise)
        depot.lire()
        assertFalse(depot.dejaUtilise)
        depot.marquerUtilise()
        assertTrue(depot.dejaUtilise)
        depot.ajouter(fiche(1)) { it.writeText("x") }; depot.supprimer("f1")
        assertTrue(DepotFiches(File(tmp.root, "neuf")).dejaUtilise)
    }

    /** Mercredi 30 decembre 2026 : la semaine commence le lundi 28 a 0 h. */
    @Test fun compteurDeLaSemaine() {
        val maintenant = ms("2026-12-30T17:00")
        val dates = listOf("2026-12-30T16:59", "2026-12-28T00:00", "2026-12-27T23:59", "2026-12-23T12:00").map(::ms)
        assertEquals(2, analysesDeLaSemaine(dates, maintenant, zone))
        assertEquals(0, analysesDeLaSemaine(emptyList(), maintenant, zone))
        assertEquals(0, analysesDeLaSemaine(listOf(ms("2026-12-31T08:00")), maintenant, zone))   // date future ignoree
    }

    @Test fun compteurLundiEtDimanche() {
        val lundi = ms("2026-12-28T09:00"); val dimanche = ms("2027-01-03T20:00")
        assertEquals(1, analysesDeLaSemaine(listOf(lundi), lundi, zone))
        assertEquals(1, analysesDeLaSemaine(listOf(lundi), dimanche, zone))   // a cheval sur deux annees
    }

    @Test fun incertainEtPhotoRejeteeNeSontPasEnregistres() {
        assertTrue(diagnostic().estEnregistrable)
        assertFalse(diagnostic(p = 0.36f).copy(seuilAbstention = 0.65).estEnregistrable)
        assertFalse(diagnostic(alerte = Alerte("Photo inutilisable", "Trop sombre")).estEnregistrable)
        assertFalse(diagnostic(p = 0.99f, alerte = Alerte.PAS_DE_BLE).estEnregistrable)   // voiture, rue... : ni fiche ni compteur
    }

    @Test fun limiteDeCentFiches() {
        val dossier = tmp.newFolder("fiches"); val depot = DepotFiches(dossier)
        repeat(103) { i -> depot.ajouter(fiche(i)) { it.writeText("photo") } }
        val lues = DepotFiches(dossier).lire()
        assertEquals(100, lues.size)
        assertEquals("f102", lues.first().id)   // la plus recente en premier
        assertEquals("f3", lues.last().id)      // les 3 plus anciennes sont effacees
        assertFalse(depot.photo("f2").exists()); assertTrue(depot.photo("f3").exists())
        assertEquals(100, dossier.listFiles { f: File -> f.extension == "jpg" }!!.size)
    }

    @Test fun relectureIdentiqueEtSuppression() {
        val depot = DepotFiches(File(tmp.root, "absent"))
        assertTrue(depot.lire().isEmpty())
        depot.ajouter(fiche(1)) { it.writeText("photo") }; depot.ajouter(fiche(2)) { it.writeText("photo") }
        assertEquals(fiche(2), depot.lire().first())
        assertEquals(listOf(fiche(1)), depot.supprimer("f2"))
        assertFalse(depot.photo("f2").exists())
        assertEquals(listOf(fiche(1)), depot.lire())
    }
}
