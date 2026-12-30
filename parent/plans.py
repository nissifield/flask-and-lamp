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


def calendar_date(value):
    require(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "Choose a calendar date.")
    date.fromisoformat(value)


def validate_declaration(value):
    """Keep adult-reviewed references as plain text. Never resolve or visit a URL."""
    require(type(value) is dict and set(value) == {"use", "contribution", "description", "links"})
    require(value["use"] in ("", "No AI used", "Used for ideas or editing",
                             "AI generated part or all of the work", "Unsure"))
    for field in ("contribution", "description"):
        text = value[field]
        require(type(text) is str and len(text) <= 400 and text.isprintable(),
                "Keep each explanation to one line of up to 400 characters.")
    links = value["links"]
    require(type(links) is list and len(links) <= 3, "Use up to three references.")
    for entry in links:
        require(type(entry) is dict and set(entry) == {"label", "url"})
        caption, url = entry["label"], entry["url"]
        require(type(caption) is str and caption.strip() and len(caption) <= 80 and caption.isprintable(),
                "Give each reference a short label of up to 80 characters.")
        message = "Use an HTTPS reference with a domain, no login details and up to 512 characters."
        require(type(url) is str and len(url) <= 512, message)
        # Only a domain and optional port are allowed in the authority. Reject user info,
        # backslashes and ambiguous or malformed escapes without echoing the private URL.
        match = re.fullmatch(r"https://([a-z0-9.-]+)(?::([0-9]{1,5}))?"
                             r"(?:[/?#](?:[a-z0-9._~:/?#@!$&'()*+,;=-]|%[0-9a-f]{2})*)?",
                             url, re.ASCII | re.IGNORECASE)
        require(match and len(match[1]) <= 253 and DOMAIN.fullmatch(match[1].lower())
                and (not match[2] or 1 <= int(match[2]) <= 65535), message)


def validate_records(records):
    require(type(records) is list and len(records) <= 24, "Use up to 24 records per milestone.")
    references = set()
    versions = set()
    limits = {"ref": 80, "note": 240, "feedback": 240, "next": 120}
    for record in records:
        require(type(record) is dict and set(record) - {"declaration", "evidenceId", "office"} == {
            "date", "kind", "status", "score", "role", "followup", *limits})
        if "office" in record:
            version = record["office"]
            require(record["kind"] == "Office file" and type(version) is dict
                    and set(version) == {"format", "sha256"}
                    and version["format"] in ("docx", "xlsx", "pptx")
                    and type(version["sha256"]) is str
                    and re.fullmatch(r"[0-9a-f]{64}", version["sha256"]),
                    "Use the planner to select a document, spreadsheet or presentation.")
            require(version["sha256"] not in versions,
                    "This file version is already recorded for this milestone. Review the existing attempt.")
            versions.add(version["sha256"])
        if "declaration" in record:
            validate_declaration(record["declaration"])
        for field, maximum in limits.items():
            value = record[field]
            require(type(value) is str and len(value) <= maximum and value.isprintable(),
                    "Use a short single line for each field.")
            record[field] = value.strip()
        ref = record["ref"].casefold()
        require(ref, "Give the task and edition a reference.")
        require(ref not in references,
                "Already recorded for this milestone. Edit the existing entry or give a revision a new reference.")
        references.add(ref)
        calendar_date(record["date"])
        if record["followup"] != "":
            calendar_date(record["followup"])
            require(record["followup"] >= record["date"], "Choose a follow-up on or after the work date.")
        require(record["kind"] in ("Paper", "Oral", "Practical", "Kolibri", "Office file", "Reviewer comment"))
        require(record["status"] in ("Assigned", "Unreturned", "Attempted", "Needs revision", "Reviewed"))
        require(record["role"] in ("Parent", "Learner", "Educator"))
        score = record["score"]
        require(score is None or (type(score) is int and 0 <= score <= 100
                                  and record["status"] not in ("Assigned", "Unreturned")
                                  and record["kind"] != "Reviewer comment"),
                "Use a whole percentage from 0 to 100 only for attempted work.")


def validate_goals(goals):
    require(type(goals) is list and len(goals) <= 46, "Use up to 46 milestones per teaching period.")
    for goal in goals:
        require(type(goal) is dict and set(goal) - {"records", "evidenceId"} == {"task", "target", "stage"})
        task = goal["task"]
        require(isinstance(task, str) and task.strip() and len(task) <= 120 and task.isprintable(),
                "Describe a milestone in 1 to 120 characters.")
        goal["task"] = task.strip()
        require(goal["stage"] in ("Planned", "Practising", "Complete"))
        calendar_date(goal["target"])
        validate_records(goal.get("records", []))


def evidence_sources(plan):
    """Only these saved objects can acquire a private transfer identifier."""
    yield from plan.get("week", {}).get("tasks", [])
    for person in plan["people"]:
        yield person
        for period in [person, *person.get("history", [])]:
            for goal in period.get("goals", []):
                yield goal
                yield from goal.get("records", [])


# Private resource shortcuts only. No inference from a child's name, device or location.
PAPERWORK = {
    "au-act": "Australia · Australian Capital Territory",
    "au-nsw": "Australia · New South Wales",
    "au-nt": "Australia · Northern Territory",
    "au-qld": "Australia · Queensland",
    "au-sa": "Australia · South Australia",
    "au-tas": "Australia · Tasmania",
    "au-vic": "Australia · Victoria",
    "au-wa": "Australia · Western Australia",
    "sg-primary": "Singapore · Primary example",
    "ph-school": "Philippines · School portfolio",
}


def check_paperwork(record, *, profile=False):
    if "paperwork" in record:
        value = record["paperwork"]
        require(type(value) is str and (value in PAPERWORK or (profile and value == "general")),
                "Choose a listed planning option or clear the preference.")


def validate(plan):
    require(set(plan) - {"household", "week", "providers", "paperwork"} == {"people", "lists"})
    check_paperwork(plan)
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
        require(set(p) - {"hagezi", "social", "goals", "history", "period", "evidenceId", "paperwork"} == {"name", "devices", "lists", "pauses"})
        check_paperwork(p, profile=True)
        validate_goals(p.get("goals", []))
        if "history" in p or "period" in p:
            history = p.get("history")
            require(type(history) is list and history and "goals" in p,
                    "Keep the earlier teaching periods with this plan.")
            previous = ""
            for earlier in history:
                require(type(earlier) is dict and set(earlier) == {"period", "goals"})
                calendar_date(earlier["period"])
                require(earlier["period"] > previous, "Use distinct teaching periods in date order.")
                previous = earlier["period"]
                validate_goals(earlier["goals"])
            calendar_date(p.get("period"))
            require(p["period"] > previous, "The new period must start after the previous one.")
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
    if "providers" in plan:
        from provider_library import validate_library
        validate_library(plan["providers"])
    if "week" in plan:
        from learning import validate_week
        validate_week(plan["week"], people)
    identifiers = set()
    for item in evidence_sources(plan):
        if "evidenceId" in item:
            value = item["evidenceId"]
            require(type(value) is str and re.fullmatch("[0-9a-f]{24}", value)
                    and value not in identifiers, "Check the private evidence links in this plan.")
            identifiers.add(value)
    return plan


def guard_periods(saved, draft):
    """Reject a stale retry that would drop or replace an existing year."""
    prior = {p["name"]: p for p in saved["people"]}
    message = "Teaching years changed. Reopen the planner and check saved work before retrying."
    for person in draft["people"]:
        old = prior.get(person["name"])
        if not old:
            continue  # Separate profile creation, removal and rename actions.
        history = person.get("history", [])
        earlier = old.get("history", [])
        if old.get("period") == person.get("period"):
            # Corrections within a period are allowed. Its identity stays fixed.
            require([h["period"] for h in history] == [h["period"] for h in earlier], message)
            continue
        require(len(history) == len(earlier) + 1 and history[:-1] == earlier, message)
        require(old.get("period", history[-1]["period"]) == history[-1]["period"], message)
        require(history[-1]["goals"] == old.get("goals", []), message)
        require(all(g["stage"] == "Planned" and not g.get("records") for g in person["goals"]),
                "Start the new year with fresh milestones and no saved attempts.")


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
