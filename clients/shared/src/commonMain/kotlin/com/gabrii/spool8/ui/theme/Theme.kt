package com.gabrii.spool8.ui.theme

import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle

private val SpoolDarkColorScheme = darkColorScheme(
    primary = Color(0xFF28CCC0),
    secondary = Color(0xFFFF5CAA),
    tertiary = Color(0xFFF4C83C),
    background = Color(0xFF000000),
    surface = Color(0xFF1E1E22),
    onPrimary = Color(0xFF000000),
    onBackground = Color(0xFFEBEBEE),
    onSurface = Color(0xFFEBEBEE),
)

@Composable
fun Spool8Theme(
    content: @Composable () -> Unit,
) {
    val font = rememberSpoolFontFamily()
    val style = remember(font) { TextStyle(fontFamily = font, fontFeatureSettings = "tnum") }
    MaterialTheme(
        colorScheme = SpoolDarkColorScheme,
        typography = remember(style) { spoolTypography(style) },
    ) {
        CompositionLocalProvider(
            LocalSpoolFontFamily provides font,
            LocalTextStyle provides style,
            content = content,
        )
    }
}
