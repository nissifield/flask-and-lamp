#!/bin/sh
# Use public certificates only. Sign on the owner host.
set -eu
umask 077
[ "$#" = 3 ] || [ "$#" = 5 ] || {
    echo 'Usage: child/build.sh LAN_IP GATEWAY_CERT CLASSROOM_CA [TAIL_IP TAIL_GATEWAY_CERT]' >&2
    exit 2
}
check_address() {
    python3 -c 'from ipaddress import IPv4Address, IPv4Network
import sys
try:
    ip=IPv4Address(sys.argv[1])
    if str(ip)==sys.argv[1] and any(ip in IPv4Network(n) for n in sys.argv[2:]):
        sys.exit(0)
except ValueError:
    pass
sys.exit("Choose a canonical IPv4 address in the permitted range.")' "$@"
}
host=$1
check_address "$host" 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
mkdir -p "$work"/classes "$work"/res/raw "$work"/res/values
# Re-encode X.509 only. Never copy a combined PEM containing a private key.
openssl x509 -in "$2" -out "$work/res/raw/gateway.pem"
openssl x509 -in "$3" -out "$work/res/raw/classroom.pem"
openssl verify -CAfile "$work/res/raw/gateway.pem" -verify_ip "$host" "$work/res/raw/gateway.pem"
openssl x509 -in "$work/res/raw/classroom.pem" -noout -ext basicConstraints | grep -q 'CA:TRUE'
tail_host=
if [ "$#" = 5 ]; then
    tail_host=$4
    check_address "$tail_host" 100.64.0.0/10
    cert=$work/res/raw/tail_gateway.pem
    openssl x509 -in "$5" -out "$cert"
    openssl verify -CAfile "$cert" -verify_ip "$tail_host" "$cert"
    if cmp -s "$work/res/raw/gateway.pem" "$cert"; then
        echo 'Use a separate Tailscale gateway certificate.' >&2
        exit 2
    fi
else
    # Keep the resource ID available without bundling a second certificate.
    echo '<resources><item type="raw" name="tail_gateway">@null</item></resources>' > "$work/res/values/no_tail.xml"
fi
cd "$(dirname "$0")"
cp -r res/xml ../android/res/drawable "$work/res/"
cp ../android/res/values/styles.xml "$work/res/values/"
printf '<resources><string name="server" translatable="false">%s</string><string name="tail_server" translatable="false">%s</string></resources>\n' "$host" "$tail_host" > "$work/res/values/host.xml"
sdk=${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}
tools=$sdk/build-tools/35.0.0
platform=$sdk/platforms/android-35/android.jar
mkdir -p build
"$tools/aapt2" compile --dir "$work/res" -o "$work/res.zip"
"$tools/aapt2" link -o "$work/raw.apk" -I "$platform" --manifest AndroidManifest.xml --java "$work/java" "$work/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" -d "$work/classes" "$work/java/org/flaskandlamp/child/R.java" src/org/flaskandlamp/child/*.java
jar cf "$work/app.jar" -C "$work/classes" .
"$tools/d8" --min-api 28 --lib "$platform" --output "$work" "$work/app.jar"
# Keep the ZIP timestamp independent of the build time and local time zone.
TZ=UTC touch -t 198001010000.02 "$work/classes.dex"
TZ=UTC jar uf "$work/raw.apk" -C "$work" classes.dex
"$tools/zipalign" -f 4 "$work/raw.apk" build/My-Lamp-unsigned.apk
