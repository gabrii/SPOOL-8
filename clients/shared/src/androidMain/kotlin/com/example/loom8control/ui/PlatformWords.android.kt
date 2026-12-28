package com.example.loom8control.ui

internal actual val platformWords = PlatformWords(
    device = "phone",
    hasBackgroundService = true,
    noPower = "your phone's USB-C port cannot supply the 500 mA it asks for — plug it in through a powered USB-C hub or power splitter.",
    securityTitle = "Check phone USB security settings",
    securityBody = "Unlock your phone before connecting, and verify that features like Samsung Auto Blocker or USB data restrictions aren't blocking external devices.",
    portsReversed = "Some Android devices and USB hubs expose the Control and Keys MIDI ports in reverse order.",
)
