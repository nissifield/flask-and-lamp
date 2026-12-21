#!/bin/sh
# Read-only checks for a local installation, before or after account setup.
set -eu
base=http://127.0.0.1:8080
curl -fsS "$base/" | grep -q 'Open classroom'
curl -fsS "$base/guide.html" | grep -q 'Class coach'
curl -fsS "$base/home.css" >/dev/null
curl -fsS "$base/lamp.svg" >/dev/null
curl -fsS "$base/status/" >/dev/null
case $(curl -fsSL -o /dev/null -w '%{url_effective}' "$base/redirectuser/") in
  "$base"/*/setup/|"$base"/*/auth/) ;;
  *) echo "Expected Kolibri setup or sign-in" >&2; exit 1 ;;
esac
# The resource server has no homepage. A proxy failure would return 502.
test "$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8081/)" = 404
for port in 8080 8081; do
  test "$(curl -sS -H 'Host: invalid.example' -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/")" = 403
done
echo 'Portal and classroom checks passed'
