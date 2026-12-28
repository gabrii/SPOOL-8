package com.example.loom8control.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.example.loom8control.resources.Res
import com.example.loom8control.resources.barlow_semi_condensed_bold
import com.example.loom8control.resources.barlow_semi_condensed_medium
import com.example.loom8control.resources.barlow_semi_condensed_semibold
import org.jetbrains.compose.resources.Font

/**
 * Barlow Semi Condensed — the exact font family rendered by LOOM-8 firmware (`tools/gen_font.py`,
 * `base/assets/fonts/BarlowSemiCondensed-*.ttf`, SIL Open Font License 1.1).
 *
 * Uses OpenType tabular figures (`tnum`) matching LOOM-8's firmware renderer so BPM, millisecond
 * timings, percentages, and track/pattern/scene numbers never jitter horizontally.
 */
@Composable
internal fun rememberLoomFontFamily(): FontFamily {
    val normal = Font(Res.font.barlow_semi_condensed_medium, FontWeight.Normal)
    val medium = Font(Res.font.barlow_semi_condensed_medium, FontWeight.Medium)
    val semiBold = Font(Res.font.barlow_semi_condensed_semibold, FontWeight.SemiBold)
    val bold = Font(Res.font.barlow_semi_condensed_bold, FontWeight.Bold)
    return remember(normal, medium, semiBold, bold) { FontFamily(normal, medium, semiBold, bold) }
}

/** The app's font, for text that is drawn without a text style of its own around it. Set by [LOOM8ControlTheme]. */
val LocalLoomFontFamily = staticCompositionLocalOf<FontFamily> { FontFamily.Default }

internal fun loomTypography(base: TextStyle) = Typography(
    displayLarge = base.copy(fontWeight = FontWeight.Bold, fontSize = 32.sp),
    headlineMedium = base.copy(fontWeight = FontWeight.SemiBold, fontSize = 24.sp),
    titleLarge = base.copy(fontWeight = FontWeight.Bold, fontSize = 20.sp),
    titleMedium = base.copy(fontWeight = FontWeight.SemiBold, fontSize = 16.sp),
    bodyLarge = base.copy(fontWeight = FontWeight.Medium, fontSize = 15.sp),
    bodyMedium = base.copy(fontWeight = FontWeight.Medium, fontSize = 13.sp),
    labelLarge = base.copy(fontWeight = FontWeight.SemiBold, fontSize = 13.sp),
    labelMedium = base.copy(fontWeight = FontWeight.SemiBold, fontSize = 11.sp),
    labelSmall = base.copy(fontWeight = FontWeight.SemiBold, fontSize = 10.sp),
)
