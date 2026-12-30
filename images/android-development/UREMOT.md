# Android Development

Create a Kotlin and Jetpack Compose project, build an existing Gradle project, or preview a trusted APK.
This UremotOS desk includes JDK 17, APKSim 0.110.0 and a local test driver. Use Linux x86_64.
Choose Medium (4 vCPUs, 8 GB) for builds. No Android Studio, KVM or GPU is required.

## Start here

- **On this desk** run `android-doctor --json`. A fresh desk reports `incomplete` and exits 1 until SDK
  setup. If `preview` is true, you can preview APKs without the SDK. Keep a hired agent's project in its
  work directory. Read the project's own guide.
- **From Uremot MCP** reuse the assigned desk, or use this listing's standard variant on a compatible
  Compute or Uremot Cloud. Use `screenshot` and `act` on the desk. Alt+Return opens its terminal.
  Your computer's localhost points elsewhere. A person can use Search (Alt+d), Android Development,
  or `android-start` for the interactive menu.
- Use trusted projects, APKs and test data only. Both Gradle and APK code can access the desk's
  files, network and granted credentials. Keep production signing keys and live accounts off the desk.
  Leave release signing, publishing and pushes to the project's authorized workflow.

## Choose a workflow

**Have an APK?** Skip SDK setup. Run `android-run /path/to/app.apk --json`. For a first look,
`android-run --sample --json` downloads APKSim's public sample from GitHub and checks its SHA-256.
Use a universal or x86_64 APK up to 300 MiB. For an AAB or split APKs, obtain a standalone APK first.

**Building from source?** Check for the project's SDK first. Setup and first builds need internet access.
The SDK downloads to `$ANDROID_HOME` on the desk. APK previews never require SDK setup.

- **Customer setup for unattended builds** — An authorized person reviews and accepts
  [Google's Android SDK License Agreement](https://developer.android.com/studio/terms) and authorizes
  installation. They can save `accepted-2026-04-28` as the Uremot Variable `android-sdk-approval`
  for the intended scope. Map it to `ANDROID_SDK_APPROVAL` at launch or hire. A person on the desk
  can instead run `android-setup` and answer once for this SDK directory.
- **Agent** — Use the customer's saved setting in `secrets` at launch or in `desk.secrets` at hire,
  mapping `ANDROID_SDK_APPROVAL` to `android-sdk-approval`. For a single desk the customer can also
  explicitly authorize the same setting in `env`. Never infer acceptance from a build request, set
  the approval yourself without authorization, or pipe answers into license prompts.
  Run `android-setup --non-interactive` with the needed versions. It skips installed packages.
  If it reports `SDK_APPROVAL_REQUIRED`, ask for approval once, continue work that needs no SDK
  and report the blocked build. For `SDK_TERMS_UNVERIFIED`, check connectivity and the agreement
  revision before retrying. Stop for any additional terms. Never reuse approval across customers.

- **Existing project** — Use the authorized checkout. Inspect its README, Gradle wrapper, build files,
  version catalog, module names, flavors and required Java version. Preserve its versions. Install the
  matching SDK, e.g. `android-setup --non-interactive --api 35 --build-tools 35.0.0`. From the wrapper root run
  `android-run --json` or `android-run --module mobile --variant freeDebug --json`.
  `android-build --json` builds without starting a preview. Both helpers disable Gradle's automatic SDK
  downloads. For a missing package, rerun `android-setup` with the required versions. For custom output
  paths or multiple APKs, add `-Pandroid.builder.sdkDownload=false` to the project's Gradle command
  and pass the exact APK to `android-run`.
- **New project** — Run `android-setup --non-interactive` for SDK platform 37.2, Build Tools 36.0.0 and platform tools.
  Then run `android-new TripPlanner`, `cd TripPlanner` and `android-run --json`. Use a new directory
  name starting with a letter, up to 50 letters and digits. The starter has a Compose counter,
  a Gradle 9.9.4 wrapper and an instrumentation test. Replace the example package before distribution.

## Verify the visible app

1. Read `apk`, `sha256` and `preview_url` from the result. A ready upload verifies the file.
   Wait for the first visible Android screen before claiming the app runs.
2. A hired agent uses its harness's **Playwright MCP** browser on the desk. Navigate the existing
   preview tab to `preview_url`. Inspect a screenshot, then use coordinates relative to the streamed
   device for Android controls. The surrounding web controls have DOM nodes. The Android screen is pixels.
   Without that browser, add `--open` to `android-run` for visible Firefox.
3. After edits rerun `android-run` and navigate to the returned URL. Browser previews keep the APK
   they opened. Close extra preview tabs if busy. Test the main flow and a failure path.
4. Leave the verified preview open. Share the Uremot watch link, project directory, APK path,
   tests and remaining limits. Only browsers on this desk can use the local preview URL.

The supervised APKSim service listens at http://127.0.0.1:18080/ with shell access disabled.
Do not start another server or expose it publicly. Two sessions can overlap. Idle sessions end after
30 minutes, and uploaded preview links expire in a day. Local project files and downloaded APKs remain.

## Automated checks

Use the project's tests and `apksim compat path.apk`. Run `android-check path.apk nodes` for the
initial Android labels. For the starter, from its project root run

```sh
apk=app/build/outputs/apk/debug/app-debug.apk
android-check "$apk" 'expect:Count 0' 'tap:Add one' 'expect:Count 1' \
  process-death 'expect:Count 1' 'tap:Reset' 'expect:Count 0'
./gradlew :app:assembleDebugAndroidTest
instrument.py "$apk" app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk --xml results.xml
```

`android-check` starts a fresh headless APKSim MCP session, separate from the browser. It also
accepts `type:TEXT`, `back` and `recreate`. A failed assertion exits nonzero. For direct local stdio
MCP use `android-mcp` with trusted files in `~/APKs`. This server is separate from Uremot MCP.

## Limits and upgrades

APKSim simulates Android on the JVM. Google Play services are unsupported. A WebView draws with
WebKit, so its pages can differ from a phone's, and Flutter apps draw on the CPU. Sensors and native
calls can differ from hardware. Verify release builds, device features, graphics and performance on
real devices.

Before switching App versions, back up projects, uncommitted work, keys and artifacts. Check versions
with `get_app`, stop the Instance, wait for stopped and use `restart_instance` with the chosen version.
Files outside retained storage can be lost. Run `android-doctor` and reinstall missing SDK packages.
Rolling the image back cannot recover lost files.

Android is a trademark of Google LLC.
