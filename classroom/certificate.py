"""Verify a running Podman classroom and export its public Caddy root."""
import argparse
import hashlib
from ipaddress import IPv4Address
import os
from pathlib import Path
import re
import ssl
import stat
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "flask-and-lamp"
PUBLIC_CA = "/data/caddy/pki/authorities/local/root.crt"


def default_output():
    return Path.home() / ".local/share/flask-and-lamp/classroom.crt"


def run(*command, data="", timeout=30, capture=False, env=None):
    # Keep all child diagnostics private, including installer tracebacks and logs.
    result = subprocess.run(command, cwd=ROOT, input=data, check=True, timeout=timeout, env=env,
                            text=True, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    return result.stdout.strip() if capture else None


def portal(project, host):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project):
        raise ValueError("Unexpected project name")
    name = project + "_portal_1"
    running = run("podman", "ps", "--filter", "label=io.podman.compose.project=" + project,
                  "--filter", "label=com.docker.compose.service=portal", "--format", "{{.Names}}",
                  capture=True)
    if running != name:
        raise ValueError("Unexpected portal")
    for port in (8080, 8081):
        binding = run("podman", "port", name, f"{port}/tcp", capture=True)
        if binding != f"{host}:{port}":
            raise ValueError("Unexpected address")
    return name


def legacy_preview(name):
    # Decide from the running container before making any HTTP request. An
    # unavailable or misconfigured HTTPS server must never trigger a downgrade.
    return run("podman", "exec", name, "sh", "-c",
               'if test -e /data/.https-required; then echo https; fi; '
               'printf "%s" "$AUTO_HTTPS$CLASSROOM_SITE$RESOURCE_SITE$CLASSROOM_HOST"',
               capture=True) == ""


def public_root(text):
    if not re.fullmatch(r"-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----",
                        text.strip()):
        raise ValueError("Expected one public certificate")
    der = ssl.PEM_cert_to_DER_cert(text.strip())
    pem = ssl.DER_cert_to_PEM_cert(der)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cadata=pem)
    if context.get_ca_certs(binary_form=True) != [der]:
        raise ValueError("Expected a certificate authority")
    return der


def match_saved(output, der):
    info = output.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_size > 65536
            or info.st_uid != os.getuid() or info.st_mode & 0o022):
        raise ValueError("Check the certificate file")
    if public_root(output.read_text()) != der:
        raise ValueError("Classroom certificate changed")


def verify(name, host, output, *, require_saved=False):
    der = public_root(run("podman", "exec", name, "cat", PUBLIC_CA, capture=True))
    if not require_saved:
        output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, mode="w") as pending:
        pending.write(ssl.DER_cert_to_PEM_cert(der))
        pending.flush()
        # A returning household with logins needs its previous public root to compare.
        existing = require_saved or os.path.lexists(output)
        if existing:
            match_saved(output, der)
        # Probe with this exact CA before publishing. Never install system trust.
        env = dict(os.environ, PORTAL_IP=host, PORTAL_SCHEME="https", CURL_CA_BUNDLE=pending.name)
        run("sh", "tests/smoke.sh", timeout=90, env=env)
        if existing:
            match_saved(output, der)
        else:
            # Publish only if still absent, including after a concurrent setup.
            os.link(pending.name, output)
    print("Verified both HTTPS ports. Public classroom certificate:", output)
    print("SHA-256 fingerprint:", hashlib.sha256(der).digest().hex(":").upper())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=PROJECT, help="Podman Compose project name")
    parser.add_argument("--host", type=IPv4Address, default="127.0.0.1", help="Published IPv4 address")
    parser.add_argument("--output", type=Path, default=default_output(), help="Public certificate file")
    args = parser.parse_args()
    try:
        if args.host.is_unspecified or args.host.is_multicast:
            raise ValueError("Use a single host address")
        host = str(args.host)
        verify(portal(args.project, host), host, args.output)
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.error("HTTPS verification failed. Check both ports, the project and the saved root. "
                     "Keep your existing trust settings. See docs/classroom-https.md.")
    print("Compare the fingerprint on the receiving device before trusting the certificate.")
    print("See docs/classroom-https.md for trust and removal instructions.")


if __name__ == "__main__":
    main()
