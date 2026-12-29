#!/bin/sh
# Build a locally signed pilot APK with Android SDK Build Tools 35 and JDK 17.
set -eu
umask 077
caller=$PWD
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:?Set ANDROID_HOME to your Android SDK}
tools=$sdk/build-tools/35.0.0
platform=$sdk/platforms/android-35/android.jar
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
out=build
unsigned=no
manifest=AndroidManifest.xml
usage() {
  echo "Usage: android/build.sh [--unsigned [--routes LAN_IP LAN_CERT TAIL_IP TAIL_CERT]|--tailnet-test]" >&2
  exit 2
}
case "${1:-}" in
  --tailnet-test)
    # Separate app storage and Keystore namespace preserve the LAN pilot pairing.
    out=build/tailnet-test
    manifest="$work/AndroidManifest.xml"
    sed 's/android:label="Flask and Lamp"/android:label="Lamp Tailnet Test"/' AndroidManifest.xml > "$manifest"
    set -- --rename-manifest-package org.flaskandlamp.parent.tailtest
    ;;
  --unsigned)
    unsigned=yes
    shift
    if [ "$#" -gt 0 ]; then
      [ "$#" -eq 5 ] && [ "$1" = --routes ] || usage
      shift
      out=build/household
      mkdir -p "$work/assets"
      script="$PWD/route_asset.py"
      (cd "$caller" && python3 "$script" "$@") > "$work/assets/server-routes.txt"
      echo "Private build with gateway addresses. Keep the household APK private." >&2
    fi
    set --
    ;;
  "") set -- ;;
  *) usage ;;
esac
mkdir -p "$work"/classes "$work"/assets "$out"
cache=${XDG_CACHE_HOME:-$HOME/.cache}/flask-and-lamp
mkdir -p "$cache"
zxing=$cache/core-3.5.3.jar
verify_decoder() {
  printf '%s\n' "8d8064c1636fdaef7189dd9055c7d59950a8940a12f2293956446ec3c109fd82  $zxing" | sha256sum -c -
}
if [ ! -f "$zxing" ] || ! verify_decoder >/dev/null 2>&1; then
  # Stage beside the cache so concurrent builds only see complete, verified files.
  (
    target=$zxing
    zxing=$(mktemp "$target.XXXXXX")
    trap 'rm -f "$zxing"' EXIT
    echo "Fetching ZXing Core from Maven Central. The cached file is missing or invalid." >&2
    curl -fsSL --retry 3 --retry-max-time 90 --connect-timeout 10 --max-time 45 \
      https://repo.maven.apache.org/maven2/com/google/zxing/core/3.5.3/core-3.5.3.jar -o "$zxing"
    verify_decoder
    mv -f "$zxing" "$target"
  )
fi
cp ../parent/providers.js ../parent/learning.js ../parent/app.js ../parent/app.css ../portal/theme.css ../portal/theme.js ../portal/lamp.svg bridge.js NOTICE "$work/assets/"
sed 's|<script src="/app.js"|<script src="/bridge.js" defer></script><script src="/app.js"|' ../parent/index.html > "$work/assets/index.html"
"$tools/aapt2" compile --dir res -o "$work/res.zip"
"$tools/aapt2" link -o "$work/raw.apk" -I "$platform" --manifest "$manifest" "$@" --java "$work/java" -A "$work/assets" "$work/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" -classpath "$zxing" -d "$work/classes" "$work"/java/org/flaskandlamp/parent/R.java src/org/flaskandlamp/parent/*.java
jar cf "$work/app.jar" -C "$work/classes" .
"$tools/d8" --min-api 28 --lib "$platform" --output "$work" "$work/app.jar" "$zxing"
# Keep the ZIP timestamp independent of the build time and local time zone.
TZ=UTC touch -t 198001010000.02 "$work/classes.dex"
TZ=UTC jar uf "$work/raw.apk" -C "$work" classes.dex
"$tools/zipalign" -f 4 "$work/raw.apk" "$work/aligned.apk"
# A workstation can compile here and leave signing to the original pilot host.
if [ "${unsigned:-no}" = yes ]; then
  cp "$work/aligned.apk" "$out/Flask-and-Lamp-unsigned.apk"
  exit 0
fi
keys=${XDG_DATA_HOME:-$HOME/.local/share}/flask-and-lamp/android-signing
mkdir -p "$keys"
if [ ! -f "$keys/pilot.p12" ]; then
  openssl rand -hex 32 > "$keys/pass"
  keytool -genkeypair -keystore "$keys/pilot.p12" -alias lamp -storepass:file "$keys/pass" -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=Flask and Lamp local pilot'
fi
apk="$out/Flask-and-Lamp.apk"
"$tools/apksigner" sign --ks "$keys/pilot.p12" --ks-pass "file:$keys/pass" --out "$apk" "$work/aligned.apk"
"$tools/apksigner" verify --print-certs "$apk"
sha256sum "$apk" > "$apk.sha256"
cat "$apk.sha256"
