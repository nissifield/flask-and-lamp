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
import portable


PLANNER = certificate.ROOT / "parent/plan_backup.py"
CHECKS = (
    "Recovery key and passphrases worked away from the original host",
    "Both HTTPS ports verified with the original public certificate",
    "Both learners and their separate goals",
    "Original plan opened from its separate copy",
    "Latest planner change, new date and unfinished activity",
    "First and later attempts with their dates",
    "Adult observation and private note in the right learner’s records",
    "Each learner’s protected evidence reopened separately with no print choices",
    "Saved picture and description in the right learner’s evidence",
    "Full originals and referenced files opened from separate storage",
    "Learner enrolment, completed lesson and book",
    "Coach report shows the expected quiz result for that learner",
    "Login, session, device and settings review complete",
    "Separate .lamp-plan and .lamp-state drafts reopened, or confirmed unused",
    "Each .lamp-family portfolio reopened with the right learner, location and notes, or confirmed unused",
)


def compare():
    print("Use your independent before-and-after sheet. See docs/recovery-check.md for a fictional example.")
    print("Enter y only for a match. Press Enter for missing, different or unchecked items.")
    print("Never enter names, scores or secrets. This checklist cannot inspect your records.")
    missed = []
    rows = [f"{index}. {check}" for index, check in enumerate(CHECKS, 1)]
    for index, row in enumerate(rows):
        try:
            answer = input(row + " · matched? [y/N] ")
        except (EOFError, KeyboardInterrupt):
            print("\nStopped. Remaining checks are unconfirmed.")
            missed.extend(rows[index:])
            break
        if answer.strip().lower() != "y":
            missed.append(row)
    if missed:
        print("Incomplete recovery. Keep originals and resolve these checks before switching over.")
        for row in missed:
            print(" -", row)
        return 1
    print("All comparisons reported by parent. Record the date. No services or access settings changed.")
    return 0


def revision():
    # Never borrow an enclosing repository's identity or fall back to Git
    # after a damaged kit. Check every file, including both image archives.
    if portable.present(certificate.ROOT):
        if os.path.lexists(certificate.ROOT / ".git"):
            raise ValueError
        try:
            return portable.verify(quiet=True)["revision"]
        except (KeyError, TypeError, AttributeError, RecursionError) as exc:
            raise ValueError from exc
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
    print("Keep .lamp, .lamp-plan, .lamp-state and .lamp-family downloads, originals and settings separately.")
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
    print("Keep these four lines independently. Copy offline .lamp, .lamp-plan, .lamp-state and .lamp-family files, originals and settings separately.")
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


def check_planner(planner, same_as, destination=None):
    action = "restore" if destination is not None else "verify"
    command = [sys.executable, "-B", str(PLANNER), action, str(planner[0]), planner[1]]
    if destination is not None:
        command.append(str(destination))
    if same_as is not None:
        command.extend(["--same-as", str(same_as.absolute())])
    try:
        certificate.run(*command, timeout=300)
    except subprocess.CalledProcessError as exc:
        if exc.returncode == 4:
            print("The saved planner differs from this backup. Keep both and compare the changes privately.")
        raise
    if same_as is None:
        print("Planner format checked. The date and latest work still need checking.")
    else:
        print("Planner matched the selected private file exactly.")
    if destination is None:
        print("Three copies opened. No classroom was started, no volumes created and no planner saved.")
        print("Recovery is still unconfirmed. Rehearse a restore and compare offline evidence and originals separately.")


def check_or_stage(args, folder):
    checking = args.action == "verify"
    print("Checking the recorded software revision, private files and original public certificate.")
    classroom, tls, planner = receipts(folder, args.receipt)
    info = args.root.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError
    root = args.root.read_bytes()
    certificate.public_root(root.decode("ascii"))
    work = backup.private(args.work)
    if any(work.iterdir()) or shutil.disk_usage(work).free < args.required_gib * 2**30:
        raise ValueError
    destination = work.stat()
    if checking:
        print("Open the three copies in temporary space on this private drive. Podman is not needed.")
        if input("Use encrypted storage. Type CHECK to continue or press Enter to cancel. ") != "CHECK":
            return 1
    else:
        volume = args.project + "_classroom"
        print("Checking space, new volumes and local Podman settings.")
        check_target(args, volume)
        print("Isolate this computer and keep the original server off. Never run both copies.")
        print("Creates", volume, "and", volume + "_tls", "plus a readable planner in the chosen empty workspace.")
        print("Use protected storage. Nothing starts. On interruption keep partial targets isolated and retry under new names.")
        if input("Type the new project name to stage both volumes or press Enter to cancel. ") != args.project:
            return 1
        check_target(args, volume)
    # Recheck removable storage after the adult has considered the prompt.
    if (not os.path.samestat(destination, backup.private(args.work).stat()) or any(work.iterdir())
            or shutil.disk_usage(work).free < args.required_gib * 2**30 or checked_folder(args) != folder):
        raise ValueError
    # Explicit storage is required. Do not fall back to the system temporary folder.
    os.environ["TMPDIR"] = str(work)
    print("Checking the classroom receipt, recovery key and database.")
    with backup.verified(*classroom, quiet=True) as data:
        print("Checking the certificate receipt, recovery key and original issuer.")
        with backup.verified(*tls, tls_root=root, quiet=True) as authority:
            print("Checking the planner receipt, recovery key and format.")
            if checking:
                check_planner(planner, args.same_as)
                return 0
            plan = work / "planner"
            plan.mkdir(mode=0o700)
            try:
                check_planner(planner, args.same_as, plan)
            except subprocess.CalledProcessError:
                # Only discard the empty directory we just created. Leave partial work isolated.
                if not any(plan.iterdir()):
                    plan.rmdir()
                raise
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
    for mode in ("save", "verify", "stage"):
        action = commands.add_parser(mode)
        action.add_argument("folder", type=Path, help="existing private backup directory")
        action.add_argument("--required-gib", type=int, required=True, help="chosen free space requirement")
        action.add_argument("--mount", type=Path, help="require this backup drive to be mounted")
        if mode == "save":
            action.add_argument("fingerprint", help="full public recovery fingerprint")
            action.add_argument("--project", default=certificate.PROJECT)
            action.add_argument("--plan", type=Path, default=Path.home() / ".local/share/flask-and-lamp/parent/plan.json")
        else:
            if mode == "stage":
                action.add_argument("--project", required=True, help="new rehearsal project")
            action.add_argument("--same-as", type=Path, help="require a byte match with this private saved planner")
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
            print("Use the original Git checkout or a complete, independently trusted portable kit. A source ZIP is insufficient.")
            print("Keep the existing classroom. See Make the three copies in docs/recovery.md.")
            return 1
        if not shutil.which("gpg"):
            print("Install GnuPG before using guided recovery. See docs/recovery.md.")
            return 1
        if args.action == "check":
            print("GnuPG found. Compare this revision with your independent installation record:", commit)
            print("This checks the project and tools only. Still check your key, drive and planner.")
            return 0
        if args.required_gib < 1:
            raise ValueError
        if args.action == "verify":
            return check_or_stage(args, checked_folder(args))
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,49}", args.project):
            raise ValueError
        if preflight.custom_config():
            print("This guide requires the default local configuration. Use manual recovery for custom setups.")
            return 1
        folder = checked_folder(args)
        if args.action == "save":
            if not re.fullmatch("[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", args.fingerprint):
                raise ValueError
            return save(args, folder, args.project + "_classroom")
        return check_or_stage(args, folder)
    except (OSError, ValueError, EOFError, KeyboardInterrupt, subprocess.SubprocessError, sqlite3.Error, tarfile.TarError):
        print("Incomplete. Check the last step, private drive, free space and keys. Keep earlier copies.")
        if args.action == "verify":
            print("Do not rely on this backup set. See docs/recovery.md before retrying.")
        else:
            print("Leave any staged data isolated. See docs/recovery.md before retrying.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
