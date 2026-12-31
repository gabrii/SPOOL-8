package com.example.loom8control.mirror

import com.example.loom8control.web.errorText
import com.example.loom8control.web.logWarning
import com.example.loom8control.web.toJs
import kotlin.js.Promise

/** The core as a WebAssembly file of its own beside the app's (clients/mirror/core/api.h's functions, its memory). */
private external interface CoreExports : JsAny {
    fun mir_reset()
    fun mir_feed(msg: Int, body: Int, n: Int): Int
    fun mir_frame(ms: Int): Int
    fun mir_list(): Int
    fun mir_ask(out: Int): Int
    fun mir_io(): Int
    fun mir_waits(): Int
}

private class WasmMirrorCore(private val core: CoreExports) : MirrorCore {
    override val list = ShortArray(MirrorCore.LIST_MAX)
    private val io = core.mir_io()

    override fun reset() = core.mir_reset()

    override fun feed(msg: Int, body: ByteArray): MirrorCore.Fed {
        val n = body.size.coerceAtMost(IO_BYTES)
        putBytes(core, io, body.toJs(), n)
        return fedOf(core.mir_feed(msg, io, n))
    }

    override fun frame(nowMs: Long): Int {
        val words = frameOf(core, nowMs.toInt())
        if (words > 0) {
            // (as one text: a call into JavaScript for each word would cost more than drawing them)
            val text = wordsAt(core, core.mir_list(), words)
            for (i in 0 until words) list[i] = text[i].code.toShort()
        }
        return words
    }

    override fun ask(): ByteArray? {
        val n = core.mir_ask(io)
        return if (n > 0) ByteArray(n) { byteAt(core, io + it).toByte() } else null
    }

    override fun isWaiting(): Boolean = core.mir_waits() != 0

    private companion object {
        const val IO_BYTES = 256
    }
}

/** A frame that the core leaves halfway (core/guard.h) ends in a trap here: it's told so, and goes on. */
private fun frameOf(core: CoreExports, ms: Int): Int = js(
    """{
        try { return core.mir_frame(ms); } catch (e) {
            if (e instanceof WebAssembly.RuntimeError) return core.mir_left();
            throw e;
        }
    }""",
)

private fun putBytes(core: CoreExports, at: Int, bytes: JsAny, n: Int): Unit =
    js("new Uint8Array(core.memory.buffer, at, n).set(bytes.subarray(0, n))")

private fun byteAt(core: CoreExports, at: Int): Int = js("new Uint8Array(core.memory.buffer, at, 1)[0]")

private fun wordsAt(core: CoreExports, at: Int, n: Int): String = js(
    """{
        const words = new Uint16Array(core.memory.buffer, at, n);
        let text = "";
        for (let i = 0; i < n; i += 8192) text += String.fromCharCode.apply(null, words.subarray(i, Math.min(n, i + 8192)));
        return text;
    }""",
)

private fun fetchCore(file: String): Promise<CoreExports> = js(
    """fetch(file).then(r => { if (!r.ok) throw new Error(file + ": " + r.status); return r.arrayBuffer(); })
        .then(b => WebAssembly.instantiate(b, {})).then(m => m.instance.exports)""",
)

internal actual fun loadMirrorCore(edition: MirrorEdition, then: (MirrorCore?) -> Unit) {
    fetchCore(if (edition == MirrorEdition.SD_CARD) "mirror_card.wasm" else "mirror_std.wasm").then(
        onFulfilled = {
            then(WasmMirrorCore(it))
            null
        },
        onRejected = {
            logWarning("The screen mirror didn't load: " + errorText(it))
            then(null)
            null
        },
    )
}
