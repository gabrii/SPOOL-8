package com.example.loom8control

import androidx.compose.ui.unit.dp
import com.example.loom8control.ui.Steps
import com.example.loom8control.ui.WindowForm
import com.example.loom8control.ui.apcPanelHeight
import com.example.loom8control.ui.windowForm
import kotlin.test.Test

/** Which windows have the large screen's layout, and how large everything is in them. */
class WindowFormTest {
    @Test
    fun aPhoneStaysAsItIs() {
        // iPhone SE, 16, 16 Pro Max; Android's, one with the smallest display size set
        for ((w, h) in listOf(667 to 375, 852 to 393, 956 to 440, 960 to 432, 1200 to 540)) {
            assertEquals("$w x $h", WindowForm(), windowForm(w.dp, h.dp))
        }
    }

    @Test
    fun everyIPadIsLargeBothWaysUp() {
        for ((w, h) in listOf(1133 to 744, 1180 to 820, 1210 to 834, 1366 to 1024, 1376 to 1032)) {
            val side = windowForm(w.dp, h.dp)
            val upright = windowForm(h.dp, w.dp)
            assertTrue("$w x $h", side.isLarge && !side.isUpright && upright.isLarge && upright.isUpright)
            assertEquals(side.scale, upright.scale)
            assertTrue("$w x $h: ${side.scale}", side.scale in 1.15f..1.6f)
        }
    }

    @Test
    fun aBrowsersWindowIsLargeUntilItIsTooLow() {
        assertTrue(windowForm(1280.dp, 650.dp).isLarge)
        assertTrue(windowForm(1920.dp, 970.dp).isLarge)
        assertFalse(windowForm(1280.dp, 500.dp).isLarge)
        assertEquals(2f, windowForm(3840.dp, 2000.dp).scale, 0f)
    }

    @Test
    fun aNarrowWindowHasEverythingSmaller() {
        val third = windowForm(375.dp, 1133.dp)
        assertFalse(third.isLarge)
        assertEquals(0.67f, third.scale, 0.01f)
        assertEquals(1f, windowForm(565.dp, 744.dp).scale, 0f)
    }

    @Test
    fun theUprightApcLeavesRoomForTheRest() {
        // (an upright iPad mini, in the sizes everything has there)
        assertTrue("${apcPanelHeight(604.dp)}", apcPanelHeight(604.dp) < 944.dp * 0.45f)
    }

    @Test
    fun aDragIsCountedInWholeClicks() {
        val steps = Steps(3f)
        assertEquals(listOf(0, 1, 2, 0, -1), listOf(2f, 2f, 5f, 1f, -4f).map { steps.add(it) })
    }
}
