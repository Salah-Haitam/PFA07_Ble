package ma.emsi.wheatscan.ui

import android.app.Application
import android.graphics.Bitmap
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import ma.emsi.wheatscan.ml.Diagnostic
import ma.emsi.wheatscan.ml.Pretraitement
import ma.emsi.wheatscan.ml.TFLiteClassifier

sealed interface EtatAnalyse {
    data object Vide : EtatAnalyse
    data object EnCours : EtatAnalyse
    data class Termine(val diagnostic: Diagnostic, val apercu: Bitmap) : EtatAnalyse
    data class Erreur(val message: String) : EtatAnalyse
}

/**
 * Porte l'interpreteur (cree une seule fois) et l'etat de l'analyse, partage par les trois ecrans.
 * L'interpreteur est libere dans onCleared.
 */
class WheatScanViewModel(application: Application) : AndroidViewModel(application) {

    private val chargement = lazy { TFLiteClassifier.obtenir(application) }
    private val classifieur by chargement

    private val _etat = MutableStateFlow<EtatAnalyse>(EtatAnalyse.Vide)
    val etat: StateFlow<EtatAnalyse> = _etat.asStateFlow()

    init {
        // Charge le modele en arriere-plan des le lancement : la premiere analyse n'attend pas le chargement.
        viewModelScope.launch(Dispatchers.Default) { runCatching { classifieur } }
    }

    fun analyser(uri: Uri) {
        _etat.value = EtatAnalyse.EnCours
        viewModelScope.launch {
            _etat.value = withContext(Dispatchers.Default) {
                runCatching {
                    val (diagnostic, image) = classifieur.analyser(getApplication(), uri)
                    EtatAnalyse.Termine(diagnostic, Pretraitement.apercu(image))
                }.getOrElse { EtatAnalyse.Erreur(it.message ?: "Erreur inconnue") }
            }
        }
    }

    fun reinitialiser() {
        _etat.value = EtatAnalyse.Vide
    }

    override fun onCleared() {
        if (chargement.isInitialized()) classifieur.close()
        super.onCleared()
    }
}
