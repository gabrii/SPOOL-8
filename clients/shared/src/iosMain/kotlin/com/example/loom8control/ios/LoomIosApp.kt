package com.example.loom8control.ios

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.window.ComposeUIViewController
import com.example.loom8control.engine.DispatchLoop
import com.example.loom8control.engine.LoomConfigStore
import com.example.loom8control.engine.LoomDashboardState
import com.example.loom8control.engine.LoopTask
import com.example.loom8control.engine.UserDefaultsStore
import com.example.loom8control.midi.CoreBluetoothMidiClient
import com.example.loom8control.midi.CoreMidiSystem
import com.example.loom8control.session.LoomSession
import com.example.loom8control.ui.ControlCenterTab
import com.example.loom8control.ui.LoomApp
import com.example.loom8control.ui.LoomAppState
import platform.Foundation.NSProcessInfo
import platform.Foundation.NSURL
import platform.UIKit.UIApplication
import platform.UIKit.UIApplicationOpenSettingsURLString
import platform.UIKit.UIBackgroundTaskInvalid
import platform.UIKit.UIViewController
import platform.darwin.dispatch_async
import platform.darwin.dispatch_get_main_queue

/** The iPhone's app: one session for as long as it runs. Swift makes one, shows [viewController] and says when it comes and goes. */
class LoomIosApp {
    private val loop = DispatchLoop()
    private lateinit var bluetooth: CoreBluetoothMidiClient
    private val app = LoomAppState()
    private var isBluetoothAllowed by mutableStateOf(CoreBluetoothMidiClient.isAllowed())
    private var scanWhenAllowed = false
    private var keepsScreenOn = false

    /** The bridge was let go of because the app left the screen, not by the person. */
    private var isPaused = false

    private val session: LoomSession = LoomSession(
        loop = loop,
        configStore = LoomConfigStore(UserDefaultsStore()),
        usb = CoreMidiSystem(loop, withVirtual = NSProcessInfo.processInfo.environment["LOOM_VIRTUAL_MIDI"] == "1"),
        ble = { listener -> CoreBluetoothMidiClient(loop, listener, ::onBluetoothAccess).also { bluetooth = it } },
        host = object : LoomSession.Host {
            // (iOS has no service to start: the bridge runs while the app does)
            override fun keepRunning() = Unit
            override fun onLinksChanged(anyLinked: Boolean) = Unit
            override fun onDashboardChanged(dashboard: LoomDashboardState) = Unit
        },
    )

    fun start() = session.start()

    fun viewController(): UIViewController = ComposeUIViewController {
        LoomApp(
            svc = session,
            app = app,
            hasBtPermissions = isBluetoothAllowed,
            onRequestPermissions = ::askForBluetooth,
            onStartBridge = session::startOrRestartBridge,
            onStopBridge = session::stopBridge,
            onKeepScreenOn = { on ->
                keepsScreenOn = on
                UIApplication.sharedApplication.idleTimerDisabled = on
            },
        )
    }

    fun didBecomeActive() {
        UIApplication.sharedApplication.idleTimerDisabled = keepsScreenOn
        session.setUiVisible(true)
        if (isPaused) {
            isPaused = false
            session.startOrRestartBridge()
        }
    }

    /**
     * iOS puts the app to sleep some seconds after it left the screen, and hands it all that the APC sent in the meantime when
     * it wakes: old turns and keys, played at once. So the bridge lets go of both here and links again in [didBecomeActive].
     */
    fun didEnterBackground() {
        session.setUiVisible(false)
        if (session.isBridgeStopped()) return
        isPaused = true
        val application = UIApplication.sharedApplication
        var task = UIBackgroundTaskInvalid
        val end = {
            if (task != UIBackgroundTaskInvalid) application.endBackgroundTask(task)
            task = UIBackgroundTaskInvalid
        }
        task = application.beginBackgroundTaskWithExpirationHandler(end)
        session.stopBridge()
        // (after the goodbye, which is on the loop already, and with time for it to go out)
        loop.postDelayed(LoopTask { dispatch_async(dispatch_get_main_queue(), end) }, 500L)
    }

    private fun askForBluetooth() {
        if (CoreBluetoothMidiClient.isDenied()) {
            val settings = NSURL.URLWithString(UIApplicationOpenSettingsURLString) ?: return
            UIApplication.sharedApplication.openURL(settings, emptyMap<Any?, Any?>(), null)
        } else {
            scanWhenAllowed = true
            loop.post { bluetooth.askPermission() }
        }
    }

    private fun onBluetoothAccess(): Unit = dispatch_async(dispatch_get_main_queue()) {
        isBluetoothAllowed = CoreBluetoothMidiClient.isAllowed()
        if (isBluetoothAllowed && scanWhenAllowed) {
            scanWhenAllowed = false
            if (app.activeOverlayTab == ControlCenterTab.DEVICES) session.startBleScan()
        }
    }
}
