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
    publishers = {}
    for pack in packs:
        provider.validate(pack)
        if pack["id"] in ids:
            raise ValueError("Use one edition per pack ID.")
        ids.add(pack["id"])
        if "publication" in pack:
            key = pack["publication"]["collection"]
            if publishers.setdefault(key, pack["publisher"]) != pack["publisher"]:
                raise ValueError("This collection ID is in use by a different publisher.")
    size = len(json.dumps(packs, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if size > MAX_LIBRARY:
        raise ValueError("The private library is limited to 256 KiB. Remove a pack before adding more.")


def same_edition(unit, packs):
    """Only exact duplicates may be skipped when selecting the remaining units."""
    for current in packs:
        incoming = unit.get("publication", {})
        prior = current.get("publication", {})
        if (incoming and incoming["collection"] == prior.get("collection")
                and unit["publisher"] != current["publisher"]):
            raise ValueError("Another publisher uses this collection ID. Check the source.")
        if current["id"] != unit["id"]:
            continue
        if current["publisher"] != unit["publisher"] or prior.get("collection") != incoming.get("collection"):
            raise ValueError("Another publisher or collection uses this pack ID. Check the source.")
        if current == unit:
            return True
        if provider.version(current["version"]) >= provider.version(unit["version"]):
            raise ValueError("This pack ID already has that version or a newer one. Check the edition.")
        if prior and incoming["changes"][:len(prior["changes"])] != prior["changes"]:
            raise ValueError("The correction history does not match the saved edition.")
    return False


def preview(args, plan):
    if not isinstance(args, dict) or set(args) != {"text"} or type(args["text"]) is not str:
        raise ValueError("Select or paste one provider pack or collection.")
    candidate = provider.load_public(args["text"])
    packs = plan.get("providers", [])
    if "units" in candidate:
        units = candidate["units"]
        unchanged = [unit["id"] for unit in units if same_edition(unit, packs)]
        if len(unchanged) == len(units):
            raise ValueError("All these editions are already saved.")
        # The normal atomic plan save validates the count and byte budget of the
        # selected subset. The contents list itself is never saved as a unit.
        return dict(candidate, unchanged=unchanged,
                    checks={unit["id"]: provider.fingerprint(unit) for unit in units})
    if same_edition(candidate, packs):
        raise ValueError("This pack ID already has that version or a newer one.")
    validate_library([p for p in packs if p["id"] != candidate["id"]] + [candidate])
    return candidate
