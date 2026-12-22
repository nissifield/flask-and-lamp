#!/bin/sh
# Read-only checks for a local installation, before or after account setup.
set -eu
host=${PORTAL_IP:-127.0.0.1}
base=http://$host:8080
home_page=$(curl -fsS "$base/")
printf '%s\n' "$home_page" | grep -F 'Open classroom' >/dev/null
printf '%s\n' "$home_page" | grep -F 'href="/family/"' >/dev/null
curl -fsS "$base/family/" | grep -F 'OpenWrt' >/dev/null
curl -fsS "$base/family/family.js" | grep -F 'WebsiteFilter' >/dev/null
curl -fsS "$base/family/family.css" >/dev/null
curl -fsS "$base/preview/" >/dev/null
curl -fsS "$base/preview/tour.js" >/dev/null
curl -fsS "$base/preview/score.png" >/dev/null
lessons=$(curl -fsS "$base/lessons.html")
printf '%s\n' "$lessons" | grep -F 'The Good Samaritan' >/dev/null
curl -fsS "$base/lessons.css" >/dev/null
guide=$(curl -fsS "$base/guide.html")
for step in 'Class coach' 'Device → Settings' 'Manage resources' 'Visible to learners' 'Sign out' 'Coach → Lessons'; do
  printf '%s\n' "$guide" | grep -Fq "$step" || { echo "Missing guide step: $step" >&2; exit 1; }
done
curl -fsS "$base/home.css" >/dev/null
curl -fsS "$base/lamp.svg" >/dev/null
curl -fsS "$base/status/" >/dev/null
case $(curl -fsSL -o /dev/null -w '%{url_effective}' "$base/redirectuser/") in
  "$base"/*/setup/|"$base"/*/auth/) ;;
  *) echo "Expected Kolibri setup or sign-in" >&2; exit 1 ;;
esac
# The resource server has no homepage. A proxy failure would return 502.
test "$(curl -sS -o /dev/null -w '%{http_code}' "http://$host:8081/")" = 404
for port in 8080 8081; do
  test "$(curl -sS -H 'Host: invalid.example' -o /dev/null -w '%{http_code}' "http://$host:$port/")" = 403
done
echo 'Portal and classroom checks passed'
