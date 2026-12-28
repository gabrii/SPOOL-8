package com.example.loom8control.ui

import androidx.compose.foundation.layout.absolutePadding
import androidx.compose.foundation.shape.AbsoluteRoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.max
import kotlin.math.sqrt

/** Between a panel and the screen's edge. */
internal val EDGE = 4.dp

/**
 * What the screen takes from the app: the camera on one side (and bars that stay, on Android), and its round corners, of
 * radius [corner]. The rest is the app's, up to [EDGE]: only what is in a corner keeps clear of it.
 */
@Immutable
internal data class ScreenEdges(
    val left: Dp = 0.dp,
    val top: Dp = 0.dp,
    val right: Dp = 0.dp,
    val bottom: Dp = 0.dp,
    val corner: Dp = 0.dp,
) {
    // (what the camera takes has room to spare)
    val panelLeft: Dp get() = if (left > 0.dp) left else EDGE
    val panelRight: Dp get() = if (right > 0.dp) right else EDGE
    val panelTop: Dp get() = top + EDGE
    val panelBottom: Dp get() = bottom + EDGE

    /** How far from the screen's side something with corners of [round] is whole, when it's [y] from the top or the bottom. */
    fun clearOfCorner(y: Dp, round: Dp = 0.dp): Dp {
        val r = (corner - round).value
        val dy = r - y.value
        return if (r <= 0f || dy <= 0f) 0.dp else (r - sqrt((r * r - dy * dy).coerceAtLeast(0f))).dp
    }

    /** What is missing to [clearOfCorner] on the left, or the right, of a panel that fills the screen. */
    fun leftOfPanel(y: Dp, round: Dp = 0.dp): Dp = max(0.dp, clearOfCorner(y, round) - panelLeft)
    fun rightOfPanel(y: Dp, round: Dp = 0.dp): Dp = max(0.dp, clearOfCorner(y, round) - panelRight)

    /** How round the corner of a panel has to be, [x] from the side and [y] from the top or the bottom, to be whole. */
    fun roundAt(x: Dp, y: Dp): Dp = max(0.dp, corner - x - y - sqrt(2f * x.value * y.value).dp)

    /** The shape of a panel that fills the screen: [round], and rounder in the screen's own corners. */
    fun panelShape(round: Dp) = AbsoluteRoundedCornerShape(
        topLeft = max(round, roundAt(panelLeft, panelTop)),
        topRight = max(round, roundAt(panelRight, panelTop)),
        bottomRight = max(round, roundAt(panelRight, panelBottom)),
        bottomLeft = max(round, roundAt(panelLeft, panelBottom)),
    )
}

/** Around what fills the screen. */
internal fun Modifier.screenPadding(edges: ScreenEdges): Modifier =
    absolutePadding(edges.panelLeft, edges.panelTop, edges.panelRight, edges.panelBottom)

/** Those of the screen the app is on, set by [LoomApp] (none in a preview). */
internal val LocalScreenEdges = staticCompositionLocalOf { ScreenEdges() }

@Composable
internal expect fun screenEdges(): ScreenEdges
