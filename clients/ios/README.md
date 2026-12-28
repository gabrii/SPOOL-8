# LOOM-8 Control for iPhone

The same app as on Android: its engine, protocol and screens are [`../shared`](../shared/), in Kotlin. Here are the Xcode project
and the little Swift that shows it. What is the iPhone's own in Kotlin (CoreMIDI for the cable, CoreBluetooth for the FM-1) is in
`../shared/src/iosMain/`.

## Build

It needs a Mac with Apple silicon, Xcode, a JDK (Android Studio's will do), the Android SDK (the Gradle project is
[`../android`](../android/)) and `brew install xcodegen`.

```sh
cd clients/ios
xcodegen                    # makes LoomControl.xcodeproj of project.yml: again whenever that changes
open LoomControl.xcodeproj
```

**On your iPhone:** put your team's ten characters (Xcode → Settings → Accounts) in `Local.xcconfig`, which git leaves out:

```
DEVELOPMENT_TEAM = XXXXXXXXXX
```

then choose the iPhone at the top of Xcode and press Run. If Apple says that the bundle identifier is taken, choose another in
`project.yml`.

## In use

- **USB**: an iPhone with USB-C, with the APC Key 25 MK2 and the FM-1 on a powered USB-C hub.
- **Bluetooth**: the FM-1 only; the app asks for the permission in the Devices menu.
- iOS puts an app to sleep soon after it leaves the screen. So the app then lets go of the FM-1 and the APC (held keys, lights), and
  links again when it is back.

## Test without the devices

`standin/standin.sh` puts a stand-in FM-1 and APC in the booted simulator. The FM-1 is the real firmware, in its simulator on the
Mac (`./build.sh --host`), so what the app shows is what LOOM-8 answers:

```sh
standin/standin.sh up                       # and starts the app, if it's installed there
standin/standin.sh do "cc 48 3" "key 60 100" "key 60 0" leds
standin/standin.sh down
```

The iOS Simulator has no Bluetooth: that takes a real iPhone. The unit tests run as iPhone code with
`cd ../android && ./gradlew :shared:iosSimulatorArm64Test`.
