package com.example.loom8control.engine

import android.os.Handler
import android.os.SystemClock

/** The engine's loop on a Handler's thread. */
class HandlerLoop(private val handler: Handler) : EngineLoop {
    override fun nowMs(): Long = SystemClock.elapsedRealtime()

    override fun post(block: () -> Unit) {
        handler.post(block)
    }

    override fun postDelayed(task: LoopTask, delayMs: Long) {
        handler.postDelayed(task.run, task, delayMs)
    }

    override fun cancel(task: LoopTask) = handler.removeCallbacksAndMessages(task)
}
