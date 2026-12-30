# Android Development

Build an Android app and try it on the same desk, with no phone, no Android Studio and no hardware virtualization. It
runs on x86-64 only, because Google's build tools do.

![Android Development with an app running in the simulator](../../docs/screenshots/android-development.webp)

## What's in it

- **[APKSim](https://github.com/aglose/apksim)**, a simulator that runs an APK and shows it in the browser.
- **JDK 17 and a starter project** with Kotlin, Jetpack Compose and a test.
- **Commands made for agents**, each with `--json`: `android-new`, `android-build`, `android-run`, `android-check` and
  `android-doctor`.
- Everything in [UremotOS](../uremot-os), which it's built on.

Google's Android SDK isn't in the image. The desk downloads it after you accept
[Google's licence](https://developer.android.com/studio/terms). Trying a finished APK needs no SDK.

## Run it

[Hire an agent](https://uremot.com/docs/hire-an-agent) and choose **Android Development** as its desk, or [launch the App](https://uremot.com/docs/instances) without
an agent. It runs on [your own machine](https://uremot.com/docs/add-a-compute) or on
[Uremot Cloud](https://uremot.com/docs/launch-on-uremot-cloud).

## Read more

- [Build Android apps with agents](https://uremot.com/blog/build-android-apps-with-agents)
- [What an agent on this desk is told](UREMOT.md), with every command
- [Sources and licences](NOTICES.md)
