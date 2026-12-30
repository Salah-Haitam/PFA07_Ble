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
import ma.emsi.wheatscan.ui.screens.FichesScreen
import ma.emsi.wheatscan.ui.screens.HomeScreen
import ma.emsi.wheatscan.ui.screens.ResultScreen

object Routes {
    const val ACCUEIL = "accueil"
    const val CAMERA = "camera"
    const val RESULTAT = "resultat"
    const val FICHES = "fiches"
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
        nav.navigate(Routes.RESULTAT) { popUpTo(Routes.ACCUEIL); launchSingleTop = true }
    }

    // Un double appui ne doit ni empiler deux fois un ecran, ni depiler l'accueil (ecran vide).
    val ouvrir: (String) -> Unit = { route -> nav.navigate(route) { launchSingleTop = true } }
    val revenir: () -> Unit = { if (nav.previousBackStackEntry != null) nav.popBackStack() }
    val nouvellePhoto: () -> Unit = {
        vm.reinitialiser()
        nav.navigate(Routes.CAMERA) { popUpTo(Routes.ACCUEIL); launchSingleTop = true }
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
                dejaUtilise = vm.dejaUtilise,
                onPrendrePhoto = { ouvrir(Routes.CAMERA) },
                onImageChoisie = analyser,
                onFiches = { ouvrir(Routes.FICHES) },
            )
        }
        composable(Routes.CAMERA) {
            CameraScreen(onPhoto = analyser, onRetour = revenir)
        }
        composable(Routes.RESULTAT) {
            ResultScreen(
                etat = etat,
                onNouvellePhoto = nouvellePhoto,
                onRetour = {   // vers l'accueil apres une analyse, vers la liste depuis une fiche
                    vm.reinitialiser()
                    revenir()
                },
            )
        }
        composable(Routes.FICHES) {
            FichesScreen(
                fiches = fiches,
                photo = vm::photo,
                onOuvrir = { vm.ouvrir(it); ouvrir(Routes.RESULTAT) },
                onSupprimer = vm::supprimer,
                onPremierePhoto = nouvellePhoto,
                onRetour = revenir,
            )
        }
    }
}
