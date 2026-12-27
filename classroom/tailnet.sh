#!/bin/sh
# Run in the private Caddy companion. Refuse to initialise an empty CA.
set -eu
for file in root.crt root.key intermediate.crt intermediate.key; do
    test -s "/data/caddy/pki/authorities/local/$file" || {
        echo "Start and verify the existing HTTPS classroom first." >&2
        exit 1
    }
done
# The value is also interpolated into the Caddyfile. Accept only a numeric
# Tailscale address or a loopback address for a disposable classroom.
awk 'BEGIN {
    if (split(ENVIRON["PORTAL_IP"], a, /[.]/) != 4) exit 1
    for (i = 1; i <= 4; i++)
        if (a[i] !~ /^(0|[1-9][0-9]?[0-9]?)$/ || a[i] + 0 > 255) exit 1
    if (a[1] != 127 && !(a[1] == 100 && a[2] >= 64 && a[2] <= 127)) exit 1
}' || { echo 'Expected a Tailscale IPv4 address.' >&2; exit 1; }
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
