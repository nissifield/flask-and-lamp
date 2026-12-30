"""Exercise the backup timer and notify-send in a disposable, offline systemd container."""
import argparse
import asyncio
import datetime
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
LAB = Path("/run/lamp-test")
ADDRESS = "unix:path=/run/lamp-test/bus"
TIMER = "lamp-backup.timer"
JOB = "lamp-backup.service"
ALERT = "lamp-backup-failed.service"
VOLUME = "fixture_classroom"


def host(image):
    if os.geteuid() == 0:
        raise SystemExit("Use an ordinary rootless Podman account.")
    # Keep even the container launcher away from the user's service and notification buses.
    env = dict(PATH="/usr/bin:/bin", HOME=str(Path.home()), XDG_RUNTIME_DIR=os.environ["XDG_RUNTIME_DIR"],
               DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent", DBUS_SYSTEM_BUS_ADDRESS="unix:path=/nonexistent")
    with tempfile.TemporaryDirectory(prefix="lamp-timer-") as tmp:
        work = Path(tmp)
        units = work / "units"
        units.mkdir()
        for filename in (TIMER, JOB, ALERT):
            shutil.copyfile(ROOT / "classroom" / filename, units / filename)
        shutil.copyfile(ROOT / "classroom/backup.py", work / "backup.py")
        shutil.copyfile(ROOT / "tests/backup.py", work / "fixtures.py")
        shutil.copyfile(__file__, work / "exercise.py")
        # Only these targets and the three units under test are visible to this manager.
        for name in ("sysinit", "basic", "timers", "time-sync", "time-set", "shutdown"):
            (units / (name + ".target")).write_text("[Unit]\nDefaultDependencies=no\n")
        (units / "lab.target").write_text("[Unit]\nDefaultDependencies=no\nWants=lab.service\n")
        (units / "lab.service").write_text("""[Unit]
DefaultDependencies=no
SuccessAction=exit
FailureAction=exit
FailureActionExitStatus=1
[Service]
Type=oneshot
StandardOutput=append:/lab/result
StandardError=append:/lab/result
ExecStart=/usr/bin/python3 -Bu /lab/exercise.py --inside
""")
        for name in (JOB, ALERT):
            overrides = units / (name + ".d")
            overrides.mkdir()
            (overrides / "isolated.conf").write_text(f"""[Service]
Environment=DBUS_SESSION_BUS_ADDRESS={ADDRESS}
Environment=PATH={LAB}/bin:/usr/bin:/bin
Environment=GNUPGHOME={LAB}/sender
Environment=XDG_STATE_HOME={LAB}/state
StandardOutput=append:/run/lamp-test/jobs.log
StandardError=append:/run/lamp-test/jobs.log
""")
        # The test mounts the host's binaries read-only. No home, bus socket or host /run is mounted.
        result = subprocess.run([
            "podman", "--cgroup-manager=cgroupfs", "run", "--rm", "--pull=never", "--network=none",
            "--cgroupns=private", "--systemd=always", "--stop-timeout=2", "--timeout=75", "--hostname=timer-test",
            "--security-opt=label=disable", "-v", "/usr:/usr:ro", "-v", f"{work}:/lab:rw",
            "-v", f"{units}:/etc/systemd/system:ro", "--env", "SYSTEMD_UNIT_PATH=/etc/systemd/system",
            "--env", "SYSTEMD_LOG_TARGET=console", "--env", "TZ=UTC", "--entrypoint",
            "/usr/lib/systemd/systemd", image, "--unit=lab.target"
        ], env=env)
        log = (work / "result").read_text() if (work / "result").exists() else ""
        print(log, end="")
        result.check_returncode()
        assert "Isolated timer rehearsal passed" in log


def control(*args):
    return subprocess.check_output(["systemctl", "--system", *args], text=True).strip()


def field(unit, name):
    return control("show", unit, "-p", name, "--value")


async def until(check, seconds=3):
    limit = time.monotonic() + seconds
    while not check():
        if time.monotonic() >= limit:
            raise AssertionError("Expected timer or service state did not arrive")
        await asyncio.sleep(0.05)


async def listener():
    from dbus_next.aio import MessageBus
    from dbus_next.service import ServiceInterface, method

    class Sink(ServiceInterface):
        def __init__(self):
            super().__init__("org.freedesktop.Notifications")
            self.messages = []

        @method()
        def GetServerInformation(self) -> 'ssss':
            return ['Test sink', 'Test', '1', '1.2']

        @method()
        def GetCapabilities(self) -> 'as':
            return ['body']

        @method()
        def Notify(self, app: 's', replace: 'u', icon: 's', title: 's', body: 's',
                   actions: 'as', hints: 'a{sv}', lifetime: 'i') -> 'u':
            self.messages.append((title, body, hints['urgency'].value))
            return len(self.messages)

    bus = await MessageBus(bus_address=ADDRESS).connect()
    sink = Sink()
    bus.export("/org/freedesktop/Notifications", sink)
    await bus.request_name("org.freedesktop.Notifications")
    return bus, sink


def prepare():
    import sqlite3
    from fixtures import keys, payload
    key = keys(LAB)
    os.environ["XDG_STATE_HOME"] = str(LAB / "state")
    (LAB / "archives").mkdir(mode=0o700)
    (LAB / "bin").mkdir()
    db = sqlite3.connect(LAB / "db.sqlite3")
    try:
        with db:
            db.execute("CREATE TABLE lesson (score INTEGER)")
            db.execute("INSERT INTO lesson VALUES (5)")
    finally:
        db.close()
    (LAB / "fixture.tar").write_bytes(payload({
        "db.sqlite3": (LAB / "db.sqlite3").read_bytes(), ".node_id": b"timer-test"
    }))
    # Replace Podman only within this container. Encryption and the scheduled command are real.
    tool = LAB / "bin/podman"
    tool.write_text("""#!/bin/sh
case "$1 $2" in
    "ps -a") if test -e /run/lamp-test/busy; then echo running; fi ;;
    "volume export") test "$3" = fixture_classroom && cat /run/lamp-test/fixture.tar ;;
    *) exit 1 ;;
esac
""")
    tool.chmod(0o700)
    config = Path("/root/.config/flask-and-lamp")
    config.mkdir(parents=True, mode=0o700)
    (config / "backup.env").write_text(f"""BACKUP_TOOL=/lab/backup.py
CLASSROOM_VOLUME={VOLUME}
BACKUP_DIRECTORY={LAB}/archives
RECOVERY_FINGERPRINT={key}
""")


async def rehearse():
    from fixtures import run, use_keyring
    bus, sink = await listener()
    try:
        prepare()
        original = Path("/lab/units", TIMER).read_text()
        schedule, = [line.split("=", 1)[1] for line in original.splitlines() if line.startswith("OnCalendar=")]
        times = run("systemd-analyze", "calendar", "--base-time=2026-12-26 12:00:00", "--iterations=2", schedule)
        assert b"Sun 2026-12-27 03:00:00" in times and b"Sun 2027-01-03 03:00:00" in times
        assert field(TIMER, "Persistent") == "no"
        assert field(JOB, "OnFailure") == ALERT
        print("Sunday 03:00 schedule and nonpersistent timer confirmed")
        # Compress four real calendar windows without adjusting the system clock.
        start = int(time.time()) + 3
        dates = [datetime.datetime.fromtimestamp(start + offset, datetime.timezone.utc)
                 for offset in (0, 4, 8, 12)]
        override = Path("/lab/units", TIMER + ".d")
        override.mkdir()
        (override / "calendar.conf").write_text("[Timer]\nAccuracySec=50ms\nOnCalendar=\n" +
            "".join(f"OnCalendar={dt:%Y-%m-%d %H:%M:%S} UTC\n" for dt in dates))
        control("daemon-reload")
        control("start", TIMER)
        last = LAB / "state/flask-and-lamp/backups" / (VOLUME + ".receipt")
        status = ("/usr/bin/python3", "/lab/backup.py", "status", VOLUME, LAB / "archives", "--max-age-days", "8")
        await until(lambda: last.is_file(), seconds=6)
        await until(lambda: field(JOB, "ActiveState") == "inactive")
        assert b"recent local receipt" in run(*status) and not sink.messages
        first = last.read_bytes()
        print("First timed encrypted export succeeded with no notification")
        (LAB / "busy").touch()
        await until(lambda: sink.messages, seconds=6)
        assert sink.messages == [("Classroom backup failed",
                                  "Check the local backup service. Keep previous copies.", 2)]
        assert field(JOB, "Result") == "exit-code"
        assert "Classroom backup failed." in (LAB / "jobs.log").read_text()
        run(*status, success=False)
        assert first == last.read_bytes()
        print("Busy classroom failed and delivered one generic critical alert to the private sink")
        control("stop", TIMER)
        (LAB / "busy").unlink()
        await asyncio.sleep(max(0, start + 9 - time.time()))
        control("start", TIMER)
        await asyncio.sleep(0.6)
        assert first == last.read_bytes() and len(list((LAB / "archives").glob("*.gpg"))) == 1
        run(*status, success=False)
        print("Missed window stayed skipped after timer restart")
        await until(lambda: first != last.read_bytes(), seconds=5)
        control("stop", TIMER)
        await until(lambda: field(JOB, "ActiveState") == "inactive")
        assert len(sink.messages) == 1 and field(JOB, "Result") == "success"
        assert b"recent local receipt" in run(*status)
        review = run("/usr/bin/python3", "/lab/backup.py", "history", LAB / "archives",
                     "--keep", "1", "--max-age-days", "8")
        assert b"Review retention" in review and len(list((LAB / "archives").glob("*.gpg"))) == 2
        checksum, filename = last.read_text().split()
        use_keyring(LAB, "custodian")
        run("/usr/bin/python3", "/lab/backup.py", "verify", LAB / "archives" / filename, checksum)
        print("Next timed run recovered, both generations remained and the latest database verified")
        # If EnvironmentFile is absent the Python helper cannot mark a failure itself.
        Path("/root/.config/flask-and-lamp/backup.env").unlink()
        run("systemctl", "--system", "start", JOB, success=False)
        await until(lambda: len(sink.messages) == 2)
        assert sink.messages[0] == sink.messages[1] and field(JOB, "Result") != "success"
        assert checksum.encode() in run(*status)
        print("Missing service configuration also notified, independently of the helper receipt")
        print("Isolated timer rehearsal passed")
    finally:
        bus.disconnect()


def inside():
    # Guard all service operations, fixture paths and bus creation against a host invocation.
    if (Path(__file__).resolve() != Path("/lab/exercise.py") or not Path("/run/.containerenv").exists()
            or os.geteuid() != 0 or Path("/proc/1/comm").read_text().strip() != "systemd"
            or not Path("/lab/units/lab.target").samefile("/etc/systemd/system/lab.target")):
        raise SystemExit("This step runs only in the disposable timer container.")
    LAB.mkdir(mode=0o700)
    config = LAB / "bus.conf"
    config.write_text(f"""<busconfig>
<type>session</type><listen>{ADDRESS}</listen><auth>EXTERNAL</auth>
<policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy>
</busconfig>""")
    daemon = subprocess.Popen(["dbus-daemon", "--nofork", "--config-file=" + str(config)])
    try:
        for _ in range(100):
            if (LAB / "bus").exists():
                break
            time.sleep(0.02)
        asyncio.run(rehearse())
    finally:
        daemon.terminate()
        daemon.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", default="registry.fedoraproject.org/fedora:latest")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.inside:
        inside()
    else:
        host(args.image)
