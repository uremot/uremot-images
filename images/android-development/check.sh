#!/bin/bash
# Run in a disposable, non-root test container with the normal entrypoint overridden.
# 'build' uses an already approved and installed SDK. The default never downloads it.
set -euo pipefail
test "$(id -u)" != 0
test ! -e /dev/kvm
test ! -e /dev/dri
work=$(mktemp -d)
cd "$work"
server='' reason=''
cleanup() {
    if [[ -n "$server" ]]; then kill "$server" 2>/dev/null || true; fi
    rm -rf -- "$work"
}
trap cleanup EXIT

reject() {
    if "$@" >output 2>&1; then
        echo "Unexpected success running $1" >&2
        exit 1
    fi
    grep -Fq -- "$reason" output || { cat output >&2; exit 1; }
}

android-new Starter
reason='already exists' reject android-new Starter
test -x Starter/gradlew
test -e Starter/app/src/androidTest/java/com/example/appstarter/CounterTest.kt
reason='Choose a name' reject android-new '../Invalid'
reason='debug variant' reject android-build --variant release
reason='module name' reject android-build --module '../app'
reason='Invalid SDK version' reject android-setup --api '35;bad'
(
    export ANDROID_HOME="$work/unapproved"
    unset ANDROID_SDK_APPROVAL
    reason='cancelled' reject android-setup <<< no
    reason='SDK_APPROVAL_REQUIRED' reject android-setup --non-interactive <<< yes
    reason='SDK_APPROVAL_REQUIRED' ANDROID_SDK_APPROVAL=accepted-old reject android-setup --non-interactive
    # A changed document must stop even an otherwise authorized installation.
    mkdir -p fake
    printf '#!/bin/sh\necho "Different agreement"\n' >fake/curl
    chmod +x fake/curl
    reason='SDK_TERMS_UNVERIFIED' ANDROID_SDK_APPROVAL=accepted-2026-04-28 PATH="$PWD/fake:$PATH" \
        reject android-setup --non-interactive
    test ! -e "$ANDROID_HOME"
)
python3 - <<'PY'
import zipfile

with zipfile.ZipFile("wrong.apk", "w") as z:
    z.writestr("classes.dex", "")
with zipfile.ZipFile("arm.apk", "w") as z:
    z.writestr("AndroidManifest.xml", "")
    z.writestr("lib/arm64-v8a/libtest.so", "")
PY
reason='AndroidManifest.xml' reject android-run wrong.apk
reason='x86_64' reject android-run arm.apk
reason='universal APK' reject android-run bundle.aab
# A stale file must not be previewed or overwritten.
mkdir -p "$work/temp-home/APKs"
touch "$work/temp-home/APKs/apksim-testapp-0.110.0.apk"
reason='sample checksum' HOME="$work/temp-home" reject android-run --sample

read -ra command <<< "$(sed -n 's/^command=//p' /etc/uremot/supervisord/apksim.conf)"
"${command[@]}" >server.log 2>&1 &
server=$!
curl -fsS --retry-connrefused --retry 5 http://127.0.0.1:18080/api/health
(
    # A partial SDK can preview. The wrapper must leave missing packages to setup.
    mkdir Project
    cd Project
    export ANDROID_HOME="$PWD/sdk"
    mkdir -p sdk/platforms/android-35 sdk/build-tools/35.0.0
    echo fixture >sdk/platforms/android-35/android.jar
    ln -s /bin/true sdk/build-tools/35.0.0/aapt2
    reason='android-setup' reject android-doctor --json
    jq -e '.preview and .adb == false and .platforms == ["android-35"] and .build_tools == ["35.0.0"]' output
    cat >gradlew <<'SH'
#!/bin/sh
printf '%s\n' "$@" | grep -Fxq -- '-Pandroid.builder.sdkDownload=false' &&
    printf '%s\n' "$@" | grep -Fxq ':mobile:app:assembleFreeDebug'
SH
    dir=mobile/app/build/outputs/apk/free/debug
    mkdir -p "$dir"
    touch "$dir/app.apk"
    meta="$dir/output-metadata.json"
    build=(android-build --module mobile:app --variant FreeDebug --json)
    echo '{"variantName":"freeDebug","elements":[{"outputFile":"app.apk"}]}' >"$meta"
    "${build[@]}" | jq -e '.status == "built" and (.apk | endswith("/app.apk"))'
    echo '{"variantName":"freeDebug","elements":[{"outputFile":"app.apk"},{"outputFile":"missing.apk"}]}' >"$meta"
    reason='Expected one APK' reject "${build[@]}"
    echo '{"variantName":"freeDebug","elements":null}' >"$meta"
    reason='Invalid APK metadata' reject "${build[@]}"
    jq -e '.status == "error"' output
)
if [[ ${1:-} != build ]]; then
    test ! -e "$ANDROID_HOME"
    reason='android-setup' reject android-doctor --json
    jq -e '.preview and .apksim_mcp and .platforms == []' output
    echo 'Fresh desk checks passed'
    exit
fi

android-doctor --json
android-setup --non-interactive
cd Starter
android-run --variant Debug --json > first.json
apk=$(jq -er .apk first.json)
test "$(sha256sum "$apk" | cut -d' ' -f1)" = "$(jq -er .sha256 first.json)"
android-check "$apk" 'expect:Count 0' 'tap:Add one' 'expect:Count 1' recreate 'expect:Count 1' \
    process-death 'expect:Count 1' 'tap:Reset' 'expect:Count 0'
reason='Expected "Count 9"' reject android-check "$apk" 'expect:Count 9'
./gradlew --console=plain :app:assembleDebugAndroidTest
instrument.py "$apk" app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk --xml results.xml
grep -Fq 'tests="1" failures="0" skipped="0"' results.xml
sed -i 's/Add one/Increase/' app/src/main/res/values/strings.xml
android-run --json > second.json
test "$(jq -er .sha256 first.json)" != "$(jq -er .sha256 second.json)"
android-check "$(jq -er .apk second.json)" 'tap:Increase' 'expect:Count 1'
echo 'Build, semantic, instrumentation and rebuild checks passed'
