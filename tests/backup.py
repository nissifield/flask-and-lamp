"""Exercise the encrypted workflow using only fictional records and disposable volumes."""
from io import BytesIO
import hashlib
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

TOOL = Path(__file__).resolve().parents[1] / "classroom" / "backup.py"
CLI = (sys.executable, TOOL)


def run(*args, data=None, success=True):
    result = subprocess.run(args, input=data, capture_output=True)
    assert (result.returncode == 0) == success, (args[0], result.stderr.decode())
    return result.stdout


def payload(contents):
    fixture = BytesIO()
    with tarfile.open(fileobj=fixture, mode="w") as tar:
        for path, value in contents.items():
            item = tarfile.TarInfo(path)
            item.size = len(value)
            tar.addfile(item, BytesIO(value))
    return fixture.getvalue()


def use_keyring(folder, name):
    os.environ["GNUPGHOME"] = str(folder / name)


def keys(folder):
    for home in ("custodian", "sender", "unrelated"):
        (folder / home).mkdir(mode=0o700)
    for home in ("custodian", "unrelated"):
        use_keyring(folder, home)
        run("gpg", "--batch", "--passphrase", "", "--quick-gen-key",
            "Test <sample@example.invalid>", "rsa2048", "encr", "1d")
    use_keyring(folder, "custodian")
    rows = run("gpg", "--with-colons", "--list-keys").decode().splitlines()
    key = next(line.split(":")[9] for line in rows if line.startswith("fpr:"))
    public = run("gpg", "--batch", "--export", key)
    use_keyring(folder, "sender")
    run("gpg", "--batch", "--import", data=public)
    assert b"sec:" not in run("gpg", "--batch", "--with-colons", "--list-secret-keys")
    return key


def schedule(folder, original, key):
    archives = folder / "archives"
    prefix = (*CLI, "scheduled", original)
    command = (*prefix, archives, key)
    status = (*CLI, "status", original, archives, "--max-age-days", "8")
    review = (*CLI, "history", archives, "--keep", "1", "--max-age-days", "8")
    pending = folder / "state/flask-and-lamp/backups" / (original + ".pending")
    last = pending.with_suffix(".receipt")

    run(*status, success=False)
    run(*command, success=False)
    assert not archives.exists() and "failed" in pending.read_text()
    archives.mkdir(mode=0o700)
    run(*review, success=False)
    run(*CLI, "backup", original, archives, "short", success=False)
    old_digest, old_name = run(*CLI, "backup", original, archives, key).decode().split()
    old = archives / "classroom-20200101T120000123456Z.tar.gpg"
    (archives / old_name).rename(old)
    run(*review, success=False)

    total, name = run(*command).decode().split()
    archive = archives / name
    assert archive.stat().st_mode & 0o777 == last.stat().st_mode & 0o777 == 0o600
    assert not pending.exists() and total.encode() in run(*status)
    assert b"Keep " + name.encode() in run(*review)
    assert b"Review retention " + old.name.encode() in run(*review)
    receipt = last.read_bytes()
    last.write_text(f"{old_digest} {old.name}\n")
    run(*status, success=False)
    last.write_bytes(receipt)
    # A successful receipt never masks an interrupted or failed next attempt.
    pending.write_text("interrupted")
    run(*status, success=False)
    run(*prefix, archives, "0" * 40, success=False)
    run(*status, success=False)
    assert last.read_bytes() == receipt and b"failed" in pending.read_bytes()
    assert set(archives.iterdir()) == {old, archive}
    total, name = run(*command).decode().split()
    assert not pending.exists() and total.encode() in run(*status)
    latest = archives / name
    intact = latest.read_bytes()
    latest.write_bytes(intact[:len(intact)//2])
    run(*status, success=False)
    run(*CLI, "verify", latest, total, success=False)
    latest.write_bytes(intact)
    return old, old_digest, latest, total


def retention(old, checksum, latest, total):
    prefix = (*CLI, "retire", old, checksum)
    replacement = ("--restored", latest.name, total)
    preview = (*prefix, "--keep", "2", *replacement)
    assert b"Preview only" in run(*preview)
    for args in ((*prefix, "--keep", "3", *replacement),
                 (*prefix, "--keep", "0", *replacement),
                 (*prefix, "--keep", "2", "--restored", latest.name, "a" * 64),
                 (*prefix, "--keep", "2", "--restored", old.name, checksum),
                 (*CLI, "retire", old, "0" * 64, "--keep", "2", *replacement),
                 (*CLI, "retire", latest, total, "--keep", "1", *replacement)):
        run(*args, "--delete", success=False)
    run(*preview, "--d", success=False)
    alias = old.parent / "other-name"
    os.link(old, alias)
    run(*preview, "--delete", success=False)
    alias.unlink()
    old.rename(alias)
    old.symlink_to(alias)
    run(*preview, "--delete", success=False)
    old.unlink()
    alias.rename(old)
    before = set(old.parent.iterdir())
    assert old in before and len(before) == 3
    assert b"Retired" in run(*preview, "--delete")
    assert set(old.parent.iterdir()) == before - {old}
    assert hashlib.sha256(latest.read_bytes()).hexdigest() == total


def check(folder):
    os.environ["XDG_STATE_HOME"] = str(folder / "state")
    os.environ["TMPDIR"] = str(folder)
    key = keys(folder)
    name = "lesson" + secrets.token_hex(10)
    original, copy = name + "_classroom", name + "copy_classroom"
    db = folder / "test.sqlite3"
    connection = sqlite3.connect(db)
    with connection:
        connection.execute("CREATE TABLE result (score INTEGER)")
        connection.execute("INSERT INTO result VALUES (5)")
    connection.close()
    contents = {"db.sqlite3": db.read_bytes(), ".node_id": b"test", "fictional-book": b"lesson"}
    db.unlink()
    run("podman", "volume", "create", original)
    try:
        run("podman", "volume", "import", original, "-", data=payload(contents))
        old, checksum, archive, total = schedule(folder, original, key)
        verify = (*CLI, "verify", archive, total)
        restore = (*CLI, "restore", copy, archive)
        for home in ("sender", "unrelated"):
            use_keyring(folder, home)
            run(*verify, success=False)
            run(*restore, total, success=False)
            run("podman", "volume", "exists", copy, success=False)
        use_keyring(folder, "custodian")
        assert b"No volume created" in run(*verify)
        os.environ["TMPDIR"] = str(folder / "unmounted")
        run(*verify, success=False)
        os.environ["TMPDIR"] = str(folder)
        run(*restore, "0" * 64, success=False)
        for bad in ({"db.sqlite3": b"damaged", ".node_id": b"test"},
                    {"db.sqlite3": contents["db.sqlite3"]},
                    {**contents, "../outside": b"invalid path"}):
            encrypted = run("gpg", "--batch", "--trust-model", "always", "--recipient", key, "--encrypt",
                            data=payload(bad))
            invalid = folder / "invalid.tar.gpg"
            invalid.write_bytes(encrypted)
            run(*CLI, "restore", copy, invalid, hashlib.sha256(encrypted).hexdigest(), success=False)
            run("podman", "volume", "exists", copy, success=False)
        run(*restore, total)
        try:
            run(*restore, total, success=False)
            run(*CLI, "restore", original, archive, total, success=False)
            for volume in (original, copy):
                result = run("podman", "volume", "export", volume)
                with tarfile.open(fileobj=BytesIO(result)) as tar:
                    records = {m.name: tar.extractfile(m).read() for m in tar if m.isfile()}
                assert records == contents
                db.write_bytes(records["db.sqlite3"])
                connection = sqlite3.connect(db)
                assert connection.execute("SELECT score FROM result").fetchall() == [(5,)]
                connection.close()
            retention(old, checksum, archive, total)
        finally:
            run("podman", "volume", "rm", copy)
    finally:
        run("podman", "volume", "rm", original)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        try:
            check(Path(directory))
        finally:
            for home in ("custodian", "sender", "unrelated"):
                subprocess.run(["gpgconf", "--homedir", str(Path(directory) / home), "--kill", "gpg-agent"])
    print("Scheduled failures, receipts, retention, independent keys and verified restore passed")
