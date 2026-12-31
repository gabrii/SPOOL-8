package com.example.loom8control.mirror

/**
 * The FM-1's own pages, built for this device (clients/mirror): they draw from the values the FM-1 sends, as a list of
 * shapes and texts ([MirrorPicture]) instead of pixels. There is one for each edition of the firmware, and it has one
 * FM-1's state: it's used from one thread, the engine's.
 */
interface MirrorCore {
    /** Forgets everything: the FM-1's next MSG_MIRROR_INFO starts it, and one while it runs only sets its clock. */
    fun reset()

    /** A message of the mirror's: its number, and what follows it. */
    fun feed(msg: Int, body: ByteArray): Fed

    /** Draws what changed: how many of [list]'s words are this frame's. */
    fun frame(nowMs: Long): Int
    val list: ShortArray

    /** What to ask the FM-1 for next (the arguments of a CMD_WATCH), until it's null. */
    fun ask(): ByteArray?

    /** Parts of the screen that still wait for their values? */
    fun isWaiting(): Boolean

    enum class Fed { WAITING, RUNNING, OTHER_FIRMWARE }

    companion object {
        /** The most words a frame can have (core/gfx_list.h GL_MAX). */
        const val LIST_MAX = 24576
    }
}

/** What the C functions give back (core/api.h). */
internal fun fedOf(state: Int): MirrorCore.Fed = MirrorCore.Fed.entries.getOrElse(state) { MirrorCore.Fed.OTHER_FIRMWARE }

/** The edition of the firmware an FM-1 runs: their pages are not the same. */
enum class MirrorEdition { STANDARD, SD_CARD }

/**
 * Gives [then] the core for [edition], or null where this build of the app has none. A browser fetches it first, so
 * [then] may be called later (on the same thread).
 */
internal expect fun loadMirrorCore(edition: MirrorEdition, then: (MirrorCore?) -> Unit)
