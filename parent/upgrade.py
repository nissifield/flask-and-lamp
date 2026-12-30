"""Read a private, offline planner copy without loading the dashboard or contacting devices."""
import argparse
import json
import os
import stat
import sys

from plans import evidence_sources, validate


def private_copy(path):
    # Stored JSON may use ASCII escapes and spaces even when the 1 MiB request did not.
    limit = 8 * 1024 * 1024
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError
        return data


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="an explicit owner-only copy of plan.json")
    parser.add_argument("--previous", action="store_true",
                        help="stop on teaching periods, evidence links, office records, paperwork or collection metadata")
    parser.add_argument("--same-as", metavar="FROZEN", help="also require an exact byte match")
    args = parser.parse_args()
    try:
        data = private_copy(args.plan)
        plan = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
        if not isinstance(plan, dict):
            raise ValueError
        # Validation may normalise in memory. Never serialise that result over the input.
        validate(plan)
        if args.same_as is not None and data != private_copy(args.same_as):
            print("STOP. Plan bytes differ. Keep both copies and reconcile changes privately.", file=sys.stderr)
            return 4
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        print("STOP. Check file access, ownership, private permissions, size and planner format.", file=sys.stderr)
        return 1

    periods = any("period" in person or "history" in person for person in plan["people"])
    collections = any("publication" in unit for unit in plan.get("providers", []))
    linked = any("evidenceId" in item for item in evidence_sources(plan))
    office = any(item.get("kind") == "Office file" for item in evidence_sources(plan))
    paperwork = "paperwork" in plan or any("paperwork" in person for person in plan["people"])
    if (periods or collections or linked or paperwork or office) and args.previous:
        print("STOP. An earlier reader can reject this plan. Use a matching snapshot.", file=sys.stderr)
        return 3
    print("Current planner accepts this copy.")
    if periods:
        print("Teaching periods present. Keep all readers on the updated version.")
    if collections:
        print("Collection units present. Update all readers before importing.")
    if linked:
        print("Private evidence links present. Keep a matching planner and snapshot.")
    if paperwork:
        print("Paperwork preferences present. Keep a matching planner and snapshot.")
    if office:
        print("Office records need RC5 or later. Keep each original and edited file separately.")
    if not periods and not collections and not linked and not paperwork and not office:
        print("No teaching periods or collection units. Check the intended reader separately.")
    if args.same_as is not None:
        print("The plan files match byte for byte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
