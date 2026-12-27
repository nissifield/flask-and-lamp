"""Install the current user's weekly schedule timer without enabling any device."""
from pathlib import Path
import subprocess
import sys

from schedule import TIMER

UNITS = Path.home() / ".config/systemd/user"
MARKER = "# Flask and Lamp weekly schedule\n"
WORKER = Path(__file__).resolve().with_name("worker.py")


def unit_path(path):
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'


def install():
    UNITS.mkdir(parents=True, exist_ok=True)
    units = {
        TIMER.replace(".timer", ".service"): f"""[Unit]
Description=Renew approved Flask and Lamp device controls
ConditionPathExistsGlob=|%h/.local/share/flask-and-lamp/parent/schedule*.json
ConditionPathExistsGlob=|%h/.local/share/flask-and-lamp/parent/filters*.json

[Service]
Type=oneshot
ExecStart={unit_path(Path(sys.executable))} {unit_path(WORKER)}
TimeoutStartSec=25
UMask=0077
NoNewPrivileges=yes
""",
        TIMER: """[Unit]
Description=Check the approved Flask and Lamp schedule every 30 seconds

[Timer]
OnCalendar=*-*-* *:*:00,30
AccuracySec=1s

[Install]
WantedBy=timers.target
"""}
    for name in units:
        path = UNITS / name
        if path.is_symlink() or (path.exists() and not path.read_text().startswith(MARKER)):
            raise SystemExit(f"Refusing to replace an unrelated unit at {path}")
    for name, body in units.items():
        (UNITS / name).write_text(MARKER + body)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", TIMER], check=True)
    subprocess.run(["systemctl", "--user", "is-active", TIMER], check=True)


if __name__ == "__main__":
    install()
