package com.example.loom8control.ui

import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.displayCutout
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.max

/**
 * The iPhone's safe area is as wide on both sides, whichever the camera is on, and keeps clear of the top and of the line at
 * the bottom, which the app hides: only the camera's side of it is taken. iOS doesn't tell how round the screen is, but that
 * width is it, within a few points, on every iPhone without a home button (and nothing on one with it).
 */
@Composable
internal actual fun screenEdges(): ScreenEdges = with(LocalDensity.current) {
    val camera = WindowInsets.displayCutout
    val safe = WindowInsets.safeDrawing
    ScreenEdges(
        left = camera.getLeft(this, LayoutDirection.Ltr).toDp(),
        right = camera.getRight(this, LayoutDirection.Ltr).toDp(),
        corner = max(
            max(safe.getLeft(this, LayoutDirection.Ltr).toDp(), safe.getRight(this, LayoutDirection.Ltr).toDp()),
            safe.getBottom(this).toDp(),
        ),
    )
}
