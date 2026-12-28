"""Exercise the pinned Caddy startup guard without publishing ports or trusting a CA."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check(folder):
    compose = (ROOT / "compose.yaml").read_text()
    image = re.search(r"image: (docker.io/library/caddy@sha256:[0-9a-f]{64})", compose)[1]
    assert 'command: ["sh", "/etc/caddy/portal.sh"]' in compose
    assert "classroom_tls:/data" in compose
    for port in (8080, 8081):
        assert f"${{PORTAL_IP:-127.0.0.1}}:{port}:{port}" in compose
    for source in ("Caddyfile", "classroom/portal.sh"):
        shutil.copyfile(ROOT / source, folder / Path(source).name)

    # The disposable container checks the two origins on its own loopback. Its
    # /data survives Caddy restarts for this test only. Never read the CA key.
    subprocess.run(["podman", "run", "--rm", "-i", "--pull=never", "--network=none",
                    "-v", f"{folder}:/etc/caddy:ro,Z", image, "sh", "-eu"], check=True,
                   timeout=60, text=True, input=r"""
deny() {
    if timeout 4 sh /etc/caddy/portal.sh >/tmp/error 2>&1; then exit 1; fi
    grep -q '^Classroom stopped' /tmp/error
}
start() {
    sh /etc/caddy/portal.sh >/tmp/log 2>&1 &
    pid=$!
}
stop() {
    kill "$pid"
    wait "$pid"
}
page() {
    curl -q --noproxy '*' --retry 6 --retry-connrefused --retry-delay 1 -fs "$@"
}

echo ready >/srv/index.html
for ip in 192.168.1.10 0.0.0.0 127.0.1 127.0.0.256 127.0.00.1 '127.0.0.1 extra'; do
    export PORTAL_IP="$ip"
    deny
done
export PORTAL_IP=127.0.0.9
export CLASSROOM_HOST=lamp.home.arpa
deny
unset CLASSROOM_HOST
start
test "$(page http://localhost:8080/)" = ready
stop
test ! -e /data/caddy/pki
touch /data/.https-required
deny
rm /data/.https-required
export AUTO_HTTPS=disable_redirects
export CLASSROOM_SITE="https://$PORTAL_IP:8080, https://localhost:8080, https://:8080"
deny
export RESOURCE_SITE="http://$PORTAL_IP:8081"
deny
export RESOURCE_SITE="https://$PORTAL_IP:8081, https://localhost:8081, https://:8081"
export CLASSROOM_HOST=lamp.home.arpa
deny
unset CLASSROOM_HOST
start
ca=/data/caddy/pki/authorities/local/root.crt
for count in 1 2 3 4 5; do
    [ ! -s "$ca" ] || break
    sleep 1
done
test "$(page --cacert "$ca" https://localhost:8080/)" = ready
for port in 8080 8081; do
    test "$(curl -qs --noproxy '*' -o /dev/null -w '%{http_code}' "http://localhost:$port/")" = 400
done
# Advance the renewal window only for this throwaway authority. Explicit
# subjects keep the accelerated policy separate from Caddy's default policy.
cat >/tmp/Caddyfile <<'CONFIG'
{
    admin off
    skip_install_trust
    auto_https disable_redirects
    renew_interval 1s
}
https://localhost:8080, https://localhost:8081 {
    tls {
        issuer internal
        renewal_window_ratio 0.9999
    }
    respond renewed
}
CONFIG
stop
cp "$ca" /tmp/first.crt
leaf=/data/caddy/certificates/local/localhost/localhost.crt
cp "$leaf" /tmp/original.crt
caddy run --config /tmp/Caddyfile >/tmp/renew 2>&1 &
pid=$!
for n in $(seq 1 25); do
    if grep -q 'certificate renewed successfully' /tmp/renew; then break; fi
    sleep 1
done
grep -q 'certificate renewed successfully' /tmp/renew
test -s "$leaf"
if cmp -s "$leaf" /tmp/original.crt; then exit 1; fi
for port in 8080 8081; do
    test "$(page --cacert /tmp/first.crt "https://localhost:$port/")" = renewed
done
stop
# Restore the stopped disposable CA and leaf data, then use the shipped configuration.
cp -a /data/caddy /tmp/stored
mv /data/caddy /data/old
cp -a /tmp/stored /data/caddy
start
test "$(page --cacert /tmp/first.crt https://localhost:8080/)" = ready
stop
test -f /data/.https-required
unset AUTO_HTTPS CLASSROOM_SITE RESOURCE_SITE
deny
# An existing HTTPS deployment predating the marker still has a local CA.
rm /data/.https-required
deny
""")
    print("Portal rejected LAN HTTP, mixed schemes and HTTPS downgrade, including legacy CA state. Renewal and recovery passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        check(Path(work))
