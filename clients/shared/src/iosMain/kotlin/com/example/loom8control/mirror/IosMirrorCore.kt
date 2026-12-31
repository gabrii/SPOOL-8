@file:OptIn(ExperimentalForeignApi::class)

package com.example.loom8control.mirror

import com.example.loom8control.mirror.native.mir_card
import com.example.loom8control.mirror.native.mir_core_t
import com.example.loom8control.mirror.native.mir_std
import kotlinx.cinterop.ExperimentalForeignApi
import kotlinx.cinterop.UByteVar
import kotlinx.cinterop.addressOf
import kotlinx.cinterop.allocArray
import kotlinx.cinterop.convert
import kotlinx.cinterop.get
import kotlinx.cinterop.invoke
import kotlinx.cinterop.memScoped
import kotlinx.cinterop.reinterpret
import kotlinx.cinterop.usePinned
import platform.posix.memcpy

/** The core linked into the app: its table of functions (clients/mirror/core/api.h). */
private class LinkedMirrorCore(private val core: mir_core_t) : MirrorCore {
    override val list = ShortArray(MirrorCore.LIST_MAX)

    override fun reset() = core.reset!!()

    override fun feed(msg: Int, body: ByteArray): MirrorCore.Fed =
        if (body.isEmpty()) fedOf(core.feed!!(msg, null, 0))
        else body.usePinned { fedOf(core.feed!!(msg, it.addressOf(0).reinterpret(), body.size)) }

    override fun frame(nowMs: Long): Int {
        val words = core.frame!!(nowMs.toUInt())
        if (words in 1..list.size) {
            list.usePinned { memcpy(it.addressOf(0), core.list!!(), (words * 2).convert()) }
        }
        return words
    }

    override fun ask(): ByteArray? = memScoped {
        val out = allocArray<UByteVar>(16)
        val n = core.ask!!(out)
        if (n > 0) ByteArray(n) { out[it].toByte() } else null
    }

    override fun isWaiting(): Boolean = core.waits!!() != 0
}

internal actual fun loadMirrorCore(edition: MirrorEdition, then: (MirrorCore?) -> Unit) =
    then(LinkedMirrorCore(if (edition == MirrorEdition.SD_CARD) mir_card else mir_std))
