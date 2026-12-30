package ma.emsi.wheatscan

import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.Prediction
import ma.emsi.wheatscan.partage.textePartage
import ma.emsi.wheatscan.ui.contenu.AVERTISSEMENT
import ma.emsi.wheatscan.ui.contenu.NiveauScore
import ma.emsi.wheatscan.ui.contenu.formaterScore
import ma.emsi.wheatscan.ui.contenu.infoClasse
import ma.emsi.wheatscan.ui.contenu.niveauScore
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ScoreTest {
    private val t = 0.36169640578640966   // modele.json

    @Test fun seuilsDuScore() {
        assertEquals(NiveauScore.INCERTAIN, niveauScore(0.3616f, t))
        assertEquals(NiveauScore.MOYEN, niveauScore(0.3617f, t))
        assertEquals(NiveauScore.MOYEN, niveauScore(0.70f, t))
        assertEquals(NiveauScore.ELEVE, niveauScore(0.701f, t))
    }

    /** « Incertain » a l'ecran et abstention du modele sont la meme regle. */
    @Test fun memeRegleQueLeModele() {
        for (i in 0..1000) {
            val p = i / 1000f
            val d = Diagnostic(listOf(Prediction("septoria", "Septoriose", p)), 0.0, 0.0, 1, 1, "m", 4, t)
            assertEquals(d.accepte, niveauScore(p, t) != NiveauScore.INCERTAIN)
        }
    }

    @Test fun formatDuScore() {
        assertEquals("62\u00A0%", formaterScore(0.624f))
        assertEquals("< 1\u00A0%", formaterScore(0.004f))
        assertEquals("> 99\u00A0%", formaterScore(0.997f))
        assertEquals("100\u00A0%", formaterScore(1f)); assertEquals("0\u00A0%", formaterScore(0f))
    }

    /** Chaque maladie a un nom latin et une source ; aucun chiffre dans les descriptions. */
    @Test fun textesDesClasses() {
        for (classe in listOf("brown_rust", "yellow_rust", "septoria", "powdery_mildew")) {
            val info = infoClasse(classe, "?")
            assertNotNull(info.latin); assertNotNull(info.source); assertNotNull(info.adresse)
            assertFalse(info.description.any { it.isDigit() })
        }
        assertNull(infoClasse("healthy", "?").latin)
        assertEquals("Classe nouvelle", infoClasse("inconnue", "Classe nouvelle").nomTitre)
    }

    @Test fun textePartageAvecAvertissement() {
        val d = Diagnostic(listOf(Prediction("yellow_rust", "Rouille jaune", 0.58f)), 0.0, 0.0, 1, 1, "m", 4, t)
        val texte = textePartage(d)
        assertTrue("Rouille jaune" in texte && "58\u00A0%" in texte && AVERTISSEMENT in texte)
    }
}
