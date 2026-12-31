# Encrypted classroom on the home LAN

**Ubuntu desktop installer** · The [desktop app](desktop-install.md) opens its own temporary Firefox profile on this computer. Leave its certificate and network settings alone. The commands here are for a separate Compose installation.

**On one computer?** [Verify the classroom in a separate browser profile](first-run.md#trust-this-classroom). Leave network settings alone.

**Adding a device?** [Choose the connection](#choose-the-right-setup), [check the public certificate](#check-the-public-certificate) and [open a lesson on the second device](#open-the-classroom). For a warning or unexpected change, [stop and check recovery](#recovery). [Tailscale](#optional-private-tailscale-access) is optional.

The classroom uses port 8080. Embedded activities use a separate origin on port 8081. Enable HTTPS on both ports together and use the same address on each. The planner and Android gateway keep their own authentication and certificates. Keep all three services private.

## Choose the right setup

- **New demo on one computer** · In a prepared Git checkout, run `python3 -B classroom/start.py` and choose **2**. This starts both HTTPS ports on loopback, checks the classroom and exports the public certificate. [Trust this classroom](first-run.md#trust-this-classroom) before signing in.
- **Another household device** · Set up the accounts locally first. Follow the steps below to enable a specific home address. Changing the address is a separate decision.
- **Optional name** · After HTTPS works, use [a name such as lamp.home.arpa or your own certificate](classroom-names.md). The guide explains private DNS and renewing certificates you supply.

The base Compose file alone supports a disposable HTTP preview on IPv4 loopback. Keep it on that computer with fictional data. The portal refuses LAN HTTP. Once the project has used HTTPS, its certificate volume also prevents returning to an HTTP preview by dropping the override. Keep that volume and the original project name. A new volume cannot remember prior use.

## Switch an existing classroom

Use the steps below only if another device needs access or you are upgrading an existing HTTP preview. Have everyone sign out. Keep a verified classroom backup, the original Compose settings and an independent way to reach the server. Keep the same project directory, engine, Linux user and project name. Before changing an existing HTTPS setup, check that the original `classroom.crt` and fingerprint are available. A different project creates empty storage.

A portable kit expects an unchanged folder. Adding `.env` there will break verification. Keep that trial local.

For a standard Git installation on home Wi-Fi, set `PORTAL_IP` in the project’s `.env` to the computer’s reserved private IPv4 address, for example `PORTAL_IP=192.168.1.42`. Preserve any other settings. Check that your shell has no conflicting overrides. After you set this address, the local start guide will detect a custom configuration. Use the commands below with your actual address for the shared classroom. Leave the address unset to stay on this computer only. Keep both ports private and disable port forwarding. Use the same Compose files on future starts. Preserve any existing LAN override before the HTTPS file.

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

## Check the public certificate

Use this check if the browser cannot find the exported file or you are preparing a second computer.

1. On the classroom computer, check the **Verified both HTTPS ports** message and its SHA-256 fingerprint. For Docker, use the OpenSSL fingerprint only after the smoke test and any comparison with the saved certificate succeed. Keep the terminal visible. If the original public certificate is missing or has changed on an existing classroom, stop and follow [recovery](#recovery).
2. In Ubuntu Files, press **Ctrl+L**, enter `~/.local/share/flask-and-lamp/` and press Enter. Copy **only** `classroom.crt` into a new, empty folder in Documents if the browser cannot open a hidden folder. Keep the original. Never copy the whole folder, login file, backup or private key to the second computer.
3. For a second computer, transfer only this public file using a trusted method such as a personal USB drive. Verify the copy against the **original computer's terminal**. Use the certificate details in Firefox, or open Terminal in the folder containing the copy and [display the fingerprint with OpenSSL](https://docs.openssl.org/master/man1/openssl-x509/).

   ```sh
   openssl x509 -in classroom.crt -noout -fingerprint -sha256
   ```

4. Compare all 32 pairs of characters. Ignore differences in capitalisation and separators. A mismatch can mean the wrong classroom, a replaced file or a different signing authority. **Cancel** if they differ or you cannot compare. Check with the original installer. Never dismiss a browser warning or replace the trusted root just to reconnect.

## Open the classroom

Use [the School profile instructions](first-run.md#trust-this-classroom) on each computer. Trust the verified public certificate for websites only in that profile. A root can issue certificates for other websites. Browser trust is manual. Phone apps use separate setup instructions.

On a second computer connected to the home network, bookmark `https://192.168.1.42:8080/` with the actual address. Here `localhost` would mean the second computer itself. Open a downloaded activity as well as the classroom. If a warning appears, stop before signing in. Check the clock, original address, profile and whether the server still verifies both ports. If the address changed, have the owner check the reservation and the [portal settings](#switch-an-existing-classroom). Plain HTTP will fail. For an SSH tunnel that forwards both ports, use `https://localhost:8080/`. A numeric loopback address can select the LAN certificate instead. Sign out when finished.

**When retiring a device or classroom**, sign out. In each School profile open **Settings → Privacy & Security → Certificates → View Certificates → Authorities**. Identify the classroom root by its saved fingerprint, then use **Delete or Distrust** for that entry. Removing a downloaded file alone leaves browser trust in place.

## Recovery

[Caddy local HTTPS](https://caddyserver.com/docs/automatic-https#local-https) renews server certificates using the private authority in the `classroom_tls` volume. The configuration [skips automatic trust installation](https://caddyserver.com/docs/caddyfile/options#skip-install-trust). Protect a backup of the **entire** volume alongside the classroom database backup. Keep it off public repositories, shared drives and client devices. Preserve both volumes when recreating containers. Never use `down -v` on a household installation.

For recovery, restore the matching volumes and Compose settings before starting the services. Test with the previously exported public certificate. A changed issuer warrants investigation. If an override is missing, restart with the original HTTPS files. If the root changed unexpectedly, stop and recover the matching certificate volume from trusted storage. Never delete the marker or reset trust to bypass the check.

For the default local HTTPS classroom with a saved private planner, [make all three encrypted copies](recovery.md#make-the-three-copies). Keep browser downloads and original work separately.

For a manual rootless Podman backup, stop the whole project before exporting either volume. Alongside the [classroom backup](recovery.md), export `flask-and-lamp_classroom_tls` with `podman volume export` to private encrypted storage. Use the correct project prefix if you changed the name. The exported archive is **unencrypted** and contains signing keys. Keep it separate from the public certificate. Restore with `podman volume import` into a newly created empty volume named for the recovery project, before starting its portal. Verify the restored service with the saved public root and check a known classroom result. Keep the original offline during a restore. A saved public `classroom.crt` alone cannot rebuild the authority. The database archive alone cannot recover trust.

## Rehearse with fictional accounts

Run `python3 tests/https_guard.py` after pulling the pinned Caddy image with Podman. This uses an isolated container and a temporary renewal window. It verifies that a renewed certificate and restored server still work with the original root. Production renewal settings are unchanged.

Use a new disposable project on an unused loopback address, never a household stack. Provision the starter classroom, enable the override and check both origins as above. For a fresh quiz and learner, run the following on Linux with Playwright Chromium and NSS certutil installed. This submits the quiz, checks the coach report and signs out. It creates its own temporary browser trust database.

```sh
python3 tests/pilot.py --https-browser 127.0.0.29 --ca "$ca" --accounts "$disposable_accounts"
```

## Optional private Tailscale access

**This shares the existing classroom and its records.** Use a separate installation with fictional accounts for a demonstration.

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

For rootless Podman substitute `podman-compose` for `docker compose` in both startup and shutdown commands. Check that both 8080 and 8081 show the exact server address with `%tailscale0`. The companion publishes only on 127.0.0.1 ports 18080 and 18081. The [device-bound user sockets](https://www.freedesktop.org/software/systemd/man/latest/systemd.socket.html#BindToDevice=) [forward encrypted TCP](https://www.freedesktop.org/software/systemd/man/latest/systemd-socket-proxyd.html) to those two loopback ports. A user timer checks each minute for missing listeners after a delayed start or interface replacement. It acts only when the original address is present on `tailscale0`. Check `loginctl show-user "$USER" -p Linger` to verify that the user manager remains available after sign-out.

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
