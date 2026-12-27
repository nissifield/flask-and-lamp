# Encrypted classroom on the home LAN

The classroom uses port 8080. Embedded activities use a separate origin on port 8081. Enable HTTPS on both ports together and use the same address on each. The planner and Android gateway keep their own authentication and certificates. Keep all three services private.

## Switch an existing classroom

Have everyone sign out first. Keep a verified classroom backup, a copy of the current Compose settings and an independent way to reach the server. Use the same project directory, engine and project name as the existing installation. A different project will create empty volumes.

For Docker Compose, keep the existing `PORTAL_IP` value in `.env`. Append `:compose.https.yaml` to the existing `COMPOSE_FILE` there, or set `COMPOSE_FILE=compose.yaml:compose.https.yaml` if there is no override. Preserve `compose.lan.yaml` if already present. Use the LAN address below in place of the example.

```sh
set -eu
umask 077
ip=192.168.1.42
mkdir -p "$HOME/.local/share/flask-and-lamp"
ca="$HOME/.local/share/flask-and-lamp/classroom.crt"
docker compose config -q
docker compose up -d --no-deps --force-recreate --wait --wait-timeout 180 portal
docker compose exec -T portal cat /data/caddy/pki/authorities/local/root.crt > "$ca"
openssl x509 -in "$ca" -noout -fingerprint -sha256
PORTAL_SCHEME=https PORTAL_IP="$ip" CURL_CA_BUNDLE="$ca" sh tests/smoke.sh
```

For rootless Podman, use `podman-compose -f compose.yaml -f compose.https.yaml` for each Compose command, keeping additional overrides in order. On a fresh disposable stack, start both services with `up -d --wait --wait-timeout 180`. Keep using the same files on future starts and restores.

## Open the classroom

Transfer only the public `classroom.crt` through a trusted channel such as an existing authenticated SSH connection. Compare its SHA-256 fingerprint with the value displayed on the server. A trusted CA can issue certificates for other sites too. Prefer a dedicated browser profile. In Firefox, open Settings → Privacy & Security → Certificates → View Certificates → Authorities, import the certificate there and trust it for websites. Use this profile only for the classroom. Remove the trust entry when retiring the server.

Bookmark `https://192.168.1.42:8080/` with the actual address. Plain HTTP requests will fail. If the browser warns, stop and check the address, clock and trusted certificate before signing in. For an SSH tunnel that forwards both ports, use `https://localhost:8080/`. A numeric loopback address can select the LAN certificate instead. Confirm the lesson opens, then sign out.

## Recovery

[Caddy local HTTPS](https://caddyserver.com/docs/automatic-https#local-https) renews server certificates using the private authority in the `classroom_tls` volume. The configuration [skips automatic trust installation](https://caddyserver.com/docs/caddyfile/options#skip-install-trust). Protect a backup of the **entire** volume alongside the classroom database backup. Keep it off public repositories, shared drives and client devices. Preserve both volumes when recreating containers. Never use `down -v` on a household installation.

For recovery, restore the matching volumes and Compose settings before starting the services. Test with the previously exported public certificate. A changed issuer warrants investigation. If you must roll back, isolate the classroom from the LAN first, restore the previous Compose settings and Caddyfile and recreate the portal. The original HTTP setup exposes sign-ins in transit.

## Rehearse with fictional accounts

Use a new disposable project on an unused loopback address, never a household stack. Provision the starter classroom, enable the override and check both origins as above. For a fresh quiz and learner, run the following on Linux with Playwright Chromium and NSS certutil installed. This submits the quiz, checks the coach report and signs out. It creates its own temporary browser trust database.

```sh
python3 tests/pilot.py --https-browser 127.0.0.29 --ca "$ca" --accounts "$disposable_accounts"
```
