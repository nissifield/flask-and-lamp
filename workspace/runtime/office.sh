#!/bin/sh
set -eu
# The connector's origin is the sole URL allow-list entry. Keep the built-in
# private and metadata address protections for other requests.
conf="$EO_CONF/local.json"
jq '.externalRequest.directIfIn.allowList=["https://files.test:18443/"]
    | .externalRequest.action.allow=false' "$conf" > "$conf.lamp"
cat "$conf.lamp" > "$conf"
rm "$conf.lamp"
export NODE_EXTRA_CA_CERTS=/usr/local/share/ca-certificates/lamp-test.crt
install -m 644 /tmp/lab/ca.pem /usr/local/share/ca-certificates/lamp-test.crt
update-ca-certificates >/dev/null 2>&1
JWT_SECRET=$(cat /tmp/lab/key)
export JWT_SECRET JWT_HEADER=AuthorizationJWT PLUGINS_ENABLED=false
rm /tmp/lab/key
exec /entrypoint.sh
