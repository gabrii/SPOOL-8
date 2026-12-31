# LOOM-8 Control for iPhone and iPad

The same app as on Android: its engine, protocol and screens are [`../shared`](../shared/), in Kotlin. Here are the Xcode project
and the little Swift that shows it. What is Apple's own in Kotlin (CoreMIDI for the cable, CoreBluetooth for the FM-1) is in
`../shared/src/iosMain/`.

## Install it without building

The app is in beta on TestFlight, Apple's free app for trying apps that aren't in the App Store yet. It takes an iPhone or iPad with
iOS 16 or later (what is said here of the iPhone goes for the iPad too).

1. On the iPhone, get [TestFlight](https://apps.apple.com/app/testflight/id899247664) from the App Store.
2. Open the invite on it, <https://testflight.apple.com/join/mPmZH6jE>, and tap Accept, then Install.

TestFlight tells you about new versions. Each one works for 90 days from the day it was uploaded.

### Without TestFlight

Each release also has the app as a file, `loom-control-<version>-ios-unsigned.ipa`, that you sign with an Apple ID of your own. A free
one will do. It takes a Mac or a Windows PC.

1. Get [Sideloadly](https://sideloadly.io/) on the computer. On Windows it needs iTunes and iCloud from Apple's site, not the
   Microsoft Store's.
2. Download the `.ipa` from [the latest release](https://github.com/gabrii/fm1-loom-control/releases) to the computer.
3. Connect the iPhone with its cable, drop the `.ipa` on Sideloadly, enter your Apple ID and press Start. Sideloadly isn't ours or
   Apple's. It says that it sends the password to Apple only; an Apple ID made just for this keeps yours out of it.
4. On the iPhone, trust yourself in Settings → General → VPN & Device Management, and turn on Settings → Privacy & Security →
   Developer Mode, which restarts it.

**It works for 7 days**, Apple's limit for a free Apple ID (which also allows no more than 3 such apps on an iPhone). Sideloadly
renews it by itself when it is running and finds the iPhone; otherwise do step 3 again, with the same Apple ID.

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

**The file of a release:** `./make_ipa.sh 0.45` makes the unsigned `.ipa` in `build/`.

**To TestFlight:** `./testflight.sh` builds the app, signs it for the App Store and uploads it. It takes the paid Apple Developer
Program, with its account in Xcode and its team in `Local.xcconfig`, and the app's entry in App Store Connect. `--build` stops
before the upload. What the app declares to Apple about privacy is in `App/PrivacyInfo.xcprivacy`: a new kind of data collected,
or another of the [functions Apple wants a reason for](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api),
goes there.

## In use

- **On an iPad** the APC's pads and buttons are on the screen too, either way up, and in a window of its own next to other apps. A
  small window has the iPhone's screen.
- **USB**: an iPhone or iPad with USB-C, with the APC Key 25 MK2 and the FM-1 on a powered USB-C hub.
- **Bluetooth**: the FM-1 only; the app asks for the permission in the Devices menu.
- iOS puts an app to sleep soon after it leaves the screen. So the app then lets go of the FM-1 and the APC (held keys, lights), and
  links again when it is back.

## Test without the devices

(`standin/standin.sh mac` puts the same two on the Mac itself, for [the app in a browser](../web/README.md).)

`standin/standin.sh` puts a stand-in FM-1 and APC in the booted simulator. The FM-1 is the real firmware, in its simulator on the
Mac (`./build.sh --host`), so what the app shows is what LOOM-8 answers:

```sh
standin/standin.sh up                       # and starts the app, if it's installed there
standin/standin.sh do "cc 48 3" "key 60 100" "key 60 0" leds
standin/standin.sh down
```

The iOS Simulator has no Bluetooth: that takes a real iPhone. The unit tests run as iPhone code with
`cd ../android && ./gradlew :shared:iosSimulatorArm64Test`.
