"""Encrypt a stopped Podman classroom or restore a trusted copy to a fresh volume."""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile

GPG = ["gpg", "--no-options", "--batch", "--no-tty"]


def digest(stream):
    stream.seek(0)
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(block)
    stream.seek(0)
    return result.hexdigest()


def stopped(volume):
    states = subprocess.check_output(["podman", "ps", "-a", "--filter", "volume=" + volume,
                                      "--format", "{{.State}}"], text=True).split()
    if set(states) - {"exited", "stopped", "created", "configured"}:
        raise ValueError("Stop the classroom for the whole backup window.")


def backup(volume, directory, fingerprint):
    if not re.fullmatch(r"[a-fA-F0-9]{40}|[a-fA-F0-9]{64}", fingerprint):
        raise ValueError("Use the full verified recovery key fingerprint.")
    stopped(volume)
    directory = directory.resolve()
    if any((p / ".git").exists() for p in (directory, *directory.parents)):
        raise ValueError("Keep backups outside Git.")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise ValueError("Use a private directory owned by this account with mode 0700.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target = directory / f"classroom-{stamp}.tar.gpg"
    with tempfile.NamedTemporaryFile(dir=directory) as encrypted:
        with subprocess.Popen(["podman", "volume", "export", volume], stdout=subprocess.PIPE) as source:
            try:
                subprocess.run([*GPG, "--trust-model", "always", "--recipient", fingerprint, "--encrypt"],
                               stdin=source.stdout, stdout=encrypted, check=True)
            finally:
                source.stdout.close()
            if source.wait():
                raise ValueError("Volume export failed.")
        stopped(volume)
        os.fsync(encrypted.fileno())
        checksum = digest(encrypted)
        os.link(encrypted.name, target)
    print(checksum, target.name)


def restore(volume, archive, checksum):
    if subprocess.run(["podman", "volume", "exists", volume]).returncode != 1:
        raise ValueError("Choose an unused volume name. Never merge classroom data.")
    with archive.open("rb", buffering=0) as encrypted, tempfile.TemporaryFile(buffering=0) as clear:
        if digest(encrypted) != checksum.lower():
            raise ValueError("Archive differs from the independently recorded checksum.")
        subprocess.run([*GPG, "--decrypt"], stdin=encrypted, stdout=clear, check=True)
        clear.seek(0)
        required = {"db.sqlite3", ".node_id"}
        with tarfile.open(fileobj=clear, mode="r:") as files:
            for entry in files:
                path = PurePosixPath(entry.name)
                if path.is_absolute() or ".." in path.parts or not (entry.isfile() or entry.isdir()):
                    raise ValueError("Unexpected archive entry. Review the backup privately.")
                if entry.isfile() and entry.size > 0:
                    required.discard(str(path))
        if required:
            raise ValueError("Missing classroom database or device identity.")
        clear.seek(0)
        subprocess.run(["podman", "volume", "create", volume], check=True)
        subprocess.run(["podman", "volume", "import", volume, "-"], stdin=clear, check=True)
    print("Imported. Verify the login, books and saved progress before use.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name, field in (("backup", "fingerprint"), ("restore", "checksum")):
        command = commands.add_parser(name)
        command.add_argument("volume")
        command.add_argument("path", type=Path, help="Private output directory or encrypted input file")
        command.add_argument(field)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*_classroom", args.volume):
        parser.error("Use the complete Podman volume name ending in _classroom.")
    try:
        if args.action == "backup":
            backup(args.volume, args.path, args.fingerprint)
        else:
            restore(args.volume, args.path, args.checksum)
    except (OSError, subprocess.CalledProcessError, tarfile.TarError, ValueError) as error:
        parser.exit(1, f"Stopped. {error}\n")


if __name__ == "__main__":
    main()
