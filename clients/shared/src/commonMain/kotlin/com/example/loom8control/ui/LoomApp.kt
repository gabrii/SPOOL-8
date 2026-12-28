package com.example.loom8control.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import com.example.loom8control.engine.BleConnectionState
import com.example.loom8control.engine.ConnectionState
import com.example.loom8control.engine.Fm1TransportPreference
import com.example.loom8control.engine.LoomConfig
import com.example.loom8control.engine.LoomDashboardState
import com.example.loom8control.session.LoomSession
import com.example.loom8control.ui.theme.LOOM8ControlTheme
import kotlinx.coroutines.flow.MutableStateFlow

/** Which of the screens is open. Kept by the platform's side, so that it outlives the screens' own life. */
class LoomAppState {
    var activeOverlayTab by mutableStateOf<ControlCenterTab?>(null)
    var showGuide by mutableStateOf(false)
    var showSplash by mutableStateOf(true)
    internal var lastGuideTabIndex by mutableIntStateOf(0)
    internal var lastGuideActionIndex by mutableIntStateOf(0)
}

private val noDashboard = MutableStateFlow(LoomDashboardState())
private val noConnection = MutableStateFlow(ConnectionState())
private val noConfig = MutableStateFlow(LoomConfig())

/** The whole app, on any platform. [svc] is null until the platform has it running. */
@Composable
fun LoomApp(
    svc: LoomSession?,
    app: LoomAppState,
    hasBtPermissions: Boolean,
    onRequestPermissions: () -> Unit,
    onStartBridge: () -> Unit,
    onStopBridge: () -> Unit,
    onKeepScreenOn: (Boolean) -> Unit,
) {
    LOOM8ControlTheme {
        val dashboard by (svc?.dashboardState ?: noDashboard).collectAsState()
        val connection by (svc?.connectionState ?: noConnection).collectAsState()
        val config by (svc?.config ?: noConfig).collectAsState()

        BackHandler(enabled = app.showGuide || app.activeOverlayTab != null) {
            if (app.showGuide) {
                app.showGuide = false
            } else if (app.activeOverlayTab != null) {
                svc?.stopBleScan()
                app.activeOverlayTab = null
            }
        }

        LaunchedEffect(config.keepScreenOn) { onKeepScreenOn(config.keepScreenOn) }

        Box(modifier = Modifier.fillMaxSize()) {
            LoomDashboardScreen(
                state = dashboard,
                activeTransport = connection.activeFm1Transport,
                bridgeStopped = connection.bridgeStopped,
                onSelectTrack = { trackNumber1 -> svc?.selectTrack(trackNumber1) },
                onToggleTrackMute = { trackNumber1 -> svc?.toggleTrackMute(trackNumber1) },
                onSelectAuxTrack = { trackId0 -> svc?.selectAuxTrack(trackId0) },
                onAskOptions = { row -> svc?.withEngine { askOptions(row) } },
                onPick = { row, value -> svc?.pickOption(row, value) },
                onOpenDevices = {
                    app.showGuide = false
                    app.activeOverlayTab = ControlCenterTab.DEVICES
                    if (!connection.bridgeStopped) {
                        svc?.refreshUsbDevices()
                        if (hasBtPermissions &&
                            config.fm1TransportPreference != Fm1TransportPreference.USB &&
                            !connection.usbFm1Connected &&
                            connection.bleState == BleConnectionState.DISCONNECTED
                        ) {
                            svc?.startBleScan()
                        }
                    }
                },
                onOpenSettings = {
                    app.showGuide = false
                    svc?.stopBleScan()
                    app.activeOverlayTab = ControlCenterTab.SETTINGS
                },
                onOpenGuide = {
                    svc?.stopBleScan()
                    app.activeOverlayTab = null
                    app.showGuide = true
                },
            )

            dashboard.menu?.let { menu ->
                BackHandler(enabled = !app.showGuide && app.activeOverlayTab == null) { svc?.withEngine { menuBack() } }
                MenuScreen(
                    menu = menu,
                    state = dashboard,
                    onTap = { row -> svc?.withEngine { menuTap(row) } },
                    onTurn = { row, delta -> svc?.withEngine { menuTurn(row, delta) } },
                    onAskOptions = { row -> svc?.withEngine { askOptions(row) } },
                    onPick = { row, value -> svc?.pickOption(row, value) },
                    onBack = { svc?.withEngine { menuBack() } },
                    onClose = { svc?.withEngine { menuClose() } },
                    onConfirm = { svc?.withEngine { menuConfirm() } },
                )
            }

            val openTab = app.activeOverlayTab
            if (openTab != null) {
                ConnectionSettingsOverlay(
                    dashboard = dashboard,
                    connection = connection,
                    config = config,
                    hasBluetoothPermissions = hasBtPermissions,
                    initialTab = openTab,
                    onRequestPermissions = onRequestPermissions,
                    onSetFm1TransportPreference = { pref ->
                        svc?.setFm1TransportPreference(pref)
                    },
                    onStartBleScan = { svc?.startBleScan() },
                    onStopBleScan = { svc?.stopBleScan() },
                    onConnectBle = { addr, name -> svc?.connectBle(addr, name) },
                    onDisconnectBle = { svc?.disconnectBle() },
                    onRefreshUsb = { svc?.refreshUsbDevices() },
                    onSelectUsbApc = { id -> svc?.selectUsbApc(id) },
                    onConnectUsbFm1 = { id -> svc?.connectUsbFm1(id) },
                    onDisconnectUsbFm1 = { svc?.disconnectUsbFm1() },
                    onUpdateConfig = { transform -> svc?.updateConfig(transform) },
                    onResync = { svc?.requestResync() },
                    onRefreshApcLeds = { svc?.refreshApcLeds() },
                    onStartBackgroundService = onStartBridge,
                    onStopBackgroundService = onStopBridge,
                    onOpenGuide = {
                        svc?.stopBleScan()
                        app.activeOverlayTab = null
                        app.showGuide = true
                    },
                    onDismiss = {
                        svc?.stopBleScan()
                        app.activeOverlayTab = null
                    },
                )
            }

            if (app.showGuide) {
                LoomGuideOverlay(
                    themeIx = dashboard.themeIx,
                    initialTabIndex = app.lastGuideTabIndex,
                    initialActionIndex = app.lastGuideActionIndex,
                    onSelectionChanged = { tabIdx, actionIdx ->
                        app.lastGuideTabIndex = tabIdx
                        app.lastGuideActionIndex = actionIdx
                    },
                    onDismiss = { app.showGuide = false },
                )
            }

            if (app.showSplash) {
                LoomSplashScreen(
                    onFinished = { app.showSplash = false },
                )
            }
        }
    }
}
