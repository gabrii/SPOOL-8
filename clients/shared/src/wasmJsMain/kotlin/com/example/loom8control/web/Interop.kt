package com.example.loom8control.web

import org.khronos.webgl.Int8Array
import org.khronos.webgl.toByteArray
import org.khronos.webgl.toInt8Array

/** The bytes for the browser's own calls, which want them without a sign. */
internal fun ByteArray.toJs(): JsAny = unsigned(toInt8Array())

/** The bytes of a Uint8Array or a DataView. */
internal fun bytesOf(view: JsAny): ByteArray = signed(view).toByteArray()

private fun unsigned(bytes: Int8Array): JsAny = js("new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.length)")

private fun signed(view: JsAny): Int8Array = js("new Int8Array(view.buffer, view.byteOffset, view.byteLength)")

/** What went wrong with a promise: the kind (NotFoundError, SecurityError...), and what the browser says about it. */
internal fun errorName(error: JsAny?): String = js("String((error && error.name) || '')")

internal fun errorText(error: JsAny?): String = js("String((error && error.message) || error)")

internal fun logWarning(text: String): Unit = js("console.warn(text)")
