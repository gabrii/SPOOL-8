package com.example.loom8control.ui

import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.PointerEventType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import kotlin.math.abs
import kotlin.math.sign

/** Movements added up into whole steps: what is left of one counts for the next, unless it turns back. */
internal class Steps(private val each: Float) {
    private var rest = 0f

    fun add(moved: Float): Int {
        if (rest * moved < 0f) rest = 0f
        rest += moved
        val steps = (rest / each).toInt()
        rest -= steps * each
        return steps
    }
}

/** Turned like a knob: dragged up or to the right for more, or with the wheel, [onTurn] told by how many clicks. */
@Composable
internal fun Modifier.turnable(onTurn: (clicks: Int) -> Unit): Modifier {
    val turn by rememberUpdatedState(onTurn)
    return pointerInput(Unit) {
        val steps = Steps(3.dp.toPx())
        detectDragGestures { change, moved ->
            change.consume()
            steps.add(moved.x - moved.y).let { if (it != 0) turn(it) }
        }
    }.pointerInput(Unit) {
        awaitPointerEventScope {
            while (true) {
                val event = awaitPointerEvent()
                if (event.type != PointerEventType.Scroll) continue
                val by = event.changes.first().scrollDelta
                val moved = if (abs(by.y) >= abs(by.x)) -by.y else by.x
                if (moved != 0f) turn(sign(moved).toInt() * abs(moved).toInt().coerceIn(1, 8))
                event.changes.forEach { it.consume() }
            }
        }
    }
}
