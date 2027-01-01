package com.example.loom8control.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.Dp

/** A speaker with its sound, or crossed out. Drawn on a grid of 24 by 24. */
@Composable
internal fun SpeakerIcon(isMuted: Boolean, color: Color, size: Dp, modifier: Modifier = Modifier) {
    Canvas(modifier.size(size)) {
        val u = this.size.width / 24f
        val line = Stroke(2f * u, cap = StrokeCap.Round, join = StrokeJoin.Round)
        val body = Path().apply {
            moveTo(3f * u, 9f * u)
            lineTo(7f * u, 9f * u)
            lineTo(12f * u, 4.5f * u)
            lineTo(12f * u, 19.5f * u)
            lineTo(7f * u, 15f * u)
            lineTo(3f * u, 15f * u)
            close()
        }
        drawPath(body, color)
        drawPath(body, color, style = Stroke(1.4f * u, join = StrokeJoin.Round))
        if (isMuted) {
            drawLine(color, Offset(16f * u, 9f * u), Offset(22f * u, 15f * u), line.width, StrokeCap.Round)
            drawLine(color, Offset(22f * u, 9f * u), Offset(16f * u, 15f * u), line.width, StrokeCap.Round)
        } else {
            for (r in listOf(4f, 8f)) {
                drawArc(color, -45f, 90f, useCenter = false, Offset((12.5f - r) * u, (12f - r) * u), Size(2 * r * u, 2 * r * u), style = line)
            }
        }
    }
}

/** Headphones, the sign of SOLO: only this one is heard. */
@Composable
internal fun HeadphonesIcon(color: Color, size: Dp, modifier: Modifier = Modifier) {
    Canvas(modifier.size(size)) {
        val u = this.size.width / 24f
        val band = Path().apply {
            moveTo(4f * u, 16f * u)
            lineTo(4f * u, 12f * u)
            cubicTo(4f * u, 1.5f * u, 20f * u, 1.5f * u, 20f * u, 12f * u)
            lineTo(20f * u, 16f * u)
        }
        drawPath(band, color, style = Stroke(2f * u, cap = StrokeCap.Round))
        for (x in listOf(3f, 16f)) drawRoundRect(color, Offset(x * u, 13f * u), Size(5f * u, 7.5f * u), CornerRadius(1.8f * u))
    }
}
