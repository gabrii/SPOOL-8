package com.example.loom8control.midi

import com.example.loom8control.engine.EngineLoop
import com.example.loom8control.engine.LoopTask
import com.example.loom8control.ui.MidiAccess
import com.example.loom8control.web.bytesOf
import com.example.loom8control.web.errorName
import com.example.loom8control.web.errorText
import com.example.loom8control.web.logWarning
import com.example.loom8control.web.toJs
import kotlin.js.Promise

/**
 * The browser's Web MIDI: the devices with a cable, for [UsbMidiBridge]. The person has to allow it once; after that the browser
 * remembers it for the site.
 */
internal class WebMidiSystem(private val loop: EngineLoop, private val onAccess: (MidiAccess) -> Unit) : MidiSystem {
    private var access: JsMidiAccess? = null
    private var isAsking = false
    private var listener: MidiSystem.Listener? = null

    private var found: Map<Int, WebMidiDevice> = emptyMap()
    private val ids = HashMap<String, Int>()

    // A device's ports come one after another, and each that is opened is a change too: looked at once, when they have come
    private val rescan = LoopTask { tellChanges() }

    /** Looks what the browser says now, and links at once where it was allowed before. */
    fun begin() {
        if (!hasWebMidi()) return onAccess(MidiAccess.MISSING)
        onAccess(MidiAccess.TO_ASK)
        askPermissionState().then { state ->
            loop.post {
                when (state.toString()) {
                    "granted" -> ask()
                    "denied" -> onAccess(MidiAccess.REFUSED)
                }
            }
            null
        }.catch { null } // (one that can't tell is asked when the person says so)
    }

    /** Asks the person, where the browser wants that: from a click. */
    fun ask() {
        if (access != null || isAsking || !hasWebMidi()) return
        isAsking = true
        requestAccess().then { given ->
            loop.post {
                isAsking = false
                access = given
                onChange(given) {
                    loop.post {
                        loop.cancel(rescan)
                        loop.postDelayed(rescan, 60L)
                    }
                }
                onAccess(MidiAccess.ALLOWED)
                tellChanges()
            }
            null
        }.catch { error ->
            loop.post {
                isAsking = false
                logWarning("Web MIDI: ${errorText(error)}")
                onAccess(if (errorName(error) == "NotSupportedError") MidiAccess.MISSING else MidiAccess.REFUSED)
            }
            null
        }
    }

    override fun start(listener: MidiSystem.Listener) {
        this.listener = listener
    }

    override fun stop() {
        listener = null
        loop.cancel(rescan)
        found = emptyMap()
    }

    override fun devices(): List<MidiDeviceDesc> {
        found = scan()
        return found.map { (id, device) -> device.describe(id) }
    }

    private fun tellChanges() {
        val listener = listener ?: return
        val before = found.mapValues { (id, device) -> device.describe(id) }
        found = scan()
        val now = found.mapValues { (id, device) -> device.describe(id) }
        // (one whose ports changed is another device: it's opened again)
        for ((id, old) in before) if (now[id] != old) listener.onDeviceRemoved(id)
        for ((id, new) in now) if (before[id] != new) listener.onDeviceAdded(new)
    }

    private fun scan(): Map<Int, WebMidiDevice> {
        val access = access ?: return emptyMap()
        val ports = portsOf(access, true).map { it.told(true) } + portsOf(access, false).map { it.told(false) }
        return WebMidiDevice.of(ports).associateBy { ids.getOrPut(it.key) { ids.size + 1 } }
    }

    private fun JsMidiPort.told(isOutput: Boolean) = WebMidiPort(id, name.orEmpty(), manufacturer.orEmpty(), isOutput)

    /** Opens every port at once: on Windows one that another program has can't be, and the device then isn't either. */
    override fun open(deviceId: Int, onOpened: (MidiConnection?) -> Unit) {
        val access = access
        val device = found[deviceId]
        if (access == null || device == null) return loop.post { onOpened(null) }
        val outputs = device.outputs.mapNotNull { portOf(access, true, it.id) }
        val inputs = device.inputs.mapNotNull { portOf(access, false, it.id) }
        openAll((outputs + inputs).toJsArray()).then {
            loop.post { onOpened(Connection(outputs, inputs)) }
            null
        }.catch { error ->
            logWarning("Web MIDI: ${device.name}: ${errorText(error)}")
            (outputs + inputs).forEach(::closePort)
            loop.post { onOpened(null) }
            null
        }
    }

    private inner class Connection(private val outputs: List<JsMidiPort>, private val inputs: List<JsMidiPort>) : MidiConnection {
        private var isClosed = false

        override fun openSender(portNumber: Int): MidiSender? {
            val port = inputs.getOrNull(portNumber) ?: return null
            // (whole messages only: the browser refuses pieces)
            return MidiSender { bytes ->
                if (bytes.isNotEmpty() && !isClosed && !trySend(port, bytes.toJs())) logWarning("Web MIDI: not sent, ${bytes.size} bytes")
            }
        }

        override fun openReceiver(portNumber: Int, onBytes: (ByteArray) -> Unit): Boolean {
            val port = outputs.getOrNull(portNumber) ?: return false
            hear(port) { data ->
                val bytes = bytesOf(data)
                loop.post { if (!isClosed) onBytes(bytes) }
            }
            return true
        }

        override fun close() {
            isClosed = true
            (outputs + inputs).forEach(::closePort)
        }
    }
}

private external interface JsMidiAccess : JsAny

private external interface JsMidiPort : JsAny {
    val id: String
    val name: String?
    val manufacturer: String?
}

private fun hasWebMidi(): Boolean = js("typeof navigator.requestMIDIAccess === 'function'")

private fun askPermissionState(): Promise<JsString> =
    js("navigator.permissions.query({ name: 'midi', sysex: true }).then(p => p.state)")

private fun requestAccess(): Promise<JsMidiAccess> = js("navigator.requestMIDIAccess({ sysex: true })")

private fun onChange(access: JsMidiAccess, changed: () -> Unit): Unit = js("{ access.onstatechange = () => changed() }")

private fun listPorts(access: JsMidiAccess, isOutput: Boolean): JsArray<JsMidiPort> =
    js("Array.from((isOutput ? access.inputs : access.outputs).values()).filter(p => p.state === 'connected')")

private fun portsOf(access: JsMidiAccess, isOutput: Boolean): List<JsMidiPort> = listPorts(access, isOutput).toList()

private fun portOf(access: JsMidiAccess, isOutput: Boolean, id: String): JsMidiPort? =
    js("(isOutput ? access.inputs : access.outputs).get(id) || null")

private fun openAll(ports: JsArray<JsMidiPort>): Promise<JsAny?> = js("Promise.all(ports.map(p => p.open()))")

private fun closePort(port: JsMidiPort): Unit = js("{ port.onmidimessage = null; port.close().catch(() => {}) }")

private fun hear(port: JsMidiPort, onData: (JsAny) -> Unit): Unit = js("{ port.onmidimessage = e => onData(e.data) }")

private fun trySend(port: JsMidiPort, bytes: JsAny): Boolean =
    js("{ try { port.send(bytes); return true } catch (e) { return false } }")
