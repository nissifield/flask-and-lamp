"""Account-free website filtering on one paired OpenWrt device."""
import fcntl
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time

from plans import address, domain, require, validate
from router import filter_action
import schedule
from storage import DATA, save
from trial import lease_checks, public_line, target


def command_for(device, tag):
    require(re.fullmatch("[0-9a-f]{12}", tag))
    mac = address(device["mac"]).lower()
    ip = str(IPv4Address(device["ip"]))
    template = Path(__file__).with_name("filter.sh").read_text()
    command = " ".join(line.strip() for line in template.splitlines() if not line.startswith("#"))
    return (command.replace("TAG", tag).replace("PORT", str(20000 + int(tag, 16) % 10000))
            .replace("DEVICE_IP", ip).replace("DEVICE_MAC", mac)
            .replace("LEASE_CHECKS", lease_checks(mac, ip)))


def rules_for(plan, mac):
    person = next((p for p in plan["people"] if any(d["mac"] == mac for d in p["devices"])), None)
    if not person:
        return None
    groups = [g for g in plan["lists"] if g["name"] in person["lists"]]
    allow = {domain(s) for g in groups if g["kind"] == "allow" for s in g["sites"]}
    block = {domain(s) for g in groups if g["kind"] == "block" for s in g["sites"]}

    def covered(site, sites):
        labels = site.split(".")
        return any(".".join(labels[i:]) in sites for i in range(len(labels) - 1))

    # dnsmasq chooses the longest suffix. Drop narrower blocks inside an allowed subtree.
    block = {s for s in block if not covered(s, allow)}
    return dict(block=sorted(block), allow=sorted(s for s in allow if covered(s, block)))


class Filters:
    def __init__(self, data, work=None):
        self.data = data
        self.router = data / "router"
        self.path = data / "filters.json"
        self.key = self.router / "sites_ed25519"
        self.temp = work / "sites_ed25519" if work else None
        self.pending = self.token = None

    def load(self):
        return json.loads(self.path.read_text()) if self.path.exists() else None

    def cancel(self):
        self.pending = self.token = None
        if self.temp:
            self.temp.unlink(missing_ok=True)
            self.temp.with_suffix(".pub").unlink(missing_ok=True)

    def guard_edit(self, plan):
        require(not self.pending, "Finish the website review before editing.")
        record = self.load()
        if record:
            require(rules_for(plan, record["device"]["mac"]) is not None,
                    "Disconnect the website filter before removing this device.")

    def prepare(self, plan, mac):
        self.cancel()
        mac = address(mac)
        rules = rules_for(plan, mac)
        require(rules and rules["block"], "Choose a block list with at least one site outside your exceptions.")
        require(sum(map(len, rules.values())) <= 5000, "Apply up to 5,000 domains at a time.")
        device = target(self.router, plan, mac)
        current = self.load()
        if current:
            old = current["device"]
            require(old["mac"] == mac and old["ip"] == device["ip"],
                    "Disconnect the current website filter before pairing a new device or address.")
        tag = current["tag"] if current else secrets.token_hex(6)
        line = None
        if not current:
            try:
                subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.temp),
                                "-C", "flask-lamp-sites-" + tag], check=True, timeout=5,
                               stdin=subprocess.DEVNULL, capture_output=True)
                line = public_line(command_for(device, tag), self.temp.with_suffix(".pub").read_text())
            except (OSError, subprocess.SubprocessError) as exc:
                self.cancel()
                raise ValueError("Could not prepare a restricted website key.") from exc
        self.pending = dict(device=device, tag=tag, rules=rules)
        return dict(**self.pending, line=line)

    def recheck(self, plan):
        require(self.pending, "Review the lists first.")
        mac = self.pending["device"]["mac"]
        require(rules_for(plan, mac) == self.pending["rules"] and
                target(self.router, plan, mac) == self.pending["device"],
                "The address, assignment or sites changed. Review again.")
        require(schedule.timer_running(), "Enable the server schedule timer before pairing.")
        reply = filter_action(self.router, self.key if self.load() else self.temp, "check", self.pending["rules"])
        require(reply == "ready-" + self.pending["tag"], "The router could not validate these rules.")

    def sync(self, record):
        record["state"] = "unknown"
        if record["enabled"]:
            try:
                reply = filter_action(self.router, self.key, "renew", record["rules"])
                require(reply == "active-" + record["tag"])
                record["state"] = "active"
            except (OSError, ValueError):
                pass
        if record["state"] == "unknown":
            try:
                if filter_action(self.router, self.key, "stop", {}) == "stopped-" + record["tag"]:
                    record["state"] = "skipped" if record["enabled"] else "disabled"
            except (OSError, ValueError):
                pass
        record["checked"] = int(time.time())
        save(self.path, record)

    def tick(self):
        with (self.data / "filters.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            record = self.load()
            if not record or (not record["enabled"] and record["state"] == "disabled"):
                return
            plan = validate(json.loads((self.data / "plan.json").read_text()))
            if rules_for(plan, record["device"]["mac"]) is None:
                record["enabled"] = False
            self.sync(record)

    def status(self, plan):
        record = self.load()
        if not record:
            return None
        rules = record.pop("rules")
        return dict(**record, timer=schedule.timer_running(), count=len(rules["block"]),
                    changed=rules != rules_for(plan, record["device"]["mac"]))

    def handle(self, action, args, plan):
        with (self.data / "filters.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if action == "prepare":
                return self.prepare(plan, args["mac"])
            if action == "verify":
                self.token = None
                self.recheck(plan)
                self.token = secrets.token_urlsafe(24)
                self.until = time.monotonic() + 180
                return dict(token=self.token)
            if action == "enable":
                require(self.token and self.token == args["token"] and time.monotonic() < self.until,
                        "Verification expired. Review again.")
                self.token = None
                self.recheck(plan)
                record = dict(**self.pending, enabled=True, state="unknown", checked=0)
                if not self.load():
                    os.replace(self.temp, self.key)
                save(self.path, record)
                self.cancel()
                self.sync(record)
            elif action == "cancel":
                self.cancel()
            elif action in ("disable", "disconnect"):
                self.cancel()
                record = self.load()
                require(record, "No website filter is paired.")
                record.update(enabled=False, state="unknown")
                save(self.path, record)
                self.sync(record)
                if action == "disconnect":
                    require(record["state"] == "disabled",
                            "Removal unconfirmed. Renewals stopped. Retry when the router is online.")
                    self.path.unlink()
                    self.key.unlink(missing_ok=True)
                    return dict(disconnected=record["tag"])
            elif action != "status":
                raise ValueError("Unknown website filter action.")
            return self.status(plan)


if __name__ == "__main__":
    os.umask(0o077)
    if (DATA / "filters.json").exists():
        Filters(DATA).tick()
