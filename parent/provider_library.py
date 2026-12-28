"""Validate private, text-only packs using the same contract as the publisher tool."""
import json
from pathlib import Path
import sys

# The dashboard and its workers run as scripts from parent/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import provider

MAX_PACKS = 12
MAX_LIBRARY = 256 * 1024


def validate_library(packs):
    if not isinstance(packs, list) or len(packs) > MAX_PACKS:
        raise ValueError("Keep up to 12 provider packs in the private planner.")
    ids = set()
    for pack in packs:
        provider.validate(pack)
        if pack["id"] in ids:
            raise ValueError("Use one edition per pack ID.")
        ids.add(pack["id"])
    size = len(json.dumps(packs, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if size > MAX_LIBRARY:
        raise ValueError("The private library is limited to 256 KiB. Remove a pack before adding more.")


def preview(args, plan):
    if not isinstance(args, dict) or set(args) != {"text"} or type(args["text"]) is not str:
        raise ValueError("Select or paste one provider pack.")
    candidate = provider.loads(args["text"])
    packs = plan.get("providers", [])
    current = next((p for p in packs if p["id"] == candidate["id"]), None)
    if current:
        if current["publisher"] != candidate["publisher"]:
            raise ValueError("Another publisher uses this pack ID. Check the source.")
        if tuple(map(int, current["version"].split("."))) >= tuple(map(int, candidate["version"].split("."))):
            raise ValueError("This pack ID already has that version or a newer one.")
    validate_library([p for p in packs if p is not current] + [candidate])
    return candidate
