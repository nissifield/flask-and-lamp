#!/bin/sh
# Run before Caddy binds either the classroom or the resource port.
set -eu
refuse() {
    echo "Classroom stopped. $1 See docs/classroom-https.md." >&2
    exit 1
}

# Compose uses PORTAL_IP for both published ports. The same value is substituted
# into Caddy's configuration, so accept only an unambiguous numeric address.
awk 'BEGIN {
    if (split(ENVIRON["PORTAL_IP"], a, /[.]/) != 4) exit 1
    for (i = 1; i <= 4; i++)
        if (a[i] !~ /^(0|[1-9][0-9]?[0-9]?)$/ || a[i] + 0 > 255) exit 1
    if (a[1] == 0 || a[1] >= 224) exit 1
}' || refuse 'Choose a specific IPv4 address.'
case ${LOOPBACK_HOST:-} in
    ''|127.0.0.1) ;;
    *) refuse 'Invalid loopback host.' ;;
esac

if [ -z "${AUTO_HTTPS:-}${CLASSROOM_SITE:-}${RESOURCE_SITE:-}" ]; then
    case $PORTAL_IP in
        127.*) ;;
        *) refuse 'Use compose.https.yaml for access from another device.' ;;
    esac
    if [ -e /data/.https-required ] || [ -e /data/caddy/pki ]; then
        refuse 'This project requires compose.https.yaml. Keep the original certificate volume.'
    fi
    [ -z "${CLASSROOM_HOST:-}" ] || refuse 'Named access requires compose.https.yaml.'
    # Caddy can initialise a local CA even for a cleartext preview. Keep
    # preview data out of the persistent HTTPS volume.
    export XDG_DATA_HOME=/tmp/preview
else
    [ "${AUTO_HTTPS:-}" = disable_redirects ] &&
    [ "${CLASSROOM_SITE:-}" = "https://$PORTAL_IP:8080, https://localhost:8080, https://:8080" ] &&
    [ "${RESOURCE_SITE:-}" = "https://$PORTAL_IP:8081, https://localhost:8081, https://:8081" ] ||
        refuse 'Enable both HTTPS origins together using compose.https.yaml.'
    case ${CLASSROOM_HOST:-} in
        *[!a-z0-9.-]*) refuse 'Invalid classroom name.' ;;
    esac
    if [ -n "${CLASSROOM_HOST:-}" ]; then
        [ -s /etc/caddy/names/host.caddy ] || refuse 'Missing named site configuration.'
    fi
    case ${CLASSROOM_TLS:-internal} in
        internal|'/etc/caddy/fullchain.pem /etc/caddy/privkey.pem') ;;
        *) refuse 'Invalid named certificate configuration.' ;;
    esac
    touch /data/.https-required
fi

for site in /etc/caddy/names/*.caddy; do
    if [ -e "$site" ] && [ -z "${CLASSROOM_HOST:-}" ]; then
        refuse 'A named site requires a configured HTTPS hostname.'
    fi
done
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
