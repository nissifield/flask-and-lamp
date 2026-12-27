"""Validate a household plan and prepare offline previews. No router or DNS writes."""
from datetime import date
from ipaddress import IPv4Address
import re
import time

DAYS = "Mon Tue Wed Thu Fri Sat Sun".split()
MAC = re.compile(r"[0-9A-F][02468ACE](?::[0-9A-F]{2}){5}")
DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{1,58}[a-z0-9])")
CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")


def require(condition, message="Check the plan format."):
    if not condition:
        raise ValueError(message)


def address(value):
    mac = value.strip().upper()
    require(MAC.fullmatch(mac) and mac != "00:00:00:00:00:00",
            "Use the device’s Wi-Fi or Ethernet address, such as 02:00:00:00:00:01.")
    return mac


def read_leases(lines, exclude):
    """Keep only display fields from dnsmasq. Never keep client IDs."""
    now = int(time.time())
    devices = {}
    for line in lines:
        try:
            expires, value, ip, name, *_ = line.split()
            mac = address(value)
            expiry = int(expires)
            if ip in exclude or (expiry and expiry <= now) or not IPv4Address(ip).is_private:
                continue
            if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", name):
                name = ""
            devices[mac] = dict(ip=ip, name=name, expires=expiry)
        except ValueError:
            continue
    require(devices, "No usable leases found. The previous snapshot is unchanged.")
    return dict(taken=now, devices=devices)


def label(value):
    value = value.strip()
    require(0 < len(value) <= 48 and value.isprintable(), "Enter a name of 1 to 48 characters.")
    return value


def domain(value):
    site = value.strip().lower().removesuffix(".")
    require(len(site) <= 253 and DOMAIN.fullmatch(site),
            "Use a domain like games.example without a URL, path, wildcard or port.")
    return site


def clock(value):
    require(CLOCK.fullmatch(value), "Select a time in hours and minutes.")
    return value


def validate(plan):
    require(set(plan) - {"household"} == {"people", "lists"})
    scope = plan.get("household", [])
    require(type(scope) is list and len(set(scope)) == len(scope) and set(scope) <= {"hagezi", "social"})
    people, lists = plan["people"], plan["lists"]
    require(type(people) is list and type(lists) is list)
    require(len(people) <= 50 and len(lists) <= 100, "Use up to 50 profiles and 100 lists.")
    for group in (people, lists):
        names = set()
        for entry in group:
            entry["name"] = label(entry["name"])
            name = entry["name"].casefold()
            require(name not in names, "Choose a different name. This one is already in use.")
            names.add(name)
    for item in lists:
        require(type(item.get("all", False)) is bool and ("all" not in item or item.get("kind") == "block"))
        require(set(item) - {"all"} == {"name", "kind", "sites"} and item["kind"] in ("allow", "block"))
        require(isinstance(item["sites"], list))
        item["sites"] = sorted(set(map(domain, item["sites"])))
        require(1 <= len(item["sites"]) <= 5000, "Use 1 to 5,000 different domains per list.")
    assigned = set()
    for p in people:
        require(set(p) - {"hagezi", "social", "goals"} == {"name", "devices", "lists", "pauses"})
        goals = p.get("goals", [])
        require(type(goals) is list and len(goals) <= 24, "Use up to 24 milestones per profile.")
        for goal in goals:
            require(type(goal) is dict and set(goal) == {"task", "target", "stage"})
            task = goal["task"]
            require(isinstance(task, str) and task.strip() and len(task) <= 120 and task.isprintable(),
                    "Describe a milestone in 1 to 120 characters.")
            goal["task"] = task.strip()
            require(goal["stage"] in ("Planned", "Practising", "Complete"))
            target = goal["target"]
            require(isinstance(target, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", target))
            date.fromisoformat(target)
        require(all(type(p.get(key, False)) is bool for key in ("hagezi", "social")))
        require(type(p["devices"]) is list and type(p["pauses"]) is list and type(p["lists"]) is list)
        require(len(p["devices"]) <= 32 and len(p["pauses"]) <= 24,
                "Use up to 32 devices and 24 schedules per profile.")
        for device in p["devices"]:
            require(set(device) == {"mac", "name"})
            device["mac"] = address(device["mac"])
            device["name"] = label(device["name"])
            require(device["mac"] not in assigned, "That device already has a profile. Unassign it first.")
            assigned.add(device["mac"])
        require(set(p["lists"]) <= {item["name"] for item in lists})
        require(len(p["lists"]) == len(set(p["lists"])))
        for i, pause in enumerate(p["pauses"]):
            require(pause not in p["pauses"][:i], "This pause is already scheduled.")
            require(set(pause) == {"days", "start", "end"})
            require(pause["days"] in ("weekdays", "weekends", "daily"))
            require(clock(pause["start"]) != clock(pause["end"]), "Choose two different times.")
    return plan


def windows(pause):
    """Split overnight pauses at midnight and carry Friday night into Saturday."""
    days = {"weekdays": DAYS[:5], "weekends": DAYS[5:], "daily": DAYS}[pause["days"]]
    start, end = pause["start"], pause["end"]
    if start < end:
        yield days, start, end
    else:
        yield days, start, "24:00"
        if end != "00:00":
            following = [DAYS[(DAYS.index(d) + 1) % 7] for d in days]
            yield following, "00:00", end


def managed(plan, person):
    return {name: True for name in ("hagezi", "social")
            if person.get(name) or name in plan.get("household", [])}


def groups_for(person, lists):
    return [g for g in lists if g.get("all") or g["name"] in person["lists"]]


def preview(plan, index, day, at, host, data=None):
    require(type(index) is int and 0 <= index < len(plan["people"]), "Select a profile.")
    require(day in DAYS)
    clock(at)
    site = domain(host)
    person = plan["people"][index]
    rules, paused = [], False
    for pause in person["pauses"]:
        for days, start, end in windows(pause):
            paused |= day in days and start <= at < end
            if not person["devices"]:
                continue
            # firewall4 includes the final second of the time range.
            hour, minute = map(int, end.split(":"))
            last = hour * 3600 + minute * 60 - 1
            stop = f"{last // 3600:02d}:{last // 60 % 60:02d}:59"
            rules.append("\n".join([
                "config rule", f"    option name 'Family pause {index+1}-{len(rules)+1}'",
                "    option enabled '0'", "    option src 'lan'", "    option dest 'wan'",
                "    option proto 'all'",
                *(f"    list src_mac '{d['mac']}'" for d in person["devices"]),
                f"    option weekdays '{' '.join(days)}'", f"    option start_time '{start}:00'",
                f"    option stop_time '{stop}'", "    option target 'REJECT'"]))
    groups = groups_for(person, plan["lists"])
    matches = [g for g in groups if any(site == s or site.endswith("." + s) for s in g["sites"])]
    allowed = [g for g in matches if g["kind"] == "allow"]
    if paused:
        result = "Internet paused for new connections. The local classroom stays available."
    elif allowed:
        result = "Allowed by " + ", ".join(g["name"] for g in allowed) + "."
    elif matches:
        result = "Blocked by " + ", ".join(g["name"] for g in matches) + "."
    elif feeds := managed(plan, person):
        import hagezi
        from storage import DATA
        hits = []
        if feeds.get("hagezi") and hagezi.matches(data or DATA, site):
            hits.append("NSFW")
        if feeds.get("social") and hagezi.matches(data or DATA, site, "both" if feeds.get("hagezi") else "social"):
            hits.append("Social")
        result = ("Blocked by HaGeZi " + " and ".join(hits) + "." if hits
                  else "No matching list. Your usual DNS settings would still apply.")
    else:
        result = "No matching list. Your usual DNS settings would still apply."
    exports = {kind: "\n".join(sorted({s for g in groups if g["kind"] == kind for s in g["sites"]}))
               for kind in ("allow", "block")}
    if rules:
        exports["router"] = "# Disabled rules for review. Never replace the firewall file.\n" + "\n\n".join(rules)
    return dict(result=result, exports=exports)
