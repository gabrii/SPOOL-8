package com.example.loom8control.mirror

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull

/** The real core of each edition, on this computer. */
class MirrorCoreTest {
    @Test
    fun bothEditionsLoad() {
        for (edition in MirrorEdition.entries) {
            var core: MirrorCore? = null
            loadMirrorCore(edition) { core = it }
            val loaded = assertNotNull(core, "$edition")
            assertEquals(0, loaded.frame(1000))
            assertEquals(null, loaded.ask())
        }
    }
}
