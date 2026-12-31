package com.example.loom8control.mirror

import com.example.loom8control.protocol.LcpConstants
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

/**
 * The real core, as it's built for the platform this runs on, linked to an FM-1 whose values are all 0: it asks, is
 * answered, and draws the whole screen. (That what it draws is the FM-1's screen: tests/mirror/run.py.)
 */
internal fun checkRealCore(edition: MirrorEdition) {
    var core: MirrorCore? = null
    val asked = mutableListOf<IntArray>()
    val mirror = ScreenMirror(
        send = { _, args -> asked.add(args) },
        load = { e, then -> loadMirrorCore(e) { core = it; then(it) } },
    )
    var now = 5_000L
    var id = 0
    fun answer() {
        for (args in asked.toList().also { asked.clear() }) {
            if (args.size == 1) {
                val card = if (edition == MirrorEdition.SD_CARD) 0x10 else 0
                val body = intArrayOf(id and 0x7F, id shr 7, 96, 1, 2, 3, 0, card)
                mirror.onMessage(LcpConstants.MSG_MIRROR_INFO, ByteArray(8) { body[it].toByte() }, now)
            }
            // slot, then runs of: how many, the first one's number
            for (run in 1 until args.size - 2 step 3) {
                repeat(args[run]) {
                    val chunk = args[run + 1] + (args[run + 2] shl 7) + it
                    mirror.onMessage(LcpConstants.MSG_CHUNK, byteArrayOf((chunk and 0x7F).toByte(), (chunk shr 7).toByte(), 0), now)
                }
            }
        }
    }

    mirror.show(true)
    mirror.onLinked(LcpConstants.CAP_MIRROR)
    mirror.tick(now)
    answer()
    // the number of its version: the one that this core takes
    val loaded = assertNotNull(core, "$edition")
    id = (0 until (1 shl 14)).first {
        loaded.reset()
        loaded.feed(LcpConstants.MSG_MIRROR_INFO, byteArrayOf((it and 0x7F).toByte(), (it shr 7).toByte(), 96, 0, 0, 0, 0, 0)) ==
            MirrorCore.Fed.RUNNING
    }
    repeat(60) {
        now += 16
        mirror.tick(now)
        answer()
    }
    assertEquals(MirrorStatus.RUNNING, mirror.status.value)
    assertEquals(false, loaded.isWaiting())
    // the screen cleared, its header's place, then its page and its hints: each once, and not the
    // knobs, which are the app's
    assertEquals(
        listOf(
            listOf(0, 0, MirrorPicture.SIDE, MirrorPicture.SIDE), listOf(0, 0, MirrorPicture.SIDE, MirrorPicture.PAGE_TOP),
            listOf(0, 20, MirrorPicture.SIDE, 124), listOf(0, 144, MirrorPicture.SIDE, 14),
            listOf(0, MirrorPicture.HINTS_TOP, MirrorPicture.HINTS_WIDTH, 16),
        ),
        mirror.picture.value.regions.map { listOf(it.x, it.y, it.w, it.h) }.sortedWith(compareBy({ it[1] }, { -it[3] })),
    )
    // (values that are all 0: a Bluetooth pairing's code, 000000, which it shows there)
    assertNotNull(mirror.picture.value.message)

    // the page's values change: it's drawn again, once
    val before = mirror.picture.value
    repeat(20) {
        now += 16
        mirror.tick(now)
    }
    mirror.onMessage(LcpConstants.MSG_CHUNK, byteArrayOf(0, 0, 1, 1, 1), now)
    repeat(20) {
        now += 16
        mirror.tick(now)
        answer()
    }
    assertTrue(before !== mirror.picture.value, "drawn again")
}
