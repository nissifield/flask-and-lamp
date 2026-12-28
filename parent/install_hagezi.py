"""Install a private, router-scoped DNS upstream and eight-hour refresh timer."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from hagezi import MODES, refresh, info
from install_timer import unit_path, UNITS
from storage import DATA

MARKER = "# Flask and Lamp HaGeZi NSFW\n"


def install(host, router, mode="nsfw"):
    folder, port = MODES[mode]
    unit = "flask-and-lamp-" + folder
    if mode == "both" and any(info(DATA, m)["host"] != host for m in ("nsfw", "social")):
        raise SystemExit("Set up both lists on this host first.")
    binary = shutil.which("unbound")
    check = shutil.which("unbound-checkconf")
    if not binary or not check:
        raise SystemExit("Install Unbound and unbound-checkconf first.")
    UNITS.mkdir(parents=True, exist_ok=True)
    config = unit_path(DATA / folder / "unbound.conf")
    script = unit_path(Path(__file__).resolve().with_name("hagezi.py"))
    resolver = unit + ".service"
    timer = unit + "-refresh.timer"
    units = {
        resolver: f"""[Unit]
Description=Private HaGeZi {mode} DNS for Flask and Lamp
After=network-online.target

[Service]
ExecStart={unit_path(binary)} -d -c {config}
ExecReload=/bin/kill -HUP $MAINPID
NoNewPrivileges=yes
UMask=0077
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
""",
        unit + "-refresh.service": f"""[Unit]
Description=Update the Flask and Lamp HaGeZi {mode} list

[Service]
Type=oneshot
Environment="PATH={Path(check).parent}:/usr/sbin:/usr/bin:/bin"
ExecStart={unit_path(sys.executable)} {script} refresh --host {host} --router {router} --mode {mode}
ExecStartPost=/usr/bin/systemctl --user reload-or-restart {resolver}
TimeoutStartSec=240
NoNewPrivileges=yes
UMask=0077
""",
        timer: f"""[Unit]
Description=Refresh HaGeZi {mode} every eight hours

[Timer]
OnCalendar=*-*-* 00,08,16:00:00
Persistent=true
RandomizedDelaySec=5min

[Install]
WantedBy=timers.target
"""}
    for name in units:
        path = UNITS / name
        if path.is_symlink() or (path.exists() and not path.read_text().startswith(MARKER)):
            raise SystemExit(f"Unrelated unit at {path}")
    result = refresh(DATA, host, router, mode)
    for name, body in units.items():
        (UNITS / name).write_text(MARKER + body)
    for args in (["daemon-reload"], ["enable", resolver, timer], ["restart", resolver, timer],
                 ["is-active", resolver, timer]):
        subprocess.run(["systemctl", "--user", *args], check=True)
    print(f"HaGeZi {mode} on port {port} {result['version']} installed with {result['count']} domains. No devices enrolled.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--router", required=True)
    parser.add_argument("--mode", choices=MODES, default="nsfw")
    args = parser.parse_args()
    os.umask(0o077)
    install(args.host, args.router, args.mode)
