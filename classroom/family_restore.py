"""Guide separate encrypted copies and stage recovery on an isolated, rootless Podman host."""
import argparse
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tarfile

import backup
import certificate
import family_status
import preflight


PLANNER = certificate.ROOT / "parent/plan_backup.py"
CHECKS = (
    "Both learners and their separate goals",
    "Original plan, changed date and unfinished activity",
    "First and later attempts, adult observation and private note",
    "Each learner’s protected evidence reopened separately with no print choices",
    "Selected picture, full original and each referenced file opened",
    "Learner enrolment, classroom lesson, book and coach score",
    "Both HTTPS ports verified with the original public certificate",
    "Login, session, device and settings review complete",
)


def compare():
    print("Open each item and compare with the independent record. Never enter names, scores or secrets.")
    missed = []
    for check in CHECKS:
        if input(check + " · matched? [y/N] ").strip().lower() != "y":
            missed.append(check)
    if missed:
        print("Incomplete recovery. Keep originals and resolve these checks before switching over.")
        for check in missed:
            print(" -", check)
        return 1
    print("All comparisons reported by parent. Record the date. No services or access settings changed.")
    return 0


def revision():
    root = certificate.run("git", "rev-parse", "--show-toplevel", capture=True)
    if Path(root).resolve() != certificate.ROOT:
        raise ValueError("Expected the classroom checkout")
    return certificate.run("git", "rev-parse", "--verify", "HEAD", capture=True)


def read_private(path, limit=None):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077
            or not info.st_size or limit and info.st_size > limit):
        raise ValueError
    return path.read_bytes() if limit else None


def receipts(folder, receipt):
    lines = read_private(receipt, 1024).decode("ascii").splitlines()
    if receipt.resolve().is_relative_to(folder) or len(lines) != 4 or lines[0] != "revision " + revision():
        raise ValueError
    files = []
    for line, pattern in zip(lines[1:], (backup.ARCHIVE, family_status.TLS, family_status.PLANNER)):
        digest, name = line.split()
        if not pattern.fullmatch(name) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError
        path = folder / name
        read_private(path)
        files.append((path, digest))
    return files


def checked_folder(args):
    folder = backup.private(args.folder)
    if args.mount and (not args.mount.is_mount() or not folder.is_relative_to(args.mount.resolve())):
        raise ValueError
    if args.action == "save" and shutil.disk_usage(folder).free < args.required_gib * 2**30:
        raise ValueError
    return folder


def save(args, folder, volume):
    destination = folder.stat()
    print("Stop both services and planner writers first. Keep older copies. Save each receipt separately.")
    print("This copies the classroom, private certificate volume and planner only.")
    print("Check the public recipient against the independent key record.", args.fingerprint)
    if input("After checking the drive, space, outage and recipient, type SAVE or Enter to cancel. ") != "SAVE":
        return 1
    # The planner helper runs from the checkout. Preserve the caller's path and reject symlinks there.
    plan = str(args.plan.absolute())
    try:
        certificate.run(sys.executable, "-B", str(PLANNER), "check", "--plan", plan)
    except (OSError, subprocess.SubprocessError):
        print("No copies made. Check the saved planner, its private permissions and format. See docs/recovery.md.")
        return 1
    for name, label in ((volume, "classroom volume"), (volume + "_tls", "certificate volume")):
        try:
            certificate.run("podman", "volume", "exists", name)
            backup.stopped(name)
        except (OSError, ValueError, subprocess.SubprocessError):
            print(f"No copies made. Check the original {label} exists and the classroom is stopped.")
            return 1
    # The selected drive and available space may have changed during confirmation.
    try:
        folder = checked_folder(args)
        if not os.path.samestat(destination, folder.stat()):
            raise ValueError
    except (OSError, ValueError):
        print("No copies made. Check the original backup drive, private folder and available space.")
        return 1
    print("revision", revision(), flush=True)
    for name in (volume, volume + "_tls"):
        backup.backup(name, folder, args.fingerprint, create=False)
    print(certificate.run(sys.executable, "-B", str(PLANNER), "backup", str(folder), args.fingerprint,
                          "--plan", plan, capture=True))
    print("Keep these four lines independently. Still copy offline evidence, originals and settings separately.")
    return 0


def check_target(args, volume):
    if preflight.custom_config() or args.project == certificate.PROJECT:
        raise ValueError
    info = certificate.run("podman", "info", "--format", "{{.Host.Security.Rootless}} {{.Store.VolumePath}}",
                           capture=True)
    rootless, location = info.split(" ", 1)
    storage = Path(location)
    if rootless != "true" or not storage.is_absolute():
        raise ValueError
    while not storage.exists():
        storage = storage.parent
    if shutil.disk_usage(storage).free < args.required_gib * 2**30:
        raise ValueError
    for name in (volume, volume + "_tls"):
        if subprocess.run(["podman", "volume", "exists", name], capture_output=True).returncode != 1:
            raise ValueError


def stage(args, folder, volume):
    print("Checking the recorded software revision, private files and original public certificate.")
    classroom, tls, planner = receipts(folder, args.receipt)
    root = args.root.read_bytes()
    certificate.public_root(root.decode("ascii"))
    work = backup.private(args.work)
    if any(work.iterdir()) or shutil.disk_usage(work).free < args.required_gib * 2**30:
        raise ValueError
    plan = work / "planner"
    print("Checking space, new volumes and local Podman settings.")
    check_target(args, volume)
    print("Isolate this computer and keep the original server off. Never run both copies.")
    print("Creates", volume, "and", volume + "_tls", "plus a readable planner in the chosen empty workspace.")
    print("Use protected storage. Nothing starts. On interruption keep partial targets isolated and retry under new names.")
    if input("Type the new project name to stage both volumes or press Enter to cancel. ") != args.project:
        return 1
    check_target(args, volume)
    if any(work.iterdir()):
        raise ValueError
    # Explicit storage is required. Do not fall back to the system temporary folder.
    os.environ["TMPDIR"] = str(work)
    print("Checking the classroom receipt, recovery key and database.")
    with backup.verified(*classroom) as data:
        print("Checking the certificate receipt, recovery key and original issuer.")
        with backup.verified(*tls, tls_root=root) as authority:
            print("Checking the planner receipt, recovery key and format.")
            plan.mkdir(mode=0o700)
            certificate.run(sys.executable, "-B", str(PLANNER), "restore", str(planner[0]), planner[1], str(plan),
                            timeout=300)
            print("Importing into new volumes. Do not start the classroom.")
            for name, stream in ((volume, data), (volume + "_tls", authority)):
                subprocess.run(["podman", "volume", "create", name], check=True, capture_output=True)
                subprocess.run(["podman", "volume", "import", name, "-"], stdin=stream, check=True,
                               capture_output=True)
    print("Staged only. Follow Isolated comparison in docs/recovery.md before any switch.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("compare", help="compare restored records with a private checklist")
    commands.add_parser("check", help="check the checkout and tools before scheduling downtime")
    for mode in ("save", "stage"):
        action = commands.add_parser(mode)
        action.add_argument("folder", type=Path, help="existing private backup directory")
        action.add_argument("--required-gib", type=int, required=True, help="chosen free space requirement")
        action.add_argument("--mount", type=Path, help="require this backup drive to be mounted")
        if mode == "save":
            action.add_argument("fingerprint", help="full public recovery fingerprint")
            action.add_argument("--project", default=certificate.PROJECT)
            action.add_argument("--plan", type=Path, default=Path.home() / ".local/share/flask-and-lamp/parent/plan.json")
        else:
            action.add_argument("--project", required=True, help="new rehearsal project")
            action.add_argument("--receipt", required=True, type=Path, help="four independently trusted lines")
            action.add_argument("--root", required=True, type=Path, help="original public classroom certificate")
            action.add_argument("--work", required=True, type=Path, help="empty directory on private encrypted storage")
    args = parser.parse_args()
    try:
        if args.action == "compare":
            return compare()
        try:
            commit = revision()
        except (OSError, ValueError, subprocess.SubprocessError):
            print("Use the original Git checkout with Git installed. A downloaded ZIP cannot identify the revision.")
            print("Keep the existing classroom. See Make the three copies in docs/recovery.md.")
            return 1
        if not shutil.which("gpg"):
            print("Install GnuPG before using guided recovery. See docs/ubuntu-setup.md.")
            return 1
        if args.action == "check":
            print("Found Git and GnuPG. Compare this revision with your installation record:", commit)
            print("This checks the project and tools only. Still check your key, drive and planner.")
            return 0
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,49}", args.project) or args.required_gib < 1:
            raise ValueError
        if preflight.custom_config():
            print("This guide requires the default local configuration. Use manual recovery for custom setups.")
            return 1
        folder = checked_folder(args)
        if args.action == "save":
            if not re.fullmatch("[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", args.fingerprint):
                raise ValueError
            return save(args, folder, args.project + "_classroom")
        return stage(args, folder, args.project + "_classroom")
    except (OSError, ValueError, EOFError, KeyboardInterrupt, subprocess.SubprocessError, sqlite3.Error, tarfile.TarError):
        print("Incomplete. Check the last step, private drive, free space and keys. Keep earlier copies.")
        print("Leave any staged data isolated. See docs/recovery.md before retrying.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
