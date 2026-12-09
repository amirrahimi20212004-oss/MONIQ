# MONIQ iPhone deployment check (S1-01)

**Question.** Can the development Mac build, sign and launch a local app on the iPhone 15 Pro Max?

**Preflight, 9 December 2026.** The M2 MacBook reports macOS 15.0.1 and about 20 GB available. The selected tools are Command Line Tools. The iPhoneOS SDK is unavailable. Xcode 26.3 is one candidate and requires macOS Sequoia 15.6 or newer. Confirm the exact Mac and iPhone combination in Apple's compatibility table before choosing an installer. [Xcode compatibility](https://developer.apple.com/xcode/system-requirements) · [Xcode 26.3 notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26_3-release-notes)

**Method.**

1. On a compatible Mac, install full Xcode and iOS platform support. Record free disk before and after. Preserve the separate MONIQ model-setup disk allowance.
2. Open `MONIQSmoke.xcodeproj`. In the MONIQSmoke target's Signing & Capabilities tab, select the owner's Personal Team in Xcode and leave automatic signing on. If Apple rejects the bundle identifier because it is already in use, enter a unique one locally. Keep account identifiers and signing settings private.
3. Connect and trust the unlocked iPhone. Follow Apple's Developer Mode prompts if needed. Select the **physical iPhone** as the run destination and click Run. [Run on a physical device](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices) · [Developer Mode](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device)
4. The pass indicator is **MONIQ deployment check / App launched** on the physical device. Log Mac and iOS versions, Xcode and SDK versions, free disk before and after, and launch result. Remove serials, device identifiers and Apple account details from any evidence.

**Scope.** This one-screen project has no models, mic permissions, or network calls. Its pass measures installation and launch only. The caption-latency pilot follows on the real device.

**Result.** Physical build and launch pending a compatible iPhone SDK and signing.
