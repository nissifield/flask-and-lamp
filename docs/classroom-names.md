# Give the classroom a name

Use this guide only for a separately managed Compose installation. Keep the [desktop app](desktop-install.md) and [portable ZIP](portable-kit.md) local and unchanged.

Already happy with the address in your bookmark? Skip this guide. To add a name, [choose one option](#choose-one-name), then [check both ports](#apply-and-check). To undo the change, follow step 4 there.

A household with a working [HTTPS classroom](classroom-https.md) can use one memorable name for both the classroom and its embedded resources. The IP address and localhost continue to use the classroom’s private certificate authority (CA). These options leave the planner, Android gateway, port bindings and DNS settings alone.

First test the original HTTPS bookmark. Keep a verified backup and an independent way to reach the host. Use the same user, project, Compose files and LAN address throughout. Have everyone sign out before recreating the portal. Use a lower-case name without a protocol, port or path. Run just one of the following commands from the project folder.

## Choose one name

**For a home network**, use a [home.arpa name](https://www.rfc-editor.org/rfc/rfc8375) such as `lamp.home.arpa`. In the household’s DNS settings, arrange for that name to resolve to the server’s reserved LAN IPv4 address. Check it on each device. This requires local DNS support. Keep the IP bookmark if a device cannot resolve it. The same verified classroom CA must be trusted on the client. Caddy manages renewal for this name.

```sh
python3 classroom/name.py lamp.home.arpa
```

**For a domain you own**, use a dedicated name such as `class.example.org`, replacing it with yours. Configure its address only in private DNS. If your certificate provider needs proof of domain control, [DNS validation](https://letsencrypt.org/docs/challenge-types/#dns-01-challenge) can avoid opening inbound ports. Public certificates can disclose the hostname in [transparency logs](https://letsencrypt.org/docs/ct-logs/). Keep learner and family identifiers out of names.

Obtain a certificate and matching key separately. Prepare a dedicated folder outside Git owned by your Linux user with permissions `0700`. Keep `:` and `$` out of its path. Place the server certificate followed by any intermediates in `fullchain.pem` and the matching unencrypted private key in `privkey.pem` with permissions `0600`. Use ordinary files owned by that user. Use dedicated copies because the container may relabel these files for SELinux. Keep the private key on the server. The helper checks the key pair, name, validity and chain using Python and the host’s OpenSSL trust store.

```sh
python3 classroom/name.py class.example.org --cert-dir "$HOME/.local/share/flask-and-lamp/domain"
```

## Apply and check

Either command prepares an override under your home directory. It contains your chosen name and, if applicable, file paths for the optional [supplied certificate](https://caddyserver.com/docs/caddyfile/directives/tls). No key material is copied. Running it again checks the inputs. If changing names or folders, move the old override to a private backup first.

From the project directory, append the generated file **last** to your usual HTTPS Compose command, preserving any other overrides. This example uses rootless Podman with the base and HTTPS files.

```sh
alias_file="$HOME/.local/share/flask-and-lamp/classroom-name.json"
podman-compose -f compose.yaml -f compose.https.yaml -f "$alias_file" up -d --no-deps --force-recreate --wait --wait-timeout 180 portal
```

For Docker Compose, substitute `docker compose` for `podman-compose`. Use the same file list on subsequent starts. Keep all ports private. If the helper or portal reports a problem, stop and check your original settings. Never accept a browser warning to make the name work.

1. Confirm the name resolves to the intended LAN address. Open `https://lamp.home.arpa:8080/` or your chosen domain. Stop if a certificate warning appears.
2. Open a lesson and an embedded activity on the same name at port 8081. Verify sign-out. Confirm the original HTTPS bookmark still works.
3. For a supplied certificate, arrange renewal through its provider. Replace both dedicated files, rerun the helper, recreate the portal and repeat these checks before expiry. No public certificate is ordered or renewed by this helper.
4. To remove the name, recreate the portal using the original **HTTPS** files without the generated override. Check the original bookmark before retiring the local DNS entry or key.

After DNS is ready, run this check for a home name. Substitute your name and verified classroom CA path.

```sh
PORTAL_IP=lamp.home.arpa PORTAL_SCHEME=https CURL_CA_BUNDLE="$HOME/.local/share/flask-and-lamp/classroom.crt" sh tests/smoke.sh
```

For a publicly trusted domain, use its name and the system trust store instead of setting `CURL_CA_BUNDLE`. This command sets the name only for the HTTP client checks. Keep the numeric LAN address in Compose.

## Rehearse privately

Run `python3 tests/classroom_names.py` for input and temporary certificate checks. Add `--podman` for a disposable loopback classroom on ports 28080 and 28081. The test uses a temporary CA and local address mapping. Real domain issuance, renewal and household DNS resolution require separate verification.
