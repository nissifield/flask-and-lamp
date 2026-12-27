"""One persistent control per record, with optional key reuse on the same device."""
from contextlib import contextmanager
import fcntl
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import re
import secrets
import subprocess

from plans import address, require
from trial import lease_checks, public_line


def filter_command(device, tag, paired=False, host=None):
    """A sites-only or combined Dropbear command with fixed device and lease checks."""
    require(re.fullmatch("[0-9a-f]{12}", tag))
    mac = address(device["mac"]).lower()
    ip = str(IPv4Address(device["ip"]))
    template = Path(__file__).with_name("filter.sh").read_text()
    if host:
        from router import PRIVATE
        host = IPv4Address(host)
        require(any(host in net for net in PRIVATE) and str(host) != ip, "Check the private DNS server address.")
    command = " ".join(line.removeprefix("WEEK ").removeprefix("FEED ").strip()
                       for line in template.splitlines() if not line.startswith("#")
                       and (paired or not line.startswith("WEEK ")) and (host or not line.startswith("FEED ")))
    command = command.replace("FEED_IP", str(host))
    command = command.replace("WEEK_ACTIONS", "|lamp-week-check|lamp-week-renew" if paired else "")
    return (command.replace("TAG", tag).replace("PORT", str(20000 + int(tag, 16) % 10000))
            .replace("DEVICE_IP", ip).replace("DEVICE_MAC", mac)
            .replace("LEASE_CHECKS", lease_checks(mac, ip))
            # Keep the combined Dropbear line below the firmware limit.
            .replace("; ", ";").replace(" | ", "|").replace(" && ", "&&").replace(" || ", "||"))


class Control:
    # The first slot preserves the original names. Additional slots use opaque suffixes.
    def __init__(self, data, work=None, suffix=""):
        require(not suffix or re.fullmatch("-[0-9a-f]{12}", suffix))
        self.data = data
        self.router = data / "router"
        self.path = data / (self.stem + suffix + ".json")
        name = self.identity + suffix + "_ed25519"
        self.key = self.router / name
        self.temp = work / name if work else None
        self.pending = self.token = None

    @classmethod
    def existing(cls, data, work=None):
        for path in sorted(data.glob(cls.stem + "*.json")):
            suffix = path.stem[len(cls.stem):]
            if not suffix or re.fullmatch("-[0-9a-f]{12}", suffix):
                yield cls(data, work, suffix)

    @contextmanager
    def locked(self):
        with self.path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def load(self):
        try:
            return json.loads(self.path.read_text())
        except FileNotFoundError:
            return None

    def cancel(self):
        self.pending = self.token = None
        if self.temp:
            self.temp.unlink(missing_ok=True)
            self.temp.with_suffix(".pub").unlink(missing_ok=True)

    def stage_key(self, device, single, *, partner=None, pair_both=False, ports=()):
        current = self.load()
        other = partner.load() if partner else None
        shared = other and other.get("paired")
        if current or shared:
            record = current or other
            old = record["device"]
            require(old["mac"] == device["mac"] and old["ip"] == device["ip"],
                    "The paired address changed. Disconnect the old controls before pairing again.")
            if not current:
                # The second control gets its own link to the one device-bound private key.
                # Removing one control will leave the other able to contact the router.
                os.link(partner.key, self.temp)
            return record["tag"], bool(record.get("paired")), None
        paired = pair_both and not other
        tag = secrets.token_hex(6)
        while int(tag, 16) % 10000 in ports:
            tag = secrets.token_hex(6)
        if paired or single is filter_command:
            host = None
            import hagezi
            hosts = {hagezi.info(self.data, mode)["host"] for mode, (folder, _) in hagezi.MODES.items()
                     if (self.data / folder / "unbound.conf").is_file()}
            require(len(hosts) <= 1, "Use one server address for the managed lists.")
            host = next(iter(hosts), None)
            command = filter_command(device, tag, paired, host)
        else:
            command = single(device, tag)
        label = "device" if paired else self.label
        try:
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.temp),
                            "-C", f"flask-lamp-{label}-{tag}"], check=True, timeout=5,
                           stdin=subprocess.DEVNULL, capture_output=True)
            line = public_line(command, self.temp.with_suffix(".pub").read_text())
            require(len(line) < 3000, "The restricted key is too long for OpenWrt.")
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            self.cancel()
            raise ValueError("Could not prepare a restricted device key.") from exc
        return tag, paired, line
