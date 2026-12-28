"""Rehearse encrypted backups using rootless Podman and disposable keys and volumes."""
from io import BytesIO
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tarfile
import tempfile

TOOL = Path(__file__).resolve().parents[1] / "classroom" / "backup.py"


def run(*args, data=None, success=True):
    result = subprocess.run(args, input=data, capture_output=True)
    assert (result.returncode == 0) == success, (args[0], result.stderr.decode())
    return result.stdout


def check(folder):
    os.environ["GNUPGHOME"] = str(folder / "keys")
    (folder / "keys").mkdir(mode=0o700)
    (folder / "empty").mkdir(mode=0o700)
    run("gpg", "--batch", "--passphrase", "", "--quick-gen-key",
        "Test <sample@example.invalid>", "rsa2048", "encr", "1d")
    rows = run("gpg", "--with-colons", "--list-keys").decode().splitlines()
    key = next(line.split(":")[9] for line in rows if line.startswith("fpr:"))
    name = "lesson" + secrets.token_hex(10)
    original, copy = name + "_classroom", name + "copy_classroom"
    contents = {"db.sqlite3": b"fictional quiz mark", ".node_id": b"test"}
    fixture = BytesIO()
    with tarfile.open(fileobj=fixture, mode="w") as tar:
        for path, value in contents.items():
            item = tarfile.TarInfo(path)
            item.size = len(value)
            tar.addfile(item, BytesIO(value))
    run("podman", "volume", "create", original)
    try:
        run("podman", "volume", "import", original, "-", data=fixture.getvalue())
        review = (sys.executable, TOOL, "history", folder, "--keep", "1", "--max-age-days", "8")
        run(*review, success=False)
        command = (sys.executable, TOOL, "backup", original, folder)
        run(*command, "short", success=False)
        digest, filename = run(*command, key).decode().split()
        archive = folder / filename
        assert archive.stat().st_mode & 0o777 == 0o600
        verify = (sys.executable, TOOL, "verify", archive, digest)
        assert b"No volume created" in run(*verify)
        run(sys.executable, TOOL, "verify", archive, "a" * 64, success=False)
        assert b"Keep " + filename.encode() in run(*review)
        old = folder / "classroom-20200101T120000123456Z.tar.gpg"
        archive.rename(old)
        run(*review, success=False)
        archive.write_bytes(old.read_bytes())
        assert b"Review retention " + old.name.encode() in run(*review)
        assert archive.read_bytes() == old.read_bytes()
        restore = (sys.executable, TOOL, "restore", copy, archive)
        run(*restore, "0" * 64, success=False)
        os.environ["GNUPGHOME"] = str(folder / "empty")
        run(*verify, success=False)
        run(*restore, digest, success=False)
        run("podman", "volume", "exists", copy, success=False)
        os.environ["GNUPGHOME"] = str(folder / "keys")
        run(*restore, digest)
        try:
            run(*restore, digest, success=False)
            for volume in (original, copy):
                result = run("podman", "volume", "export", volume)
                with tarfile.open(fileobj=BytesIO(result)) as tar:
                    assert {m.name: tar.extractfile(m).read() for m in tar if m.isfile()} == contents
        finally:
            run("podman", "volume", "rm", copy)
    finally:
        run("podman", "volume", "rm", original)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        try:
            check(Path(directory))
        finally:
            for home in ("keys", "empty"):
                subprocess.run(["gpgconf", "--homedir", str(Path(directory) / home), "--kill", "gpg-agent"])
    print("History, offline verification, encrypted restore, wrong key, integrity and existing-volume checks passed")
