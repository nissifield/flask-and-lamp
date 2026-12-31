"""Import verified units into an existing private planner without changing other records."""
import copy
import fcntl
import json
import os

from plans import validate
from provider_library import same_edition, validate_library
import storage
from upgrade import private_copy, unique


def read(path):
    try:
        plan = json.loads(private_copy(path).decode("utf-8"), object_pairs_hook=unique)
        # The planner normalises some fields in place. Keep the original household intact.
        validate(copy.deepcopy(plan))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError):
        raise ValueError("Open your saved family planner privately and check its records first.") from None
    return plan


def import_units(path, selected, expected):
    """Caller holds the family lock and has reverified the bundle and classroom."""
    if not selected or len({unit["id"] for unit in selected}) != len(selected):
        raise ValueError("Choose one edition per unit before importing.")
    fd = os.open(path.with_name("lock"), os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Close the other parent planner, then try again.") from None
        plan = read(path)
        packs = plan.get("providers", [])
        if packs != expected:
            raise ValueError("The library changed. Preview the bundle again.")
        library = {pack["id"]: pack for pack in packs}
        for unit in selected:
            if same_edition(unit, packs):
                raise ValueError("This edition is already saved. Preview the bundle again.")
            library[unit["id"]] = unit
        plan["providers"] = list(library.values())
        validate_library(plan["providers"])
        if len(json.dumps(plan, ensure_ascii=False, separators=(",", ":")).encode()) > 1024 * 1024:
            raise ValueError("The planner would exceed 1 MiB. Select fewer resources.")
        storage.save(path, plan)
