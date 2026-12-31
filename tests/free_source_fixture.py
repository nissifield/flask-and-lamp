"""Create a disposable signed repository from an existing demonstration. QA only."""
from contextlib import contextmanager
from datetime import timedelta
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import free_sources as free
import provider

REPO = "example-free"
LICENCE = "CC-BY-SA-4.0"
NOTICE = "Flask and Lamp contributors. Fictional QA metadata only."


@contextmanager
def signing_key():
    with tempfile.TemporaryDirectory() as home:
        def gpg(*args):
            return subprocess.run(["gpg", "--no-options", "--homedir", home, "--batch", "--no-tty",
                                   *args], capture_output=True, check=True, timeout=30).stdout
        try:
            gpg("--passphrase", "", "--quick-gen-key", "Disposable repository QA", "ed25519", "sign", "1d")
            fpr = next(row.split(":")[9] for row in gpg("--with-colons", "--list-keys").decode().splitlines()
                       if row.startswith("fpr:"))
            key = Path(home) / "public.gpg"
            key.write_bytes(gpg("--export", fpr))
            yield key, fpr, gpg
        finally:
            subprocess.run(["gpgconf", "--homedir", home, "--kill", "gpg-agent"], capture_output=True)


def add_pack(folder, name="sample-provider", **changes):
    item = provider.load_public((ROOT / "portal" / (name + ".json")).read_bytes())
    item.update(changes)
    for unit in item.get("units", [item]):
        unit["rights"] = free.rights(LICENCE, NOTICE)
    path = folder / (item["id"] + ".json")
    path.write_bytes(provider.encoded(item))
    return path


def sign(gpg, folder):
    gpg("--detach-sign", "--output", str(folder / free.SIGNATURE), str(folder / free.CATALOGUE))


def create(base):
    base = Path(base)
    base.mkdir(mode=0o700, exist_ok=True)
    source, trust = base / "source", base / "trust"
    source.mkdir(mode=0o700)
    trust.mkdir(mode=0o700)
    add_pack(source)
    digest = free.catalogue(source, REPO, "1.0.0", LICENCE, NOTICE)
    with signing_key() as (key, fpr, gpg):
        sign(gpg, source)
        free.approve(source, trust, key, fpr, digest, (free._today() + timedelta(days=1)).isoformat())
    return source, trust


if __name__ == "__main__":
    os.umask(0o077)
    create(Path(sys.argv[1]))
