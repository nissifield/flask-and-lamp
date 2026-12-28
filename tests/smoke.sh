#!/bin/sh
# Read-only checks for a local installation, before or after account setup.
set -eu
host=${PORTAL_IP:-127.0.0.1}
scheme=${PORTAL_SCHEME:-http}
case $scheme in
  http|https) ;;
  *) echo "Expected PORTAL_SCHEME=http or https" >&2; exit 1 ;;
esac
base=$scheme://$host:8080
home_page=$(curl -fsS "$base/")
printf '%s\n' "$home_page" | grep -F 'Open classroom' >/dev/null
printf '%s\n' "$home_page" | grep -F 'href="/family/"' >/dev/null
curl -fsS "$base/family/" | grep -F 'OpenWrt' >/dev/null
curl -fsS "$base/family/family.js" | grep -F 'WebsiteFilter' >/dev/null
curl -fsS "$base/family/family.css" >/dev/null
curl -fsS "$base/preview/" >/dev/null
curl -fsS "$base/preview/tour.js" >/dev/null
curl -fsS "$base/preview/score.png" >/dev/null
curl -fsS "$base/garden.html" | grep -F "Present your plan" >/dev/null
curl -fsS "$base/providers.html" | grep -F "sample-collection-correction.json" >/dev/null
for pack in sample-collection sample-collection-correction; do
  curl -fsS "$base/$pack.json" | grep -F "collection-1" >/dev/null
done
curl -fsS "$base/term.html" | grep -F "Welcome to Willow Bend" >/dev/null
curl -fsS "$base/term-two.html" | grep -F "Harbour Lights" >/dev/null
curl -fsS "$base/term-three.html" | grep -F "The Clockwork Fair" >/dev/null
curl -fsS "$base/term-four.html" | grep -F "Mountain Mail" >/dev/null
curl -fsS "$base/term.css" | grep -F ".weeklinks" >/dev/null
curl -fsS "$base/planning.html" | grep -F "Plan my week" >/dev/null
curl -fsS "$base/coop.html" | grep -F "Start a Christian learning co-op" >/dev/null
curl -fsS "$base/coop.css" >/dev/null
curl -fsS "$base/assessment.html" | grep -F "Paper review" >/dev/null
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
destination=$(curl -fsSL --proto-redir "=$scheme" -o /dev/null -w '%{url_effective}' "$base/redirectuser/")
case $destination in
  "$base"/*/setup/|"$base"/*/auth/) ;;
  *) echo "Expected Kolibri setup or sign-in" >&2; exit 1 ;;
esac
# The resource server has no homepage. A proxy failure would return 502.
test "$(curl -sS -o /dev/null -w '%{http_code}' "$scheme://$host:8081/")" = 404
for port in 8080 8081; do
  test "$(curl -sS -H 'Host: invalid.example' -o /dev/null -w '%{http_code}' "$scheme://$host:$port/")" = 403
  if [ "$scheme" = https ]; then
    # Plain HTTP must fail closed on both TLS ports.
    test "$(curl -sS -o /dev/null -w '%{http_code}' "http://$host:$port/")" = 400
  fi
done
if [ "$scheme" = https ]; then
  # Check the CSRF cookie without signing in or writing the token to disk.
  curl -fsS -X OPTIONS -D - -o /dev/null "$base/api/auth/session/" |
    grep -Ei '^set-cookie: kolibri_csrftoken=.*; *secure([;[:space:]]|$)' >/dev/null
fi
echo 'Portal and classroom checks passed'
