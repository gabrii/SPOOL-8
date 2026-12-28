package com.example.loom8control

import com.example.loom8control.engine.ActiveFm1Transport
import com.example.loom8control.engine.BleConnectionState
import com.example.loom8control.engine.Fm1TransportPreference
import com.example.loom8control.engine.LoomConfigStore
import com.example.loom8control.protocol.LcpConstants
import kotlin.test.Test

/** The session with fake devices: which link the FM-1 is on, and what each of them hears when that changes. */
class LoomSessionTest {
    private val remembered = FakeStore().also { s ->
        LoomConfigStore(s).run { save(load().copy(lastBleAddress = FakeBle.ADDRESS, lastBleName = "FM-1 01A1")) }
    }

    @Test
    fun theFm1OnACableIsGreetedAndShown() {
        val r = SessionRig().start()
        assertEquals(ActiveFm1Transport.NONE, r.connection.activeFm1Transport)
        r.usb.plug(FakeUsb.FM1)
        assertEquals(listOf(LcpConstants.CMD_HELLO), r.wire.lcp("usb").take(1))
        assertEquals(ActiveFm1Transport.USB, r.connection.activeFm1Transport)
        assertEquals("LOOM-8 FM-1", r.connection.usbFm1DeviceName)
        assertEquals(true, r.linked)
    }

    @Test
    fun devicesPluggedInBeforeTheStartAreFound() {
        val r = SessionRig()
        r.usb.plug(FakeUsb.FM1)
        r.usb.plug(FakeUsb.APC)
        r.start()
        assertTrue(r.connection.usbFm1Connected)
        assertTrue(r.connection.apcConnected)
        assertEquals("Control (#1 OUT)", r.connection.apcControlPortLabel)
        assertEquals("Keys (#0 OUT)", r.connection.apcKeysPortLabel)
    }

    @Test
    fun anApcKeyPlaysOnTheFm1() {
        val r = SessionRig().start()
        r.usb.plug(FakeUsb.FM1)
        r.usb.plug(FakeUsb.APC)
        bootOverUsb(r)
        r.wire.log.clear()
        r.usb.says(FakeUsb.APC, 0, byteArrayOf(0x90.toByte(), 60, 100))
        val notes = r.wire.log.filter { (to, m) -> to == "usb" && m.isNotEmpty() && (m[0].toInt() and 0xF0) == 0x90 }
        assertEquals(1, notes.size)
        assertEquals(100, notes[0].second[2].toInt())
    }

    @Test
    fun theCableTakesOverFromBluetooth() {
        val r = SessionRig().start()
        r.linkBle()
        assertEquals(ActiveFm1Transport.BLUETOOTH, r.connection.activeFm1Transport)
        assertEquals(LcpConstants.CMD_HELLO, r.wire.lcp("ble").first())
        r.usb.plug(FakeUsb.FM1)
        assertEquals("the FM-1 is told on Bluetooth first", LcpConstants.CMD_BYE, r.wire.lcp("ble").last())
        assertEquals(ActiveFm1Transport.USB, r.connection.activeFm1Transport)
        assertEquals(BleConnectionState.DISCONNECTED, r.connection.bleState)
        assertEquals(LcpConstants.CMD_HELLO, r.wire.lcp("usb").first())
    }

    @Test
    fun withTheCableOutTheRememberedBluetoothIsTried() {
        val r = SessionRig(remembered)
        r.usb.plug(FakeUsb.FM1)
        r.start()
        assertNull("(not while there is a cable)", r.ble.target)
        r.usb.unplug(FakeUsb.FM1)
        assertEquals(FakeBle.ADDRESS, r.ble.target)
        assertEquals(ActiveFm1Transport.NONE, r.connection.activeFm1Transport)
    }

    @Test
    fun onUsbOnlyBluetoothIsLeftAlone() {
        val r = SessionRig(remembered).start()
        assertEquals(FakeBle.ADDRESS, r.ble.target)
        r.session.setFm1TransportPreference(Fm1TransportPreference.USB)
        r.loop.run()
        assertNull(r.ble.target)
        assertFalse(r.ble.reconnects)
        r.usb.plug(FakeUsb.FM1)
        r.usb.unplug(FakeUsb.FM1)
        assertNull(r.ble.target)
    }

    @Test
    fun onBluetoothOnlyTheCableIsLetGo() {
        val r = SessionRig(remembered).start()
        r.usb.plug(FakeUsb.FM1)
        r.session.setFm1TransportPreference(Fm1TransportPreference.BLUETOOTH)
        r.loop.run()
        assertEquals(LcpConstants.CMD_BYE, r.wire.lcp("usb").last())
        assertFalse(r.connection.usbFm1Connected)
        assertEquals(FakeBle.ADDRESS, r.ble.target)
    }

    @Test
    fun aBluetoothFm1IsRememberedForTheNextTime() {
        val r = SessionRig().start()
        r.linkBle()
        val next = SessionRig(r.store).start()
        assertEquals(FakeBle.ADDRESS, next.ble.target)
    }

    @Test
    fun aStoppedBridgeIsSilentAndStartsAgain() {
        val r = SessionRig().start()
        r.usb.plug(FakeUsb.FM1)
        r.usb.plug(FakeUsb.APC)
        r.session.stopBridge()
        r.loop.run()
        assertTrue(r.connection.bridgeStopped)
        assertEquals(ActiveFm1Transport.NONE, r.connection.activeFm1Transport)
        r.wire.log.clear()
        r.loop.run(2_000L)
        assertEquals(0, r.wire.log.size)
        r.session.startOrRestartBridge()
        r.loop.run()
        assertEquals(LcpConstants.CMD_HELLO, r.wire.lcp("usb").first())
        assertTrue(r.connection.apcConnected)
    }

    @Test
    fun stoppingSaysGoodbyeLetsGoOfTheKeysAndDarkensTheApc() = saysGoodbye { it.stopBridge() }

    @Test
    fun theEndSaysGoodbyeLetsGoOfTheKeysAndDarkensTheApc() = saysGoodbye { it.destroy() }

    private fun saysGoodbye(stop: (com.example.loom8control.session.LoomSession) -> Unit) {
        val r = SessionRig().start()
        r.usb.plug(FakeUsb.FM1)
        r.usb.plug(FakeUsb.APC)
        bootOverUsb(r)
        r.usb.says(FakeUsb.APC, 0, byteArrayOf(0x90.toByte(), 60, 100))
        val on = r.wire.log.last { (to, m) -> to == "usb" && m.isNotEmpty() && (m[0].toInt() and 0xF0) == 0x90 }.second
        r.wire.log.clear()
        stop(r.session)
        r.loop.run()
        val sent = r.wire.log.take(r.wire.indexOfNote("usb closed").let { if (it < 0) r.wire.log.size else it })
        assertTrue(
            "the held key is let go",
            sent.any { (to, m) -> to == "usb" && m.size == 3 && m[1] == on[1] && ((m[0].toInt() and 0xF0) == 0x80 || m[2].toInt() == 0) },
        )
        assertEquals(listOf(LcpConstants.CMD_BYE), r.wire.lcp("usb"))
        val dark = r.wire.log.take(r.wire.indexOfNote("apc closed")).filter { (to, m) -> to == "apc" && m.size == 3 && m[2].toInt() == 0 }
        assertTrue("every pad and button goes dark (${dark.size})", dark.size >= 56)
    }

    /** As [bootLinkedSession], over the cable. */
    private fun bootOverUsb(r: SessionRig) {
        for (f in listOf(
            lcpFrame(LcpConstants.MSG_HELLO_REPLY, 1, 1, 0, 34, OLD_CAPS and 0x7F, (OLD_CAPS ushr 7) and 0x7F, 8, 32, 36, 1, 0, 1),
            lcpFrame(LcpConstants.MSG_STATE_BOUNDARY, 0, 1, 1, 0, 1),
            lcpFrame(LcpConstants.MSG_SCENE_MASK, 1, 1, 0, 0, 0, 0),
            lcpFrame(LcpConstants.MSG_SCENE_STATE, 1, 0, 0x7F, 0, 0, 2),
            lcpFrame(LcpConstants.MSG_TRANSPORT_STATE, 1, 0, 0, 0, 0, 0, 0, 1200 and 0x7F, (1200 ushr 7) and 0x7F),
            lcpFrame(LcpConstants.MSG_TRACK_SELECTED, 1, 0, 0, 0, 10),
            lcpFrame(LcpConstants.MSG_STATE_BOUNDARY, 1, 1, 1, 0, 1),
        )) r.usb.says(FakeUsb.FM1, 0, f)
    }
}
