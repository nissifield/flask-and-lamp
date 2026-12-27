"""Build a private Unbound configuration for the HaGeZi NSFW and Social feeds."""
import argparse
from datetime import datetime
import fcntl
from http.client import HTTPSConnection, HTTPException
from ipaddress import IPv4Address
import mmap
import os
import re
import stat
import subprocess
import tempfile

from router import PRIVATE
from storage import DATA

SOURCE = "raw.githubusercontent.com"
PATH = "/hagezi/dns-blocklists/main/wildcard/nsfw-onlydomains.txt"
MAX_BYTES = 16 * 1024 * 1024
MIN_ENTRIES, MAX_ENTRIES = 100_000, 600_000
VERSION = r"[0-9]{4}\.[0-9]{4}\.[0-9]{4}\.[0-9]{1,8}"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
DOMAIN = re.compile(rf"(?:{LABEL}\.)+(?:[a-z]{{2,63}}|xn--[a-z0-9-]{{1,58}}[a-z0-9])")
HEADER = re.compile(rf"# HaGeZi (?P<mode>NSFW|SOCIAL|BOTH) ({VERSION}) ([0-9]{{1,6}}) ([0-9.]{{7,15}})\n")
NOT_READY = "Set up the private HaGeZi resolver on the server first."


MODES = {"nsfw": ("hagezi", 15353), "social": ("hagezi-social", 15354), "both": ("hagezi-both", 15355)}
SOCIAL_MIN, SOCIAL_MAX = 2000, 30000


def limits(mode):
    return (MIN_ENTRIES, MAX_ENTRIES) if mode == "nsfw" else (SOCIAL_MIN, SOCIAL_MAX)


def download(mode="nsfw"):
    # Fixed origin and path. Refuse redirects and partial or oversized responses.
    conn = HTTPSConnection(SOURCE, timeout=30)
    try:
        path = PATH if mode == "nsfw" else PATH.replace("nsfw-", "social-")
        conn.request("GET", path, headers={"Accept-Encoding": "identity"})
        reply = conn.getresponse()
        size = reply.getheader("Content-Length")
        if reply.status != 200 or (size is not None and not 0 < int(size) <= MAX_BYTES):
            raise ValueError("HaGeZi download unavailable or too large.")
        body = reply.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES or (size is not None and len(body) != int(size)):
            raise ValueError("Incomplete or oversized HaGeZi download.")
        return body
    finally:
        conn.close()


def valid_site(site):
    if len(site) > 253 or not DOMAIN.fullmatch(site):
        return False
    tld = site.rsplit(".", 1)[1]
    if tld.startswith("xn--"):
        try:
            tld.encode("ascii").decode("idna")
        except UnicodeError:
            return False
    return True


def version_key(version):
    stamp, serial = version.rsplit(".", 1)
    return datetime.strptime(stamp, "%Y.%m%d.%H%M"), int(serial)


def parse(raw, mode="nsfw"):
    low, high = limits(mode)
    title = "NSFW" if mode == "nsfw" else "Social Networks"
    if len(raw) > MAX_BYTES or not raw.endswith(b"\n"):
        raise ValueError("Incomplete or oversized HaGeZi feed.")
    if raw.count(b"\n") > high + 64:
        raise ValueError("Too many lines in HaGeZi feed.")
    lines = raw.decode("ascii").splitlines()
    metadata = {}
    domains = set()
    for line in lines:
        if line.startswith("#") and not domains:
            key, sep, value = line.partition(": ")
            if sep:
                if key in metadata:
                    raise ValueError("Duplicate HaGeZi metadata.")
                metadata[key] = value
        elif (not valid_site(line) or line in domains or len(domains) >= high
              or line.endswith((".test", ".invalid", ".local", ".localhost", ".arpa", ".lan", ".internal"))):
            raise ValueError("Invalid or duplicate HaGeZi domain.")
        else:
            domains.add(line)
    version = metadata.get("# Version", "")
    if (not metadata.get("# Title", "").startswith(f"HaGeZi's {title} - ")
            or metadata.get("# Syntax") != "Domains (without subdomains)"
            or not re.fullmatch(VERSION, version)
            or len(domains) < low or str(len(domains)) != metadata.get("# Number of entries")):
        raise ValueError("Check the HaGeZi feed type, version and entry count.")
    version_key(version)
    return version, domains


def private_ip(host):
    ip = IPv4Address(host)
    if not any(ip in network for network in PRIVATE):
        raise ValueError("Use private IPv4 addresses for the server and router.")
    return str(ip)


def check_private(path, kind):
    item = path.lstat()
    if not kind(item.st_mode) or item.st_uid != os.getuid() or item.st_mode & 0o077:
        raise ValueError("Keep the private HaGeZi cache accessible only to its owner.")


def read_header(file, mode):
    low, high = limits(mode)
    header = HEADER.fullmatch(file.readline(128).decode("ascii"))
    if not header or header["mode"] != mode.upper() or not low <= int(header[3]) <= high:
        raise ValueError(NOT_READY)
    version_key(header[2])
    return dict(count=int(header[3]), version=header[2], host=private_ip(header[4]))


def cached(data, mode):
    folder = data / MODES[mode][0]
    path = folder / "unbound.conf"
    try:
        check_private(folder, stat.S_ISDIR)
        check_private(path, stat.S_ISREG)
        return path.open("rb")
    except OSError as error:
        raise ValueError(NOT_READY) from error


def info(data, mode="nsfw"):
    with cached(data, mode) as file:
        return read_header(file, mode)


def matches(data, site, mode="nsfw"):
    site = site.strip().lower().removesuffix(".")
    if not valid_site(site):
        raise ValueError("Use a domain without a wildcard, URL or port.")
    with cached(data, mode) as file:
        read_header(file, mode)
        # Preview the exact same generation as the resolver without loading a second list.
        with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as config:
            while "." in site:
                if config.find(zone(site).encode("ascii")) != -1:
                    return True
                site = site.split(".", 1)[1]
    return False


def zone(site):
    return f'    local-zone: "{site}." always_nxdomain\n'


def write_config(out, host, router, version, domains, mode):
    # The combined listener checks Social first, then forwards to the NSFW listener.
    upstream = host + "@15353" if mode == "both" else router
    # Forward the health probe too. Unbound otherwise answers .test locally.
    probe = f"""    outgoing-interface: {host}
    local-zone: "test." nodefault
""" if mode == "both" else """    local-zone: "lamp-nsfw.test." static
    local-data: "lamp-nsfw.test. 60 IN A 127.0.0.3"
"""
    out.write(f"""# HaGeZi {mode.upper()} {version} {len(domains)} {host}
server:
    interface: {host}
    port: {MODES[mode][1]}
    do-ip6: no
    access-control: 0.0.0.0/0 refuse
    access-control: 127.0.0.0/8 refuse
    access-control: {host}/32 allow
    access-control: {router}/32 allow
    username: ""
    chroot: ""
    directory: "/"
    pidfile: ""
    do-daemonize: no
    use-syslog: no
    verbosity: 0
    log-queries: no
    log-replies: no
    hide-identity: yes
    hide-version: yes
{probe}""")
    out.writelines(zone(site) for site in sorted(domains))
    out.write(f"""forward-zone:
    name: "."
    forward-addr: {upstream}
    forward-first: no
""")


def refresh(data, host, router, mode="nsfw"):
    host, router = private_ip(host), private_ip(router)
    if host == router:
        raise ValueError("Choose distinct server and router addresses.")
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    check_private(data, stat.S_ISDIR)
    folder = data / MODES[mode][0]
    folder.mkdir(mode=0o700, exist_ok=True)
    check_private(folder, stat.S_ISDIR)
    path = folder / "unbound.conf"
    lock = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        version, domains = parse(download(mode), mode)
        if path.exists():
            old = info(data, mode)
            if version_key(version) < version_key(old["version"]) or len(domains) * 4 < old["count"] * 3:
                raise ValueError("HaGeZi feed is older or unexpectedly small.")
        fd, name = tempfile.mkstemp(dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="ascii") as out:
                write_config(out, host, router, version, domains, mode)
                out.flush()
                os.fsync(out.fileno())
            check = subprocess.run(["unbound-checkconf", name], capture_output=True, timeout=120)
            if check.returncode:
                raise ValueError("Unbound rejected the HaGeZi configuration.")
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    finally:
        os.close(lock)
    return dict(count=len(domains), version=version, host=host)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["refresh"])
    parser.add_argument("--host", required=True)
    parser.add_argument("--router", required=True)
    parser.add_argument("--mode", choices=MODES, default="nsfw")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        result = refresh(DATA, args.host, args.router, args.mode)
    except (ValueError, OSError, HTTPException, subprocess.SubprocessError) as error:
        parser.exit(1, f"HaGeZi refresh failed ({type(error).__name__}). Previous configuration retained.\n")
    print(f"HaGeZi {args.mode} {result['version']} ready with {result['count']} domains.")


if __name__ == "__main__":
    main()
