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
    "Each editable Office file opened separately and matched the right learner and attempt, or confirmed unused",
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


# Reviewed desktop releases use the same platform images and data handlers.
# Any change needs a fresh compatibility review and rehearsal.
EARLIER_DESKTOP = {
    "dd3a771811d77e33ed65e50f6a1f0a53727108e7": "RC9.1",
    "052fa1d411307a9ed02bfcecdd3d542bedc7ee77": "RC9.1.1",
    "a80d4910a50cce5d0c9c3bb2fc3607d5e68422d2": "RC9.2 for Ubuntu",
    "16495b5497d2ab852817615c3d95b8e9c39782c4": "RC9.2 for Fedora",
    # Each release shares one receipt revision between its Ubuntu and Fedora packages.
    "efc973cc55cdb249ba699a85bcb545eda88900a8": "RC10.1 (Ubuntu or Fedora)",
    "e94723750199795ce9b8a0fa41f86f1739668c36": "RC10 (Ubuntu or Fedora)",
}
DESKTOP_IMAGES = {
    "kolibri": {
        "id": "6854680a8b3b93436180ecd8e36a1cb4756fd2cae3a467bdf6bf37d566abf93d",
        "pin": "ghcr.io/learningequality/kolibri@sha256:19810f674f1e94a4f925f4f45f8a45de1735310e83540361c4e8614eca34a9fe",
    },
    "portal": {
        "id": "5813f7eb9b94fac4970f9f576695fe1ed1d53d41586fd3eaa350caf7c4627d9c",
        "pin": "docker.io/library/caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0",
    },
}
DESKTOP_FILES = {
    "compose.yaml": "5be9406d88e55574768ec15cc5c4068f927078b149dc88920fdf611604d139d3",
    "compose.https.yaml": "3ccfce4d07bed3e4442b3a65ba37f05fa7437154f7544742039356ddb3e8840b",
    "Caddyfile": "8093779890eea8ae66e09eb28e6306275120c66d495d4cb62ab013a482a968a4",
    "classroom/backup.py": "2d5add14a507e36b9b0db1b7eee59f261ff5d1a11d1f672e5718955c6318d3a1",
    "classroom/family_status.py": "1ddabb76c12c69627f6e5aad48a6d6aedc260bccfffb22851cf6f2f3f28c126c",
    "classroom/certificate.py": "6e1e3aea9fe48006a2197f0c6423783da2467e7359da73ff66284b4f54601045",
    "parent/plan_backup.py": "0705ae2a51f377be116abcc097dacff90b1afca978374f183ad46897dde7bd22",
    "parent/plans.py": "9ebee8a070a2aee2d9cf61f496a365da7e683260328d63e60a70d81516d1680d",
}


def earlier_source(lines, kit):
    """Require an exact published source and unchanged verified desktop formats."""
    source = lines[0].removeprefix("revision ") if lines else ""
    if (source not in EARLIER_DESKTOP or lines[0] != "revision " + source
            or kit["revision"] in EARLIER_DESKTOP or kit["architecture"] != "amd64"
            or kit["images"] != DESKTOP_IMAGES
            or any(kit["files"].get(path) != digest for path, digest in DESKTOP_FILES.items())):
        raise ValueError("Unconfirmed desktop backup compatibility")
    return source


def receipt_files(folder, lines, *, earlier_desktop=None):
    if earlier_desktop is None:
        expected = revision()
    else:
        # Bind this second read to the exact receipt and installation approved
        # before the key prompt. Never rewrite the source receipt or its revision.
        kit = portable.verify(quiet=True)
        if earlier_desktop != (tuple(lines), kit["revision"]):
            raise ValueError("Desktop backup or installation changed")
        expected = earlier_source(lines, kit)
    files = family_status.receipt_entries(folder, lines, expected)
    for path, _ in files:
        family_status.read_private(path)
    return files


def check_mount(folder, mount, label):
    if mount is None:
        return
    if (not mount.is_mount() or not folder.resolve().is_relative_to(mount.resolve())
            or folder.stat().st_dev != mount.stat().st_dev):
        print(f"{label} drive unconfirmed. Reconnect the intended drive and check its mount point and folder.")
        raise ValueError


def check_access(folder, label):
    # Creating files needs write and search. Listing and syncing folders also need read.
    if not os.access(folder, os.R_OK | os.W_OK | os.X_OK):
        print(f"{label} needs permission to enter the folder, list its files and save changes.")
        raise ValueError


def private_destination(path, label):
    # Check access before private() looks for .git inside the directory.
    # On Python 3.12 that lookup raises PermissionError without search access.
    check_access(path, label)
    return backup.private(path)


def checked_folder(args, *, check_space=True):
    check_mount(args.folder, args.mount, "Backup")
    if args.action in ("verify", "stage"):
        return backup.private(args.folder)  # Existing copies can be on read-only storage.
    folder = private_destination(args.folder, "Backup folder")
    if check_space and args.required_gib is not None:
        if args.required_gib < 1 or shutil.disk_usage(folder).free < args.required_gib * 2**30:
            print("Check backup space. Choose a positive GiB target and a drive with at least that much free.")
            raise ValueError
    return folder


def receipt_target(path, folder, mount):
    check_mount(path.parent, mount, "Receipt")
    parent = private_destination(path.parent, "Receipt folder")
    if parent.is_relative_to(folder) or os.path.lexists(path):
        raise ValueError
    if shutil.disk_usage(parent).free < 4096:
        print("Receipt drive low on space. Choose trusted storage with room for a new receipt.")
        raise ValueError
    return parent.stat()


def planner_stamp(path):
    # The dashboard publishes changes by replacing plan.json. Also catch an
    # in-place save or permission change without exposing any planner contents.
    info = path.lstat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def save(args, folder, volume, commit, *, confirmed=False):
    destination = folder.stat()
    receipt = args.write_receipt
    if receipt is not None:
        try:
            receipt_dir = receipt_target(receipt, folder, args.receipt_mount)
        except (OSError, ValueError):
            print("No copies made. Choose a new receipt name in an existing private folder outside Git and the backups.")
            return 1
        print("Keep the receipt on separate trusted storage. This check cannot confirm a separate drive.")
    print("Stop both services and planner writers first. Keep older copies. Save each receipt separately.")
    print("This copies the classroom, private certificate volume and planner only.")
    print("The planner cannot restore Office files. Back up each editable attempt separately.")
    print("Keep .lamp, .lamp-plan, .lamp-state and .lamp-family downloads, originals and settings separately.")
    print("Check the public recipient against the independent key record.", args.fingerprint)
    if not confirmed and input("After checking the drive, space, outage and recipient, type SAVE or Enter to cancel. ") != "SAVE":
        return 1
    # The planner helper runs from the checkout. Preserve the caller's path and reject symlinks there.
    plan = str(args.plan.absolute())
    try:
        original = planner_stamp(args.plan)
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

    def confirm_destinations(*, before_first=False):
        # Apply the overall free-space budget before the first export only.
        current = checked_folder(args, check_space=before_first)
        if current != folder or not os.path.samestat(destination, current.stat()):
            raise ValueError
        if receipt is not None:
            target = receipt_target(receipt, folder, args.receipt_mount)
            if not os.path.samestat(receipt_dir, target):
                raise ValueError

    try:
        confirm_destinations(before_first=True)
    except (OSError, ValueError):
        print("No copies made. Check the original backup drive, receipt location and available space.")
        return 1
    # Withhold the entire receipt until all three outputs can be read back.
    lines = ["revision " + commit]
    for name in (volume, volume + "_tls"):
        lines.append(" ".join(backup.backup(name, folder, args.fingerprint, create=False, quiet=True)))
        confirm_destinations()
    lines.append(certificate.run(sys.executable, "-B", str(PLANNER), "backup", str(folder),
                                 args.fingerprint, "--plan", plan, capture=True))
    for path, digest in receipt_files(folder, lines):
        backup.matches(path, digest)
    for name in (volume, volume + "_tls"):
        backup.stopped(name)
    if planner_stamp(args.plan) != original:
        print("The saved planner changed during backup. Keep all files. Stop edits and repeat the full backup.")
        return 1
    confirm_destinations()
    record = "\n".join(lines)
    if receipt is None:
        print(record)
        print("Keep these four lines independently.")
    else:
        backup.receipt(receipt, record, replace=False)
        print("Private receipt saved. Keep it separate. Verify the three copies with the recovery key.")
    print("Copy offline .lamp, .lamp-plan, .lamp-state and .lamp-family files, Office attempts, originals and settings separately.")
    return 0


def check_target(args, volume, *, replacement_check=None):
    # The CLI always uses a non-default rehearsal project. Only the desktop
    # replacement flow supplies a second, clean-machine check under its lock.
    if preflight.custom_config() or (args.project == certificate.PROJECT and replacement_check is None):
        raise ValueError
    if replacement_check is not None:
        replacement_check()
    info = certificate.run("podman", "info", "--format", "{{.Host.Security.Rootless}} {{.Store.VolumePath}}",
                           capture=True)
    rootless, location = info.split(" ", 1)
    storage = Path(location)
    if rootless != "true" or not storage.is_absolute():
        raise ValueError
    while not storage.exists():
        storage = storage.parent
    check_access(storage, "Classroom storage")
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
        print("Recovery is still unconfirmed. Rehearse a restore and compare offline evidence, Office files and originals separately.")


def checked_workspace(args):
    work = private_destination(args.work, "Workspace")
    if any(work.iterdir()) or shutil.disk_usage(work).free < args.required_gib * 2**30:
        raise ValueError
    return work


def check_or_stage(args, folder, *, confirmed=False, replacement_check=None,
                   earlier_desktop=None, before_import=None):
    checking = args.action == "verify"
    print("Checking the recorded software revision, private files and original public certificate.")
    if earlier_desktop is not None and (not confirmed or args.project != certificate.PROJECT
                                       or (not checking and replacement_check is None)):
        raise ValueError("Use desktop recovery on an isolated replacement computer")
    classroom, tls, planner = receipt_files(folder, family_status.receipt_lines(folder, args.receipt),
                                             earlier_desktop=earlier_desktop)
    info = args.root.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError
    root = args.root.read_bytes()
    certificate.public_root(root.decode("ascii"))
    work = checked_workspace(args)
    destination = work.stat()
    if checking:
        print("Open the three copies in temporary space on this private drive. Podman is not needed.")
        if not confirmed and input("Use encrypted storage. Type CHECK to continue or press Enter to cancel. ") != "CHECK":
            return 1
    else:
        volume = args.project + "_classroom"
        print("Checking space, new volumes and local Podman settings.")
        check_target(args, volume, replacement_check=replacement_check)
        print("Isolate this computer and keep the original server off. Never run both copies.")
        print("Creates", volume, "and", volume + "_tls", "plus a readable planner in the chosen empty workspace.")
        print("Use protected storage. Nothing starts. On interruption keep partial targets isolated and retry under new names.")
        if not confirmed and input("Type the new project name to stage both volumes or press Enter to cancel. ") != args.project:
            return 1
        check_target(args, volume, replacement_check=replacement_check)
    # Recheck removable storage after the adult has considered the prompt.
    if not os.path.samestat(destination, checked_workspace(args).stat()) or checked_folder(args) != folder:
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
            if replacement_check is not None:
                check_target(args, volume, replacement_check=replacement_check)
            if before_import is not None:
                before_import()
            print("Importing into new volumes. Do not start the classroom.")
            for name, stream, label in ((volume, data, "classroom"), (volume + "_tls", authority, "certificate")):
                try:
                    subprocess.run(["podman", "volume", "create", name], check=True, capture_output=True)
                    subprocess.run(["podman", "volume", "import", name, "-"], stdin=stream, check=True,
                                   capture_output=True)
                except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
                    print(f"Incomplete {label} import. The readable planner is already in the private workspace.")
                    print("Do not start this project. Protect the workspace and any volumes. "
                          "Recheck the original copies, then use a new project name and empty workspace.")
                    return 1
    print("Staged only. Follow Isolated comparison in docs/recovery.md before any switch.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("compare", help="compare restored records with a private checklist")
    for mode, description in (
        ("check", "check tools and optional destinations before scheduling downtime"),
        ("save", "make three encrypted copies while services are stopped"),
        ("verify", "open the three copies without creating volumes"),
        ("stage", "restore to a new isolated project without starting it"),
    ):
        action = commands.add_parser(mode, help=description)
        action.add_argument("--required-gib", type=int, required=mode != "check", help="chosen free space requirement")
        action.add_argument("--mount", type=Path, help="require this backup drive to be mounted")
        if mode in ("check", "save"):
            action.add_argument("--receipt-mount", type=Path, help="require this receipt drive to be mounted")
        if mode == "check":
            action.add_argument("--backup-dir", dest="folder", type=Path,
                                help="check the private backup folder with --write-receipt")
            action.add_argument("--write-receipt", type=Path, metavar="NEW_FILE",
                                help="check the proposed receipt location without writing anything")
            continue
        action.add_argument("folder", type=Path, help="existing private backup directory")
        if mode == "save":
            action.add_argument("fingerprint", help="full public recovery fingerprint")
            action.add_argument("--project", default=certificate.PROJECT)
            action.add_argument("--write-receipt", type=Path, metavar="NEW_FILE",
                                help="save all four lines in a new private file outside the backup directory")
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
            locations = (args.folder, args.write_receipt, args.mount, args.receipt_mount, args.required_gib)
            if any(value is not None for value in locations):
                if args.folder is None or args.write_receipt is None:
                    parser.error("Use --backup-dir and --write-receipt together for the location check.")
                try:
                    receipt_target(args.write_receipt, checked_folder(args), args.receipt_mount)
                except (OSError, ValueError):
                    print("Check both private folders and choose a new receipt name outside the backup folder.")
                    return 1
                print("Receipt name available. Folder access checked. No files written.")
                print("Confirm the drives are separate and can save files before stopping the classroom.")
            print("GnuPG found. Compare this revision with your independent installation record:", commit)
            print("No backup made. Still check your recovery key, drives and saved planner.")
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
            if args.receipt_mount is not None and args.write_receipt is None:
                parser.error("Use --receipt-mount with --write-receipt.")
            if not re.fullmatch("[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", args.fingerprint):
                raise ValueError
            return save(args, folder, args.project + "_classroom", commit)
        return check_or_stage(args, folder)
    except (OSError, ValueError, EOFError, KeyboardInterrupt, subprocess.SubprocessError, sqlite3.Error, tarfile.TarError):
        print("Incomplete. Check the last step, private drive, free space and keys. Keep earlier copies.")
        if args.action == "verify":
            print("Do not rely on this backup set. See docs/recovery.md before retrying.")
        elif args.action == "save":
            print("Do not rely on this set or receipt. Keep older copies. Check the files and repeat the full backup.")
        else:
            print("Leave any staged data isolated. See docs/recovery.md before retrying.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
