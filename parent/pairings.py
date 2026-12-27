"""Dispatch owner actions to the selected device, keeping approvals and controls separate."""
import secrets

from filters import Filters
from plans import address, require
import schedule
from schedule import Weekly


TYPES = {"weekly": Weekly, "sites": Filters}


class Pairings:
    """One dashboard owns enrollment. The timer only updates existing records."""

    def __init__(self, data, work):
        self.data = data
        self.work = work
        self.pending = None
        self.devices = {kind: {} for kind in TYPES}
        for kind, cls in TYPES.items():
            for control in cls.existing(data, work):
                mac = address(control.load()["device"]["mac"])
                require(mac not in self.devices[kind], "Duplicate pairing. Check the server’s saved controls.")
                self.devices[kind][mac] = control

    def status(self, plan):
        timer = schedule.timer_running() if any(self.devices.values()) else False
        return {kind: [control.status(plan, timer) for control in group.values()]
                for kind, group in self.devices.items()}

    def guard_edit(self, plan):
        require(not self.pending, "Finish the current device review before editing.")
        for group in self.devices.values():
            for control in group.values():
                control.guard_edit(plan)

    def guard_trial(self, mac):
        require(not self.pending, "Finish the current device review before testing.")
        control = self.devices["weekly"].get(address(mac))
        require(not control or not control.load()["enabled"],
                "Disable the pause controls on this device before testing.")

    def prepare(self, kind, args, plan):
        require(not self.pending, "Finish the current device review first.")
        mac = address(args["mac"])
        control = self.devices[kind].get(mac)
        if not control:
            cls = TYPES[kind]
            # Keep the legacy primary file when available. Each additional record
            # has a server-generated slot unrelated to a submitted device name.
            suffix = "-" + secrets.token_hex(6) if (self.data / (cls.stem + ".json")).exists() else ""
            control = cls(self.data, self.work, suffix)
            require(not control.path.exists(), "Pairing changed. Please try again.")
        partner = self.devices["weekly" if kind == "sites" else "sites"].get(mac)
        # A shared key reserves its DNS listener port even if filtering is still off.
        ports = {int(item.load()["tag"], 16) % 10000
                 for group in self.devices.values() for item in group.values()}
        result = control.handle("prepare", args, plan, partner=partner,
                                pair_both=args.get("pair_both") is True, ports=ports)
        self.pending = kind, mac, control
        return result

    def handle(self, kind, action, args, plan):
        if action == "prepare":
            return self.prepare(kind, args, plan)
        group = self.devices[kind]
        mac = address(args["mac"]) if "mac" in args else None
        if action in ("cancel", "verify", "enable"):
            if not self.pending and action == "cancel":
                return group[mac].status(plan) if mac in group else None
            require(self.pending, "Review the device again.")
            expected, target, control = self.pending
            require(expected == kind and (mac is None or mac == target), "The reviewed device changed.")
            try:
                return control.handle(action, args, plan)
            finally:
                if not control.pending:
                    self.pending = None
                if control.path.exists():
                    group[target] = control

        # Legacy callers omit the selector only when there is a single unambiguous target.
        if mac is None:
            require(len(group) <= 1, "Choose the device to manage.")
            mac = next(iter(group), None)
        control = group.get(mac)
        if action == "status":
            return control.status(plan) if control else None
        require(not self.pending, "Finish the current device review first.")
        require(control, "No control is paired for this device.")
        record = control.load()
        if "mac" in args or "tag" in args:
            require(args.get("tag") == record["tag"], "This pairing changed. Refresh its status.")
        result = control.handle(action, args, plan)
        if action == "disconnect":
            del group[mac]
            other = self.devices["weekly" if kind == "sites" else "sites"].get(mac)
            paired = bool(record.get("paired"))
            retained = bool(paired and other and other.load()["tag"] == record["tag"])
            result.update(paired=paired, retained=retained)
            result.setdefault("confirmed", True)
        return result
