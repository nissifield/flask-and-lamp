"""Check a default local installation without signing in, starting services or writing records."""
import argparse
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPConnection, HTTPException
from ipaddress import IPv4Address
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

import backup
import certificate


VOLUME = certificate.PROJECT + "_classroom"
TLS = re.compile(r"tls-([0-9]{8}T[0-9]{12}Z)\.tar\.gpg")
PLANNER = re.compile(r"planner-([0-9]{8}T[0-9]{12}Z)\.json\.gpg")
COPIES = (("Classroom", backup.ARCHIVE), ("Certificate", TLS), ("Planner", PLANNER))
SEPARATE = {
    "classroom": "Classroom record check",
    "planner": "Planner record check",
    "plans": "Standalone plans",
    "subjects": "Encrypted subject drafts (.lamp-plan)",
    "portfolios": "Encrypted family portfolios (.lamp-family)",
    "worksheets": "Encrypted worksheet drafts (.lamp-state)",
    "evidence": "Protected evidence for every learner",
    "originals": "Original pictures and referenced files",
    "office": "Editable Office files for every attempt",
    "tls": "Private classroom certificates",
    "settings": "Logins and settings",
    "controls": "Optional device settings",
    "keys": "Separate key and passphrase access",
    "restore": "Last full restore test",
}


def services(port, loopback):
    # Connect directly to loopback. Never follow redirects or use a proxy.
    try:
        ca = certificate.default_output()
        info = ca.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
            raise ValueError
        certificate.match_saved(ca, certificate.public_root(ca.read_text()))
        for number, path, expected in ((8080, "/status/", "200"), (8081, "/", "404")):
            code = certificate.run("curl", "-q", "--noproxy", "*", "--max-time", "5",
                                   "--resolve", f"localhost:{number}:{loopback}", "--ipv4",
                                   "--cacert", str(ca), "-sS", "-o", os.devnull, "-w", "%{http_code}",
                                   f"https://localhost:{number}{path}", capture=True)
            if code != expected:
                raise ValueError
        print("Classroom available · Both HTTPS ports passed using the saved public certificate.")
    except (OSError, ValueError, subprocess.SubprocessError):
        print("Classroom or HTTPS unconfirmed · Check the original server and certificate. Do not bypass warnings.")
    conn = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/")
        response = conn.getresponse()
        if response.status != 200 or b"<title>Family planner" not in response.read(1024):
            raise ValueError
        print("Planner page available · Use your private link to open it.")
    except (OSError, HTTPException, ValueError):
        print("Planner unavailable here · Open the planner on demand or check its port.")
    finally:
        conn.close()


def space(label, directory, required):
    free = shutil.disk_usage(directory).free
    message = f"{label} · {free / 2**30:.2f} GiB free"
    if free < required * 2**30:
        message += " · Low space. Make room before saving a new copy."
    print(message)


def read_private(path, limit=None):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077
            or not info.st_size or limit and info.st_size > limit):
        raise ValueError
    return path.read_bytes() if limit else None


def receipt_lines(folder, receipt):
    lines = read_private(receipt, 1024).decode("ascii").splitlines()
    if receipt.resolve().is_relative_to(folder):
        raise ValueError
    return lines


def receipt_entries(folder, lines, revision=None):
    # Status can run without the original software. Restore always supplies its revision.
    if (len(lines) != 4 or not re.fullmatch("revision [0-9a-f]{40}", lines[0])
            or revision is not None and lines[0] != "revision " + revision):
        raise ValueError
    files = []
    for line, (_, pattern) in zip(lines[1:], COPIES):
        digest, name = line.split()
        if not pattern.fullmatch(name) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError
        files.append((folder / name, digest))
    return files


def latest(directory, pattern, age):
    # A visible filename never counts as an authenticated receipt.
    choices = [(m[1], path) for path in directory.iterdir() if (m := pattern.fullmatch(path.name))]
    if not choices:
        return "missing", None
    stamp, path = max(choices)
    when = datetime.strptime(stamp, backup.STAMP).replace(tzinfo=timezone.utc)
    elapsed = datetime.now(timezone.utc) - when
    try:
        read_private(path)
    except ValueError:
        return "partial or unsafe file", None
    if elapsed < timedelta():
        return "future date · check clock", None
    expiry = "stale" if elapsed > timedelta(days=age) else "date only"
    return f"{when.date()} · {expiry}", path.name


def check_set(folder, receipt, age, newest):
    print("Family receipt · Checking the three files without opening learner records.")
    try:
        files = receipt_entries(folder, receipt_lines(folder, receipt))
    except (OSError, ValueError):
        print("Receipt unavailable or invalid. Use the original private four-line receipt kept outside the backup folder.")
        return False
    ready = True
    for (label, pattern), (path, digest) in zip(COPIES, files):
        try:
            read_private(path)
            backup.matches(path, digest)
            when = datetime.strptime(pattern.fullmatch(path.name)[1], backup.STAMP).replace(tzinfo=timezone.utc)
        except (OSError, ValueError):
            print(f"{label} receipt check failed · Missing, changed, unreadable or unsafe copy.")
            ready = False
            continue
        elapsed = datetime.now(timezone.utc) - when
        if elapsed < timedelta() or elapsed > timedelta(days=age):
            print(f"{label} matches · {when.date()} · Check the clock and age of this copy.")
            ready = False
        elif newest[label] is None:
            print(f"{label} matches · {when.date()} · Could not confirm the latest file.")
            ready = False
        elif newest[label] != path.name:
            print(f"{label} matches · {when.date()} · A newer file is present. Check it separately.")
            ready = False
        else:
            print(f"{label} matches · {when.date()}")
    if not ready:
        print("Review this set before updating. Keep every copy and its original receipt.")
    print("Software revision, recovery key and contents unchecked. Use family_restore.py verify before relying on a set.")
    return ready


def archives(folder, mount, required, age, receipt):
    try:
        folder = backup.private(folder)
        if mount and (not mount.is_mount() or not folder.is_relative_to(mount.resolve())):
            raise ValueError
        space("Backup folder", folder, required)
    except (OSError, ValueError):
        print("Backup folder unavailable · Check the drive, mount and private folder before saving.")
        print("Classroom, certificate and planner copies unknown.")
        return receipt is None
    newest = {}
    for label, pattern in COPIES:
        try:
            summary, name = latest(folder, pattern, age)
        except (OSError, ValueError):
            summary, name = "unknown · check files and dates", None
        newest[label] = name
        print(f"{label} copy · {summary}")
        if pattern is backup.ARCHIVE:
            try:
                _, checked = backup.checked_receipt(VOLUME, folder, age)
                if checked == name:
                    print("Scheduled copy · Latest file verified against its local receipt only.")
                else:
                    print("Scheduled copy · Receipt matches a different file. Check the latest copy separately.")
            except (OSError, ValueError):
                print("Scheduled copy unconfirmed · Check the timer, receipt and interrupted attempts if scheduled.")
    return receipt is None or check_set(folder, receipt, age, newest)


def reported(notes, age):
    # Only allow known row keys and dates. Never echo user-supplied text.
    states = {}
    if notes:
        try:
            info = notes.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_size > 2048
                    or info.st_mode & 0o077 or info.st_uid != os.getuid()):
                raise ValueError
            for line in notes.read_text().splitlines():
                key, value = line.split()
                if key not in SEPARATE or key in states:
                    raise ValueError
                if value not in ("partial", "missing", "unknown", "unused"):
                    when = date.fromisoformat(value)
                    days = (datetime.now(timezone.utc).date() - when).days
                    if days < 0:
                        raise ValueError
                    value = str(when) + (" · stale" if days > age and key != "restore" else "")
                states[key] = value
        except (OSError, ValueError):
            print("Parent checklist unreadable · Check dates, permissions and format in docs/recovery.md.")
            states.clear()
    print("Reported by parent only · Confirm these items separately.")
    for key, label in SEPARATE.items():
        print(f"  {label} · {states.get(key, 'unknown')}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backups", type=Path, default=Path.home() / "private-backups")
    parser.add_argument("--mount", type=Path, help="require this backup drive to be mounted")
    parser.add_argument("--loopback", type=IPv4Address, default=IPv4Address("127.0.0.1"),
                        help="local classroom loopback IP for an isolated test")
    parser.add_argument("--planner-port", type=int, default=8765)
    parser.add_argument("--required-gib", type=int, default=1, help="warn below this free space on each disk")
    parser.add_argument("--max-age-days", type=int, default=8)
    parser.add_argument("--receipt", type=Path, help="check three files against an independent family receipt")
    parser.add_argument("--notes", type=Path, help="private dated parent checklist from docs/recovery.md")
    args = parser.parse_args(argv)
    if not (args.loopback.is_loopback and 1 <= args.max_age_days <= 36500 and 1 <= args.planner_port <= 65535 and args.required_gib > 0):
        parser.error("Use a loopback address, valid port and positive age and storage targets.")
    print("On this host · Read-only checks. No internet needed.")
    services(args.planner_port, args.loopback)
    try:
        space("Home folder", Path.home(), args.required_gib)
    except OSError:
        print("Home storage unknown · Check disk space on the host.")
    checked = archives(args.backups, args.mount, args.required_gib, args.max_age_days, args.receipt)
    reported(args.notes, args.max_age_days)
    print("Check unsaved tabs before closing. No file or running service proves recovery.")
    print("Use docs/recovery.md before updates. Teach on paper with docs/start-here.html.")
    return 0 if checked else 1


if __name__ == "__main__":
    raise SystemExit(main())
