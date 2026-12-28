package com.example.loom8control.ui

import android.os.Build
import android.view.RoundedCorner
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.displayCutout
import androidx.compose.foundation.layout.systemBars
import androidx.compose.foundation.layout.union
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp

/** The camera, and the bars where they can't be hidden (nothing while they are). */
@Composable
internal actual fun screenEdges(): ScreenEdges = with(LocalDensity.current) {
    val taken = WindowInsets.systemBars.union(WindowInsets.displayCutout)
    val display = LocalView.current.display
    val corner = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && display != null) {
        listOf(
            RoundedCorner.POSITION_TOP_LEFT, RoundedCorner.POSITION_TOP_RIGHT,
            RoundedCorner.POSITION_BOTTOM_LEFT, RoundedCorner.POSITION_BOTTOM_RIGHT,
        ).maxOf { display.getRoundedCorner(it)?.radius ?: 0 }.toDp()
    } else {
        0.dp
    }
    ScreenEdges(
        left = taken.getLeft(this, LayoutDirection.Ltr).toDp(),
        top = taken.getTop(this).toDp(),
        right = taken.getRight(this, LayoutDirection.Ltr).toDp(),
        bottom = taken.getBottom(this).toDp(),
        corner = corner,
    )
}
