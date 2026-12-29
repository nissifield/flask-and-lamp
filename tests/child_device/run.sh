#!/bin/bash
# Use only on an unlocked test device. No pairing, usage access or special permissions.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
name=org.flaskandlamp.test.childscreen
sdk=${ANDROID_HOME:?Set ANDROID_HOME}
tools=$sdk/build-tools/35.0.0
platform=$sdk/platforms/android-35/android.jar
picker=false
case "$*" in
    --build-only) build_only=true ;;
    --files) build_only=false; picker=true; serial=$(adb get-serialno) ;;
    "") build_only=false; serial=$(adb get-serialno) ;;
    *) echo 'Usage: tests/child_device/run.sh [--build-only|--files]' >&2; exit 2 ;;
esac
device() { adb -s "$serial" "$@"; }
if ! $build_only; then
    packages=$(device shell pm list packages -u "$name")
    if [[ -n $packages ]]; then
        echo 'Rehearsal package already present. Leaving it intact.' >&2
        exit 1
    fi
fi
work=$(mktemp -d)
installed=false
folder=''
cleanup() {
    local rc=$?
    rm -r -- "$work" || rc=1
    if [[ -n $folder ]]; then
        # Never delete anything else in Downloads, even after a failed run.
        if ! device shell rm -f "$folder/$sample.json" || ! device shell rmdir "$folder"; then
            echo "Check $folder and remove only $sample.json manually." >&2
            rc=1
        fi
    fi
    if $installed; then device uninstall "$name" || rc=1; fi
    exit "$rc"
}
trap cleanup EXIT
mkdir -p "$work"/{classes,res/values}
cp -r android/res/drawable "$work/res/"
cp android/res/values/styles.xml "$work/res/values/"
echo '<resources><string name="server">127.0.0.1</string><string name="tail_server"></string></resources>' > "$work/res/values/host.xml"
"$tools/aapt2" compile --dir "$work/res" -o "$work/res.zip"
"$tools/aapt2" link -o "$work/raw.apk" -I "$platform" --manifest tests/child_device/AndroidManifest.xml \
    --custom-package org.flaskandlamp.child --java "$work/java" "$work/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" \
    -d "$work/classes" "$work/java/org/flaskandlamp/child/R.java" tests/child_device/ChildScreenTest.java \
    child/src/org/flaskandlamp/child/{AppSuspensions,ChildRoutes,ClassroomActivity,LampPage,LearningDay,MainActivity,RequestClock,SuspensionPlan,TodayActivity,UsageDay,Wellbeing}.java
jar cf "$work/app.jar" -C "$work/classes" .
"$tools/d8" --min-api 28 --lib "$platform" --output "$work" "$work/app.jar"
jar uf "$work/raw.apk" -C "$work" classes.dex
"$tools/zipalign" 4 "$work/raw.apk" "$work/aligned.apk"
export TEST_KEY_PASS
TEST_KEY_PASS=$(openssl rand -hex 24)
keytool -genkeypair -keyalg RSA -validity 1 -alias example -dname CN=Disposable -keystore "$work/test.jks" \
    -storepass:env TEST_KEY_PASS -keypass:env TEST_KEY_PASS
"$tools/apksigner" sign --ks "$work/test.jks" --ks-pass env:TEST_KEY_PASS --out "$work/device.apk" "$work/aligned.apk"
unset TEST_KEY_PASS
permissions=$("$tools/aapt" dump permissions "$work/device.apk")
[[ "$permissions" == "package: $name" ]]
if $build_only; then
    echo 'Child rehearsal APK built with no permissions.'
    exit 0
fi
device install --no-incremental -t "$work/device.apk"
installed=true
args=()
if $picker; then
    sample=Lamp$(openssl rand -hex 5)
    device shell mkdir "/sdcard/Download/$sample"
    folder="/sdcard/Download/$sample"
    echo "Temporary fictional file: $folder/$sample.json"
    cat > "$work/day.json" <<'JSON'
{"schema":"my-lamp-day-1","day":"2028-03-07","tasks":[{"title":"Check the paper list","minutes":5}],"assessment":"","feedback":"Sample file opened"}
JSON
    device push "$work/day.json" "$folder/$sample.json" >/dev/null
    args=(-e sample "$sample")
fi
result=$(device shell am instrument -w "${args[@]}" "$name/org.flaskandlamp.child.ChildScreenTest")
echo "$result"
grep -Fq 'child_checks=passed' <<<"$result"
grep -Fq 'INSTRUMENTATION_CODE: -1' <<<"$result"
if $picker; then grep -Fq 'files_picker=passed' <<<"$result"; fi
