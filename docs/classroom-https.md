# Encrypted classroom on the home LAN

The classroom uses port 8080. Embedded activities use a separate origin on port 8081. Enable HTTPS on both ports together and use the same address on each. The planner and Android gateway keep their own authentication and certificates. Keep all three services private.

## Choose the right setup

- **New classroom on one computer** · Run `python3 classroom/start.py` and choose **2**. This starts both HTTPS ports on loopback, checks the classroom and exports the public certificate. [Trust this classroom](first-run.md#trust-this-classroom) before signing in.
- **Another household device** · Set up the accounts locally first. Follow the steps below to enable a specific home address. Changing the address is a separate decision.
- **Optional name** · After HTTPS works, use [a name such as lamp.home.arpa or your own certificate](classroom-names.md). The guide explains private DNS and renewing certificates you supply.

The base Compose file alone supports a disposable HTTP preview on IPv4 loopback. Keep it on that computer with fictional data. The portal refuses LAN HTTP. Once the project has used HTTPS, its certificate volume also prevents returning to an HTTP preview by dropping the override. Keep that volume and the original project name. A new volume cannot remember prior use.

## Switch an existing classroom

Have everyone sign out. Keep a verified classroom backup, the original Compose settings and an independent way to reach the server. Keep the same project directory, engine, Linux user and project name. A different project creates empty storage.

For home Wi-Fi, set `PORTAL_IP` in the project’s `.env` to the computer’s reserved private IPv4 address, for example `PORTAL_IP=192.168.1.42`. Preserve any other settings. Check that your shell has no conflicting overrides. Leave the address unset to stay on this computer only. Keep both ports private and disable port forwarding. Use the same Compose files on future starts. Preserve any existing LAN override before the HTTPS file.

### Rootless Podman

On an existing, running classroom, recreate only the portal. Replace the example address with the one in your settings. For a host-only setup use `127.0.0.1`. Stop on any error.

```sh
podman-compose -f compose.yaml -f compose.https.yaml up -d --no-deps --force-recreate --wait --wait-timeout 180 portal
python3 classroom/certificate.py --host 192.168.1.42
```

For a custom project use the original `-p` option and pass the same name to `certificate.py --project`. The helper checks both bindings and verifies the two HTTPS endpoints. It saves only the public root at `~/.local/share/flask-and-lamp/classroom.crt`. If that file already exists, its certificate must match. The helper never changes a client trust store. After a restart repeat the check with the same address.

### Docker Compose

For a running Docker installation, append `:compose.https.yaml` to the existing `COMPOSE_FILE` in `.env`, or set `COMPOSE_FILE=compose.yaml:compose.https.yaml` if using only the base file. Check the address first. Keep any earlier certificate for comparison.

```sh
set -eu
umask 077
ip=192.168.1.42
mkdir -p "$HOME/.local/share/flask-and-lamp"
ca="$HOME/.local/share/flask-and-lamp/classroom.crt"
candidate=$(mktemp "$ca.XXXXXXXX")
trap 'rm -- "$candidate"' EXIT
docker compose config -q
docker compose up -d --no-deps --force-recreate --wait --wait-timeout 180 portal
docker compose exec -T portal cat /data/caddy/pki/authorities/local/root.crt > "$candidate"
openssl x509 -in "$candidate" -noout -fingerprint -sha256
PORTAL_SCHEME=https PORTAL_IP="$ip" CURL_CA_BUNDLE="$candidate" sh tests/smoke.sh
if test -e "$ca"; then cmp "$candidate" "$ca"; else ln "$candidate" "$ca"; fi
```

A failed comparison requires investigation before changing any trusted certificate.

## Open the classroom

Transfer only the public `classroom.crt` through a trusted channel such as an existing authenticated SSH connection. Compare its SHA-256 fingerprint with the value displayed on the server. A trusted CA can issue certificates for other sites too. Prefer a dedicated browser profile. In Firefox, open Settings → Privacy & Security → Certificates → View Certificates → Authorities, import the certificate there and trust it for websites. Use this profile only for the classroom. Remove the trust entry when retiring the server.

Bookmark `https://192.168.1.42:8080/` with the actual address. Plain HTTP requests will fail. If the browser warns, stop and check the address, clock and trusted certificate before signing in. For an SSH tunnel that forwards both ports, use `https://localhost:8080/`. A numeric loopback address can select the LAN certificate instead. Confirm the lesson opens, then sign out.

## Recovery

[Caddy local HTTPS](https://caddyserver.com/docs/automatic-https#local-https) renews server certificates using the private authority in the `classroom_tls` volume. The configuration [skips automatic trust installation](https://caddyserver.com/docs/caddyfile/options#skip-install-trust). Protect a backup of the **entire** volume alongside the classroom database backup. Keep it off public repositories, shared drives and client devices. Preserve both volumes when recreating containers. Never use `down -v` on a household installation.

For recovery, restore the matching volumes and Compose settings before starting the services. Test with the previously exported public certificate. A changed issuer warrants investigation. If an override is missing, restart with the original HTTPS files. If the root changed unexpectedly, stop and recover the matching certificate volume from trusted storage. Never delete the marker or reset trust to bypass the check.

For rootless Podman, stop the whole project before exporting either volume. Alongside the [classroom backup](recovery.md), export `flask-and-lamp_classroom_tls` with `podman volume export` to private encrypted storage. This archive contains signing keys. Keep it separate from the public certificate. Restore with `podman volume import` into a newly created empty volume named for the recovery project, before starting its portal. Verify the restored service with the saved public root and check a known classroom result. Keep the original offline during a restore. The database archive alone cannot recover trust.

## Rehearse with fictional accounts

Run `python3 tests/https_guard.py` after pulling the pinned Caddy image with Podman. This uses an isolated container and a temporary renewal window. It verifies that a renewed certificate and restored server still work with the original root. Production renewal settings are unchanged.

Use a new disposable project on an unused loopback address, never a household stack. Provision the starter classroom, enable the override and check both origins as above. For a fresh quiz and learner, run the following on Linux with Playwright Chromium and NSS certutil installed. This submits the quiz, checks the coach report and signs out. It creates its own temporary browser trust database.

```sh
python3 tests/pilot.py --https-browser 127.0.0.29 --ca "$ca" --accounts "$disposable_accounts"
```

## Optional private Tailscale access

First verify the existing LAN classroom with HTTPS, complete Kolibri setup and save its public CA as above. Keep the LAN Compose files and address unchanged. A separate Caddy process uses the same Kolibri service, lessons and CA. Each process can present its own address certificate to numeric clients that omit the TLS server name. Both routes still require the usual classroom sign-in for private lessons. Sign in separately on each address.

Use a Linux server with a working `tailscale0` device, a persistent systemd user manager, `ip`, `ss`, `curl`, Python 3 and `/usr/lib/systemd/systemd-socket-proxyd`. Restrict tailnet access to the intended family devices on TCP 8080 and 8081. Keep both ports off the public internet. Leave Tailscale Funnel and router port forwarding off. This setup needs no Tailscale Serve configuration.

From the project directory, set `CLASSROOM_PROJECT` to the original Compose project name. The companion expects the existing `<project>_default` network and `<project>_classroom_tls` volume. It refuses an empty authority. Use the same container engine and account as the LAN deployment. Run this as the service owner.

```sh
set -eu
export CLASSROOM_PROJECT=flask-and-lamp
TAIL_IP=$(tailscale ip -4)
export TAIL_IP
ca="$HOME/.local/share/flask-and-lamp/classroom.crt"
docker compose -p flask-and-lamp-tailnet -f compose.tailnet.yaml up -d --wait --wait-timeout 90
python3 classroom/tailnet.py "$TAIL_IP" --ca "$ca"
systemctl --user daemon-reload
systemctl --user enable --now flask-and-lamp-classroom@8080.socket flask-and-lamp-classroom@8081.socket flask-and-lamp-classroom-watch.timer
ss -Hln4t | grep -F "$TAIL_IP%tailscale0:"
```

For rootless Podman substitute `podman-compose` for `docker compose`. Check that both 8080 and 8081 show the exact server address with `%tailscale0`. The companion publishes only on 127.0.0.1 ports 18080 and 18081. The [device-bound user sockets](https://www.freedesktop.org/software/systemd/man/latest/systemd.socket.html#BindToDevice=) [forward encrypted TCP](https://www.freedesktop.org/software/systemd/man/latest/systemd-socket-proxyd.html) to those two loopback ports. A user timer checks each minute for missing listeners after a delayed start or interface replacement. It acts only when the original address is present on `tailscale0`. Check `loginctl show-user "$USER" -p Linger` to verify that the user manager remains available after sign-out.

From an authorized tailnet device, open `https://<server-tail-IP>:8080/` using the same verified classroom CA. Open a lesson and embedded activity and sign out. On the LAN, verify the original bookmark still works. An offline tailnet does not stop the LAN classroom.

### Turn off remote classroom access

Disable the watch timer before stopping the sockets. Run these commands with the same environment as above before taking the LAN project down or changing the Tailscale address.

```sh
systemctl --user disable --now flask-and-lamp-classroom-watch.timer
systemctl --user disable --now flask-and-lamp-classroom@8080.socket flask-and-lamp-classroom@8081.socket
docker compose -p flask-and-lamp-tailnet -f compose.tailnet.yaml down
```

The helper refuses to replace differing unit files. When changing addresses, first stop remote access and move the four old `flask-and-lamp-classroom` unit files out of `~/.config/systemd/user/` for review. Repeat setup with the new address. Keep the existing LAN CA.

For an isolated Linux rehearsal, run `python3 tests/classroom_tailnet.py` with rootless Podman, podman-compose and a user systemd manager. Add `--lessons` with Chromium, Playwright and NSS certutil installed for the fictional learner and coach exercise. The test uses temporary loopback sockets and a synthetic tailnet certificate. It makes no changes to Tailscale or the browser trust store.
