package com.example.loom8control.ui

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf

/** What the browser says about the MIDI devices of the computer. */
enum class MidiAccess { TO_ASK, ALLOWED, REFUSED, MISSING }

/** What the app can use in a browser, which the person has to allow, or which this one may not have at all. */
@Immutable
data class BrowserLinks(
    val midi: MidiAccess,
    val hasBluetooth: Boolean,
    /** Asks the person for [midi], in a window of the browser's. */
    val onAllowMidi: () -> Unit,
)

/** Null where the app isn't in a browser. */
val LocalBrowserLinks = staticCompositionLocalOf<BrowserLinks?> { null }
