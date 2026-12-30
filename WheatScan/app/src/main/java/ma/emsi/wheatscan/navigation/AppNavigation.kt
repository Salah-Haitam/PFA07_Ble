package ma.emsi.wheatscan.navigation

import android.net.Uri
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import ma.emsi.wheatscan.donnees.analysesDeLaSemaine
import ma.emsi.wheatscan.ui.WheatScanViewModel
import ma.emsi.wheatscan.ui.composants.animationsActives
import ma.emsi.wheatscan.ui.screens.CameraScreen
import ma.emsi.wheatscan.ui.screens.HomeScreen
import ma.emsi.wheatscan.ui.screens.ResultScreen

object Routes {
    const val ACCUEIL = "accueil"
    const val CAMERA = "camera"
    const val RESULTAT = "resultat"
}

@Composable
fun AppNavigation(vm: WheatScanViewModel = viewModel()) {
    val nav = rememberNavController()
    val etat by vm.etat.collectAsState()
    val modelePret by vm.modelePret.collectAsState()
    val fiches by vm.fiches.collectAsState()
    val anime = animationsActives()

    // Une photo (appareil ou galerie) lance l'analyse et ouvre le resultat ; l'accueil reste en bas de la pile.
    val analyser: (Uri) -> Unit = { uri ->
        vm.analyser(uri)
        nav.navigate(Routes.RESULTAT) { popUpTo(Routes.ACCUEIL) }
    }

    NavHost(
        navController = nav, startDestination = Routes.ACCUEIL,
        enterTransition = { if (anime) fadeIn(tween(250)) else EnterTransition.None },
        exitTransition = { if (anime) fadeOut(tween(250)) else ExitTransition.None },
    ) {
        composable(Routes.ACCUEIL) {
            HomeScreen(
                analysesSemaine = fiches?.let { l -> analysesDeLaSemaine(l.map { it.dateMs }, System.currentTimeMillis()) },
                modelePret = modelePret,
                onPrendrePhoto = { nav.navigate(Routes.CAMERA) },
                onImageChoisie = analyser,
                onFiches = { },
            )
        }
        composable(Routes.CAMERA) {
            CameraScreen(onPhoto = analyser, onRetour = { nav.popBackStack() })
        }
        composable(Routes.RESULTAT) {
            ResultScreen(
                etat = etat,
                onNouvellePhoto = {
                    vm.reinitialiser()
                    nav.navigate(Routes.CAMERA) { popUpTo(Routes.ACCUEIL) }
                },
                onRetour = {
                    vm.reinitialiser()
                    nav.popBackStack()
                },
            )
        }
    }
}
