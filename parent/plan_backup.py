"""Check or encrypt a private planner snapshot, or recover it outside the live planner."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from plans import validate
from storage import DATA
from upgrade import private_copy, unique

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classroom.backup import GPG, STAMP, private, sync_directory


def checked(data):
    plan = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(plan, dict):
        raise ValueError
    validate(plan)
    if len(json.dumps(plan, ensure_ascii=False, separators=(",", ":")).encode()) > 1024 * 1024:
        raise ValueError
    return data


def publish(path, data):
    # Never replace a previous backup, an existing plan or a symlink.
    with tempfile.NamedTemporaryFile(dir=path.parent) as pending:
        pending.write(data)
        pending.flush()
        os.fsync(pending.fileno())
        os.link(pending.name, path)
    sync_directory(path.parent)


def backup(path, directory, fingerprint):
    if not re.fullmatch(r"[a-fA-F0-9]{40}|[a-fA-F0-9]{64}", fingerprint):
        raise ValueError
    data = checked(private_copy(path))
    encrypted = subprocess.check_output([*GPG, "--trust-model", "always", "--recipient",
                                         fingerprint, "--encrypt"], input=data)
    stamp = datetime.now(timezone.utc).strftime(STAMP)
    target = private(directory) / f"planner-{stamp}.json.gpg"
    publish(target, encrypted)
    print(hashlib.sha256(encrypted).hexdigest(), target.name)


class PlannerMismatch(ValueError):
    """The protected snapshot and independent private file differ."""


def decrypted(archive, checksum, same_as=None):
    data = private_copy(archive)
    if hashlib.sha256(data).hexdigest() != checksum.lower():
        raise ValueError
    clear = subprocess.check_output([*GPG, "--max-output", str(8 * 1024 * 1024), "--decrypt"],
                                    input=data, stderr=subprocess.DEVNULL)
    data = checked(clear)
    if same_as is not None and data != private_copy(same_as):
        raise PlannerMismatch
    return data


def restore(archive, checksum, directory, same_as=None):
    target = private(directory)
    if target == DATA.resolve() or any(target.iterdir()):
        raise ValueError
    publish(target / "plan.json", decrypted(archive, checksum, same_as))
    print("Private plan recovered. Compare both years before returning to service.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    check = commands.add_parser("check", help="check a saved planner without writing a copy")
    check.add_argument("--plan", type=Path, default=DATA / "plan.json")
    save = commands.add_parser("backup")
    save.add_argument("directory", type=Path, help="existing private directory outside Git")
    save.add_argument("fingerprint", help="full verified recovery key fingerprint")
    save.add_argument("--plan", type=Path, default=DATA / "plan.json")
    verify = commands.add_parser("verify", help="open a protected planner in memory without saving a readable file")
    load = commands.add_parser("restore")
    for action in (load, verify):
        action.add_argument("archive", type=Path)
        action.add_argument("checksum", help="SHA-256 from a separate trusted record")
        action.add_argument("--same-as", type=Path, help="also require the exact saved private planner")
    load.add_argument("directory", type=Path, help="empty private recovery directory outside Git")
    args = parser.parse_args()
    try:
        if args.action == "check":
            checked(private_copy(args.plan))
            print("Saved planner passed the snapshot checks.")
        elif args.action == "backup":
            backup(args.plan, args.directory, args.fingerprint)
        elif args.action == "verify":
            decrypted(args.archive, args.checksum, args.same_as)
            print("Planner archive opened and passed the format checks. No planner was saved.")
        else:
            restore(args.archive, args.checksum, args.directory, args.same_as)
    except PlannerMismatch:
        parser.exit(4, "Planner copies differ. Keep both and check which changes are missing.\n")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError,
            subprocess.SubprocessError):
        if args.action == "check":
            parser.exit(1, "Stopped. Check the saved planner, its private permissions and format.\n")
        parser.exit(1, "Stopped. Check the key, checksum, private files, planner format and destination.\n")


if __name__ == "__main__":
    main()
