"""Encrypt a stopped Podman classroom or restore a trusted copy to a fresh volume."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sqlite3
import stat
import subprocess
import tarfile
import tempfile

GPG = ["gpg", "--no-options", "--batch", "--no-tty"]
ARCHIVE = re.compile(r"classroom-([0-9]{8}T[0-9]{12}Z)\.tar\.gpg")
STAMP = "%Y%m%dT%H%M%S%fZ"


def private(directory, *, create=False):
    if directory.is_symlink():
        raise ValueError("Choose the private directory itself, not a symlink.")
    directory = directory.resolve()
    if any((p / ".git").exists() for p in (directory, *directory.parents)):
        raise ValueError("Keep backups outside Git.")
    if create:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = directory.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Use a private directory owned by this account with mode 0700.")
    return directory


def sync_directory(directory):
    fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def receipt(path, content, *, replace=True):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as pending:
        try:
            pending.write(content + "\n")
            pending.flush()
            os.fsync(pending.fileno())
            if replace:
                os.replace(pending.name, path)
            else:
                # A family receipt must never overwrite an earlier recovery point.
                os.link(pending.name, path)
            sync_directory(path.parent)
        finally:
            Path(pending.name).unlink(missing_ok=True)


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


def backup(volume, directory, fingerprint, *, create=True, quiet=False):
    if not re.fullmatch(r"[a-fA-F0-9]{40}|[a-fA-F0-9]{64}", fingerprint):
        raise ValueError("Use the full verified recovery key fingerprint.")
    stopped(volume)
    directory = private(directory, create=create)
    stamp = datetime.now(timezone.utc).strftime(STAMP)
    prefix = "tls" if volume.endswith("_classroom_tls") else "classroom"
    target = directory / f"{prefix}-{stamp}.tar.gpg"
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
    sync_directory(directory)
    if not quiet:
        print(checksum, target.name)
    return checksum, target.name


def state_files(volume, create=False):
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    if not base.is_absolute():
        raise ValueError("Use an absolute local state directory.")
    parent = private(base / "flask-and-lamp" / "backups", create=create)
    return parent / (volume + ".pending"), parent / (volume + ".receipt")


def scheduled(volume, directory, fingerprint):
    # Keep the previous success. A power loss must remain visible even without a journal.
    pending, last = state_files(volume, create=True)
    receipt(pending, "An attempt started but has no completed receipt.")
    try:
        # Never create a missing destination during an unattended run.
        checksum, name = backup(volume, directory, fingerprint, create=False)
        receipt(last, f"{checksum} {name}")
        pending.unlink()
        sync_directory(last.parent)
    except (OSError, ValueError, subprocess.SubprocessError):
        receipt(pending, "The latest attempt failed. Check the outage, destination and public key.")
        raise


def matches(path, checksum):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
        raise ValueError("Expected a nonempty regular archive.")
    with path.open("rb") as stream:
        if digest(stream) != checksum.lower():
            raise ValueError("Archive differs from the recorded checksum.")
    return info


def checked_receipt(volume, directory, age):
    pending, last = state_files(volume)
    if os.path.lexists(pending):
        raise ValueError("Latest backup failed, is running or was interrupted. Check the service.")
    if last.is_symlink() or not last.is_file():
        raise ValueError("No scheduled backup receipt.")
    checksum, name = last.read_text().split()
    match = ARCHIVE.fullmatch(name)
    if not match or not re.fullmatch(r"[0-9a-f]{64}", checksum):
        raise ValueError("Invalid local receipt.")
    stamp = datetime.strptime(match[1], STAMP).replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if not 1 <= age <= 36500 or stamp > now or now - stamp > timedelta(days=age):
        raise ValueError("Scheduled backup overdue or clock incorrect.")
    matches(private(directory) / name, checksum)
    return checksum, name


def status(volume, directory, age):
    print("Scheduled archive matches the recent local receipt.", *checked_receipt(volume, directory, age))


def check_database(stream):
    # Stage only the main database, never paths chosen by the archive.
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or None) as work:
        path = Path(work) / "database.sqlite3"
        with path.open("xb") as db:
            shutil.copyfileobj(stream, db)
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        try:
            if (not connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1").fetchone()
                    or connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]):
                raise ValueError("Classroom database integrity check failed.")
        finally:
            connection.close()


@contextmanager
def verified(archive, checksum, *, tls_root=None, quiet=False):
    if not re.fullmatch(r"[a-fA-F0-9]{64}", checksum):
        raise ValueError("Use the independently recorded SHA-256 value.")
    # Respect a designated protected workspace. Never silently fall back if it goes away.
    scratch = os.environ.get("TMPDIR") or None
    with archive.open("rb", buffering=0) as encrypted, tempfile.TemporaryFile(dir=scratch, buffering=0) as clear:
        if digest(encrypted) != checksum.lower():
            raise ValueError("Archive differs from the independently recorded checksum.")
        subprocess.run([*GPG, "--decrypt"], stdin=encrypted, stdout=clear, check=True,
                       stderr=subprocess.DEVNULL if quiet else None)
        clear.seek(0)
        authority = "caddy/pki/authorities/local/root"
        required = ({"db.sqlite3", ".node_id"} if tls_root is None else
                    {".https-required", authority + ".crt", authority + ".key"})
        seen = set()
        with tarfile.open(fileobj=clear, mode="r:") as files:
            for entry in files:
                path = PurePosixPath(entry.name)
                if path.is_absolute() or ".." in path.parts or not (entry.isfile() or entry.isdir()):
                    raise ValueError("Unexpected archive entry. Review the backup privately.")
                if path in seen:
                    raise ValueError("Duplicate archive path. Review the backup privately.")
                seen.add(path)
                if entry.isfile() and (entry.size > 0 or str(path) == ".https-required"):
                    if tls_root is None and str(path) == "db.sqlite3":
                        check_database(files.extractfile(entry))
                    if tls_root is not None and str(path) == authority + ".crt":
                        if entry.size > 65536 or files.extractfile(entry).read().strip() != tls_root.strip():
                            raise ValueError("Unexpected certificate authority.")
                    required.discard(str(path))
        if required:
            raise ValueError("Missing classroom records or required certificate material.")
        clear.seek(0)
        yield clear


def generations(directory):
    now = datetime.now(timezone.utc)
    dates = []
    for path in directory.iterdir():
        match = ARCHIVE.fullmatch(path.name)
        if not match or path.is_symlink() or not path.is_file():
            continue
        if path.stat().st_size == 0:
            raise ValueError("Empty backup found. Review storage and the last scheduled run.")
        stamp = datetime.strptime(match[1], STAMP).replace(tzinfo=timezone.utc)
        if stamp > now:
            raise ValueError("Future backup date. Check the system clock and backup folder.")
        dates.append((stamp, path.name))
    return sorted(dates, reverse=True)


def history(directory, keep, age):
    """Read-only review. Use a separate backup directory for each classroom."""
    if keep < 1 or age < 1 or age > 36500:
        raise ValueError("Choose a positive number of copies and a review interval of 1 to 36500 days.")
    dates = generations(directory)
    for index, (_, name) in enumerate(dates):
        print("Keep" if index < keep else "Review retention", name)
    print("Filename dates only. Check the receipt and test a restore before retiring any copy.")
    if not dates or datetime.now(timezone.utc) - dates[0][0] > timedelta(days=age):
        raise ValueError("No recent backup found. Review the service and storage.")


def retire(archive, checksum, keep, restored, delete):
    """Require independent receipts and a newer, retained recovery rehearsal."""
    directory = private(archive.parent)
    names = [name for _, name in generations(directory)]
    if keep < 1 or archive.name not in names[keep:]:
        raise ValueError("Only an older archive outside the retained set can be retired.")
    restored_name, restored_digest = restored
    if restored_name not in names[:keep] or restored_digest.lower() == checksum.lower():
        raise ValueError("Identify a distinct, newer restored archive in the retained set.")
    info = matches(archive, checksum)
    matches(directory / restored_name, restored_digest)
    current = archive.lstat()
    if (info.st_nlink != 1 or info.st_uid != os.getuid() or not os.path.samestat(info, current)
            or info.st_ctime_ns != current.st_ctime_ns):
        raise ValueError("Archive changed, has another owner or has multiple links.")
    if not delete:
        print("Preview only. Eligible for removal after review.", archive.name)
        return
    archive.unlink()
    sync_directory(directory)
    print("Retired", archive.name)


def restore(volume, archive, checksum):
    if subprocess.run(["podman", "volume", "exists", volume]).returncode != 1:
        raise ValueError("Choose an unused volume name. Never merge classroom data.")
    with verified(archive, checksum) as clear:
        subprocess.run(["podman", "volume", "create", volume], check=True)
        subprocess.run(["podman", "volume", "import", volume, "-"], stdin=clear, check=True)
    print("Imported. Verify the login, books and saved progress before use.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name, field in (("backup", "fingerprint"), ("scheduled", "fingerprint"), ("restore", "checksum")):
        command = commands.add_parser(name)
        command.add_argument("volume")
        command.add_argument("path", type=Path, help="Private output directory or encrypted input file")
        command.add_argument(field)
    verify = commands.add_parser("verify", help="Decrypt and inspect without creating a volume")
    verify.add_argument("path", type=Path)
    verify.add_argument("checksum")
    review = commands.add_parser("history", help="Review one classroom directory without deleting backups")
    review.add_argument("path", type=Path)
    review.add_argument("--keep", type=int, required=True)
    review.add_argument("--max-age-days", type=int, required=True)
    state = commands.add_parser("status", help="Check the last scheduled run against its local receipt")
    state.add_argument("volume")
    state.add_argument("path", type=Path)
    state.add_argument("--max-age-days", type=int, required=True)
    old = commands.add_parser("retire", allow_abbrev=False, help="Review one older archive. Deletion requires --delete.")
    old.add_argument("path", type=Path)
    old.add_argument("checksum")
    old.add_argument("--keep", type=int, required=True)
    old.add_argument("--restored", nargs=2, metavar=("NEWER_FILENAME", "SHA256"), required=True)
    old.add_argument("--delete", action="store_true")
    args = parser.parse_args()
    if hasattr(args, "volume") and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*_classroom", args.volume):
        parser.error("Use the complete Podman volume name ending in _classroom.")
    try:
        if args.action == "scheduled":
            scheduled(args.volume, args.path, args.fingerprint)
        elif args.action == "status":
            status(args.volume, args.path, args.max_age_days)
        elif args.action == "retire":
            retire(args.path, args.checksum, args.keep, args.restored, args.delete)
        elif args.action == "history":
            history(args.path, args.keep, args.max_age_days)
        elif args.action == "verify":
            with verified(args.path, args.checksum):
                print("Checksum, decryption, archive and main SQLite database checked. No volume created.")
        elif args.action == "backup":
            backup(args.volume, args.path, args.fingerprint)
        else:
            restore(args.volume, args.path, args.checksum)
    except (OSError, subprocess.SubprocessError, tarfile.TarError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Stopped. {error}\n")


if __name__ == "__main__":
    main()
