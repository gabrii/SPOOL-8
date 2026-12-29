package com.example.loom8control.engine

import org.w3c.dom.MessageChannel
import org.w3c.dom.Worker

/**
 * The engine's loop on the page's one thread. A browser slows the timers of a page in the background down to one a second, but
 * not those of a worker, so the times are waited for in one: the APC plays on with another tab or window in front.
 */
internal class BrowserLoop : EngineLoop {
    private class Waiting(val task: LoopTask, val atMs: Double)

    private val posted = ArrayDeque<() -> Unit>()
    private val waiting = ArrayList<Waiting>()

    /** Wakes the page for what was posted: as soon as it can, where a timer would wait 4 ms or more. */
    private val wake = MessageChannel()
    private val clock: Worker = startClock()

    /** When the clock was last told to ring, or never. */
    private var ringsAt = Double.POSITIVE_INFINITY

    init {
        wake.port1.onmessage = { runPosted() }
        clock.onmessage = {
            ringsAt = Double.POSITIVE_INFINITY
            runDue()
        }
    }

    override fun nowMs(): Long = now().toLong()

    override fun post(block: () -> Unit) {
        posted.addLast(block)
        if (posted.size == 1) wake.port2.postMessage(null)
    }

    override fun postDelayed(task: LoopTask, delayMs: Long) {
        waiting.add(Waiting(task, now() + delayMs))
        setClock()
    }

    override fun cancel(task: LoopTask) {
        waiting.removeAll { it.task === task }
    }

    /** All that was posted, now: also as the page closes, when nothing of it would run any more. */
    fun runPosted() {
        // (what these post in their turn comes after a breath, so that the page is drawn between)
        val now = posted.toList()
        posted.clear()
        now.forEach(::runSafely)
    }

    private fun runDue() {
        val until = now() + 0.5
        while (true) {
            // (one by one: a task can cancel the next)
            val next = waiting.filter { it.atMs <= until }.minByOrNull { it.atMs } ?: break
            waiting.remove(next)
            runSafely(next.task.run)
        }
        setClock()
    }

    private fun setClock() {
        val next = waiting.minOfOrNull { it.atMs } ?: return
        if (next >= ringsAt) return
        ringsAt = next
        clock.postMessage((next - now()).coerceAtLeast(0.0).toJsNumber())
    }

    /** One that fails must not take the others with it. */
    private fun runSafely(block: () -> Unit) {
        try {
            block()
        } catch (e: Throwable) { // (the browser's own errors are no Exceptions)
            logError("LOOM-8 Control: ${e.stackTraceToString()}")
        }
    }
}

private fun now(): Double = js("performance.now()")

private fun logError(text: String): Unit = js("console.error(text)")

/** Rings once, the given milliseconds after it was last told. */
private fun startClock(): Worker = js(
    """new Worker(URL.createObjectURL(new Blob(
        ["let t; onmessage = e => { clearTimeout(t); t = setTimeout(() => postMessage(0), e.data) }"], { type: "text/javascript" })))""",
)
