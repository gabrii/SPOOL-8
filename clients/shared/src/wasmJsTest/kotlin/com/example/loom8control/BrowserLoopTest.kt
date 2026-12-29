package com.example.loom8control

import com.example.loom8control.engine.BrowserLoop
import com.example.loom8control.engine.LocalStorageStore
import com.example.loom8control.engine.LoopTask
import kotlin.js.Promise
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class BrowserLoopTest {
    @Test
    fun tasksComeInTheirTimeAndOneThatFailsTakesNoneWithIt(): Promise<JsAny?> {
        val loop = BrowserLoop()
        val began = loop.nowMs()
        val done = ArrayList<String>()
        val never = LoopTask { done += "never" }
        return Promise { resolve, reject ->
            loop.postDelayed(LoopTask { done += "late" }, 120)
            loop.postDelayed(LoopTask { error("on purpose") }, 20)
            loop.postDelayed(LoopTask { done += "soon" }, 30)
            loop.postDelayed(never, 40)
            loop.post { done += "at once" }
            loop.post { loop.cancel(never) }
            loop.postDelayed(
                LoopTask {
                    try {
                        assertEquals(listOf("at once", "soon", "late"), done)
                        assertTrue(loop.nowMs() - began >= 199, "came after ${loop.nowMs() - began} ms")
                        resolve(null)
                    } catch (e: Throwable) {
                        reject(e.message.orEmpty().toJsString())
                    }
                },
                200,
            )
        }
    }

    @Test
    fun aTaskCancelsAnotherOfTheSameMoment(): Promise<JsAny?> {
        val loop = BrowserLoop()
        val done = ArrayList<String>()
        val second = LoopTask { done += "second" }
        return Promise { resolve, reject ->
            loop.postDelayed(LoopTask { done += "first"; loop.cancel(second) }, 10)
            loop.postDelayed(second, 10)
            // (the page is busy until both are late)
            loop.post { val from = loop.nowMs(); while (loop.nowMs() - from < 30) Unit }
            loop.postDelayed(
                LoopTask { if (done == listOf("first")) resolve(null) else reject(done.toString().toJsString()) },
                80,
            )
        }
    }

    @Test
    fun whatIsPostedRunsAtOnceWhenThePageCloses() {
        val loop = BrowserLoop()
        val done = ArrayList<Int>()
        loop.post { done += 1 }
        loop.post { done += 2 }
        loop.runPosted()
        assertEquals(listOf(1, 2), done)
    }

    @Test
    fun settingsLastAndCanBeForgotten() {
        LocalStorageStore().putAll(mapOf("t_name" to "FM-1 01A1", "t_on" to true, "t_n" to 7, "t_at" to 5_000_000_000L))
        val store = LocalStorageStore()
        assertEquals("FM-1 01A1", store.getString("t_name", null))
        assertEquals(true, store.getBoolean("t_on", false))
        assertEquals(7, store.getInt("t_n", 0))
        assertEquals(5_000_000_000L, store.getLong("t_at", 0))
        store.putAll(mapOf("t_name" to null))
        assertEquals("none", LocalStorageStore().getString("t_name", "none"))
    }
}
