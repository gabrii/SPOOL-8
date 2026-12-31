package com.example.loom8control.mirror

import com.example.loom8control.protocol.LcpConstants
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** How the mirror is doing, for the screen that shows it. */
enum class MirrorStatus {
    OFF,

    /** Asked for: nothing to show yet, or no FM-1 is linked. */
    WAITING,
    RUNNING,

    /** The FM-1's firmware has no mirror: an earlier one. */
    NOT_IN_FIRMWARE,

    /** The FM-1's firmware and this app are not of the same version: their pages differ. */
    OTHER_FIRMWARE,

    /** This build of the app has no mirror. */
    NOT_IN_APP,
}

/**
 * The FM-1's screen in the app. The FM-1 sends no picture: its own pages run here ([MirrorCore]) on the values they
 * read, which the FM-1 sends once and then again when they change. Which ones those are the pages find out as they draw,
 * so only what the open page shows is ever asked for.
 *
 * It is on while someone looks at it ([show]). Everything here happens on the engine's thread.
 */
class ScreenMirror(
    /** Sends a command to the FM-1. */
    private val send: (cmd: Int, args: IntArray) -> Unit,
    private val load: (MirrorEdition, (MirrorCore?) -> Unit) -> Unit = ::loadMirrorCore,
) {
    private val _picture = MutableStateFlow(MirrorPicture())
    val picture: StateFlow<MirrorPicture> = _picture.asStateFlow()

    private val _status = MutableStateFlow(MirrorStatus.OFF)
    val status: StateFlow<MirrorStatus> = _status.asStateFlow()

    private var isShown = false
    private var isLinked = false
    private var isInFirmware = false

    private val cores = HashMap<MirrorEdition, MirrorCore?>()
    private var loading: MirrorEdition? = null
    private var core: MirrorCore? = null
    private var askedMs = Long.MIN_VALUE
    private var waitingSinceMs = 0L
    private var clockMs = 0L

    /** Shown on a screen, or not any more: then the FM-1 stops sending. */
    fun show(shown: Boolean) {
        if (shown == isShown) return
        isShown = shown
        if (!shown && isLinked && isInFirmware) send(LcpConstants.CMD_WATCH, intArrayOf(0))
        restart()
    }

    /** The FM-1 said hello, with what its firmware can do. */
    fun onLinked(caps: Int) {
        isLinked = true
        isInFirmware = caps and LcpConstants.CAP_MIRROR != 0
        restart()
    }

    fun onUnlinked() {
        isLinked = false
        restart()
    }

    /** The FM-1 said hello again on a link that was silent: it may have dropped its side meanwhile, the mirror with it. */
    fun onHelloAgain() {
        if (core != null) send(LcpConstants.CMD_WATCH, intArrayOf(2))
    }

    private fun restart() {
        core = null
        askedMs = Long.MIN_VALUE
        // (the last picture stays while the link comes back)
        if (!isShown) _picture.value = MirrorPicture()
        _status.value = when {
            !isShown -> MirrorStatus.OFF
            isLinked && !isInFirmware -> MirrorStatus.NOT_IN_FIRMWARE
            else -> MirrorStatus.WAITING
        }
    }

    fun onMessage(msg: Int, body: ByteArray, nowMs: Long) {
        if (!isShown) return
        if (msg == LcpConstants.MSG_MIRROR_INFO) {
            onInfo(body, nowMs)
        } else {
            core?.feed(msg, body)
        }
    }

    private fun onInfo(body: ByteArray, nowMs: Long) {
        if (body.size < INFO_BYTES) return
        if (body[2].toInt() == 0) { // off there: the answer to turning it off, or the FM-1 forgot
            if (core != null) restart()
            return
        }
        core?.let {
            if (it.feed(LcpConstants.MSG_MIRROR_INFO, body) != MirrorCore.Fed.RUNNING) restart()
            return
        }
        val edition = if (body[7].toInt() and INFO_SD_CARD != 0) MirrorEdition.SD_CARD else MirrorEdition.STANDARD
        if (edition !in cores) {
            if (loading == edition) return
            loading = edition
            load(edition) {
                cores[edition] = it
                loading = null
                // (asked again: the FM-1's clock is in the answer)
                askedMs = Long.MIN_VALUE
            }
            return
        }
        val found = cores[edition]
        if (found == null) {
            _status.value = MirrorStatus.NOT_IN_APP
            return
        }
        found.reset()
        found.frame(nowMs) // (its clock goes by the last frame's)
        core = found.takeIf { it.feed(LcpConstants.MSG_MIRROR_INFO, body) == MirrorCore.Fed.RUNNING }
        if (core == null) _status.value = MirrorStatus.OTHER_FIRMWARE
        waitingSinceMs = nowMs
        clockMs = nowMs
    }

    /** Every frame: draws what changed, and asks for what the page needs besides. */
    fun tick(nowMs: Long) {
        if (!isShown || !isLinked || !isInFirmware) return
        val running = core
        if (running == null) {
            val isOver = _status.value != MirrorStatus.WAITING || loading != null
            if (!isOver && (askedMs == Long.MIN_VALUE || nowMs - askedMs >= ASK_AGAIN_MS)) {
                askedMs = nowMs
                send(LcpConstants.CMD_WATCH, intArrayOf(1))
            }
            return
        }
        val words = running.frame(nowMs)
        if (words > 0) {
            _picture.value = _picture.value.with(running.list, words)
            _status.value = MirrorStatus.RUNNING
        }
        while (true) {
            val args = running.ask() ?: break
            send(LcpConstants.CMD_WATCH, IntArray(args.size) { args[it].toInt() and 0x7F })
        }
        // Two clocks never go exactly as fast: the FM-1's again, now and then
        if (nowMs - clockMs >= CLOCK_AGAIN_MS) {
            clockMs = nowMs
            send(LcpConstants.CMD_WATCH, intArrayOf(2))
        }
        // (nothing comes for so long: the FM-1 forgot, after a restart say)
        if (!running.isWaiting()) {
            waitingSinceMs = nowMs
        } else if (nowMs - waitingSinceMs >= START_OVER_MS) {
            restart()
        }
    }

    private companion object {
        const val INFO_BYTES = 8
        const val INFO_SD_CARD = 0x10
        const val ASK_AGAIN_MS = 500L // (its answer is lost when much else is on its way: just after the hello)
        const val START_OVER_MS = 5000L
        const val CLOCK_AGAIN_MS = 5 * 60_000L
    }
}
