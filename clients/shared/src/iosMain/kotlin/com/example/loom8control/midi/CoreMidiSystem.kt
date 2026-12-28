@file:OptIn(ExperimentalForeignApi::class)

package com.example.loom8control.midi

import com.example.loom8control.engine.EngineLoop
import com.example.loom8control.engine.LoopTask
import kotlinx.cinterop.CPointer
import kotlinx.cinterop.ExperimentalForeignApi
import kotlinx.cinterop.IntVar
import kotlinx.cinterop.UIntVar
import kotlinx.cinterop.addressOf
import kotlinx.cinterop.alloc
import kotlinx.cinterop.allocArray
import kotlinx.cinterop.convert
import kotlinx.cinterop.memScoped
import kotlinx.cinterop.plus
import kotlinx.cinterop.pointed
import kotlinx.cinterop.ptr
import kotlinx.cinterop.readBytes
import kotlinx.cinterop.reinterpret
import kotlinx.cinterop.usePinned
import kotlinx.cinterop.value
import platform.CoreFoundation.CFStringRef
import platform.CoreFoundation.CFStringRefVar
import platform.CoreMIDI.*
import platform.Foundation.CFBridgingRelease
import platform.Foundation.CFBridgingRetain
import platform.Foundation.NSLog
import platform.Foundation.NSThread
import platform.darwin.ByteVar

/**
 * The iPhone's CoreMIDI: the devices with a cable, for [UsbMidiBridge]. The iPhone's own Bluetooth MIDI and network sessions are
 * devices there too; those aren't USB, and the FM-1's Bluetooth is [CoreBluetoothMidiClient]'s.
 *
 * @param withVirtual also shows ports other programs make up, as devices: a stand-in FM-1 for the simulator.
 */
internal class CoreMidiSystem(private val loop: EngineLoop, private val withVirtual: Boolean = false) : MidiSystem {
    private var client: MIDIClientRef = 0u
    private var listener: MidiSystem.Listener? = null

    /** The endpoints of a device: what it sends on and what it listens on, each in the order of the port numbers. */
    private class Found(val desc: MidiDeviceDesc, val sources: List<MIDIEndpointRef>, val destinations: List<MIDIEndpointRef>)

    private var found: Map<Int, Found> = emptyMap()

    // Plugging a device in is a row of notices (it, its entities, their ports): looked at once, when they have come
    private val rescan = LoopTask { tellChanges() }

    init {
        // CoreMIDI tells of devices that come and go on the run loop of the thread the client was made on: a queue has none
        check(NSThread.isMainThread) { "CoreMidiSystem is made on the main thread" }
        memScoped {
            val ref = alloc<UIntVar>()
            val status = withCFString("LOOM-8 Control") { name ->
                MIDIClientCreateWithBlock(name, ref.ptr) { notice ->
                    val id = notice?.pointed?.messageID
                    if (id == kMIDIMsgSetupChanged || id == kMIDIMsgObjectAdded || id == kMIDIMsgObjectRemoved || id == kMIDIMsgPropertyChanged) {
                        loop.post {
                            loop.cancel(rescan)
                            loop.postDelayed(rescan, 60L)
                        }
                    }
                }
            }
            if (status != 0) NSLog("CoreMIDI: no client ($status)")
            client = ref.value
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
        return found.values.map { it.desc }
    }

    private fun tellChanges() {
        val listener = listener ?: return
        val before = found
        val now = scan()
        found = now
        // (one whose ports changed is another device: it's opened again)
        for ((id, old) in before) if (now[id]?.desc != old.desc) listener.onDeviceRemoved(id)
        for ((id, new) in now) if (before[id]?.desc != new.desc) listener.onDeviceAdded(new.desc)
    }

    override fun open(deviceId: Int, onOpened: (MidiConnection?) -> Unit) {
        val device = found[deviceId]
        val connection = if (device != null && client != 0u) Connection(device) else null
        // (never from inside the call, as on Android)
        loop.post { onOpened(connection) }
    }

    private inner class Connection(private val device: Found) : MidiConnection {
        private val ports = ArrayList<MIDIPortRef>()

        override fun openSender(portNumber: Int): MidiSender? {
            val to = device.destinations.getOrNull(portNumber) ?: return null
            val port = memScoped {
                val ref = alloc<UIntVar>()
                val status = withCFString("LOOM-8 out") { MIDIOutputPortCreate(client, it, ref.ptr) }
                if (status == 0) ref.value else return null
            }
            ports.add(port)
            return MidiSender { bytes -> send(port, to, bytes) }
        }

        override fun openReceiver(portNumber: Int, onBytes: (ByteArray) -> Unit): Boolean {
            val from = device.sources.getOrNull(portNumber) ?: return false
            memScoped {
                val ref = alloc<UIntVar>()
                val created = withCFString("LOOM-8 in") { name ->
                    // (comes on CoreMIDI's own thread: copied there, heard on the loop)
                    MIDIInputPortCreateWithBlock(client, name, ref.ptr) { list, _ ->
                        val bytes = list?.let(::bytesOf)
                        if (bytes != null && bytes.isNotEmpty()) loop.post { onBytes(bytes) }
                    }
                }
                if (created != 0) return false
                ports.add(ref.value)
                return MIDIPortConnectSource(ref.value, from, null) == 0
            }
        }

        override fun close() {
            ports.forEach { MIDIPortDispose(it) }
            ports.clear()
        }
    }

    private fun send(port: MIDIPortRef, to: MIDIEndpointRef, bytes: ByteArray) {
        if (bytes.isEmpty()) return
        memScoped {
            val room = bytes.size + 64
            val list = allocArray<ByteVar>(room).reinterpret<MIDIPacketList>()
            val first = MIDIPacketListInit(list)
            val added = bytes.usePinned {
                MIDIPacketListAdd(list, room.convert(), first, 0u, bytes.size.convert(), it.addressOf(0).reinterpret())
            }
            val status = if (added == null) -1 else MIDISend(port, to, list)
            if (status != 0) NSLog("CoreMIDI: send failed ($status)")
        }
    }

    private fun bytesOf(list: CPointer<MIDIPacketList>): ByteArray {
        var out = ByteArray(0)
        var packet: CPointer<MIDIPacket>? = list.pointed.packet
        repeat(list.pointed.numPackets.toInt()) {
            val p = packet ?: return out
            out += p.pointed.data.readBytes(p.pointed.length.toInt())
            packet = MIDIPacketNext(p)
        }
        return out
    }

    private fun scan(): Map<Int, Found> {
        val all = LinkedHashMap<Int, Found>()
        for (i in 0 until MIDIGetNumberOfDevices().toInt()) {
            val device = MIDIGetDevice(i.convert())
            if (device == 0u || int(device, kMIDIPropertyOffline) == 1) continue
            val entities = (0 until MIDIDeviceGetNumberOfEntities(device).toInt()).map { MIDIDeviceGetEntity(device, it.convert()) }
            val sources = entities.flatMap { e -> (0 until MIDIEntityGetNumberOfSources(e).toInt()).map { MIDIEntityGetSource(e, it.convert()) } }
            val dests = entities.flatMap { e -> (0 until MIDIEntityGetNumberOfDestinations(e).toInt()).map { MIDIEntityGetDestination(e, it.convert()) } }
            if (sources.isEmpty() && dests.isEmpty()) continue
            val driver = string(device, kMIDIPropertyDriverOwner).orEmpty()
            val vidPid = USB_VENDOR_PRODUCT.let { key -> withCFString(key) { int(device, it) } }
            add(all, device, sources, dests, vidPid, isUsb = NOT_USB.none { driver.contains(it, ignoreCase = true) })
        }
        if (withVirtual) addVirtual(all)
        return all
    }

    /** Made-up ports have no device: those of one name are taken as one, their ports in the order they were made. */
    private fun addVirtual(all: MutableMap<Int, Found>) {
        val known = all.values.flatMap { it.sources + it.destinations }.toSet()
        fun byName(ports: List<MIDIEndpointRef>) = ports.filter { it !in known }.groupBy { string(it, kMIDIPropertyName) }
        val dests = byName((0 until MIDIGetNumberOfDestinations().toInt()).map { MIDIGetDestination(it.convert()) })
        val sources = byName((0 until MIDIGetNumberOfSources().toInt()).map { MIDIGetSource(it.convert()) })
        for ((name, from) in sources) add(all, from.first(), from, dests[name].orEmpty(), null, isUsb = true)
    }

    private fun add(
        all: MutableMap<Int, Found>,
        device: MIDIObjectRef,
        sources: List<MIDIEndpointRef>,
        dests: List<MIDIEndpointRef>,
        vidPid: Int?,
        isUsb: Boolean,
    ) {
        val id = device.toInt()
        val desc = MidiDeviceDesc(
            id = id,
            name = string(device, kMIDIPropertyName),
            product = string(device, kMIDIPropertyModel),
            manufacturer = string(device, kMIDIPropertyManufacturer),
            vendorId = vidPid?.let { it ushr 16 },
            productId = vidPid?.let { it and 0xFFFF },
            isUsb = isUsb,
            ports = dests.mapIndexed { n, e -> MidiPortDesc(n, isOutput = false, name = string(e, kMIDIPropertyName)) } +
                sources.mapIndexed { n, e -> MidiPortDesc(n, isOutput = true, name = string(e, kMIDIPropertyName)) },
        )
        all[id] = Found(desc, sources, dests)
    }

    private companion object {
        /** Drivers whose devices have no cable: Bluetooth MIDI, network sessions, a Mac's own bus. */
        val NOT_USB = listOf("Bluetooth", "RTP", "IAC")

        /** What CoreMIDI's USB driver calls the vendor's and the product's number (vendor in the upper half). */
        const val USB_VENDOR_PRODUCT = "USBVendorProduct"

        fun string(of: MIDIObjectRef, property: CFStringRef?): String? = memScoped {
            val out = alloc<CFStringRefVar>()
            if (MIDIObjectGetStringProperty(of, property, out.ptr) != 0) null else CFBridgingRelease(out.value) as? String
        }

        fun int(of: MIDIObjectRef, property: CFStringRef?): Int? = memScoped {
            val out = alloc<IntVar>()
            if (MIDIObjectGetIntegerProperty(of, property, out.ptr) != 0) null else out.value
        }

        inline fun <T> withCFString(s: String, block: (CFStringRef?) -> T): T {
            val ref = CFBridgingRetain(s)
            try {
                return block(ref?.reinterpret())
            } finally {
                platform.CoreFoundation.CFRelease(ref)
            }
        }
    }
}
