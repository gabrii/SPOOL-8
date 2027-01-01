package com.example.loom8control.session

import com.example.loom8control.engine.ActiveFm1Transport
import com.example.loom8control.engine.ApcUi
import com.example.loom8control.engine.BleConnectionState
import com.example.loom8control.engine.ConnectionState
import com.example.loom8control.engine.DiscoveredBleDevice
import com.example.loom8control.engine.EngineLoop
import com.example.loom8control.engine.Fm1TransportPreference
import com.example.loom8control.engine.LoomConfig
import com.example.loom8control.engine.LoomConfigStore
import com.example.loom8control.engine.LoomControlEngine
import com.example.loom8control.engine.LoomDashboardState
import com.example.loom8control.engine.LoopTask
import com.example.loom8control.engine.MidiTransportSink
import com.example.loom8control.engine.UsbMidiDeviceSummary
import com.example.loom8control.midi.BleMidiLink
import com.example.loom8control.midi.MidiSystem
import com.example.loom8control.midi.UsbMidiBridge
import com.example.loom8control.mirror.MirrorPicture
import com.example.loom8control.mirror.MirrorStatus
import com.example.loom8control.protocol.LcpConstants
import kotlin.concurrent.Volatile
import kotlin.random.Random
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

/**
 * The bridge between the APC Key 25 MK2 (USB MIDI) and the FM-1 (USB MIDI or BLE MIDI): the engine, both links, which of them
 * the FM-1 is on, the settings, and what the screens show. The same on every platform; what keeps it running is the [Host]'s.
 */
class LoomSession(
    private val loop: EngineLoop,
    private val configStore: LoomConfigStore,
    usb: MidiSystem,
    ble: (BleMidiLink.Listener) -> BleMidiLink,
    private val host: Host,
    initialReqId: Int = Random.nextInt(0, 127),
) {
    /** What the platform does around the bridge. Called from any thread. */
    interface Host {
        /** The bridge is in use: keep it alive with the screen off, where the platform can. */
        fun keepRunning()

        /** A device came or went: is any of them linked? */
        fun onLinksChanged(anyLinked: Boolean)

        fun onDashboardChanged(dashboard: LoomDashboardState)
    }

    @Volatile
    private var bridgeStopped = false

    @Volatile
    private var uiVisible = false

    /** The Devices screen is open, and Bluetooth allowed: see [updateSearch]. Of the loop only, as the four below. */
    private var isDevicesOpen = false
    private var isSearching = false

    /** The person stopped the search, until the Devices screen is opened again. */
    private var isSearchDeclined = false

    /** The last try to search couldn't start, and said why. */
    private var isSearchRefused = false

    /** The person picked an FM-1, and it's being linked. */
    private var isLinkingPicked = false

    private val _config = MutableStateFlow(configStore.load())
    val config: StateFlow<LoomConfig> = _config.asStateFlow()

    private val _dashboardState = MutableStateFlow(LoomDashboardState())
    val dashboardState: StateFlow<LoomDashboardState> = _dashboardState.asStateFlow()

    /** The APC's picture, told only while a screen shows it: see [setApcShown]. */
    private val _apcState = MutableStateFlow(ApcUi())
    val apcState: StateFlow<ApcUi> = _apcState.asStateFlow()
    private var isApcShown = false

    private val _connectionState = MutableStateFlow(ConnectionState())
    val connectionState: StateFlow<ConnectionState> = _connectionState.asStateFlow()

    /** The bridge is stopped, and what the engine has to say at the end is still going out. Of the loop only. */
    private var sayingGoodbye = false

    /** Nothing goes to the devices of a stopped bridge but its goodbye. */
    private val isSilent: Boolean get() = bridgeStopped && !sayingGoodbye

    private val transportSink: MidiTransportSink = object : MidiTransportSink {
        override fun sendToApcControl(message: ByteArray) {
            if (isSilent) return
            usbBridge.sendToApcControl(message)
        }

        override fun sendToApcControlBatch(messages: ByteArray) {
            if (isSilent) return
            usbBridge.sendToApcControl(messages)
        }

        override fun sendToFm1(message: ByteArray) {
            if (isSilent) return
            if (usbBridge.isUsbFm1Connected()) {
                usbBridge.sendToUsbFm1(message)
            } else if (bleClient.isConnectedAndReady()) {
                bleClient.sendMidi(message)
            }
        }

        override fun isFm1TransportReady(): Boolean =
            !isSilent && (usbBridge.isUsbFm1Connected() || bleClient.isConnectedAndReady())
    }

    private val engine: LoomControlEngine = LoomControlEngine(
        sink = transportSink,
        initialConfig = _config.value,
        initialReqId = initialReqId,
    )

    /** The FM-1's screen, told only while the app shows it: see [setMirrorShown]. */
    val mirrorPicture: StateFlow<MirrorPicture> get() = engine.mirror.picture
    val mirrorStatus: StateFlow<MirrorStatus> get() = engine.mirror.status
    private var isMirrorShown = false

    private val tick: LoopTask = LoopTask { onTick() }

    private fun onTick() {
        if (bridgeStopped) return
        engine.tick(loop.nowMs())
        publishIfDirty()
        loop.postDelayed(tick, if (uiVisible || engine.isActivelyAnimating()) 16L else 50L)
    }

    private val bleListener: BleMidiLink.Listener = object : BleMidiLink.Listener {
        override fun onBleStateChanged(
            state: BleConnectionState,
            deviceName: String?,
            deviceAddress: String?,
            mtuPayload: Int,
            error: String?,
        ) {
            val wasReady = _connectionState.value.bleState == BleConnectionState.CONNECTED
            _connectionState.update {
                it.copy(
                    bleState = state,
                    bleDeviceName = deviceName,
                    bleDeviceAddress = deviceAddress,
                    bleMtuPayload = mtuPayload,
                    activeFm1Transport = computeActiveFm1Transport(
                        usbConnected = usbBridge.isUsbFm1Connected(),
                        bleConnected = state == BleConnectionState.CONNECTED,
                    ),
                    lastTransportError = error,
                )
            }
            if (state != BleConnectionState.CONNECTING) isLinkingPicked = false
            updateSearch()
            if (bridgeStopped) return

            val nowMs = loop.nowMs()
            if (state == BleConnectionState.CONNECTED) {
                if (deviceAddress != null) {
                    persistLastBleDevice(deviceAddress, deviceName)
                }
                // If USB FM-1 is not active, bind the LCP session to BLE
                if (!usbBridge.isUsbFm1Connected()) {
                    engine.onFm1TransportConnected(nowMs)
                    publishDashboardImmediately()
                }
                linksChanged()
            } else if (wasReady && !usbBridge.isUsbFm1Connected()) {
                val reason = error ?: "FM-1 Bluetooth disconnected"
                engine.onFm1TransportDisconnected(reason)
                publishDashboardImmediately()
                linksChanged()
            }
            host.onDashboardChanged(_dashboardState.value)
        }

        override fun onBleDevicesUpdated(devices: List<DiscoveredBleDevice>, scanning: Boolean) {
            val isAllowedNow = scanning && isSearchRefused
            if (isAllowedNow) isSearchRefused = false
            _connectionState.update {
                it.copy(
                    discoveredBleDevices = devices,
                    bleScanning = scanning,
                    lastTransportError = if (isAllowedNow) null else it.lastTransportError,
                )
            }
        }

        override fun onBleMidiMessageReceived(message: ByteArray) {
            if (bridgeStopped || usbBridge.isUsbFm1Connected()) return
            engine.onFm1MidiMessage(message, loop.nowMs())
            publishIfDirty()
        }
    }

    private val usbListener: UsbMidiBridge.Listener = object : UsbMidiBridge.Listener {
        override fun onApcControlReceived(message: ByteArray) {
            if (bridgeStopped) return
            engine.onApcControlMessage(message, loop.nowMs())
            publishIfDirty()
        }

        override fun onApcKeysReceived(message: ByteArray) {
            if (bridgeStopped) return
            engine.onApcKeysMessage(message, loop.nowMs())
            publishIfDirty()
        }

        override fun onApcConnectionChanged(
            connected: Boolean,
            deviceId: Int?,
            deviceName: String?,
            controlPortLabel: String?,
            keysPortLabel: String?,
        ) {
            _connectionState.update {
                it.copy(
                    apcConnected = connected,
                    apcDeviceId = deviceId,
                    apcDeviceName = deviceName,
                    apcControlPortLabel = controlPortLabel,
                    apcKeysPortLabel = keysPortLabel,
                )
            }
            if (!bridgeStopped) {
                if (connected) {
                    host.keepRunning()
                    engine.onApcConnected(loop.nowMs())
                } else {
                    engine.onApcDisconnected()
                }
                publishDashboardImmediately()
                linksChanged()
                host.onDashboardChanged(_dashboardState.value)
            }
        }

        override fun onUsbFm1Received(message: ByteArray) {
            if (bridgeStopped) return
            engine.onFm1MidiMessage(message, loop.nowMs())
            publishIfDirty()
        }

        override fun onUsbFm1ConnectionChanged(
            connected: Boolean,
            deviceId: Int?,
            deviceName: String?,
            error: String?,
        ) {
            if (connected && !bridgeStopped && bleClient.isConnectedAndReady()) {
                // Send BYE over BLE before switching FM-1 over to USB so FM-1 drops TO_BLE_HOST cleanly
                bleClient.sendMidi(buildByeSysex())
                bleClient.disconnect(clearTarget = false)
            }

            _connectionState.update {
                it.copy(
                    usbFm1Connected = connected,
                    usbFm1DeviceId = deviceId,
                    usbFm1DeviceName = deviceName,
                    activeFm1Transport = computeActiveFm1Transport(
                        usbConnected = connected,
                        bleConnected = bleClient.isConnectedAndReady(),
                    ),
                    lastTransportError = error ?: if (connected) null else it.lastTransportError,
                )
            }
            updateSearch()
            if (bridgeStopped) return

            val nowMs = loop.nowMs()
            if (connected) {
                host.keepRunning()
                engine.onFm1TransportConnected(nowMs)
            } else if (!bleClient.isConnectedAndReady()) {
                engine.onFm1TransportDisconnected("FM-1 USB disconnected")
                // In Auto mode, gracefully fall back to remembered BLE FM-1 if configured
                val cfg = _config.value
                if (cfg.fm1TransportPreference == Fm1TransportPreference.AUTO &&
                    cfg.autoReconnectBle &&
                    !cfg.lastBleAddress.isNullOrBlank()
                ) {
                    bleClient.connect(
                        address = cfg.lastBleAddress,
                        displayName = cfg.lastBleName ?: "FM-1",
                        isAutoReconnect = true,
                    )
                }
            }
            publishDashboardImmediately()
            linksChanged()
            host.onDashboardChanged(_dashboardState.value)
        }

        override fun onUsbDevicesListChanged(devices: List<UsbMidiDeviceSummary>) {
            _connectionState.update { it.copy(usbMidiDevices = devices) }
        }
    }

    private val bleClient: BleMidiLink = ble(bleListener)
    private val usbBridge: UsbMidiBridge = UsbMidiBridge(usb, usbListener)

    /** Opens the links there are and goes on from there. Once, when the platform is ready. */
    fun start() {
        _dashboardState.value = engine.buildUiState()
        loop.post { startBridgeInternal(_config.value) }
    }

    fun isBridgeStopped(): Boolean = bridgeStopped

    fun hasAnyUsbMidiConnected(): Boolean = usbBridge.hasAnyUsbMidiConnected()

    /** The FM-1's screen on this one, or not any more. */
    fun setMirrorShown(shown: Boolean) {
        loop.post {
            isMirrorShown = shown
            engine.isFm1ScreenShown = shown
            engine.mirror.show(shown && uiVisible)
            _dashboardState.value = engine.buildUiState()
        }
    }

    fun setUiVisible(visible: Boolean) {
        loop.post {
            uiVisible = visible
            engine.mirror.show(isMirrorShown && visible)
            updateSearch()
            if (visible) {
                _dashboardState.value = engine.buildUiState()
            }
        }
    }

    /** The [Host] says whether the bridge goes on with the screen off, and why not when it tried and couldn't. */
    fun setRunningInBackground(running: Boolean, error: String? = null) {
        _connectionState.update {
            it.copy(
                serviceRunningInBackground = running,
                lastTransportError = error ?: it.lastTransportError,
            )
        }
    }

    fun startOrRestartBridge() {
        bridgeStopped = false
        _connectionState.update {
            it.copy(
                bridgeStopped = false,
                lastTransportError = null,
            )
        }
        host.keepRunning()
        loop.post {
            startBridgeInternal(_config.value)
        }
    }

    /** The Devices screen is open (and Bluetooth allowed), or not any more. */
    fun setDevicesOpen(open: Boolean) {
        loop.post {
            isDevicesOpen = open
            isSearchDeclined = false
            updateSearch()
            if (!open) stopScan()
        }
    }

    /**
     * While the Devices screen is open and the FM-1 has no link, Bluetooth is searched for it all the time, however it came to
     * that: the screen just opened, the permission just given, the cable out, or back from another app.
     */
    private fun updateSearch() {
        val connection = _connectionState.value
        val should = bleClient.findsByItself && isDevicesOpen && uiVisible && !bridgeStopped && !isSearchDeclined && !isLinkingPicked &&
            _config.value.fm1TransportPreference != Fm1TransportPreference.USB &&
            !usbBridge.isUsbFm1Connected() && connection.bleState != BleConnectionState.CONNECTED
        if (should == isSearching) return
        isSearching = should
        if (should) {
            loop.cancel(endScan)
            // (the remembered FM-1 links sooner without a scan beside it)
            loop.postDelayed(search, if (connection.bleState == BleConnectionState.CONNECTING) SEARCH_WAIT_MS else 0L)
        } else {
            stopScan()
        }
    }

    /** Goes on until [updateSearch] ends it: a scan that couldn't start, with Bluetooth off, is tried again. */
    private val search: LoopTask = LoopTask { onSearch() }

    private fun onSearch() {
        if (!_connectionState.value.bleScanning) {
            bleClient.startScan()
            isSearchRefused = !_connectionState.value.bleScanning
        }
        loop.postDelayed(search, SEARCH_AGAIN_MS)
    }

    private val endScan = LoopTask { bleClient.stopScan() }

    private fun stopScan() {
        loop.cancel(search)
        loop.cancel(endScan)
        bleClient.stopScan()
    }

    /** By hand: what was found is forgotten first. */
    fun startBleScan() {
        if (bridgeStopped) startOrRestartBridge()
        loop.post {
            isSearchDeclined = false
            updateSearch()
            bleClient.startScan()
            // (beside a cable, say, nothing else would end it)
            loop.cancel(endScan)
            if (!isSearching) loop.postDelayed(endScan, SCAN_MS)
        }
    }

    fun stopBleScan() {
        loop.post {
            isSearchDeclined = true
            updateSearch()
            stopScan()
        }
    }

    fun connectBle(address: String, name: String) {
        if (bridgeStopped) startOrRestartBridge()
        host.keepRunning()
        loop.post {
            // If currently on USB FM-1, send BYE first so FM-1 clears TO_USB cleanly
            if (usbBridge.isUsbFm1Connected()) {
                engine.sendByeIfReady()
                usbBridge.setAutoConnectFm1(false)
                usbBridge.disconnectUsbFm1()
            }
            isLinkingPicked = true
            updateSearch()
            bleClient.setAutoReconnect(_config.value.autoReconnectBle)
            bleClient.connect(address, name, isAutoReconnect = false)
        }
    }

    fun disconnectBle() {
        loop.post {
            if (bleClient.isConnectedAndReady()) {
                engine.sendByeIfReady()
                engine.onFm1TransportDisconnected("FM-1 Bluetooth disconnected")
            }
            bleClient.disconnect(clearTarget = false)
            publishDashboardImmediately()
        }
    }

    fun connectUsbFm1(deviceId: Int) {
        if (bridgeStopped) startOrRestartBridge()
        host.keepRunning()
        loop.post {
            if (bleClient.isConnectedAndReady()) {
                engine.sendByeIfReady()
                bleClient.disconnect(clearTarget = false)
            }
            usbBridge.connectUsbFm1ById(deviceId)
        }
    }

    fun disconnectUsbFm1() {
        loop.post {
            if (usbBridge.isUsbFm1Connected()) {
                engine.sendByeIfReady()
            }
            usbBridge.disconnectUsbFm1()
        }
    }

    /** A touch on the app's screen, done on the engine's own thread and shown at once. */
    fun withEngine(action: LoomControlEngine.() -> Unit) {
        if (bridgeStopped) return
        loop.post {
            engine.action()
            publishDashboardImmediately()
        }
    }

    fun selectTrack(trackNumber1: Int) = withEngine { selectTrack(trackNumber1, loop.nowMs()) }

    fun pickOption(row: Int, value: Int) = withEngine { pickOption(row, value, loop.nowMs()) }

    fun openPage(index: Int) = withEngine { openPage(index, loop.nowMs()) }

    fun turnPage(by: Int) = withEngine { turnPage(by, loop.nowMs()) }

    fun toggleTrackMute(trackNumber1: Int) = withEngine { toggleTrackMute(trackNumber1, loop.nowMs()) }

    fun selectAuxTrack(trackId0: Int) = withEngine { selectAuxTrack(trackId0, loop.nowMs()) }

    fun toggleTrackSolo(trackNumber1: Int) = withEngine { toggleTrackSolo(trackNumber1, loop.nowMs()) }

    fun turnKnob(knob: Int, clicks: Int) = withEngine { turnKnob(knob, clicks, loop.nowMs()) }

    fun pressApc(note: Int, down: Boolean) = withEngine { pressApc(note, down, loop.nowMs()) }

    fun tapApcWithShift(note: Int) = withEngine { tapApcWithShift(note, loop.nowMs()) }

    fun tapSustain() = withEngine { tapSustain(loop.nowMs()) }

    /** A screen large enough for the APC's picture shows it, or not any more. */
    fun setApcShown(shown: Boolean) {
        loop.post {
            isApcShown = shown
            if (shown) _apcState.value = engine.buildApcUi()
        }
    }

    fun setFm1TransportPreference(pref: Fm1TransportPreference) {
        if (bridgeStopped) startOrRestartBridge()
        loop.post {
            val prev = _config.value.fm1TransportPreference
            val updated = _config.value.copy(fm1TransportPreference = pref)
            _config.value = updated
            configStore.save(updated)

            when (pref) {
                Fm1TransportPreference.USB -> {
                    if (bleClient.isConnectedAndReady()) {
                        engine.sendByeIfReady()
                    }
                    bleClient.setAutoReconnect(false)
                    bleClient.disconnect(clearTarget = false)
                    usbBridge.setAutoConnectFm1(true)
                    if (!usbBridge.isUsbFm1Connected()) {
                        usbBridge.refreshDevices()
                        if (!usbBridge.isUsbFm1Connected()) {
                            usbBridge.connectFirstDetectedUsbFm1()
                        }
                    }
                }
                Fm1TransportPreference.BLUETOOTH -> {
                    if (usbBridge.isUsbFm1Connected()) {
                        engine.sendByeIfReady()
                    }
                    usbBridge.setAutoConnectFm1(false)
                    usbBridge.disconnectUsbFm1()
                    bleClient.setAutoReconnect(updated.autoReconnectBle)
                    if (!bleClient.isConnectedAndReady() && !updated.lastBleAddress.isNullOrBlank()) {
                        bleClient.connect(
                            address = updated.lastBleAddress,
                            displayName = updated.lastBleName ?: "FM-1",
                            isAutoReconnect = true,
                        )
                    }
                }
                Fm1TransportPreference.AUTO -> {
                    bleClient.setAutoReconnect(updated.autoReconnectBle)
                    usbBridge.setAutoConnectFm1(true)
                    if (prev != Fm1TransportPreference.AUTO && !usbBridge.isUsbFm1Connected()) {
                        usbBridge.refreshDevices()
                    }
                    if (!usbBridge.isUsbFm1Connected() &&
                        !bleClient.isConnectedAndReady() &&
                        updated.autoReconnectBle &&
                        !updated.lastBleAddress.isNullOrBlank()
                    ) {
                        bleClient.connect(
                            address = updated.lastBleAddress,
                            displayName = updated.lastBleName ?: "FM-1",
                            isAutoReconnect = true,
                        )
                    }
                }
            }
            updateSearch()
            publishDashboardImmediately()
        }
    }

    fun selectUsbApc(deviceId: Int) {
        if (bridgeStopped) startOrRestartBridge()
        loop.post { usbBridge.selectApcDeviceById(deviceId) }
    }

    fun refreshUsbDevices() {
        if (bridgeStopped) startOrRestartBridge()
        loop.post { usbBridge.refreshDevices() }
    }

    fun updateConfig(transform: (LoomConfig) -> LoomConfig) {
        loop.post {
            val prev = _config.value
            val updated = transform(prev)
            _config.value = updated
            configStore.save(updated)
            bleClient.setAutoReconnect(shouldAutoReconnectBle(updated))
            usbBridge.setSwapApcPorts(updated.swapApcPorts)
            usbBridge.setAutoConnectFm1(shouldAutoConnectUsbFm1(updated))
            engine.updateConfig(updated, loop.nowMs())
            publishDashboardImmediately()
        }
    }

    fun requestResync() {
        if (bridgeStopped) startOrRestartBridge()
        loop.post {
            engine.requestResync(loop.nowMs())
            publishDashboardImmediately()
        }
    }

    fun refreshApcLeds() {
        if (bridgeStopped) startOrRestartBridge()
        loop.post {
            engine.refreshApcLeds(loop.nowMs())
        }
    }

    /** Lets go of both links until [startOrRestartBridge]. */
    fun stopBridge() {
        bridgeStopped = true
        loop.cancel(tick)
        loop.post {
            updateSearch()
            stopScan()
            sayGoodbye()
            bleClient.setAutoReconnect(false)
            bleClient.disconnect(clearTarget = false)
            usbBridge.pause()
            engine.onFm1TransportDisconnected("Bridge stopped — open Devices to start")
            publishDashboardImmediately()
        }
        _connectionState.update {
            it.copy(
                serviceRunningInBackground = false,
                bridgeStopped = true,
                activeFm1Transport = ActiveFm1Transport.NONE,
                usbFm1Connected = false,
                usbFm1DeviceId = null,
                usbFm1DeviceName = null,
                apcConnected = false,
                apcDeviceId = null,
                apcDeviceName = null,
                apcControlPortLabel = null,
                apcKeysPortLabel = null,
                bleScanning = false,
            )
        }
    }

    /** The end: says goodbye to the FM-1, darkens the APC and closes everything, then calls [onDone] on the loop. */
    fun destroy(onDone: () -> Unit = {}) {
        bridgeStopped = true
        loop.cancel(tick)
        loop.post {
            try {
                updateSearch()
                sayGoodbye()
                bleClient.destroy()
                usbBridge.destroy()
            } finally {
                onDone()
            }
        }
        _connectionState.update { it.copy(serviceRunningInBackground = false, bridgeStopped = true) }
    }

    /** Lets go of the held keys, tells the FM-1, darkens the APC: before the links close. */
    private fun sayGoodbye() {
        sayingGoodbye = true
        try {
            engine.shutdownCleanly()
        } finally {
            sayingGoodbye = false
        }
    }

    private fun startBridgeInternal(cfg: LoomConfig) {
        if (bridgeStopped) return
        val allowUsbFm1 = shouldAutoConnectUsbFm1(cfg)
        bleClient.setAutoReconnect(shouldAutoReconnectBle(cfg))
        usbBridge.start(swapPorts = cfg.swapApcPorts, autoConnectFm1 = allowUsbFm1)

        // Start BLE reconnect if allowed and no USB FM-1 was immediately detected
        if (shouldAutoReconnectBle(cfg) && !usbBridge.hasDetectedUsbFm1() && !usbBridge.isUsbFm1Connected()) {
            val lastAddr = cfg.lastBleAddress
            if (!lastAddr.isNullOrBlank()) {
                bleClient.connect(
                    address = lastAddr,
                    displayName = cfg.lastBleName ?: "FM-1",
                    isAutoReconnect = true,
                )
            }
        }

        if (!transportSink.isFm1TransportReady()) {
            engine.onFm1TransportDisconnected("Tap link dot to connect FM-1")
            publishDashboardImmediately()
        }

        updateSearch()
        loop.cancel(tick)
        loop.postDelayed(tick, 0L)
        host.onDashboardChanged(_dashboardState.value)
    }

    private fun shouldAutoConnectUsbFm1(cfg: LoomConfig): Boolean =
        cfg.fm1TransportPreference != Fm1TransportPreference.BLUETOOTH

    private fun shouldAutoReconnectBle(cfg: LoomConfig): Boolean =
        cfg.autoReconnectBle && cfg.fm1TransportPreference != Fm1TransportPreference.USB

    private fun computeActiveFm1Transport(
        usbConnected: Boolean,
        bleConnected: Boolean,
    ): ActiveFm1Transport = when {
        usbConnected -> ActiveFm1Transport.USB
        bleConnected -> ActiveFm1Transport.BLUETOOTH
        else -> ActiveFm1Transport.NONE
    }

    private fun buildByeSysex(): ByteArray = byteArrayOf(
        LcpConstants.SYSEX_START.toByte(),
        LcpConstants.H0.toByte(),
        LcpConstants.H1.toByte(),
        LcpConstants.H2.toByte(),
        LcpConstants.VER.toByte(),
        LcpConstants.CMD_BYE.toByte(),
        0x01,
        LcpConstants.SYSEX_END.toByte(),
    )

    private fun publishDashboardImmediately() {
        engine.consumeUiDirty()
        engine.consumeApcDirty()
        val snap = engine.buildUiState()
        _dashboardState.value = snap
        if (isApcShown) _apcState.value = engine.buildApcUi()
        host.onDashboardChanged(snap)
    }

    private fun persistLastBleDevice(address: String, name: String?) {
        val current = _config.value
        if (current.lastBleAddress == address && current.lastBleName == name) return
        val updated = current.copy(lastBleAddress = address, lastBleName = name)
        _config.value = updated
        configStore.save(updated)
    }

    private fun publishIfDirty() {
        val isApcDirty = engine.consumeApcDirty()
        val isUiDirty = engine.consumeUiDirty()
        // (what a pad stands for changes with the screen, not only with its light)
        if (isApcShown && (isApcDirty || isUiDirty)) _apcState.value = engine.buildApcUi()
        if (isUiDirty) {
            val snapshot = engine.buildUiState()
            _dashboardState.value = snapshot
            host.onDashboardChanged(snapshot)
        }
    }

    private fun linksChanged() {
        host.onLinksChanged(
            !bridgeStopped &&
                (bleClient.isConnectedAndReady() || usbBridge.isUsbFm1Connected() || usbBridge.isApcConnected()),
        )
    }

    private companion object {
        const val SCAN_MS = 12_000L
        const val SEARCH_WAIT_MS = 2_000L

        /** (Android refuses a sixth scan within 30 seconds) */
        const val SEARCH_AGAIN_MS = 6_500L
    }
}
