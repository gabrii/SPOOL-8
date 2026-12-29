package com.example.loom8control.engine

/**
 * The one thread the engine and both links live on: everything they do and hear is run here, one thing at a time.
 * Android's is a Handler, the iPhone's a serial dispatch queue, a browser's the page itself.
 */
interface EngineLoop {
    /** Milliseconds that only go up, also while the device sleeps. */
    fun nowMs(): Long

    fun post(block: () -> Unit)

    /** Runs [task] once, [delayMs] from now. A task can wait more than once, as a Handler's Runnable can. */
    fun postDelayed(task: LoopTask, delayMs: Long)

    /** Forgets every time [task] is still waiting for. */
    fun cancel(task: LoopTask)
}

class LoopTask(val run: () -> Unit)
