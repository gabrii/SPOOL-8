package com.example.loom8control

import kotlin.test.assertContentEquals
import kotlin.test.assertEquals as same
import kotlin.test.assertFalse as isFalse
import kotlin.test.assertNull as isNull
import kotlin.test.assertTrue as isTrue

// JUnit's asserts, the message first, on every platform the tests run on.

internal fun assertEquals(expected: Any?, actual: Any?) = same(expected, actual)
internal fun assertEquals(message: String, expected: Any?, actual: Any?) = same(expected, actual, message)
internal fun assertEquals(expected: Float, actual: Float, delta: Float) = same(expected, actual, delta)
internal fun assertEquals(expected: Double, actual: Double, delta: Double) = same(expected, actual, delta)
internal fun assertTrue(condition: Boolean) = isTrue(condition)
internal fun assertTrue(message: String, condition: Boolean) = isTrue(condition, message)
internal fun assertFalse(condition: Boolean) = isFalse(condition)
internal fun assertFalse(message: String, condition: Boolean) = isFalse(condition, message)
internal fun assertNull(actual: Any?) = isNull(actual)
internal fun assertNull(message: String, actual: Any?) = isNull(actual, message)
internal fun assertArrayEquals(expected: ByteArray, actual: ByteArray) = assertContentEquals(expected, actual)
