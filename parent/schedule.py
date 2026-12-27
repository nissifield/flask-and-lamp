"""One paired device with timed pauses and optional weekly hours."""
from datetime import datetime
from ipaddress import IPv4Address
import json
import os
import secrets
import subprocess
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from family_rules import day as local_day, periods, remaining, validate_rules
from plans import DAYS, address, require, validate, windows
from router import schedule_action
from storage import DATA, save
from control import Control
from trial import device_rule, target

TIMER = "flask-and-lamp-schedule.timer"


def timer_running():
    try:
        return subprocess.run(["systemctl", "--user", "is-active", "--quiet", TIMER],
                              capture_output=True, timeout=3).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def command_for(device, tag):
    """Dropbear accepts three fixed commands, with no free-form rule arguments."""
    require(len(tag) == 12 and all(c in "0123456789abcdef" for c in tag))
    table = f"inet lamp_week_{tag}"
    checks, batch = device_rule(address(device["mac"]).lower(), str(IPv4Address(device["ip"])), table, 90)
    return (
        "case ${SSH_ORIGINAL_COMMAND-} in "
        f"lamp-week-resume) nft destroy table {table} && echo released-{tag};; "
        f"lamp-week-check|lamp-week-renew) {checks}"
        "if [ $SSH_ORIGINAL_COMMAND = lamp-week-check ]; then op=-c; else op=; fi; "
        f"echo 'destroy table {table}; {batch}' | nft $op -f - || exit 1; "
        f"if [ x$op = x-c ]; then echo ready-{tag}; "
        "uci -q get system.@system[0].zonename && date '+%s %z'; "
        f"else echo paused-{tag}; fi;; *) exit 1;; esac"
    )


def zone_from_check(reply, tag):
    fields = reply.split()
    require(len(fields) == 4 and fields[0] == "ready-" + tag,
            "Set a named time zone in OpenWrt and check the restricted key.")
    try:
        zone = ZoneInfo(fields[1])
        instant = int(fields[2])
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError("The router needs a valid named time zone.") from exc
    require(abs(time.time() - instant) < 60 and
            datetime.fromtimestamp(instant, zone).strftime("%z") == fields[3],
            "The router clock or UTC offset differs from the server. Check time synchronisation.")
    return zone.key


def pauses_for(plan, mac):
    for person in plan["people"]:
        if any(d["mac"] == mac for d in person["devices"]):
            return person["pauses"]
    return None


def due(record, now):
    if not record["enabled"] or record["allow_until"] > now:
        return False
    if record.get("pause_until", 0) > now:
        return True
    local = datetime.fromtimestamp(now, ZoneInfo(record["zone"]))
    day, clock = DAYS[local.weekday()], local.strftime("%H:%M")
    return remaining(record, local.date().isoformat()) == 0 or any(day in days and start <= clock < end
               for pause in periods(record) for days, start, end in windows(pause))


def next_change(record, now):
    """Walk real minutes so skipped or repeated local times follow the worker."""
    if not record["enabled"]:
        return None
    current = due(record, now)
    until = record.get("pause_until", 0)
    if until > now:
        if not due(record, until):
            return dict(at=until, pause=False)
        now = until
    exhausted = remaining(record, local_day(record, now)) == 0
    if not periods(record) and not exhausted:
        return None
    boundaries = [window for pause in periods(record) for window in windows(pause)]
    zone = ZoneInfo(record["zone"])
    for minute in range(now // 60 + 1, now // 60 + 8 * 1440 + 1):
        instant = minute * 60
        local = datetime.fromtimestamp(instant, zone)
        day = DAYS[local.weekday()]
        clock = f"{local.hour:02d}:{local.minute:02d}"
        over_limit = exhausted and remaining(record, local.date().isoformat()) == 0
        scheduled = any(day in days and start <= clock < end for days, start, end in boundaries)
        paused = instant >= record["allow_until"] and (over_limit or scheduled)
        if paused != current:
            return dict(at=instant, pause=paused)
    return None


class Weekly(Control):
    stem, identity, label = "schedule", "weekly", "week"

    def guard_edit(self, plan):
        record = self.load()
        if record:
            require(pauses_for(plan, record["device"]["mac"]) is not None,
                    "Disconnect the pause controls before removing this device.")
        require(not self.pending, "Finish the schedule review before editing.")

    def prepare(self, plan, mac, manual_only=False, **options):
        self.cancel()
        mac = address(mac)
        pauses = pauses_for(plan, mac)
        require(pauses is not None, "Choose an assigned device.")
        device = target(self.router, plan, mac)
        tag, paired, line = self.stage_key(device, command_for, **options)
        self.pending = dict(device=device, tag=tag, paired=paired, pauses=[] if manual_only else pauses)
        return dict(**self.pending, line=line)

    def recheck(self, plan):
        require(self.pending, "Review this schedule again.")
        mac = self.pending["device"]["mac"]
        require((not self.pending["pauses"] or pauses_for(plan, mac) == self.pending["pauses"]) and
                target(self.router, plan, mac) == self.pending["device"],
                "The device, address or draft changed. Review the schedule again.")
        require(timer_running(), "The server schedule timer is offline. Enable it before pairing.")
        reply = schedule_action(self.router, self.key if self.load() else self.temp, "check")
        return zone_from_check(reply, self.pending["tag"])

    def verify(self, plan):
        self.token = None
        zone = self.recheck(plan)
        self.pending["zone"] = zone
        self.token = secrets.token_urlsafe(24)
        self.until = time.monotonic() + 180
        preview = self.reviewed_record(self.load())
        return dict(token=self.token, zone=zone, starts_paused=due(preview, time.time()),
                    preserved_family="family" in preview)

    def reviewed_record(self, old):
        record = dict(**self.pending, enabled=True, state="unknown", allow_until=0, pause_until=0, checked=0)
        if old and old["tag"] == record["tag"] and old["device"]["ip"] == record["device"]["ip"]:
            for key in ("family", "activity"):
                if key in old:
                    record[key] = old[key]
        return record

    def sync(self, record, now, force=False, manual=False, persist=True):
        """Renew only an approved window. Never read new rules from an edited draft."""
        pause = manual or due(record, now)
        if not force and not pause and record["state"] == "released":
            return
        try:
            if pause:
                reply = schedule_action(self.router, self.key, "renew")
                require(reply == "paused-" + record["tag"])
                record["state"] = "paused"
                if manual:
                    record.update(pause_until=now + 1800, allow_until=0)
            else:
                reply = schedule_action(self.router, self.key, "resume")
                require(reply == "released-" + record["tag"])
                record["state"] = "released"
        except (OSError, ValueError):
            # A lost reply can follow a successful write. Try to remove it immediately.
            record["state"] = "unknown"
            if pause:
                try:
                    if schedule_action(self.router, self.key, "resume") == "released-" + record["tag"]:
                        record["state"] = "skipped"
                except (OSError, ValueError):
                    pass
        record["checked"] = now
        if persist:
            save(self.path, record)

    def tick(self):
        with self.locked():
            record = self.load()
            if not record or not record["enabled"]:
                return
            if "activity" in record and record["activity"]["day"] != local_day(record, time.time()):
                record.pop("activity")
                save(self.path, record)
            plan = validate(json.loads((self.data / "plan.json").read_text()))
            if pauses_for(plan, record["device"]["mac"]) is None:
                record["enabled"] = False
                save(self.path, record)
                self.sync(record, int(time.time()), force=True)
                return
            self.sync(record, int(time.time()))

    def enable(self, plan, token):
        require(self.token and self.token == token and time.monotonic() < self.until,
                "Verification expired. Review the schedule again.")
        self.token = None
        require(self.recheck(plan) == self.pending["zone"], "The router time zone changed. Review again.")
        old = self.load()
        record = self.reviewed_record(old)
        if not old:
            os.replace(self.temp, self.key)
        save(self.path, record)
        self.cancel()
        self.sync(record, int(time.time()), force=True)

    def status(self, plan, timer=None):
        record = self.load()
        if not record:
            return None
        now = int(time.time())
        request = record.get("time_request")
        if request and (request["state"] != "pending" or request["expires"] <= now):
            record.pop("time_request")
        if "activity" in record and record["activity"]["day"] != local_day(record, now):
            record["activity"] = dict(record["activity"], minutes=None, apps=[], suspended=[])
        return dict(**record, remaining=remaining(record, local_day(record, now)), timer=timer_running() if timer is None else timer,
                    next=next_change(record, now), due=due(record, now))

    def handle(self, action, args, plan, **options):
        with self.locked():
            if action == "prepare":
                return self.prepare(plan, args["mac"], args.get("manual_only") is True, **options)
            if action == "verify":
                return self.verify(plan)
            if action == "enable":
                self.enable(plan, args["token"])
            elif action == "cancel":
                self.cancel()
            elif action == "family":
                record = self.load()
                require(record and record["enabled"] and not self.pending and args["tag"] == record["tag"])
                require(set(args) == {"mac", "tag", "rules", "previous"} and
                        args["previous"] == record.get("family"), "Settings changed. Refresh before saving.")
                now = int(time.time())
                rules = validate_rules(record, args["rules"], now)
                device = record["device"]
                require(timer_running() and target(self.router, plan, device["mac"]) == device,
                        "Check the timer and device lease before saving.")
                record["family"] = rules
                if not due(record, now):
                    record.pop("time_request", None)
                self.sync(record, now, force=True)
            elif action == "pause":
                record = self.load()
                require(record and record["enabled"] and not self.pending, "Enable device controls first.")
                device = record["device"]
                require(isinstance(args, dict) and args.get("tag") == record["tag"] and
                        target(self.router, plan, device["mac"]) == device,
                        "The paired device changed. Review its address and settings.")
                require(timer_running(), "The server timer is offline. Check it before pausing.")
                now = int(time.time())
                require(not due(record, now), "This device already has a pause. Refresh its status.")
                record.pop("time_request", None)
                self.sync(record, now, manual=True)
            elif action in ("allow", "disable", "disconnect"):
                self.cancel()
                record = self.load()
                require(record, "No device is paired.")
                now = int(time.time())
                record.pop("time_request", None)
                if action == "allow":
                    require(record["enabled"], "The schedule is disabled.")
                    record["allow_until"] = now + 1800 if (periods(record) or record.get("family", {}).get("daily")) else 0
                else:
                    record.pop("activity", None)
                    record.update(enabled=False, allow_until=0)
                # Persist the stop intent before contacting the router.
                record.update(state="unknown", pause_until=0)
                save(self.path, record)
                self.sync(record, now, force=True)
                if action == "disconnect":
                    self.path.with_suffix(".child").unlink(missing_ok=True)
                    self.path.unlink()
                    self.key.unlink(missing_ok=True)
                    return dict(disconnected=record["tag"], confirmed=record["state"] == "released")
            elif action != "status":
                raise ValueError("Unknown schedule action.")
            return self.status(plan)


if __name__ == "__main__":
    os.umask(0o077)
    if (DATA / "schedule.json").exists():
        Weekly(DATA).tick()
