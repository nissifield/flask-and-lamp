"""A device-bound view with enrollment on the home LAN. The child never receives planner authority."""
import argparse
import hashlib
import json
import os
import re
import secrets
import time
from ipaddress import IPv4Address

from family_rules import day, eligible_apps, remaining, report
from plans import require
from router import fetch_leases
from schedule import Weekly, due, next_change, timer_running
from storage import DATA, save

EXTRA = 30 * 60


def reviewed(data, peer):
    matches = [control for control in Weekly.existing(data)
               if (control.load() or {}).get("device", {}).get("ip") == peer]
    require(len(matches) == 1, "Choose a device with its own approved pause controls.")
    return matches[0]


def credentials(control):
    return control.path.with_suffix(".child")


def arm(data, peer, revoke=False):
    control = reviewed(data, peer)
    with control.locked():
        record = control.load()
        path = credentials(control)
        if revoke:
            path.unlink(missing_ok=True)
            record.pop("time_request", None)
            record.pop("activity", None)
            if "family" in record:
                record["family"].update(daily=0, blocked_apps=[])
            save(control.path, record)
            return
        require(record["enabled"], "Enable pause controls for this phone first.")
        require(not path.exists() or json.loads(path.read_text()).get("expires", float("inf")) < time.time(),
                "Already paired or waiting. Revoke before replacing an existing child phone.")
        confirm_lease(control, record, peer)
        save(path, dict(tag=record["tag"], ip=peer, expires=int(time.time()) + 90))


def confirm_lease(control, record, peer):
    leases = fetch_leases(control.router)["devices"]
    require([mac for mac, device in leases.items() if device["ip"] == peer] == [record["device"]["mac"]]
            and record["device"]["ip"] == peer, "Verify this phone's current Wi-Fi lease.")


def window(record, now):
    """Return the start of the requested extension, or None if there is no imminent pause."""
    if not record["enabled"]:
        return None
    if due(record, now):
        return now
    change = next_change(record, now)
    if change and change["pause"] and change["at"] <= now + EXTRA:
        return change["at"]
    return None


def pending(record, now):
    item = record.get("time_request")
    return item if item and item["state"] == "pending" and item["expires"] > now else None


def view(control, record, now, timer):
    paused = due(record, now)
    confirmed = (record["enabled"] and timer and
                 (record["state"] == "paused" and paused and now - record["checked"] < 75
                  or record["state"] == "released" and not paused))
    change = next_change(record, now) if confirmed else None
    state = ("paused" if paused else "available") if confirmed else "unknown"
    item = record.get("time_request", {})
    result = item["state"] if item.get("expires", 0) > now else "none"
    # Keep the request ID, decision controls and device details in the parent view.
    extras = {"request_seconds": item["expires"] - now} if result != "none" else {}
    if record["enabled"] and "family" in record:
        rules = record["family"]
        eligible = eligible_apps(record, now)
        extras.update(daily=rules["daily"], remaining=remaining(record, day(record, now)),
                      blocked_apps=[app for app in rules["blocked_apps"] if app in eligible])
    return dict(**extras, now=now, state=state, next=change["at"] if change else None,
                request=result,
                can_request=confirmed and result == "none" and window(record, now) is not None)


def paired_address(data, digest):
    """Only an enrolled device can identify its LAN record over the tailnet."""
    matches = []
    for control in Weekly.existing(data):
        path = credentials(control)
        if path.is_file():
            auth = json.loads(path.read_text())
            if secrets.compare_digest(auth.get("digest", ""), digest):
                matches.append(auth["ip"])
    require(len(matches) == 1)
    return matches[0]


def handle(data, peer, action, token, activity=None, *, remote=False):
    require(action in ("pair", "status", "request") and re.fullmatch("[a-f0-9]{64}", token))
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    if remote:
        require(action != "pair")
        # The request cannot nominate a device. Recheck token, tag and IP under its lock.
        peer = paired_address(data, digest)
    control = reviewed(data, peer)
    with control.locked():
        now = int(time.time())
        record = control.load()
        path = credentials(control)
        require(path.is_file() and record and record["device"]["ip"] == peer)
        auth = json.loads(path.read_text())
        require(auth["tag"] == record["tag"] and auth["ip"] == peer)
        if action == "pair":
            require("digest" not in auth and auth["expires"] > now and record["enabled"])
            confirm_lease(control, record, peer)
            save(path, dict(tag=record["tag"], ip=peer, digest=digest))
        else:
            require(secrets.compare_digest(auth.get("digest", ""), digest))
        timer = timer_running()
        if activity is not None and record["enabled"]:
            require(action == "status")
            before = due(record, now)
            report(record, activity, now)
            if before and not due(record, now) and pending(record, now):
                record.pop("time_request")
            if before != due(record, now) and timer:
                control.sync(record, now, force=True)
            else:
                save(control.path, record)
        current = view(control, record, now, timer)
        if action == "request" and current["can_request"]:
            record["time_request"] = dict(id=secrets.token_hex(16), created=now, expires=now + 900,
                                          minutes=30, state="pending")
            save(control.path, record)
            current = view(control, record, now, timer)
        return current


def decide(controls, action, args, plan):
    require(action in ("approve", "decline") and set(args) == {"id", "mac", "tag"})
    require(not controls.pending, "Finish the device review first.")
    control = controls.devices["weekly"].get(args["mac"])
    require(control, "This device is no longer paired.")
    with control.locked():
        record = control.load()
        now = int(time.time())
        item = pending(record, now) if record else None
        require(item and item["id"] == args["id"] and record["tag"] == args["tag"] and
                record["device"]["mac"] == args["mac"], "This request expired or was already answered.")
        if action == "decline":
            item.update(state="declined", expires=now + 300)
            save(control.path, record)
        else:
            start = window(record, now)
            require(start is not None and timer_running(), "The pause changed or the timer is unavailable.")
            confirm_lease(control, record, record["device"]["ip"])
            previous = record.copy()
            record.update(allow_until=start + EXTRA, pause_until=0)
            record["time_request"] = dict(item, state="approved", expires=start + EXTRA)
            control.sync(record, now, force=True, persist=False)
            if record["state"] != "released":
                control.sync(previous, now, force=True)
                raise ValueError("The router did not confirm extra time. Check this device and retry.")
            save(control.path, record)
    return controls.status(plan)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["arm", "revoke"])
    parser.add_argument("address", type=IPv4Address)
    args = parser.parse_args()
    try:
        arm(DATA, str(args.address), args.action == "revoke")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Child pairing open for 90 seconds." if args.action == "arm" else "Child access revoked.")
