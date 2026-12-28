package com.example.loom8control.ui

/** What the Devices menu says and offers where Android and the iPhone differ. */
internal class PlatformWords(
    /** What the app runs on, after "your". */
    val device: String,
    /** The bridge can go on with the screen off: a service of its own, to start and to stop. */
    val hasBackgroundService: Boolean,
    val noPower: String,
    val securityTitle: String,
    val securityBody: String,
    val portsReversed: String,
)

internal expect val platformWords: PlatformWords
