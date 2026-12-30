package ma.emsi.wheatscan.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import ma.emsi.wheatscan.donnees.DepotFiches
import ma.emsi.wheatscan.donnees.Fiche
import ma.emsi.wheatscan.donnees.estEnregistrable
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.Pretraitement
import ma.emsi.wheatscan.ml.TFLiteClassifier
import java.io.File

sealed interface EtatAnalyse {
    data object Vide : EtatAnalyse
    data object EnCours : EtatAnalyse
    data class Termine(val diagnostic: Diagnostic, val apercu: Bitmap) : EtatAnalyse
    data class Erreur(val message: String) : EtatAnalyse
}

/**
 * Porte l'interpreteur (cree une seule fois), l'etat de l'analyse et les fiches, partages par tous les ecrans.
 * L'interpreteur est libere dans onCleared.
 */
class WheatScanViewModel(application: Application) : AndroidViewModel(application) {

    private val chargement = lazy { TFLiteClassifier.obtenir(application) }
    private val classifieur by chargement
    private val depot = DepotFiches(File(application.filesDir, "fiches"))

    private val _etat = MutableStateFlow<EtatAnalyse>(EtatAnalyse.Vide)
    val etat: StateFlow<EtatAnalyse> = _etat.asStateFlow()

    private val _modelePret = MutableStateFlow(false)
    /** Vrai seulement quand le modele est charge et verifie. */
    val modelePret: StateFlow<Boolean> = _modelePret.asStateFlow()

    private val _fiches = MutableStateFlow<List<Fiche>?>(null)
    /** Fiches, la plus recente en premier ; null tant que le stockage n'est pas lu. */
    val fiches: StateFlow<List<Fiche>?> = _fiches.asStateFlow()

    /** Lu au lancement : l'accueil ne change pas de position pendant la premiere utilisation. */
    val dejaUtilise: Boolean = depot.dejaUtilise

    private var travail: Job? = null

    init {
        // Charge le modele en arriere-plan des le lancement : la premiere analyse n'attend pas le chargement.
        viewModelScope.launch(Dispatchers.Default) { runCatching { classifieur }.onSuccess { _modelePret.value = true } }
        viewModelScope.launch(Dispatchers.IO) { _fiches.compareAndSet(null, depot.lire()) }
    }

    fun analyser(uri: Uri) = lancer {
        val (diagnostic, image) = classifieur.analyser(getApplication(), uri)
        val apercu = Pretraitement.apercu(image)
        depot.marquerUtilise()
        if (diagnostic.estEnregistrable) enregistrer(diagnostic, apercu)
        EtatAnalyse.Termine(diagnostic, apercu)
    }

    /** Un stockage plein ne doit pas empecher d'afficher le diagnostic. */
    private fun enregistrer(diagnostic: Diagnostic, apercu: Bitmap) {
        val date = System.currentTimeMillis()
        runCatching {
            _fiches.value = depot.ajouter(Fiche("fiche_$date", date, diagnostic)) { f ->
                f.outputStream().use { apercu.compress(Bitmap.CompressFormat.JPEG, 88, it) }
            }
        }
    }

    /** Rouvre une fiche : meme ecran de resultat, sans nouvelle analyse. */
    fun ouvrir(fiche: Fiche) = lancer {
        val image = BitmapFactory.decodeFile(photo(fiche).path) ?: error("la photo de cette fiche est introuvable")
        EtatAnalyse.Termine(fiche.diagnostic, image)
    }

    fun photo(fiche: Fiche): File = depot.photo(fiche.id)

    fun supprimer(fiche: Fiche) {
        viewModelScope.launch(Dispatchers.IO) { _fiches.value = depot.supprimer(fiche.id) }
    }

    fun reinitialiser() {
        travail?.cancel()
        _etat.value = EtatAnalyse.Vide
    }

    private fun lancer(calcul: () -> EtatAnalyse.Termine) {
        travail?.cancel()
        _etat.value = EtatAnalyse.EnCours
        travail = viewModelScope.launch {
            val resultat = withContext(Dispatchers.Default) {
                runCatching(calcul).getOrElse { EtatAnalyse.Erreur(it.message ?: "Erreur inconnue") }
            }
            _etat.value = resultat
        }
    }

    override fun onCleared() {
        if (chargement.isInitialized()) classifieur.close()
        super.onCleared()
    }
}
