package com.example.loom8control.web

import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.platform.LocalFontFamilyResolver
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.window.ComposeViewport
import com.example.loom8control.engine.BrowserLoop
import com.example.loom8control.engine.LocalStorageStore
import com.example.loom8control.engine.LoomConfigStore
import com.example.loom8control.engine.LoomDashboardState
import com.example.loom8control.midi.WebBluetoothMidiClient
import com.example.loom8control.midi.WebMidiSystem
import com.example.loom8control.resources.Res
import com.example.loom8control.resources.loom_symbols
import com.example.loom8control.session.LoomSession
import com.example.loom8control.ui.BrowserLinks
import com.example.loom8control.ui.ControlCenterTab
import com.example.loom8control.ui.LocalBrowserLinks
import com.example.loom8control.ui.LoomApp
import com.example.loom8control.ui.LoomAppState
import com.example.loom8control.ui.MidiAccess
import kotlinx.browser.document
import kotlinx.browser.window
import org.jetbrains.compose.resources.ExperimentalResourceApi
import org.jetbrains.compose.resources.preloadFont

/** The browser's app: one session for as long as the page is open. */
private class LoomWebApp {
    private val loop = BrowserLoop()
    private val app = LoomAppState()
    private var midiAccess by mutableStateOf(MidiAccess.TO_ASK)
    private var hasSymbols by mutableStateOf(false)
    private var keepsScreenOn = false

    private val midi = WebMidiSystem(loop, ::onMidiAccess)

    private val session: LoomSession = LoomSession(
        loop = loop,
        configStore = LoomConfigStore(LocalStorageStore()),
        usb = midi,
        ble = { listener -> WebBluetoothMidiClient(loop, listener, ::onFm1Chosen) },
        host = object : LoomSession.Host {
            override fun keepRunning() = Unit
            override fun onLinksChanged(anyLinked: Boolean) = Unit
            override fun onDashboardChanged(dashboard: LoomDashboardState) = Unit
        },
    )

    private fun onFm1Chosen(address: String, name: String) = session.connectBle(address, name)

    private fun onMidiAccess(access: MidiAccess) {
        midiAccess = access
    }

    @OptIn(ExperimentalComposeUiApi::class, ExperimentalResourceApi::class)
    fun run() {
        session.start()
        midi.begin()
        // A first visit starts where the devices are allowed
        if (!wasHere()) app.activeOverlayTab = ControlCenterTab.DEVICES
        session.setUiVisible(isPageVisible())
        document.addEventListener("visibilitychange") {
            session.setUiVisible(isPageVisible())
            if (isPageVisible() && keepsScreenOn) keepScreenOn(true) // (the browser lets go of it with the page)
        }
        // The goodbye goes out before the page is gone; one that comes back from the browser's memory links again
        var isPaused = false
        window.addEventListener("pagehide") {
            isPaused = !session.isBridgeStopped()
            if (isPaused) session.stopBridge()
            loop.runPosted()
        }
        window.addEventListener("pageshow") {
            if (isPaused) session.startOrRestartBridge()
            isPaused = false
        }
        ComposeViewport("app") {
            // The symbols come first, or Compose would look for them on a server
            val symbols by preloadFont(Res.font.loom_symbols)
            val fonts = LocalFontFamilyResolver.current
            LaunchedEffect(symbols) {
                fonts.preload(FontFamily(symbols ?: return@LaunchedEffect))
                hasSymbols = true
            }
            if (!hasSymbols) return@ComposeViewport
            val links = BrowserLinks(midiAccess, WebBluetoothMidiClient.isSupported(), onAllowMidi = midi::ask)
            CompositionLocalProvider(LocalBrowserLinks provides links) {
                LoomApp(
                    svc = session,
                    app = app,
                    hasBtPermissions = true,
                    onRequestPermissions = {},
                    onStartBridge = session::startOrRestartBridge,
                    onStopBridge = session::stopBridge,
                    onKeepScreenOn = { on ->
                        keepsScreenOn = on
                        keepScreenOn(on)
                    },
                )
            }
            LaunchedEffect(Unit) {
                document.getElementById("loading")?.remove()
                focusApp()
            }
        }
    }
}

/** The keyboard is the app's from the start, not only after a click on it. */
private fun focusApp(): Unit = js(
    """{
        const find = root => root.querySelector('canvas') ||
            [...root.querySelectorAll('*')].map(e => e.shadowRoot && find(e.shadowRoot)).find(Boolean);
        const canvas = find(document);
        if (canvas) canvas.focus();
    }""",
)

private fun isPageVisible(): Boolean = js("document.visibilityState === 'visible'")

/** Whether the app was opened in this browser before; from now on it was. */
private fun wasHere(): Boolean = js(
    "{ try { const was = localStorage.getItem('loom8.seen'); localStorage.setItem('loom8.seen', '1'); return was !== null } catch (e) { return false } }",
)

private fun keepScreenOn(on: Boolean): Unit = js(
    """{
        const old = globalThis.loom8Awake;
        globalThis.loom8Awake = null;
        if (old) old.then(lock => lock && lock.release());
        if (on && navigator.wakeLock) globalThis.loom8Awake = navigator.wakeLock.request('screen').catch(() => null);
    }""",
)

fun main() = LoomWebApp().run()
