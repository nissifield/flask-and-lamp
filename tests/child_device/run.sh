#!/bin/bash
# Use only on an unlocked test device. No pairing, usage access or special permissions.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
name=org.flaskandlamp.test.childscreen
sdk=${ANDROID_HOME:?Set ANDROID_HOME}
tools=$sdk/build-tools/35.0.0
platform=$sdk/platforms/android-35/android.jar
case "${1:-}" in
    --build-only) build_only=true ;;
    "") build_only=false; serial=$(adb get-serialno) ;;
    *) echo 'Usage: tests/child_device/run.sh [--build-only]' >&2; exit 2 ;;
esac
device() { adb -s "$serial" "$@"; }
if ! $build_only && [[ -n $(device shell pm path "$name") ]]; then
    echo 'Rehearsal package already present. Leaving it intact.' >&2
    exit 1
fi
work=$(mktemp -d)
installed=false
cleanup() {
    rm -r -- "$work"
    if $installed; then device uninstall "$name"; fi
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
device install -t "$work/device.apk"
installed=true
result=$(device shell am instrument -w "$name/org.flaskandlamp.child.ChildScreenTest")
echo "$result"
grep -Fq 'child_checks=passed' <<<"$result"
