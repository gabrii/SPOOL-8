package com.example.loom8control.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.util.VelocityTracker
import androidx.compose.ui.layout.onPlaced
import androidx.compose.ui.layout.positionInParent
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.loom8control.engine.PagesUi
import kotlin.math.abs
import kotlinx.coroutines.launch

private val TAB_HEIGHT = 38.dp
private val TAB_GAP = 4.dp
private val TAB_LEAST = 120.dp
private val TAB_MOST = 240.dp
private val TAB_SHAPE = RoundedCornerShape(7.dp)

/**
 * The pages SELECT turns, under each other: in two columns when one is too short for them, scrolled when two are. Over
 * them, always in the same place, SEL: it opens the list of what the page can do.
 */
@Composable
internal fun PageTabs(pages: PagesUi, palette: LoomUiPalette, onNavigate: PageActions, modifier: Modifier = Modifier) {
    BoxWithConstraints(modifier) {
        val inOne = ((maxHeight - TAB_HEIGHT) / (TAB_HEIGHT + TAB_GAP)).toInt()
        val columns = if (pages.names.size > inOne && maxWidth >= TAB_LEAST * 2 + TAB_GAP) 2 else 1
        val width = minOf(maxWidth, TAB_MOST * columns)
        val rows = (pages.names.size + columns - 1) / columns
        Column(verticalArrangement = Arrangement.spacedBy(TAB_GAP)) {
            MenuTab(palette, onNavigate.onOpenMenu, Modifier.width(width))
            val scroll = rememberScrollState()
            Row(
                Modifier.width(width).weight(1f).clip(TAB_SHAPE).verticalScroll(scroll),
                horizontalArrangement = Arrangement.spacedBy(TAB_GAP),
            ) {
                for (column in pages.names.withIndex().chunked(rows.coerceAtLeast(1))) {
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(TAB_GAP)) {
                        for ((i, name) in column) {
                            PageTab(name, i == pages.current, scroll, palette) { onNavigate.onOpenPage(i) }
                        }
                    }
                }
            }
        }
    }
}

/** What the open page can do, as SEL on the FM-1. A tab like the pages', though never the current one. */
@Composable
private fun MenuTab(palette: LoomUiPalette, onOpen: () -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier
            .height(TAB_HEIGHT)
            .clip(TAB_SHAPE)
            .background(palette.panel)
            .clickable(onClickLabel = "Open the page's menu", role = Role.Button, onClick = onOpen)
            .padding(horizontal = 12.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        ButtonBadge("SEL", palette, height = 23.dp, fontSize = TAB_TEXT)
    }
}

@Composable
private fun PageTab(
    name: String,
    isCurrent: Boolean,
    scroll: ScrollState,
    palette: LoomUiPalette,
    onOpen: () -> Unit,
) {
    var middle by remember { mutableIntStateOf(0) }
    LaunchedEffect(isCurrent, middle) {
        if (isCurrent) scroll.animateScrollTo(middle - scroll.viewportSize / 2)
    }
    Box(
        Modifier
            .fillMaxWidth()
            .onPlaced { middle = it.positionInParent().y.toInt() + it.size.height / 2 }
            .height(TAB_HEIGHT)
            .clip(TAB_SHAPE)
            .background(if (isCurrent) palette.text else palette.panel)
            .selectable(isCurrent, role = Role.Tab, onClick = onOpen)
            .padding(horizontal = 12.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        Text(
            name, color = if (isCurrent) palette.bg else palette.dim, fontSize = TAB_TEXT,
            fontWeight = if (isCurrent) FontWeight.Bold else FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis,
        )
    }
}

/** A finger across it turns the page: to the left for the next one (1), to the right for the one before (-1). It gives way meanwhile. */
@Composable
internal fun Modifier.swiped(isEnabled: Boolean, onTurn: (Int) -> Unit): Modifier {
    val turn by rememberUpdatedState(onTurn)
    val moved = remember { Animatable(0f) }
    val scope = rememberCoroutineScope()
    if (!isEnabled) return this
    return pointerInput(Unit) {
        val speed = VelocityTracker()
        var way = 0f
        fun back() = scope.launch { moved.animateTo(0f) }
        detectHorizontalDragGestures(
            onDragStart = { way = 0f; speed.resetTracking() },
            onDragCancel = { back() },
            onDragEnd = {
                val fast = speed.calculateVelocity().x
                when {
                    abs(way) < SWIPE_LEAST.toPx() -> Unit
                    abs(way) < SWIPE_FAR.toPx() && abs(fast) < SWIPE_FAST.toPx() -> Unit
                    else -> turn(if (way < 0) 1 else -1)
                }
                back()
            },
        ) { change, by ->
            change.consume()
            speed.addPosition(change.uptimeMillis, change.position)
            way += by
            scope.launch { moved.snapTo(way * SWIPE_GIVES) }
        }
    }.graphicsLayer { translationX = moved.value }
}

private val TAB_TEXT = 18.sp
private val SWIPE_LEAST = 16.dp
private val SWIPE_FAR = 64.dp
private val SWIPE_FAST = 250.dp // (a second)
private const val SWIPE_GIVES = 0.35f
