package com.example.loom8control.engine

import com.example.loom8control.protocol.LcpConstants.Rgb8

/** How a pad's light moves: steady, or on and off, or up and down (as the APC does by itself). */
enum class PadMotion { STEADY, BLINK, PULSE }

/** One pad as it is lit now: [level] from 0 (dark) to 1, and what it stands for ("S3", "P1", "KICK", a step's number). */
data class ApcPadUi(
    val label: String = "",
    val rgb: Rgb8? = null,
    val level: Float = 0f,
    val motion: PadMotion = PadMotion.STEADY,
)

/** The buttons that say more than on or off. */
enum class RecordState { OFF, ARMED, RECORDING }

/**
 * The APC Key 25 MK2 as LOOM-8 Control has it lit, for a picture of it to play on (large screens): the same whether one is
 * plugged in or not. [pads] go from the top left one, by rows of eight; [lit] and [blinking] hold the buttons' notes.
 */
data class ApcUi(
    val pads: List<ApcPadUi> = List(ApcKeys.PADS) { ApcPadUi() },
    val lit: Set<Int> = emptySet(),
    val blinking: Set<Int> = emptySet(),
    val isLinked: Boolean = false,
    val isShiftHeld: Boolean = false,
    val sustain: SustainState = SustainState.OFF,
    val isFixedVelocity: Boolean = false,
    val isPlaying: Boolean = false,
    val isOnBeat: Boolean = false,
    val record: RecordState = RecordState.OFF,
)

/** The notes and controllers of the APC Key 25 MK2's Control port. */
object ApcKeys {
    const val PADS = 40
    const val COLUMNS = 8
    const val UP = 64
    const val DOWN = 65
    const val LEFT = 66
    const val RIGHT = 67
    const val VOLUME = 68
    const val PAN = 69
    const val SEND = 70
    const val DEVICE = 71
    const val STOP_ALL = 81
    const val CLIP_STOP = 82
    const val SOLO = 83
    const val MUTE = 84
    const val REC_ARM = 85
    const val SELECT = 86
    const val PLAY = 91
    const val RECORD = 93
    const val SHIFT = 98

    /** Controllers: the sustain button, and the first of the eight knobs. */
    const val CC_SUSTAIN = 64
    const val CC_KNOB_1 = 48

    /** The note of the pad [i], counted from the top left, by rows. */
    fun pad(i: Int): Int = LoomControlEngine.indexToPad(i)
}
