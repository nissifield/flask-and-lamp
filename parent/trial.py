"""One explicitly confirmed, time-limited OpenWrt trial in an owner session."""
import json
import os
from ipaddress import IPv4Address
import secrets
import subprocess
import time

from plans import address, require
from router import PRIVATE, fetch_leases, trial_action


def device_rule(mac, ip, table, seconds):
    """Compose the bounded rule for a validated device and a private table."""
    # One atomic transaction. Even if the server disappears the set element expires.
    batch = (
        f"create table {table}; "
        f"add set {table} clients {{ type ether_addr; flags timeout; timeout {seconds}s; }}; "
        f"add chain {table} trial {{ type filter hook forward priority -1; policy accept; }}; "
        f"add rule {table} trial iifname '$lan' oifname '$wan' ip saddr {ip} "
        f"ether saddr @clients ct state new counter reject; "
        f"add element {table} clients {{ {mac} }}"
    )
    return lease_checks(mac, ip), batch


def lease_checks(mac, ip):
    return (
        f"awk -v m={mac} -v i={ip} -v t=$(date +%s) "
        "'!$1 || $1>t {if(tolower($2)==m) a++; if($3==i) b++; if(tolower($2)==m && $3==i) ok=1} "
        "END {exit !(ok && a==1 && b==1)}' /tmp/dhcp.leases || exit 1; "
        "lan=$(ubus call network.interface.lan status | jsonfilter -e '@.l3_device'); "
        "wan=$(ubus call network.interface.wan status | jsonfilter -e '@.l3_device'); "
        "case $lan:$wan in :*|*:|*[!a-zA-Z0-9_.:-]*) exit 1;; esac; "
        "[ x$lan != x$wan ] || exit 1; "
    )


def forced_command(mac, ip, tag, deadline):
    """Bind a single-use public key to one MAC, one IPv4 lease and one table.

    All nft syntax is fixed here. No part of SSH_ORIGINAL_COMMAND is evaluated.
    Use only single quotes inside the double-quoted Dropbear key option.
    """
    mac = address(mac).lower()
    ip = str(IPv4Address(ip))
    require(tag.isalnum() and tag.isascii() and type(deadline) is int)
    table = f"inet lamp_{tag}"
    checks, batch = device_rule(mac, ip, table, 600)
    return (
        f"case ${{SSH_ORIGINAL_COMMAND-}} in "
        f"lamp-stop) nft destroy table {table} && echo removed;; "
        f"lamp-status) nft -j list table {table};; "
        f"lamp-check|lamp-start) "
        f"[ $(date +%s) -le {deadline} ] || exit 1; "
        f"{checks}"
        "if [ $SSH_ORIGINAL_COMMAND = lamp-check ]; then op=-c; "
        f"else op=; mkdir /tmp/lamp_{tag} || exit 1; fi; "
        f"echo '{batch}' | nft $op -f - || exit 1; "
        f"if [ x$op = x-c ]; then echo ready; else nft -j list table {table}; fi;; "
        "*) exit 1;; esac"
    )


def public_line(command, public_key):
    escaped = command.replace("\\", "\\\\").replace('"', '\\"')
    return (f'command="{escaped}",no-port-forwarding,no-agent-forwarding,'
            f'no-X11-forwarding,no-pty {public_key.strip()}')


def target(directory, plan, mac):
    matches = [(p, d) for p in plan["people"] for d in p["devices"] if d["mac"] == mac]
    require(len(matches) == 1, "Choose one assigned device.")
    person, device = matches[0]
    devices = fetch_leases(directory)["devices"]
    require(mac in devices, "This device has no current lease. Check its Wi-Fi address.")
    ip = devices[mac]["ip"]
    require(any(IPv4Address(ip) in net for net in PRIVATE), "Use a private LAN device.")
    require(sum(d["ip"] == ip for d in devices.values()) == 1, "Multiple leases share this address.")
    require(ip not in os.environ.get("SSH_CONNECTION", "").split()[::2],
            "This is the computer running your parent session. Choose a different device.")
    return dict(mac=mac, ip=ip, name=device["name"], profile=person["name"])


class Trial:
    def __init__(self, router, work):
        self.router = router
        self.key = work / "trial_ed25519"
        self.device = None
        self.active = False
        self.confirmation = None

    def reset(self):
        self.device = self.confirmation = None
        self.active = False
        self.key.unlink(missing_ok=True)
        self.key.with_suffix(".pub").unlink(missing_ok=True)

    def prepare(self, plan, mac):
        require(not self.device, "Close the current test first.")
        device = target(self.router, plan, address(mac))
        self.tag = secrets.token_hex(6)
        self.deadline = int(time.time()) + 900
        command = forced_command(device["mac"], device["ip"], self.tag, self.deadline)
        try:
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key),
                            "-C", "flask-lamp-test-" + self.tag], check=True,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
            line = public_line(command, self.key.with_suffix(".pub").read_text())
        except (OSError, subprocess.SubprocessError) as exc:
            self.reset()
            raise ValueError("Unable to create a temporary trial key.") from exc
        self.device = device
        return dict(device=device, line=line, deadline=self.deadline, tag=self.tag)

    def request(self, action):
        return trial_action(self.router, self.key, action)

    def recheck(self, plan):
        require(self.device and not self.active and time.time() < self.deadline,
                "Prepare a fresh test before starting.")
        require(target(self.router, plan, self.device["mac"]) == self.device,
                "The assignment or IP address changed. Close this test and check the device again.")

    def check(self, plan):
        self.confirmation = None
        self.recheck(plan)
        require(self.request("check").strip() == "ready", "The router did not validate the trial.")
        self.confirmation = secrets.token_urlsafe(24)
        return dict(confirmation=self.confirmation)

    def start(self, plan, confirmation):
        require(self.confirmation and self.confirmation == confirmation, "Verify the test key first.")
        self.confirmation = None
        self.recheck(plan)
        # A transport failure after sending 'start' may still mean a live timer.
        self.active = True
        try:
            return self.report(self.request("start"))
        except ValueError:
            try:
                self.close()
            except ValueError:
                raise ValueError("Start uncertain. Try Resume now. The router timer limits the pause to ten minutes.")
            raise ValueError("Could not verify the pause. The trial table was removed.")

    def report(self, raw):
        try:
            entries = json.loads(raw)["nftables"]
            sets = [e["set"] for e in entries if "set" in e and e["set"]["name"] == "clients"]
            require(len(sets) == 1 and sets[0]["table"] == "lamp_" + self.tag)
            require(sets[0]["timeout"] == 600 and "timeout" in sets[0]["flags"])
            rules = [e["rule"] for e in entries if "rule" in e]
            require(len(rules) == 1 and rules[0]["table"] == "lamp_" + self.tag)
            elements = sets[0].get("elem", [])
            if not elements:
                return dict(seconds=0, expired=True)
            require(len(elements) == 1)
            item = elements[0]["elem"]
            require(item["val"].upper() == self.device["mac"])
            seconds = item["expires"]
            require(type(seconds) is int and 0 <= seconds <= 600)
            packets = next(expr["counter"]["packets"] for expr in rules[0]["expr"] if "counter" in expr)
            require(type(packets) is int and packets >= 0)
            return dict(seconds=seconds, packets=packets, expired=False)
        except (KeyError, TypeError, ValueError, AttributeError, StopIteration) as exc:
            raise ValueError("Unexpected trial status. Resume now or wait for automatic expiry.") from exc

    def close(self):
        if self.active:
            require(self.request("stop").strip() == "removed", "Removal could not be confirmed.")
        self.reset()
        return dict(closed=True)

    def handle(self, action, args, plan):
        if action == "prepare":
            return self.prepare(plan, args["mac"])
        if action == "close":
            return self.close()
        require(self.device, "No test is currently prepared.")
        if action == "check":
            return self.check(plan)
        if action == "start":
            return self.start(plan, args["confirmation"])
        if action == "status" and self.active:
            return self.report(self.request("status"))
        raise ValueError("Unknown test action.")
