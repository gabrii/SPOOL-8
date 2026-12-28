package com.example.loom8control.midi

import android.content.Context
import android.hardware.usb.UsbDevice
import android.media.midi.MidiDevice
import android.media.midi.MidiDeviceInfo
import android.media.midi.MidiManager
import android.media.midi.MidiReceiver
import android.os.Build
import android.os.Handler
import android.util.Log
import java.io.IOException

/** Android's [MidiManager]: the devices with a cable, for [UsbMidiBridge]. */
class AndroidMidiSystem(context: Context, private val handler: Handler) : MidiSystem {
    private val midiManager: MidiManager? =
        context.getSystemService(Context.MIDI_SERVICE) as? MidiManager
    private val infos = HashMap<Int, MidiDeviceInfo>()
    private var listener: MidiSystem.Listener? = null

    private val deviceCallback = object : MidiManager.DeviceCallback() {
        override fun onDeviceAdded(device: MidiDeviceInfo) {
            handler.post {
                infos[device.id] = device
                listener?.onDeviceAdded(describe(device))
            }
        }

        override fun onDeviceRemoved(device: MidiDeviceInfo) {
            handler.post {
                infos.remove(device.id)
                listener?.onDeviceRemoved(device.id)
            }
        }
    }

    override fun start(listener: MidiSystem.Listener) {
        this.listener = listener
        val mm = midiManager ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            mm.registerDeviceCallback(
                MidiManager.TRANSPORT_MIDI_BYTE_STREAM,
                { cmd -> handler.post(cmd) },
                deviceCallback,
            )
        } else {
            @Suppress("DEPRECATION")
            mm.registerDeviceCallback(deviceCallback, handler)
        }
    }

    override fun stop() {
        listener = null
        try {
            midiManager?.unregisterDeviceCallback(deviceCallback)
        } catch (_: Exception) {
        }
    }

    override fun devices(): List<MidiDeviceDesc> {
        val mm = midiManager ?: return emptyList()
        val list: Collection<MidiDeviceInfo> = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            mm.getDevicesForTransport(MidiManager.TRANSPORT_MIDI_BYTE_STREAM)
        } else {
            @Suppress("DEPRECATION")
            mm.devices.toList()
        }
        infos.clear()
        list.forEach { infos[it.id] = it }
        return list.map(::describe)
    }

    override fun open(deviceId: Int, onOpened: (MidiConnection?) -> Unit) {
        val info = infos[deviceId]
        val mm = midiManager
        if (info == null || mm == null) {
            onOpened(null)
            return
        }
        mm.openDevice(
            info,
            { device ->
                if (device == null) Log.w(TAG, "Failed to open USB MIDI device ${describe(info).displayName}")
                onOpened(device?.let { Connection(it) })
            },
            handler,
        )
    }

    private inner class Connection(private val device: MidiDevice) : MidiConnection {
        private val opened = ArrayList<AutoCloseable>()

        override fun openSender(portNumber: Int): MidiSender? {
            val port = device.openInputPort(portNumber) ?: return null
            opened.add(port)
            return MidiSender { bytes ->
                try {
                    port.send(bytes, 0, bytes.size)
                } catch (e: IOException) {
                    Log.w(TAG, "USB MIDI send failed", e)
                }
            }
        }

        override fun openReceiver(portNumber: Int, onBytes: (ByteArray) -> Unit): Boolean {
            val port = device.openOutputPort(portNumber) ?: return false
            opened.add(port)
            port.connect(
                object : MidiReceiver() {
                    override fun onSend(msg: ByteArray, offset: Int, count: Int, timestamp: Long) {
                        val copy = msg.copyOfRange(offset, (offset + count).coerceAtMost(msg.size))
                        handler.post { onBytes(copy) }
                    }
                },
            )
            return true
        }

        override fun close() {
            for (it in opened + device) {
                try {
                    it.close()
                } catch (_: Exception) {
                }
            }
            opened.clear()
        }
    }

    private companion object {
        const val TAG = "AndroidMidiSystem"

        fun describe(info: MidiDeviceInfo): MidiDeviceDesc {
            val props = info.properties
            val usb: UsbDevice? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                props.getParcelable(MidiDeviceInfo.PROPERTY_USB_DEVICE, UsbDevice::class.java)
            } else {
                @Suppress("DEPRECATION")
                props.getParcelable(MidiDeviceInfo.PROPERTY_USB_DEVICE) as? UsbDevice
            }
            return MidiDeviceDesc(
                id = info.id,
                name = props.getString(MidiDeviceInfo.PROPERTY_NAME),
                product = props.getString(MidiDeviceInfo.PROPERTY_PRODUCT),
                manufacturer = props.getString(MidiDeviceInfo.PROPERTY_MANUFACTURER),
                vendorId = usb?.vendorId,
                productId = usb?.productId,
                isUsb = info.type == MidiDeviceInfo.TYPE_USB,
                ports = info.ports.map {
                    MidiPortDesc(it.portNumber, it.type == MidiDeviceInfo.PortInfo.TYPE_OUTPUT, it.name)
                },
            )
        }
    }
}
