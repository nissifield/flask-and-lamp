"""Parent-approved controls and a single replaceable, child-consented daily summary."""
from datetime import datetime
import re
from zoneinfo import ZoneInfo

from plans import clock, require


def day(record, now):
    return datetime.fromtimestamp(now, ZoneInfo(record["zone"])).date().isoformat()


def packages(items):
    require(type(items) is list and len(items) <= 60)
    require(all(isinstance(p, str) and len(p) <= 180 and
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+", p)
                for p in items))
    require(len(set(items)) == len(items))


def minutes(n):
    return type(n) is int and 0 <= n <= 1500


def report(record, data, now):
    require(type(data) is dict and set(data) == {"day", "minutes", "apps", "managed", "suspended"})
    require(type(data["managed"]) is bool and type(data["apps"]) is list and len(data["apps"]) <= 60)
    require(data["minutes"] is None or minutes(data["minutes"]))
    require(data["minutes"] is not None or not data["apps"])
    packages(data["suspended"])
    for app in data["apps"]:
        require(type(app) is dict and set(app) == {"id", "label", "minutes"} and minutes(app["minutes"]))
        label = app["label"]
        require(isinstance(label, str) and 0 < len(label) <= 48 and label.isprintable())
    ids = [app["id"] for app in data["apps"]]
    packages(ids)
    require(not data["suspended"] or data["managed"] and set(data["suspended"]) <= set(ids))
    today = day(record, now)
    if data["day"] != today:
        # Never charge yesterday's total to today or trust a client-supplied time zone.
        data = dict(data, day=today, minutes=None, apps=[], suspended=[])
    record["activity"] = dict(data, seen=now)


def remaining(record, date):
    limit = record.get("family", {}).get("daily", 0)
    activity = record.get("activity", {})
    if limit and activity.get("day") == date and activity.get("minutes") is not None:
        return max(0, limit - activity["minutes"])


def periods(record):
    family = record.get("family", {})
    return record["pauses"] + [family[k] for k in ("bedtime", "school") if family.get(k)]


def eligible_apps(record, now):
    activity = record.get("activity", {})
    if (activity.get("managed") and activity.get("day") == day(record, now)
            and 0 <= now - activity["seen"] <= 2700 and activity["minutes"] is not None):
        return {app["id"] for app in activity["apps"]}
    return set()


def validate_rules(record, rules, now):
    require(type(rules) is dict and set(rules) == {"bedtime", "school", "daily", "blocked_apps"})
    require(type(rules["daily"]) is int and 0 <= rules["daily"] <= 1440,
            "Choose 1–1440 minutes or 0 for no daily limit.")
    for key in ("bedtime", "school"):
        pause = rules[key]
        if pause is not None:
            require(type(pause) is dict and set(pause) == {"start", "end", "days"})
            require(pause["days"] in ("weekdays", "weekends", "daily"))
            require(isinstance(pause["start"], str) and isinstance(pause["end"], str))
            require(clock(pause["start"]) != clock(pause["end"]), "Choose two different times.")
    packages(rules["blocked_apps"])
    if rules["blocked_apps"]:
        require(set(rules["blocked_apps"]) <= eligible_apps(record, now),
                "Refresh My Lamp on a managed device and select only shared apps.")
    return rules
