package com.example.loom8control.mirror

import kotlin.test.Test

class MirrorCoreTest {
    @Test
    fun standard() = checkRealCore(MirrorEdition.STANDARD)

    @Test
    fun sdCard() = checkRealCore(MirrorEdition.SD_CARD)
}
