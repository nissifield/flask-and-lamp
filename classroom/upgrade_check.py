"""Compare two trusted Git checkouts or two portable kits before stopping a classroom. No deployment."""
import argparse
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys


TARGET = Path(__file__).resolve().parents[1]
PARTS = {
    "Planner": ("parent",),
    "Offline evidence organiser": ("docs/evidence-review.html",),
    "Classroom and HTTPS setup": ("compose.yaml", "compose.https.yaml", "Caddyfile", "classroom/certificate.py"),
}


def git(folder, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(
        ["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false", *args],
        cwd=folder, env=env, timeout=30, stderr=subprocess.DEVNULL)


def inventory(files, *, kit=False):
    # Report all files without printing local paths or lesson names. Older versions
    # may predate a worksheet, the launcher or the portal, so compare missing
    # optional groups as empty and still enforce the original required components.
    remaining = files.copy()
    groups = {**PARTS}
    groups["Classroom and HTTPS setup"] += ("classroom", "portal", "Start Flask and Lamp.sh")
    if kit:
        groups["Container archives"] = ("portable-images",)
    required = {path for paths in (groups if kit else PARTS).values() for path in paths}
    groups["Plans and portfolio forms"] = (
        "docs/educator-demo.html", "docs/state-review.html", "docs/victoria-plan.html")
    parts = {}
    for title, paths in groups.items():
        parts[title] = {}
        for path in paths:
            matching = [k for k in remaining if k == path or k.startswith(path + "/")]
            if not matching and path in required:
                raise ValueError("Missing a standard component. Review compatibility separately.")
            for key in matching:
                parts[title][key] = remaining.pop(key)
    parts["Other kit files" if kit else "Other tracked files"] = remaining
    return parts


def inspect(folder, label, expected):
    if not re.fullmatch("[0-9a-f]{40}", expected):
        raise ValueError("Use the full 40-character revision from the trusted record.")
    root = git(folder, "rev-parse", "--show-toplevel").rstrip(b"\n")
    if root != os.fsencode(folder.resolve()):
        raise ValueError("Use the root of a Git checkout. A downloaded ZIP cannot be checked here.")
    if git(folder, "rev-parse", "--verify", "HEAD").strip() != expected.encode():
        raise ValueError("The checkout does not match the recorded revision.")
    # Skip-worktree and assume-unchanged can hide changes from status.
    tracked = git(folder, "ls-files", "-v", "-z").split(b"\0")
    if any(name and not name.startswith(b"H ") for name in tracked) or git(
            folder, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Use a clean, complete checkout. Preserve local changes separately.")
    if any(os.path.lexists(folder / name) for name in (".env", "compose.override.yml", "compose.override.yaml")):
        raise ValueError("Review custom Compose settings separately.")
    print(f"{label} revision matches the supplied record · {expected}")
    images = re.findall(rb"^ +image: (\S+)$", git(folder, "show", expected + ":compose.yaml"), re.M)
    repos = (b"ghcr.io/learningequality/kolibri", b"docker.io/library/caddy")
    if len(images) != len(repos):
        raise ValueError("Expected the pinned classroom and web server images.")
    for repo, image in zip(repos, images):
        if not re.fullmatch(re.escape(repo) + rb"@sha256:[0-9a-f]{64}", image):
            raise ValueError("Expected the pinned classroom and web server images.")
        print("  " + image.decode())
    files = {}
    for entry in git(folder, "ls-tree", "-r", "-z", expected).split(b"\0"):
        if entry:
            mode_and_object, name = entry.split(b"\t", 1)
            files[os.fsdecode(name)] = mode_and_object
    return inventory(files), set(images)


def inspect_kit(folder, label, expected, kit):
    import portable

    try:
        manifest = portable.verify(quiet=True, root=folder, kit=kit)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise ValueError("Kit verification failed. Check the folder, original ZIP and trusted checksum.") from exc
    if manifest["revision"] != expected:
        raise ValueError("The kit does not match the recorded revision.")
    print(f"{label} ZIP, files and revision verified · {expected} · Linux {manifest['architecture']}")
    for image in manifest["images"].values():
        print(" ", image["pin"], "· image ID", image["id"])

    return inventory(manifest["files"], kit=True), {image["pin"] for image in manifest["images"].values()}


def check_window(minutes):
    if minutes is None:
        print("Outage time not checked. Time a rehearsal in both directions before scheduling a stop.")
        return
    window, switch, rollback = minutes
    if min(minutes) < 1:
        raise ValueError("Use positive whole minutes for the outage, switch and rollback.")
    spare = window - switch - rollback
    print(f"Outage {window} min · switch and checks {switch} min · rollback and checks {rollback} min.")
    if spare < 0:
        raise ValueError(f"Window short by {-spare} min. Leave the classroom running and agree on more time.")
    print(f"{spare} min spare. If the switch is unverified, start rollback by minute {window - rollback} "
          "after stopping. Turn back sooner if a check fails.")


def compare_recovery(before, after):
    # Compare verified file identities only. Never open a family's checklist or
    # import a reader from the other checkout or kit.
    status = "classroom/family_status.py"
    restore = "classroom/family_restore.py"
    if before.get(status) != after.get(status):
        print("Status reader changed. Keep a separate dated checklist for each version.")
        print("RC6 and earlier reject the whole checklist if it includes the 'office' row.")
    if before.get(restore) != after.get(restore):
        print("Recovery helper changed. Use each backup's original software and repeat the checks.")
        print("An older 15-answer sheet leaves the Office check unanswered in this preview.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--current", required=True, type=Path, help="current trusted checkout or extracted kit folder")
    parser.add_argument("--current-id", required=True, help="recorded installed revision")
    parser.add_argument("--target-id", required=True, help="independently reviewed candidate revision")
    parser.add_argument("--storage", required=True, type=Path, help="existing local classroom storage directory")
    parser.add_argument("--required-gib", required=True, type=int, help="your free space budget in whole GiB")
    parser.add_argument("--outage-minutes", type=int, nargs=3, metavar=("WINDOW", "SWITCH", "ROLLBACK"),
                        help="agreed outage and both rehearsed durations including checks, in whole minutes")
    for name in ("current", "target"):
        parser.add_argument("--" + name + "-kit", nargs=2, metavar=("ZIP", "SHA256"),
                            help="Original portable ZIP and independently recorded SHA-256")
    parser.add_argument("--target-folder", type=Path, help="Extracted proposed kit, checked without running its code")
    args = parser.parse_args(argv)
    if bool(args.current_kit) != bool(args.target_kit) or (args.target_folder and not args.target_kit):
        parser.error("To compare kits, supply both --current-kit and --target-kit with their checksums.")
    target = args.target_folder or TARGET
    if args.required_gib < 1:
        parser.error("Use a positive space budget.")
    print("Read-only source and space check. No services will change.")
    print("Host requirement · Linux x86-64 or ARM64, Python 3.10 or newer.")
    step = "Host"
    try:
        if (platform.system() != "Linux" or platform.machine() not in ("x86_64", "aarch64", "arm64")
                or sys.version_info < (3, 10)):
            raise ValueError("Check the host requirements.")
        if not args.storage.is_dir():
            raise ValueError("Check the classroom storage directory.")
        if not os.access(args.storage, os.R_OK | os.W_OK | os.X_OK):
            raise ValueError("Classroom storage needs read and write access. Check the drive and folder permissions.")
        free = shutil.disk_usage(args.storage).free
        print(f"Selected storage · {free / 2**30:.2f} GiB free. Requested {args.required_gib} GiB.")
        if free < args.required_gib * 2**30:
            raise ValueError("Below the requested free space. Leave the classroom running.")
        step = "Current"
        if args.current_kit:
            before, current_pins = inspect_kit(args.current, step, args.current_id, args.current_kit)
        else:
            before, current_pins = inspect(args.current, step, args.current_id)
        step = "Target"
        if args.current.samefile(target):
            raise ValueError("Keep the current and proposed folders separate.")
        if args.target_kit:
            after, target_pins = inspect_kit(target, step, args.target_id, args.target_kit)
        else:
            after, target_pins = inspect(target, step, args.target_id)
        if current_pins == target_pins:
            print("Image pins match. Check the running images separately.")
        else:
            print("Image pins changed. The standard host rehearsal cannot test this change.")
            print("Keep the classroom running until a separate migration and rollback trial succeeds.")
        step = "Outage"
        check_window(args.outage_minutes)
    except (OSError, subprocess.SubprocessError):
        print(f"STOP. {step} check unavailable. Check Git, folders and permissions privately.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"STOP. {step} · {error}", file=sys.stderr)
        return 1

    unchanged = "· same packaged files" if args.current_kit else "· same tracked files"
    for title in before:
        print(title, "· changed, rehearse before switching" if before[title] != after[title] else unchanged)
    compare_recovery(before["Classroom and HTTPS setup"], after["Classroom and HTTPS setup"])
    print("Source comparison complete. Compatibility, running images and backups remain unverified.")
    print("Pause here. Back up the classroom, certificate and planner. Rehearse an isolated restore.")
    print("Check the original certificate, learner login and lesson result. Compare plan.json with the frozen copy.")
    print("Back up and reopen each editable Office attempt separately. The planner cannot restore the files.")
    print("Keep .lamp, .lamp-plan, .lamp-state, .lamp-family, originals and settings separately. Try older files on copies.")
    print("Older readers can reject newer records. Roll back with the previous release and matching data.")
    print("Do not switch versions until recovery checks pass and the owner confirms the outage. See docs/upgrade.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
