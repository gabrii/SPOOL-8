package com.gabrii.spool8.ui

import androidx.compose.ui.graphics.Color
import com.gabrii.spool8.protocol.LcpConstants

/** The color as the FM-1's screen shows it: that has 5, 6 and 5 bits for red, green and blue (its grays lean to blue). */
fun LcpConstants.Rgb8.toComposeColor(alpha: Float = 1f): Color =
    Color(red = (r shr 3) / 31f, green = (g shr 2) / 63f, blue = (b shr 3) / 31f, alpha = alpha)

data class SpoolUiPalette(
    val bg: Color,
    val panel: Color,
    val panel2: Color,
    val line: Color,
    val faint: Color,
    val dim: Color,
    val text: Color,
    val rec: Color,
    val aux: Color,
    val ok: Color,
    val warn: Color,
)

fun spoolPaletteFor(themeIx: Int): SpoolUiPalette {
    val th = LcpConstants.themeAt(themeIx)
    return SpoolUiPalette(
        bg = th.bg.toComposeColor(),
        panel = th.panel.toComposeColor(),
        panel2 = th.panel2.toComposeColor(),
        line = th.line.toComposeColor(),
        faint = th.faint.toComposeColor(),
        dim = th.dim.toComposeColor(),
        text = th.text.toComposeColor(),
        rec = th.rec.toComposeColor(),
        aux = th.aux.toComposeColor(),
        ok = LcpConstants.STATUS_OK.toComposeColor(),
        warn = LcpConstants.STATUS_WARN.toComposeColor(),
    )
}
