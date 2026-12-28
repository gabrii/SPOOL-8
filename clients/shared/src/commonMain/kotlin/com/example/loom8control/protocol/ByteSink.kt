package com.example.loom8control.protocol

/** A growing row of bytes (java.io.ByteArrayOutputStream isn't on every platform). */
internal class ByteSink(capacity: Int) {
    private var buf = ByteArray(capacity.coerceAtLeast(16))
    private var n = 0

    fun write(b: Int) {
        if (n == buf.size) buf = buf.copyOf(n * 2)
        buf[n++] = b.toByte()
    }

    fun size(): Int = n

    fun reset() {
        n = 0
    }

    fun toByteArray(): ByteArray = buf.copyOf(n)
}
