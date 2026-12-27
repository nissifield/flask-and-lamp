#!/bin/sh
# Run from the owner account over a private terminal, after installing the APK.
set -eu
umask 077
cd "$(dirname "$0")/.."
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || { [ "$#" -eq 2 ] && [ "$2" != "--tailscale" ] && [ "$2" != "--dual" ]; }; then
  echo 'Usage: android/pair.sh SERVER_LAN_IPV4 [--tailscale|--dual]' >&2
  exit 2
fi
qr="$HOME/.local/share/flask-and-lamp/qr"
if [ ! -x "$qr/bin/python" ]; then
  python3 -m venv "$qr"
fi
if ! "$qr/bin/python" -c 'import qrcode' 2>/dev/null; then
  "$qr/bin/python" -m pip install 'qrcode==8.2'
fi
lan=$1
shift
python3 parent/phone.py install --bind "$lan" "$@"
sleep 1
systemctl --user is-active --quiet flask-and-lamp-phone.service || {
  echo 'Check the server address and phone service before pairing.' >&2
  exit 1
}
if [ "${1:-}" = --dual ]; then set --; fi
exec "$qr/bin/python" parent/phone.py invite "$@"
