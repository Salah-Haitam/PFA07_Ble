package ma.emsi.wheatscan.ui.composants

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.unit.dp

/** Effet « verre » de la maquette, sans flou : fond translucide et bordure fine. */
fun Modifier.verre(forme: Shape, fond: Color = Color.White.copy(alpha = 0.14f), bordure: Color = Color.White.copy(alpha = 0.22f)) =
    clip(forme).background(fond).border(1.dp, bordure, forme)
