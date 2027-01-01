package com.gabrii.spool8

import com.gabrii.spool8.midi.UsbMidiBridge
import kotlin.test.Test

class UsbMidiBridgeTest {

    @Test
    fun detectsFm1ByVidPidOrUsbStrings() {
        // The firmware's VID/PID and USB strings (app/fm1.toml, usb.c), and those until 0.47-3, as upstream's LOOM-8 has them;
        // each by its name alone too
        for (name in listOf("SPOOL-8", "LOOM-8")) {
            assertTrue(
                UsbMidiBridge.matchesFm1Descriptor(
                    vendorId = 0x1209,
                    productId = 0x0001,
                    name = "$name FM-1",
                    product = "$name FM-1",
                    manufacturer = name,
                ),
            )
            assertTrue(UsbMidiBridge.matchesFm1Descriptor(vendorId = null, productId = null, name = name, product = null, manufacturer = null))
        }
        // Generic Felucca dev build fallback strings
        assertTrue(
            UsbMidiBridge.matchesFm1Descriptor(
                vendorId = null,
                productId = null,
                name = "Felucca",
                product = null,
                manufacturer = "Hügelton Instruments",
            ),
        )
    }

    @Test
    fun detectsApcKey25AndNeverConfusesWithFm1() {
        assertTrue(
            UsbMidiBridge.matchesApcDescriptor(
                vendorId = 0x09E8,
                productId = 0x004E,
                name = "APC Key 25 mk2",
                product = "APC Key 25 mk2",
                manufacturer = "AKAI PROFESSIONAL,LP",
            ),
        )
        assertFalse(
            UsbMidiBridge.matchesFm1Descriptor(
                vendorId = 0x09E8,
                productId = 0x004E,
                name = "APC Key 25 mk2",
                product = "APC Key 25 mk2",
                manufacturer = "AKAI PROFESSIONAL,LP",
            ),
        )
    }

    @Test
    fun ignoresUnrelatedUsbMidiDevices() {
        assertFalse(
            UsbMidiBridge.matchesFm1Descriptor(
                vendorId = 0x1234,
                productId = 0x5678,
                name = "Generic USB MIDI Interface",
                product = "MIDI 1x1",
                manufacturer = "Acme",
            ),
        )
        assertFalse(
            UsbMidiBridge.matchesApcDescriptor(
                vendorId = 0x1234,
                productId = 0x5678,
                name = "Generic USB MIDI Interface",
                product = "MIDI 1x1",
                manufacturer = "Acme",
            ),
        )
    }
}
