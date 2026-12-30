"""Account-free website filtering on one paired OpenWrt device."""
import json
import os
import secrets
import time

from plans import groups_for, managed, address, domain, require, validate
from router import filter_action
import schedule
from storage import DATA, save
from control import Control, filter_command as command_for
from trial import target


def rules_for(plan, mac):
    person = next((p for p in plan["people"] if any(d["mac"] == mac for d in p["devices"])), None)
    if not person:
        return None
    groups = groups_for(person, plan["lists"])
    allow = {domain(s) for g in groups if g["kind"] == "allow" for s in g["sites"]}
    block = {domain(s) for g in groups if g["kind"] == "block" for s in g["sites"]}

    def covered(site, sites):
        labels = site.split(".")
        return any(".".join(labels[i:]) in sites for i in range(len(labels) - 1))

    # dnsmasq chooses the longest suffix. Drop narrower blocks inside an allowed subtree.
    block = {s for s in block if not covered(s, allow)}
    feeds = managed(plan, person)
    inherited = {s for g in groups if g.get("all") for s in g["sites"]}
    household = plan.get("household", [])
    rules = dict(block=sorted(block), allow=sorted(s for s in allow if feeds or covered(s, block)
                                                  or covered(s, inherited)), **feeds)
    if inherited or household:
        rules["inherited"] = sorted([g["name"] for g in groups if g.get("all")])
        rules["managed_all"] = sorted(household)
        # A managed feed can change underneath an exception at any refresh.
        rules["exceptions"] = sorted(s for s in allow if household or covered(s, inherited))
        parents = {s.split(".", i)[-1] for s in inherited for i in range(1, s.count("."))}
        rules["broad"] = sorted(allow & parents)
    return rules


class Filters(Control):
    stem, identity, label = "filters", "sites", "sites"

    def guard_edit(self, plan):
        require(not self.pending, "Finish the website review before editing.")
        record = self.load()
        if record:
            require(rules_for(plan, record["device"]["mac"]) is not None,
                    "Disconnect the website filter before removing this device.")

    def prepare(self, plan, mac, **options):
        self.cancel()
        mac = address(mac)
        rules = rules_for(plan, mac)
        require(rules and (rules["block"] or rules.get("hagezi") or rules.get("social")), "Choose a block list with at least one site outside your exceptions.")
        require(len(rules["allow"]) + len(rules["block"]) <= 5000, "Apply up to 5,000 domains at a time.")
        require(not rules.get("broad"), "An exception covers a wider domain than a household block. Narrow it first.")
        device = target(self.router, plan, mac)
        feed = None
        if rules.get("hagezi"):
            import hagezi
            feed = hagezi.info(self.data)
        social = None
        if rules.get("social"):
            import hagezi
            mode = "both" if feed else "social"
            try:
                social = hagezi.info(self.data, mode)
                social["refreshed"] = int((self.data / hagezi.MODES[mode][0] / "unbound.conf").stat().st_mtime)
            except (ValueError, OSError) as exc:
                raise ValueError(f"Set up the private HaGeZi Social resolver ({mode}) on the server first.") from exc
        tag, paired, line = self.stage_key(device, command_for, **options)
        self.pending = dict(device=device, tag=tag, paired=paired, rules=rules)
        return dict(**self.pending, line=line, feed=feed, social=social)

    def recheck(self, plan):
        require(self.pending, "Review the lists first.")
        mac = self.pending["device"]["mac"]
        require(rules_for(plan, mac) == self.pending["rules"] and
                target(self.router, plan, mac) == self.pending["device"],
                "The address, assignment or sites changed. Review again.")
        require(schedule.timer_running(), "Enable the server schedule timer before pairing.")
        try:
            reply = filter_action(self.router, self.key if self.load() else self.temp, "check", self.pending["rules"])
        except ValueError as exc:
            if self.pending["rules"].get("hagezi") or self.pending["rules"].get("social"):
                raise ValueError("Check the HaGeZi service and the current device lease. Older website keys "
                                 "need to be replaced, including both controls for a combined key.") from exc
            raise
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
        with self.locked():
            record = self.load()
            if not record or (not record["enabled"] and record["state"] == "disabled"):
                return
            plan = validate(json.loads((self.data / "plan.json").read_text()))
            if rules_for(plan, record["device"]["mac"]) is None:
                record["enabled"] = False
            self.sync(record)

    def status(self, plan, timer=None):
        record = self.load()
        if not record:
            return None
        rules = record.pop("rules")
        return dict(**record, timer=schedule.timer_running() if timer is None else timer,
                    count=len(rules["block"]), hagezi=rules.get("hagezi", False),
                    social=rules.get("social", False),
                    changed=rules != rules_for(plan, record["device"]["mac"]))

    def handle(self, action, args, plan, **options):
        with self.locked():
            if action == "prepare":
                return self.prepare(plan, args["mac"], **options)
            if action == "verify":
                self.token = None
                self.recheck(plan)
                self.token = secrets.token_urlsafe(24)
                self.until = time.monotonic() + 180
                return dict(token=self.token)
            if action == "enable":
                require(self.token and self.token == args["token"] and time.monotonic() < self.until,
                        "Verification expired. Review again.")
                if self.pending["rules"].get("exceptions"):
                    require(args.get("approve_exceptions") is True,
                            "Review and approve these household exceptions for this device.")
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
