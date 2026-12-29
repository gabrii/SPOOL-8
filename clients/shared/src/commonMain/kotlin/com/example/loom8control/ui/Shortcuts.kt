package com.example.loom8control.ui

import androidx.compose.foundation.focusable
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEvent
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.isAltPressed
import androidx.compose.ui.input.key.isCtrlPressed
import androidx.compose.ui.input.key.isMetaPressed
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type
import com.example.loom8control.engine.ApcKeys

/** What a computer's keyboard can do, or one with an iPad or a tablet. */
internal class ShortcutActions(
    /** A button of the APC ([ApcKeys]) pressed or let go. */
    val onPress: (note: Int, down: Boolean) -> Unit,
    val onSelectTrack: (trackNumber1: Int) -> Unit,
    /** Closes what is over the dashboard. */
    val onClose: () -> Unit,
)

/** The button of the APC that [key] is: held as long as the key is. */
internal fun apcKeyOf(key: Key): Int? = when (key) {
    Key.Spacebar -> ApcKeys.PLAY
    Key.R -> ApcKeys.RECORD
    Key.ShiftLeft, Key.ShiftRight -> ApcKeys.SHIFT
    Key.DirectionUp -> ApcKeys.UP
    Key.DirectionDown -> ApcKeys.DOWN
    Key.DirectionLeft -> ApcKeys.LEFT
    Key.DirectionRight -> ApcKeys.RIGHT
    else -> null
}

internal fun trackOf(key: Key): Int? = when (key) {
    Key.One -> 1
    Key.Two -> 2
    Key.Three -> 3
    Key.Four -> 4
    Key.Five -> 5
    Key.Six -> 6
    Key.Seven -> 7
    Key.Eight -> 8
    else -> null
}

/** Keeps which keys are down: a key that repeats is pressed once, and all are let go of when the keyboard goes elsewhere. */
internal class Shortcuts {
    private val held = HashMap<Key, Int>()

    /** True when the key is one of these: nobody else gets it then. [isOverlaid]: only closing works. */
    fun onKey(key: Key, isDown: Boolean, hasModifier: Boolean, isOverlaid: Boolean, actions: ShortcutActions): Boolean {
        if (!isDown) {
            val note = held.remove(key) ?: return false
            // (two keys can be the same button: Shift on the left and on the right)
            if (note !in held.values) actions.onPress(note, false)
            return true
        }
        if (key in held) return true
        if (hasModifier) return false // (the browser's and the system's own)
        if (key == Key.Escape) {
            actions.onClose()
            return true
        }
        if (isOverlaid) return false
        trackOf(key)?.let {
            actions.onSelectTrack(it)
            return true
        }
        val note = apcKeyOf(key) ?: return false
        val isNew = note !in held.values
        held[key] = note
        if (isNew) actions.onPress(note, true)
        return true
    }

    fun letGo(actions: ShortcutActions) {
        val notes = held.values.toSet()
        held.clear()
        notes.forEach { actions.onPress(it, false) }
    }
}

/** Around the whole app: hears the keyboard before what is in it does, wherever the focus is. */
@Composable
internal fun Modifier.shortcuts(isOverlaid: Boolean, actions: ShortcutActions): Modifier {
    val shortcuts = remember { Shortcuts() }
    val focus = remember { FocusRequester() }
    var hasFocus by remember { mutableStateOf(false) }
    val overlaid by rememberUpdatedState(isOverlaid)
    val act by rememberUpdatedState(actions)
    // (what had the focus went away with its panel)
    LaunchedEffect(hasFocus, isOverlaid) { if (!hasFocus) focus.requestFocus() }
    return onPreviewKeyEvent { event: KeyEvent ->
        val hasModifier = event.isCtrlPressed || event.isMetaPressed || event.isAltPressed
        shortcuts.onKey(event.key, event.type == KeyEventType.KeyDown, hasModifier, overlaid, act)
    }
        .onFocusChanged {
            hasFocus = it.hasFocus
            if (!it.hasFocus) shortcuts.letGo(act)
        }
        .focusRequester(focus)
        .focusable()
}
