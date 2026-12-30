"""Data actions for the private desktop recovery window. No shell or in-place restore."""
from argparse import Namespace
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import backup
import desktop_import
import certificate
import desktop_family as family
import family_restore
import family_status
import portable
import preflight
import start
import upgrade_check

RECEIPT = "family.receipt"
KEY = "recovery-key.gpg"
ROOT = "classroom.crt"
LAST = "last-desktop-backup"


class Notice(ValueError):
    """Only these fixed, non-identifying messages may be shown."""


def need(condition, message):
    if not condition:
        raise Notice(message)


def location(path):
    """Never silently use a project folder or write secrets in a known share."""
    need(path.is_absolute() and path.is_dir() and not path.is_symlink(),
         "Reconnect your drive and select its folder directly.")
    path = path.resolve()
    forbidden = (certificate.ROOT, family.record_path().parent, Path.home() / "Downloads")
    need(not any(path.is_relative_to(p.resolve()) for p in forbidden)
         and not any((d / marker).exists() for d in (path, *path.parents)
                     for marker in (".git", ".stfolder")),
         "Use private storage outside the app, Downloads, Syncthing and Git.")
    return path


def publish(path, data):
    with path.open("xb") as f:
        os.fchmod(f.fileno(), 0o600)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    backup.sync_directory(path.parent)


@contextmanager
def private_session():
    """Use only a fresh GPG home. Never import a key into the desktop keyring."""
    need(shutil.which("gpg") and shutil.which("gpgconf"), "Install the recovery tools with the desktop installer.")
    runtime = Path("/run/user") / str(os.getuid())
    backup.private(runtime)
    prior = {key: os.environ.get(key) for key in ("GNUPGHOME", "TMPDIR")}
    with tempfile.TemporaryDirectory(prefix="lamp-", dir=runtime) as directory:
        os.environ["GNUPGHOME"] = directory
        try:
            # The CLI guides report local paths and key fingerprints. Keep them
            # out of desktop diagnostics. Run only one job per window.
            with open(os.devnull, "w") as quiet, redirect_stdout(quiet):
                yield
        finally:
            try:
                subprocess.run(["gpgconf", "--kill", "gpg-agent"], capture_output=True, timeout=20)
            finally:
                for key, value in prior.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value


def gpg(*args, data=b""):
    return subprocess.run([*backup.GPG, *args], input=data, capture_output=True, check=True, timeout=300).stdout


def make_key(folder, passphrase):
    # GPG generates and protects the key. The passphrase travels only via stdin.
    need(len(passphrase.strip()) >= 16 and not any(c in passphrase for c in "\n\r\0"),
         "Use a unique recovery phrase with at least 16 characters.")
    secret = passphrase.encode("utf-8") + b"\n"
    options = ("--pinentry-mode", "loopback", "--passphrase-fd", "0")
    gpg(*options, "--quick-generate-key", "Family recovery", "default", "default", "never", data=secret)
    fingerprint = next(row.split(":")[9] for row in gpg("--with-colons", "--list-keys").decode().splitlines()
                       if row.startswith("fpr:"))
    key = gpg(*options, "--export-secret-keys", fingerprint, data=secret)
    need(key, "Recovery key creation failed. No backup has been made.")
    publish(folder / KEY, key)
    return fingerprint


def new_set(parent, name):
    folder = parent / name
    folder.mkdir(mode=0o700)
    return backup.private(folder)


def save(copies, recovery, gib, phrase, notify):
    copies, recovery = location(copies), location(recovery)
    need(copies.stat().st_dev != recovery.stat().st_dev,
         "Keep the key and receipt on a separate drive from the encrypted copies.")
    state = family.state()
    need(state in ("running", "stopped"), "Open your family classroom and finish setup first.")
    need(not (recovery / RECEIPT).exists() and not any(copies.glob("classroom-*.tar.gpg")),
         "Choose drive folders outside earlier backup sets. Use Verify only to check an existing set.")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H%M%S UTC")
    plan = family.record_path().parent / "parent/plan.json"
    need(plan.is_file(), "Save your family planner before making a complete backup.")
    folder = new_set(copies, "Family backup " + stamp)
    keys = new_set(recovery, "Recovery key " + stamp)
    args = Namespace(action="save", folder=folder, write_receipt=keys / RECEIPT,
                     plan=plan, mount=None, receipt_mount=None, required_gib=gib)
    family_restore.checked_folder(args)
    family_restore.receipt_target(args.write_receipt, folder, None)
    revision = family_restore.revision()
    notify("Creating a new protected recovery key. Keep both drives connected.")
    args.fingerprint = make_key(keys, phrase)
    family.issuer()
    publish(keys / ROOT, certificate.default_output().read_bytes())
    # Confirm both newly created folders are still on the original drives
    # immediately before interrupting service. The helper checks during export.
    need(backup.private(folder).stat().st_dev != backup.private(keys).stat().st_dev,
         "The drives changed. Reconnect both drives and retry with a fresh set.")
    if state == "running":
        notify("Stopping only your verified classroom while the copies are made…")
        family.stop(locked=True)
    try:
        notify("Encrypting and checking classroom records, certificates and planner…")
        need(family_restore.save(args, folder, family_status.VOLUME, revision, confirmed=True) == 0,
             "Backup incomplete. Keep earlier sets. Check storage, keys and saved planner before retrying.")
    finally:
        if state == "running":
            family.start(notify=notify, existing=True, locked=True)
    backup.receipt(family.record_path().with_name(LAST), stamp)
    return ("Three encrypted copies and a separate recovery folder were written at " + stamp +
            ". Check both folders using Verify on a trusted computer. Copy evidence and original files separately.")


def clean_target():
    need(not family.restore_pending(), family.RESTORE_WARNING)
    need(family.state() == "missing" and not os.path.lexists(family.record_path().parent / "parent")
         and not preflight.main([], assisted=True),
         "Restore requires a fresh computer with empty family storage and free classroom ports. "
         "Keep the originals. Never reinstall over existing or incomplete records.")


@contextmanager
def workspace():
    # The CLI sets TMPDIR for its lifetime. Restore it before starting Podman.
    previous = os.environ.get("TMPDIR")
    with tempfile.TemporaryDirectory(prefix="check-", dir=family.record_path().parent) as name:
        try:
            yield Path(name)
        finally:
            if previous is None:
                os.environ.pop("TMPDIR", None)
            else:
                os.environ["TMPDIR"] = previous


def check_set(copies, recovery, gib, restore, notify, *, earlier_kit=None):
    folder, keys = (backup.private(location(path)) for path in (copies, recovery))
    receipt = keys / RECEIPT
    need(receipt.is_file() and (keys / ROOT).is_file() and (keys / KEY).is_file(),
         "Choose the dated Family backup and Recovery key folders from the same backup.")
    lines = family_status.receipt_lines(folder, receipt)
    installed = family_restore.revision()
    expected = installed
    earlier_desktop = None
    notice = ""
    if not lines or lines[0] != "revision " + installed:
        need(earlier_kit is not None, "Use the installer matching your receipt. For an RC9.1 or RC9.1.1 "
             "desktop backup, select the earlier backup option first.")
        try:
            expected = family_restore.earlier_source(lines, earlier_kit)
        except ValueError as exc:
            raise Notice("This backup or installation is not compatible. Use the original matching installer.") from exc
        need(earlier_kit["revision"] == installed, "Installation changed. Close and reopen the app.")
        earlier_desktop = (tuple(lines), installed)
        notice = f"Backup from {family_restore.EARLIER_DESKTOP[expected]}. Keep the original backup and installer. "
        notify(notice)
    for path, digest in family_status.receipt_entries(folder, lines, expected):
        family_status.read_private(path)
        backup.matches(path, digest)
    if restore:
        clean_target()
    certificate_data = family_status.read_private(keys / ROOT, 65536)
    certificate.public_root(certificate_data.decode("ascii"))
    notify("Unlock the key in the GnuPG prompt. Do not share your recovery phrase.")
    gpg("--import", data=family_status.read_private(keys / KEY, 1024 * 1024))
    # Keep readable temporary files under the user's private, encrypted home.
    with workspace() as work:
        args = Namespace(action="stage" if restore else "verify", folder=folder, work=work,
                         required_gib=gib, receipt=receipt, root=keys / ROOT, mount=None,
                         project=certificate.PROJECT, same_as=None)
        notify("Checking the database, original certificate and planner with your key…")
        need(family_restore.check_or_stage(args, folder, confirmed=True,
                                          before_import=desktop_import.begin if restore else None,
                                          earlier_desktop=earlier_desktop,
                                          replacement_check=clean_target if restore else None) == 0,
             "Recovery incomplete. Keep your original files and any partial volumes isolated.")
        if not restore:
            return (notice + "The three encrypted files opened. No classroom was imported. "
                    "Rehearse a full restore and check separate files before relying on this set.")
        # Retain only fresh files. A second restore never overwrites an original.
        plan = family.record_path().parent / "parent"
        plan.mkdir(mode=0o700)
        publish(plan / "plan.json", (work / "planner/plan.json").read_bytes())
        publish(certificate.default_output(), certificate_data)
    notify("Opening the restored classroom and verifying both HTTPS addresses…")
    portable.load()
    certificate.run(*start.COMPOSE, "up", "-d", "--wait", "--wait-timeout", "180", timeout=1200)
    result = finish_restore()
    desktop_import.complete()
    return notice + result


def finish_restore():
    # Only reached after the original certificate, encrypted set and revision
    # matched on a clean target. Partial or changed accounts must still fail.
    state = start.check_classroom(True)
    need(state in ("LAMP_READY", "LAMP_EMPTY"), "Classroom setup could not be confirmed. Keep the computer isolated.")
    family.remember_restored()
    if state == "LAMP_EMPTY":
        # A parent can save plans before creating the first administrator.
        # Stop only the verified pair while still holding the desktop lock.
        try:
            family.stop(locked=True)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            raise Notice("The restored classroom may still be open without an administrator. "
                         "Keep this computer private. Choose Stop classroom. If that fails, ask for help.") from exc
        return ("Restored your planner and stopped the classroom for privacy. Keep the original computer off. "
                "Choose Reopen classroom in private to create the first administrator. "
                "Check your saved plans and separate files before switching over.")
    return ("Restored on this computer. Keep the original computer off. Reopen the family classroom. "
            "Check the learner, quiz mark, dates, planner and separate files before switching over.")


def compare(target):
    before = portable.verify(quiet=True)
    after = portable.verify(quiet=True, root=target)
    old, new = (upgrade_check.inventory(m["files"], kit=True) for m in (before, after))
    changes = [title for title in old if old[title] != new[title]]
    return ("Current " + before["revision"][:12] + " · Candidate " + after["revision"][:12]
            + ". Changes in " + (", ".join(changes) or "no files") +
            ". File checks alone cannot confirm source or compatibility. No changes applied. "
            "Keep your original kit and a verified recovery set. Rehearse a return on an isolated computer.")


def perform(mode, first, second, gib, phrase, notify, *, allow_earlier=False):
    if mode == "update":
        return compare(first)
    need(isinstance(gib, int) and gib > 0, "Choose a positive space budget.")
    with family.exclusive(), private_session():
        kit = family.verified_kit()
        if mode == "backup":
            return save(first, second, gib, phrase, notify)
        need(mode in ("verify", "restore"), "Choose a recovery task.")
        return check_set(first, second, gib, mode == "restore", notify,
                         earlier_kit=kit if allow_earlier is True else None)
