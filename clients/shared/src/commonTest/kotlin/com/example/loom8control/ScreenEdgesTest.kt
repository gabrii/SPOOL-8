package com.example.loom8control

import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.example.loom8control.ui.EDGE
import com.example.loom8control.ui.ScreenEdges
import kotlin.math.hypot
import kotlin.test.Test

/** What the app keeps clear of: the camera, and the screen's round corners. */
class ScreenEdgesTest {
    private val iphone = ScreenEdges(left = 62.dp, corner = 62.dp)

    /** By how much a corner of [round], at ([x], [y]) from the screen's, is cut by one of [screen]. */
    private fun cut(screen: Dp, x: Dp, y: Dp, round: Dp): Float {
        val dx = (screen - x - round).value.coerceAtLeast(0f)
        val dy = (screen - y - round).value.coerceAtLeast(0f)
        return hypot(dx, dy) + round.value - screen.value
    }

    @Test
    fun onlyTheCamerasSideIsTaken() {
        assertEquals(62.dp, iphone.panelLeft)
        assertEquals(EDGE, iphone.panelRight)
        assertEquals(EDGE, iphone.panelTop)
        assertEquals(EDGE, ScreenEdges().panelLeft)
    }

    @Test
    fun aButtonBesideTheCornerIsWholeAndNoFurtherThanItTakes() {
        for (y in listOf(4.dp, 10.dp, 30.dp)) {
            val x = iphone.clearOfCorner(y, 5.dp)
            assertTrue("whole at $y", cut(62.dp, x, y, 5.dp) < 0.01f)
            assertTrue("near at $y", cut(62.dp, x - 1.dp, y, 5.dp) > 0f)
        }
        assertEquals(0.dp, iphone.clearOfCorner(60.dp, 5.dp))
        assertEquals("a square screen", 0.dp, ScreenEdges().clearOfCorner(4.dp))
    }

    @Test
    fun aPanelInTheCornerIsAsRoundAsItTakes() {
        val round = iphone.roundAt(4.dp, 4.dp)
        assertTrue("whole", cut(62.dp, 4.dp, 4.dp, round) < 0.01f)
        assertTrue("no rounder", cut(62.dp, 4.dp, 4.dp, round - 1.dp) > 0f)
        assertEquals("beside the camera", 0.dp, iphone.roundAt(62.dp, 4.dp))
    }

    @Test
    fun whatTheCameraTakesCountsForTheCorner() {
        assertEquals(0.dp, iphone.leftOfPanel(10.dp, 5.dp))
        assertTrue("on the other side", iphone.rightOfPanel(10.dp, 5.dp) > 15.dp)
    }
}
