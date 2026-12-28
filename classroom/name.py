"""Prepare an optional Compose override for one HTTPS classroom name."""
import argparse
import json
import os
from pathlib import Path
import re
import ssl
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def certificate_files(directory, host):
    folder = directory.resolve(strict=True)
    if folder.is_relative_to(ROOT) or any(c in str(folder) for c in ":$\r\n"):
        raise ValueError("Choose a dedicated certificate folder outside the project without : or $.")
    info = folder.stat()
    if not folder.is_dir() or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Use a private certificate folder owned by you with permissions 0700.")
    chain, key = folder / "fullchain.pem", folder / "privkey.pem"
    for path in (chain, key):
        if path.is_symlink() or not path.is_file() or path.stat().st_uid != os.getuid():
            raise ValueError("Use regular certificate and key files owned by you.")
    if key.stat().st_mode & 0o077:
        raise ValueError("Restrict the private key to its owner.")
    # Fail before changing the portal if the pair, dates, hostname or system trust fails.
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(chain, key, password="")
    names = subprocess.run(["openssl", "x509", "-in", chain, "-noout", "-ext", "subjectAltName"],
                           check=True, capture_output=True, timeout=10)
    if b"DNS:" not in names.stdout:
        raise ValueError("The server certificate needs a DNS subject alternative name.")
    subprocess.run(["openssl", "verify", "-purpose", "sslserver", "-verify_hostname", host,
                    "-untrusted", chain, chain], check=True, capture_output=True, timeout=10)
    return [f"{path}:/etc/caddy/{path.name}:ro,Z" for path in (chain, key)]


def overlay(host, directory=None):
    parts = host.split(".")
    if len(host) > 253 or len(parts) < 2 or not all(LABEL.fullmatch(p) for p in parts):
        raise ValueError("Use a lower-case DNS name without a port or scheme.")
    env = {"CLASSROOM_HOST": host}
    mounts = ["./classroom/name.caddy:/etc/caddy/names/host.caddy:ro,z"]
    if directory is None:
        if len(parts) < 3 or not host.endswith(".home.arpa"):
            raise ValueError("Use a name under home.arpa or supply --cert-dir for your domain.")
    else:
        if not parts[-1].isalpha() or parts[-1] in {"local", "arpa", "localhost"}:
            raise ValueError("Choose a hostname under your own domain.")
        mounts.extend(certificate_files(directory, host))
        env["CLASSROOM_TLS"] = "/etc/caddy/fullchain.pem /etc/caddy/privkey.pem"
    return {"services": {"portal": {"environment": env, "volumes": mounts}}}


def prepare(host, directory):
    data = json.dumps(overlay(host, directory), indent=2) + "\n"
    output = Path.home() / ".local/share/flask-and-lamp/classroom-name.json"
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("Save the override outside the project.")
    output.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    try:
        with open(output, "x", opener=lambda path, flags: os.open(path, flags, 0o600)) as f:
            f.write(data)
    except FileExistsError:
        if output.is_symlink() or not output.is_file() or output.read_text() != data:
            raise ValueError("Review and move aside the existing override before changing names.")
    print("Validated", host, "for both HTTPS ports. No services or DNS settings changed.")
    print("Add this override after compose.https.yaml", output, sep=" · ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="For example, lamp.home.arpa")
    parser.add_argument("--cert-dir", type=Path, help="Private directory for an owned domain")
    args = parser.parse_args()
    try:
        prepare(args.host, args.cert_dir)
    except ValueError as exc:
        parser.error(str(exc))
    except (OSError, subprocess.SubprocessError):
        parser.error("Check file permissions, OpenSSL, certificate chain, hostname, key and expiry.")
