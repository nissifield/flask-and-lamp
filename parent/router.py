"""Pinned OpenWrt transport with separate lease and trial identities."""
from ipaddress import IPv4Address, IPv4Network
import json
import subprocess

from plans import read_leases

PRIVATE = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


def _request(directory, key, action, payload=None):
    """All connection settings come from owner-only files on the server."""
    hosts = directory / "known_hosts"
    config = directory / "config.json"
    if not all(path.is_file() for path in (config, hosts, key)):
        raise ValueError("Set up the dedicated OpenWrt key on the server first.")
    if any(path.stat().st_mode & 0o077 for path in (directory, key)):
        raise ValueError("Only the server owner should have access to the router keys and their directory.")
    try:
        settings = json.loads(config.read_text())
        router = IPv4Address(settings["host"])
        port = settings.get("port", 22)
        if not any(router in net for net in PRIVATE) or type(port) is not int or not 1 <= port <= 65535:
            raise ValueError()
        exclude = {str(IPv4Address(value)) for value in settings.get("exclude", [])}
    except (ValueError, TypeError, AttributeError, KeyError) as exc:
        raise ValueError("Check the server’s private router configuration.") from exc
    exclude.add(str(router))
    # Never inherit a general-purpose agent, user SSH configuration or fallback host keys.
    command = [
        "ssh", "-F", "/dev/null", "-nT" if payload is None else "-T", "-i", str(key), "-p", str(port),
        "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "IdentitiesOnly=yes",
        "-o", "IdentityAgent=none", "-o", "PreferredAuthentications=publickey",
        "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no",
        "-o", "GlobalKnownHostsFile=/dev/null", "-o", f'UserKnownHostsFile="{hosts}"',
        f"root@{router}", action,
    ]
    try:
        result = subprocess.run(command, input=payload, capture_output=True, timeout=8, env={"LC_ALL": "C"})
    except subprocess.TimeoutExpired as exc:
        raise ValueError("OpenWrt took too long to respond. Please retry.") from exc
    except OSError as exc:
        raise ValueError("The server could not start its SSH client.") from exc
    if result.returncode:
        if action.startswith("lamp-"):
            raise ValueError("OpenWrt did not confirm this action. Check the full restricted key, current lease and router connection.")
        if b"Host key verification failed" in result.stderr:
            raise ValueError("Router identity check failed. Verify its SSH fingerprint before retrying.")
        if b"Permission denied" in result.stderr:
            raise ValueError("OpenWrt denied access. Check the restricted lease key on the router.")
        raise ValueError("Could not read leases from OpenWrt. Check the router connection.")
    if len(result.stdout) > 1024 * 1024:
        raise ValueError("The router response was too large.")
    return result.stdout.decode("utf-8", errors="replace"), exclude


def fetch_leases(directory):
    raw, exclude = _request(directory, directory / "leases_ed25519", "/bin/cat /tmp/dhcp.leases")
    return read_leases(raw.splitlines(), exclude)


def trial_action(directory, key, action):
    if action not in ("check", "start", "status", "stop"):
        raise ValueError("Unknown test action.")
    return _request(directory, key, "lamp-" + action)[0]


def schedule_action(directory, key, action):
    if action not in ("check", "renew", "resume"):
        raise ValueError("Unknown schedule action.")
    return _request(directory, key, "lamp-week-" + action)[0].strip()


def filter_action(directory, key, action, rules):
    if action not in ("check", "renew", "stop"):
        raise ValueError("Unknown filter action.")
    # Older device keys reject this marker rather than silently omitting the managed list.
    payload = "hagezi\n" if rules.get("hagezi") else ""
    if rules.get("social"):
        payload = "both\n" if rules.get("hagezi") else "social\n"
    payload += "".join(f"{kind} {site}\n" for kind in ("block", "allow") for site in rules.get(kind, []))
    return _request(directory, key, "lamp-sites-" + action, payload.encode("ascii"))[0].strip()
