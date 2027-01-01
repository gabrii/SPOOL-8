package com.example.loom8control.engine

import androidx.compose.runtime.Immutable
import com.example.loom8control.protocol.LcpConstants

/** The pages SELECT turns on the FM-1 now, by name ("" while one is on its way), and which of them it shows (-1: not known). */
@Immutable
data class PagesUi(val names: List<String> = emptyList(), val current: Int = -1)

/** The FM-1's buttons with pages behind them: each called as its button is. */
enum class FmSection(val nav: Int) {
    HOME(LcpConstants.UI_NAV_HOME),
    SEQ(LcpConstants.UI_NAV_SEQ),
    EDIT(LcpConstants.UI_NAV_EDIT),
    ENV(LcpConstants.UI_NAV_ENV),
    FX(LcpConstants.UI_NAV_FX),
    LFO(LcpConstants.UI_NAV_LFO),
    ARP(LcpConstants.UI_NAV_ARP),
    GLO(LcpConstants.UI_NAV_GLOBAL),
}

/**
 * What the FM-1's pages are called. It says how many SELECT turns and which is shown, but names them only when asked ([ask]
 * gives the question's number): once for each [Place] and count, as the same ones always have the same names.
 */
internal class PageNames(private val ask: () -> Int) {
    /** What decides which pages there are. [isStepHeld]: a held step has pages of its own. */
    data class Place(val track: Int, val engine: Int, val section: String, val isStepHeld: Boolean)

    private data class Pages(val place: Place, val count: Int)

    private val known = HashMap<Pages, List<String>>()
    private var wanted: Pages? = null
    private var askId = 0
    private var askAgainMs = Long.MIN_VALUE
    private var coming: List<String?> = emptyList()
    private var isRefused = false

    /** Until they are here only that of the one shown, its [title]; the others "", or numbered where the FM-1 doesn't tell. */
    fun find(place: Place, count: Int, shown: Int, title: String): List<String> = known[Pages(place, count)]
        ?: List(count.coerceAtLeast(1)) { if (it == shown) title else if (isRefused) "Page ${it + 1}" else "" }

    /** Asks when the names of these are missing, unless another question is on its way ([isFree] is false). */
    fun tick(place: Place, count: Int, isFree: Boolean, nowMs: Long) {
        val pages = Pages(place, count)
        if (pages != wanted) {
            wanted = pages
            askAgainMs = Long.MIN_VALUE
            isRefused = false
        }
        if (count < 2 || !isFree || nowMs < askAgainMs || pages in known) return
        askAgainMs = nowMs + LOST_MS
        isRefused = false
        coming = emptyList()
        askId = ask()
    }

    /**
     * Some of the names, from the [from]-th of [count] on, as the FM-1 writes them: "#24" for page 24, which [nameOf] names.
     * The FM-1 may have moved on before it answered: they are [place]'s only if the [current]-th of them is the page [shown].
     */
    fun onNames(place: Place, count: Int, current: Int, from: Int, names: List<String>, shown: Int, nameOf: (Int) -> String) {
        if (coming.size != count) coming = List(count) { null }
        coming = coming.mapIndexed { i, was -> names.getOrNull(i - from) ?: was }
        val all = coming.filterNotNull()
        if (all.size < count) return
        coming = emptyList()
        val pages = all.map { it.removePrefix("#").toIntOrNull() }
        if (!place.isStepHeld && pages.getOrNull(current) != shown) return
        known[Pages(place, count)] = pages.mapIndexed { i, page -> if (page == null) "Page ${i + 1}" else nameOf(page) }
    }

    /** The FM-1 had none to tell: it was on its way to another page, or its firmware is an earlier one. */
    fun onRefused(askId: Int, nowMs: Long): Boolean {
        if (askId != this.askId) return false
        askAgainMs = nowMs + REFUSED_MS
        isRefused = true
        return true
    }

    fun forget() {
        known.clear()
        wanted = null
        coming = emptyList()
        askId = 0
        isRefused = false
    }

    private companion object {
        const val LOST_MS = 600L
        const val REFUSED_MS = 3000L
    }
}
