package com.example.loom8control

import androidx.compose.ui.input.key.Key
import com.example.loom8control.engine.ApcKeys
import com.example.loom8control.ui.ShortcutActions
import com.example.loom8control.ui.Shortcuts
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class ShortcutsTest {
    private val did = ArrayList<String>()
    private val actions = ShortcutActions(
        onPress = { note, down -> did += "$note ${if (down) "down" else "up"}" },
        onSelectTrack = { did += "track $it" },
        onClose = { did += "close" },
    )
    private val shortcuts = Shortcuts()

    private fun key(key: Key, down: Boolean, modifier: Boolean = false, overlaid: Boolean = false) =
        shortcuts.onKey(key, down, modifier, overlaid, actions)

    @Test
    fun aKeyThatRepeatsIsHeldOnce() {
        repeat(5) { assertTrue(key(Key.Spacebar, true)) }
        assertTrue(key(Key.Spacebar, false))
        assertEquals(listOf("${ApcKeys.PLAY} down", "${ApcKeys.PLAY} up"), did)
    }

    @Test
    fun bothShiftKeysAreOneButton() {
        key(Key.ShiftLeft, true)
        key(Key.ShiftRight, true)
        key(Key.ShiftLeft, false)
        assertEquals(listOf("${ApcKeys.SHIFT} down"), did)
        key(Key.ShiftRight, false)
        assertEquals(listOf("${ApcKeys.SHIFT} down", "${ApcKeys.SHIFT} up"), did)
    }

    @Test
    fun theBrowsersOwnShortcutsStayIts() {
        assertFalse(key(Key.R, true, modifier = true))
        assertFalse(key(Key.One, true, modifier = true))
        assertFalse(key(Key.Q, true))
        assertTrue(did.isEmpty())
    }

    @Test
    fun underTheGuideOnlyEscapeWorks() {
        assertFalse(key(Key.Spacebar, true, overlaid = true))
        assertTrue(key(Key.Escape, true, overlaid = true))
        assertEquals(listOf("close"), did)
    }

    @Test
    fun aHeldKeyIsLetGoOfWhenTheKeyboardGoesElsewhere() {
        key(Key.ShiftLeft, true)
        shortcuts.letGo(actions)
        assertEquals("${ApcKeys.SHIFT} up", did.last())
        assertFalse(key(Key.ShiftLeft, false)) // (its own end comes late)
        assertEquals(2, did.size)
        key(Key.Three, true)
        assertEquals("track 3", did.last())
    }
}
