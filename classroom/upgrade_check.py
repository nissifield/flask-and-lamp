"""Compare two trusted local Git checkouts before stopping a classroom. No deployment."""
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
    parts = {}
    for title, paths in PARTS.items():
        entries = git(folder, "ls-tree", expected, "--", *paths).splitlines()
        if len(entries) != len(paths):
            raise ValueError("Missing a standard component. Review compatibility separately.")
        parts[title] = entries
    return parts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--current", required=True, type=Path, help="current trusted checkout folder")
    parser.add_argument("--current-id", required=True, help="recorded installed revision")
    parser.add_argument("--target-id", required=True, help="independently reviewed candidate revision")
    parser.add_argument("--storage", required=True, type=Path, help="existing local classroom storage directory")
    parser.add_argument("--required-gib", required=True, type=int, help="your free space budget in whole GiB")
    args = parser.parse_args(argv)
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
        free = shutil.disk_usage(args.storage).free
        print(f"Selected storage · {free / 2**30:.2f} GiB free. Requested {args.required_gib} GiB.")
        if free < args.required_gib * 2**30:
            raise ValueError("Below the requested free space. Leave the classroom running.")
        step = "Current"
        before = inspect(args.current, step, args.current_id)
        step = "Target"
        if args.current.samefile(TARGET):
            raise ValueError("Keep the current and proposed checkouts separate.")
        after = inspect(TARGET, step, args.target_id)
    except (OSError, subprocess.SubprocessError):
        print(f"STOP. {step} check unavailable. Check Git, folders and permissions privately.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"STOP. {step} · {error}", file=sys.stderr)
        return 1

    for title in PARTS:
        print(title, "· changed, rehearse before switching" if before[title] != after[title] else "· same tracked files")
    print("Source comparison complete. Compatibility, running images and backups remain unverified.")
    print("Pause here. Rehearse a restore with the original certificate, plan, evidence and originals.")
    print("Keep the previous release and matching data. Confirm the outage and rollback time with the owner.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
