#!/bin/sh
# A household-specific build uses only the two public certificates. Sign on the owner host.
set -eu
umask 077
[ "$#" = 3 ] || { echo 'Usage: child/build.sh LAN_IP GATEWAY_CERT CLASSROOM_CA' >&2; exit 2; }
host=$(python3 -c 'from ipaddress import IPv4Address, IPv4Network
import sys
ip=IPv4Address(sys.argv[1])
if not any(ip in IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
    sys.exit("Choose a private IPv4 address")
print(ip)' "$1")
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
mkdir -p "$work"/classes "$work"/res/raw "$work"/res/values
# Re-encode X.509 only. Never copy a combined PEM containing a private key.
openssl x509 -in "$2" -out "$work/res/raw/gateway.pem"
openssl x509 -in "$3" -out "$work/res/raw/classroom.pem"
openssl verify -CAfile "$work/res/raw/gateway.pem" -verify_ip "$host" "$work/res/raw/gateway.pem"
openssl x509 -in "$work/res/raw/classroom.pem" -noout -ext basicConstraints | grep -q 'CA:TRUE'
cd "$(dirname "$0")"
cp -r res/xml ../android/res/drawable "$work/res/"
cp ../android/res/values/styles.xml "$work/res/values/"
printf '<resources><string name="server" translatable="false">%s</string></resources>\n' "$host" > "$work/res/values/host.xml"
sdk=${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}
tools=$sdk/build-tools/35.0.0
platform=$sdk/platforms/android-35/android.jar
mkdir -p build
"$tools/aapt2" compile --dir "$work/res" -o "$work/res.zip"
"$tools/aapt2" link -o "$work/raw.apk" -I "$platform" --manifest AndroidManifest.xml --java "$work/java" "$work/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" -d "$work/classes" "$work/java/org/flaskandlamp/child/R.java" src/org/flaskandlamp/child/*.java
jar cf "$work/app.jar" -C "$work/classes" .
"$tools/d8" --min-api 28 --lib "$platform" --output "$work" "$work/app.jar"
jar uf "$work/raw.apk" -C "$work" classes.dex
"$tools/zipalign" -f 4 "$work/raw.apk" build/My-Lamp-unsigned.apk
