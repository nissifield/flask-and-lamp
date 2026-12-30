#!/bin/bash
# Run after android/build.sh --unsigned. Never install the household or pilot app.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
name=org.flaskandlamp.test.parentscreen
sdk=${ANDROID_HOME:?Set ANDROID_HOME}
tools=$sdk/build-tools/35.0.0
platform=$sdk/platforms/android-35/android.jar
case "$*" in
    --build-only) build_only=true ;;
    "") build_only=false; serial=$(adb get-serialno) ;;
    *) echo 'Usage: tests/parent_device/run.sh [--build-only]' >&2; exit 2 ;;
esac
device() { adb -s "$serial" "$@"; }
work=$(mktemp -d)
installed=false
cleanup() {
    rm -r -- "$work"
    if $installed; then device uninstall "$name"; fi
}
trap cleanup EXIT
# Validate and extract from the same bytes. No household addresses or signing material.
python3 -B - "$work" <<'PY'
import sys
from io import BytesIO
from zipfile import ZipFile
sys.path.insert(0, "tests")
import parent_package as pilot

data = pilot.GENERIC.read_bytes()
pilot.check(data)
with ZipFile(BytesIO(data)) as package:
    package.extractall(sys.argv[1], members=["classes.dex", *pilot.expected_assets()])
PY
mkdir "$work/classes" "$work/extra"
"$tools/aapt2" compile --dir android/res -o "$work/res.zip"
"$tools/aapt2" link -o "$work/raw.apk" -I "$platform" --manifest tests/parent_device/AndroidManifest.xml \
    -A "$work/assets" "$work/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" \
    -d "$work/classes" tests/parent_device/ParentScreenTest.java
jar cf "$work/test.jar" -C "$work/classes" .
"$tools/d8" --min-api 28 --lib "$platform" --output "$work/extra" "$work/test.jar"
mv "$work/extra/classes.dex" "$work/classes2.dex"
jar uf "$work/raw.apk" -C "$work" classes.dex -C "$work" classes2.dex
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
    echo 'Parent rehearsal APK built with no permissions.'
    exit 0
fi
packages=$(device shell pm list packages -u "$name")
if [[ -n "$packages" ]]; then
    echo 'Rehearsal package already present. Leaving it intact.' >&2
    exit 1
fi
device install --no-incremental -t "$work/device.apk"
installed=true
result=$(device shell am instrument -w "$name/org.flaskandlamp.parent.ParentScreenTest")
echo "$result"
grep -Fq 'orientation_checks=passed' <<<"$result"
grep -Fq 'paperwork_checks=passed' <<<"$result"
grep -Fq 'milestone_checks=passed' <<<"$result"
grep -Fq 'portfolio_checks=passed' <<<"$result"
grep -Fq 'parent_checks=passed' <<<"$result"
grep -Fq 'INSTRUMENTATION_CODE: -1' <<<"$result"
