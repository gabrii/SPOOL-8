package com.example.loom8control.mirror

import com.example.loom8control.protocol.LcpConstants
import kotlin.test.Test
import kotlin.test.assertContentEquals
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** What a picture has of the FM-1's header: only what it says for a moment. */
class MirrorPictureTest {
    private fun header(vararg drawing: Short) = shortArrayOf(1, (5 + drawing.size).toShort(), 0, 0, 240, 20, 0) + drawing
    private fun page(vararg drawing: Short) = shortArrayOf(1, (5 + drawing.size).toShort(), 0, 20, 240, 124, 0) + drawing
    private fun MirrorPicture.and(list: ShortArray) = with(list, list.size)

    @Test
    fun aMessageIsThereUntilTheHeaderIsEmptyAgain() {
        val quiet = MirrorPicture().and(header() + page(7, 0, 0, 0, 0))
        assertEquals(null, quiet.message)
        val says = quiet.and(header(7, 1, 2, 3, 4))
        assertContentEquals(shortArrayOf(7, 1, 2, 3, 4), says.message?.words)
        // (the page goes on under it, and it stays the same one)
        assertTrue(says.message === says.and(page(7, 5, 5, 5, 5)).message)
        assertEquals(null, says.and(header()).message)
    }
}

/** When the mirror asks, what it says of itself, and when it starts over: with a core that draws one region. */
class ScreenMirrorTest {
    private class FakeCore(private val isOfThisApp: Boolean = true) : MirrorCore {
        val fed = mutableListOf<Int>()
        val asks = ArrayDeque<ByteArray>()
        var resets = 0
        var words = 0
        var waiting = false

        override fun reset() {
            resets++
        }

        override fun feed(msg: Int, body: ByteArray): MirrorCore.Fed {
            fed.add(msg)
            return if (isOfThisApp) MirrorCore.Fed.RUNNING else MirrorCore.Fed.OTHER_FIRMWARE
        }

        override fun frame(nowMs: Long): Int = words
        override val list = shortArrayOf(1, 6, 0, 28, 240, 100, 5, 7)
        override fun ask(): ByteArray? = asks.removeFirstOrNull()
        override fun isWaiting() = waiting
    }

    private val sent = mutableListOf<List<Int>>()
    private val loads = mutableListOf<MirrorEdition>()
    private var cores: (MirrorEdition) -> MirrorCore? = { null }
    private var later: (() -> Unit)? = null
    private var isLoadedLater = false
    private val mirror = ScreenMirror(
        send = { cmd, args ->
            assertEquals(LcpConstants.CMD_WATCH, cmd)
            sent.add(args.toList())
        },
        load = { edition, then ->
            loads.add(edition)
            if (isLoadedLater) later = { then(cores(edition)) } else then(cores(edition))
        },
    )
    private var now = 1000L

    private fun info(edition: MirrorEdition = MirrorEdition.STANDARD, slots: Int = 96) = mirror.onMessage(
        LcpConstants.MSG_MIRROR_INFO,
        byteArrayOf(1, 2, slots.toByte(), 0, 0, 0, 0, if (edition == MirrorEdition.SD_CARD) 0x10 else 0),
        now,
    )

    private fun tick(ms: Long = 16) {
        now += ms
        mirror.tick(now)
    }

    /** What was sent since the last time. */
    private fun sent(): List<List<Int>> = sent.toList().also { sent.clear() }

    private fun start(core: FakeCore) {
        cores = { core }
        mirror.show(true)
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        tick()
        info()
        tick()
        info()
        assertEquals(listOf(listOf(1), listOf(1)), sent())
    }

    @Test
    fun nothingIsSentUntilSomeoneLooks() {
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        repeat(100) { tick(100) }
        assertEquals(MirrorStatus.OFF, mirror.status.value)
        assertEquals(emptyList(), sent())
        mirror.show(true)
        assertEquals(MirrorStatus.WAITING, mirror.status.value)
        tick()
        assertEquals(listOf(listOf(1)), sent())
    }

    @Test
    fun anEarlierFirmwareIsNotAsked() {
        mirror.show(true)
        assertEquals(MirrorStatus.WAITING, mirror.status.value)
        mirror.onLinked(0x5F)
        assertEquals(MirrorStatus.NOT_IN_FIRMWARE, mirror.status.value)
        repeat(100) { tick(100) }
        mirror.show(false)
        assertEquals(emptyList(), sent())
        assertEquals(MirrorStatus.OFF, mirror.status.value)
    }

    @Test
    fun withoutAnAnswerItIsAskedAgain() {
        mirror.show(true)
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        repeat(8) { tick(100) }
        assertEquals(listOf(listOf(1), listOf(1)), sent())
    }

    @Test
    fun itRunsAndDraws() {
        val core = FakeCore()
        start(core)
        assertEquals(listOf(MirrorEdition.STANDARD), loads)
        assertEquals(MirrorStatus.WAITING, mirror.status.value)
        core.words = 8
        core.asks.addAll(listOf(byteArrayOf(0, 5, 0, 0), byteArrayOf(5, 1, 0x7F, 3)))
        mirror.onMessage(LcpConstants.MSG_CHUNK, byteArrayOf(0, 0, 0), now)
        tick()
        assertEquals(MirrorStatus.RUNNING, mirror.status.value)
        assertEquals(LcpConstants.MSG_CHUNK, core.fed.last())
        assertEquals(listOf(listOf(0, 5, 0, 0), listOf(5, 1, 0x7F, 3)), sent())
        assertEquals(1, mirror.picture.value.regions.size)
        // not looked at any more: the FM-1 is told, and its answer starts nothing
        mirror.show(false)
        assertEquals(listOf(listOf(0)), sent())
        info(slots = 0)
        tick()
        assertEquals(MirrorStatus.OFF, mirror.status.value)
        assertEquals(0, mirror.picture.value.regions.size)
        assertEquals(emptyList(), sent())
    }

    @Test
    fun theCardEditionHasItsOwnPages() {
        mirror.show(true)
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        tick()
        info(MirrorEdition.SD_CARD)
        assertEquals(listOf(MirrorEdition.SD_CARD), loads)
        tick()
        info(MirrorEdition.SD_CARD)
        assertEquals(MirrorStatus.NOT_IN_APP, mirror.status.value)
        sent()
        repeat(100) { tick(100) }
        assertEquals(emptyList(), sent())
    }

    @Test
    fun aCoreThatDidNotLoadIsTriedAgainWhenTheMirrorIsOpenedAgain() {
        mirror.show(true)
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        tick()
        info()
        info()
        assertEquals(MirrorStatus.NOT_IN_APP, mirror.status.value)
        cores = { FakeCore().apply { words = 8 } }
        mirror.show(false)
        mirror.show(true)
        tick()
        info()
        info()
        tick()
        assertEquals(2, loads.size)
        assertEquals(MirrorStatus.RUNNING, mirror.status.value)
    }

    @Test
    fun aCoreThatTakesLongIsFetchedOnce() {
        isLoadedLater = true
        cores = { FakeCore() }
        mirror.show(true)
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        tick()
        info()
        info()
        repeat(100) { tick(100) }
        assertEquals(1, loads.size)
        assertEquals(1, sent().size)
        later!!()
        tick()
        assertEquals(listOf(listOf(1)), sent())
    }

    @Test
    fun anotherVersionIsSaid() {
        cores = { FakeCore(isOfThisApp = false) }
        mirror.show(true)
        mirror.onLinked(LcpConstants.CAP_MIRROR)
        tick()
        info()
        tick()
        info()
        sent()
        assertEquals(MirrorStatus.OTHER_FIRMWARE, mirror.status.value)
        repeat(100) { tick(100) }
        assertEquals(emptyList(), sent())
        // another FM-1, or this one after an update
        mirror.onUnlinked()
        assertEquals(MirrorStatus.WAITING, mirror.status.value)
    }

    @Test
    fun theCoresOwnQuestionIsPassedOnAndItsAnswerDoesNotStartItOver() {
        val core = FakeCore()
        start(core)
        core.words = 8
        // (the clock and what a lost message left wrong: the core asks for those by itself, not this class)
        repeat(600) { tick(1000) }
        assertEquals(emptyList(), sent())
        core.asks.add(byteArrayOf(5))
        tick()
        assertEquals(listOf(listOf(5)), sent())
        info()
        tick()
        assertEquals(1, core.resets)
        assertEquals(MirrorStatus.RUNNING, mirror.status.value)
        assertEquals(emptyList(), sent())
    }

    @Test
    fun valuesThatNeverComeStartItOver() {
        val core = FakeCore()
        start(core)
        core.words = 8
        core.waiting = true
        repeat(45) { tick(100) }
        assertEquals(emptyList(), sent())
        repeat(10) { tick(100) }
        assertEquals(listOf(listOf(1)), sent())
        assertTrue(mirror.picture.value.regions.isNotEmpty(), "the last picture stays meanwhile")
    }

    @Test
    fun anFm1ThatForgotOnASilentLinkIsAskedAgain() {
        val core = FakeCore()
        start(core)
        core.words = 8
        tick()
        // still on there: nothing else happens
        mirror.onHelloAgain()
        assertEquals(listOf(listOf(10)), sent())
        info()
        tick()
        assertEquals(1, core.resets)
        assertEquals(emptyList(), sent())
        // off there, though the core waits for nothing
        mirror.onHelloAgain()
        info(slots = 0)
        assertEquals(MirrorStatus.WAITING, mirror.status.value)
        assertTrue(mirror.picture.value.regions.isNotEmpty(), "the last picture stays meanwhile")
        tick()
        assertEquals(listOf(listOf(10), listOf(1)), sent())
        info()
        tick()
        assertEquals(2, core.resets)
        assertEquals(MirrorStatus.RUNNING, mirror.status.value)
        // not looked at, or not running: nothing to ask
        mirror.show(false)
        sent()
        mirror.onHelloAgain()
        assertEquals(emptyList(), sent())
    }

    @Test
    fun aPictureKeepsWhatIsNotDrawnOver() {
        fun region(x: Int, y: Int, w: Int, h: Int, vararg words: Int) =
            (listOf(1, 5 + words.size, x, y, w, h, 0xFFFF) + words.toList()).map { it.toShort() }

        val first = (region(0, 0, 240, 28, 9) + region(0, 28, 240, 100) + region(4, 40, 20, 20, 3, 4)).toShortArray()
        val picture = MirrorPicture().with(first, first.size)
        assertEquals(listOf(0, 28, 40), picture.regions.map { it.y })
        assertEquals(0xFFFF, picture.regions[0].background)
        assertContentEquals(shortArrayOf(3, 4), picture.regions[2].words)
        // the page's band again: what was in it goes, the header stays
        val then = region(0, 28, 240, 100, 5).toShortArray()
        assertEquals(listOf(0, 28), picture.with(then, then.size).regions.map { it.y })
        // a list cut short, or something else in it: what is whole counts
        assertEquals(2, MirrorPicture().with(first, first.size - 1).regions.size)
        assertEquals(0, MirrorPicture().with(ShortArray(20), 20).regions.size)
    }
}
