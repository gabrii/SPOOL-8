@file:OptIn(ExperimentalForeignApi::class)

package com.example.loom8control.engine

import kotlinx.cinterop.ExperimentalForeignApi
import kotlinx.cinterop.convert
import platform.Foundation.NSLock
import platform.darwin.DISPATCH_TIME_NOW
import platform.darwin.dispatch_after
import platform.darwin.dispatch_async
import platform.darwin.dispatch_queue_attr_make_with_qos_class
import platform.darwin.dispatch_queue_create
import platform.darwin.dispatch_queue_t
import platform.darwin.dispatch_time
import platform.posix.CLOCK_MONOTONIC_RAW
import platform.posix.QOS_CLASS_USER_INTERACTIVE
import platform.posix.clock_gettime_nsec_np

/** The engine's loop on a serial queue of its own. CoreBluetooth answers on [queue] too. */
internal class DispatchLoop : EngineLoop {
    val queue: dispatch_queue_t = dispatch_queue_create(
        "loom8.engine",
        dispatch_queue_attr_make_with_qos_class(null, QOS_CLASS_USER_INTERACTIVE.convert(), 0),
    )

    /** One time a task waits for: [cancel] can only mark it, a dispatched block can't be taken back. */
    private class Waiting(var isCancelled: Boolean = false)

    private val lock = NSLock()
    private val waiting = HashMap<LoopTask, MutableList<Waiting>>()

    // (goes on while the device sleeps, as Android's elapsedRealtime does)
    override fun nowMs(): Long = (clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW.convert()) / 1_000_000uL).toLong()

    override fun post(block: () -> Unit) = dispatch_async(queue, block)

    override fun postDelayed(task: LoopTask, delayMs: Long) {
        val w = Waiting()
        locked { waiting.getOrPut(task) { ArrayList(1) }.add(w) }
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, delayMs * 1_000_000L), queue) {
            val runs = locked {
                waiting[task]?.let { list ->
                    list.remove(w)
                    if (list.isEmpty()) waiting.remove(task)
                }
                !w.isCancelled
            }
            if (runs) task.run()
        }
    }

    override fun cancel(task: LoopTask) = locked {
        waiting.remove(task)?.forEach { it.isCancelled = true }
        Unit
    }

    private inline fun <T> locked(block: () -> T): T {
        lock.lock()
        try {
            return block()
        } finally {
            lock.unlock()
        }
    }
}
