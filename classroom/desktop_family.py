"""Desktop lifecycle of the blank household classroom in a verified installation."""
from contextlib import contextmanager, nullcontext
import fcntl
import hashlib
import json
import os
import socket
import stat
import subprocess
import time

import certificate
from live_demo import pod, private, require, save
import portable
import preflight
import start as guided
import wizard

ROOT = certificate.ROOT
PROJECT = certificate.PROJECT
SERVICES = ("kolibri", "portal")
STOPPED = ("configured", "created", "stopped", "exited")
CHANGED = ("The original classroom could not be confirmed. Keep its records and use the "
           "original installation. Do not replace the classroom or its certificate.")


RESTORE_WARNING = ("A restore did not finish. Keep this computer private and both backup folders intact. "
                   "Choose Check backup to verify the copies. Use a fresh, isolated computer for another attempt. "
                   "Do not delete or replace the partial records.")


def record_path():
    return certificate.default_output().with_name("desktop.json")


def pending_path():
    return record_path().with_name("desktop-setup.json")


def restore_path():
    return record_path().with_name("desktop-restore.pending")


def restore_pending():
    # A damaged marker or a dangling link must still block adoption.
    return os.path.lexists(restore_path())


def has_records():
    return any(os.path.lexists(p) for p in (record_path(), pending_path(), restore_path(), certificate.default_output(),
                                            preflight.account_file(), record_path().parent / "parent/plan.json"))


def private_folder(path):
    path.mkdir(mode=0o700, exist_ok=True, parents=True)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "The family folder must be private to this desktop account.")


@contextmanager
def exclusive():
    """Hold across a desktop action, including any browser using a family account."""
    folder = record_path().parent
    private_folder(folder)
    fd = os.open(folder / "desktop.lock", os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Close the other family session and try again.") from None
        yield


def verified_kit():
    require(os.getuid() and not preflight.custom_config(), "Use your regular local desktop account.")
    portable.local_store()
    return portable.verify(quiet=True)


def identifiers():
    rows = pod("ps", "-a", "--filter", f"label=io.podman.compose.project={PROJECT}",
               "--format", "{{.Names}}").splitlines()
    return sorted(rows)


def check_unused():
    """Unknown volumes may be a partially restored household. Never claim them."""
    for volume in (PROJECT + "_classroom", PROJECT + "_classroom_tls"):
        result = subprocess.run(["podman", "--remote=false", "volume", "exists", volume],
                                capture_output=True, timeout=20)
        require(result.returncode == 1, CHANGED)


def identity(kit):
    """Validate both services, including stopped ones, before issuing a start or stop."""
    names = [f"{PROJECT}_{service}_1" for service in SERVICES]
    require(identifiers() == names, CHANGED)
    items = json.loads(pod("inspect", "--type", "container", *names))
    require(len(items) == 2, CHANGED)
    ids, states = [], []
    for service, name, obj in zip(SERVICES, names, items, strict=True):
        labels = obj["Config"]["Labels"]
        portal = service == "portal"
        expected = {f"{p}/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(p)}]
                    for p in (8080, 8081)} if portal else {}
        mounts = {m["Destination"]: m for m in obj["Mounts"]}
        volume = PROJECT + ("_classroom_tls" if portal else "_classroom")
        dest = "/data" if portal else "/kolibri"
        require(obj["Name"] == name and obj["Image"] == kit["images"][service]["id"]
                and labels.get("com.docker.compose.project.working_dir") == str(ROOT)
                and labels.get("com.docker.compose.project.config_files") == "compose.yaml,compose.https.yaml"
                and labels.get("com.docker.compose.service") == service
                and (obj["HostConfig"]["PortBindings"] or {}) == expected
                and mounts.get(dest, {}).get("Name") == volume, CHANGED)
        if portal:
            for src, target in (("Caddyfile", "/etc/caddy/Caddyfile"), ("classroom/portal.sh", "/etc/caddy/portal.sh"),
                                ("portal", "/srv")):
                require(mounts.get(target, {}).get("Source") == str(ROOT / src)
                        and mounts[target].get("RW") is False, CHANGED)
        pod("volume", "exists", volume)
        ids.append(obj["Id"])
        states.append(obj["State"]["Status"])
    return dict(folder=str(ROOT), revision=kit["revision"], services=ids), states


def issuer():
    cert = certificate.default_output()
    der = certificate.public_root(cert.read_text())
    certificate.match_saved(cert, der)
    return hashlib.sha256(der).hexdigest()


def current(kit):
    require(not os.path.lexists(pending_path()) and not os.path.lexists(preflight.account_file()), CHANGED)
    expected = private(record_path())
    record, states = identity(kit)
    record["issuer"] = issuer()
    require(record == expected, CHANGED)
    return record["services"], states


def state():
    """Only 'missing' permits a fresh install. Reading status never creates a household."""
    require(not restore_pending(), RESTORE_WARNING)
    kit = verified_kit()
    if os.path.lexists(record_path()):
        _, states = current(kit)
        if states == ["running", "running"]:
            return "running"
        if all(s in STOPPED for s in states):
            return "stopped"
        return "partial"
    if os.path.lexists(pending_path()):
        return "interrupted"
    require(not has_records() and not identifiers(), CHANGED)
    check_unused()
    return "missing"


def remember(kit):
    require(not os.path.lexists(record_path()) and not os.path.lexists(preflight.account_file()), CHANGED)
    record, statuses = identity(kit)
    require(statuses == ["running", "running"], CHANGED)
    record["issuer"] = issuer()
    save(record_path(), record)


def stopped_restore(kit):
    """Bind the new, never-started pair to this restore before reading its data."""
    require(restore_pending() and not os.path.lexists(record_path())
            and not os.path.lexists(pending_path()) and not os.path.lexists(preflight.account_file()), CHANGED)
    record, statuses = identity(kit)
    require(all(status in STOPPED for status in statuses), CHANGED)
    record["issuer"] = issuer()
    return record


def inspect_restore():
    """Run only the account query. Neither the web server nor the portal starts."""
    kit = verified_kit()
    record = stopped_restore(kit)
    # Mount only the classroom volume checked by identity(). Never inherit host
    # mounts, the TLS volume, or a service network. Bypass the web entrypoint.
    reply = pod("run", "--rm", "-i", "--network=none", "--pull=never", "--log-driver=none",
                "--env", "KOLIBRI_DISABLE_PING=true", "--env", "KOLIBRI_ZEROCONF_ENABLED=false",
                "--volume", PROJECT + "_classroom:/kolibri", "--entrypoint=python",
                kit["images"]["kolibri"]["id"], *guided.MANAGE[1:], "shell",
                stdin=guided.STATUS + "print(state)\n")
    return guided.checked_state(reply), record


def remember_restored(record):
    require(stopped_restore(verified_kit()) == record, CHANGED)
    save(record_path(), record)


def ensure_plan():
    """Give an empty new classroom a valid blank planner for protected copies."""
    parent = record_path().parent / "parent"
    private_folder(parent)
    path = parent / "plan.json"
    if not os.path.lexists(path):
        with (parent / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if not os.path.lexists(path):
                save(path, {"people": [], "lists": []})


def port_available(port):
    # Recently closed HTTPS connections can remain in TIME_WAIT. A real
    # listener still prevents listen(), even if both sockets allow reuse.
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
            probe.listen(1)
        except OSError:
            return False
        return True


def wait_for_ports():
    for attempt in range(11):
        if all(port_available(port) for port in (8080, 8081)):
            return
        if attempt < 10:
            time.sleep(0.2)
    raise ValueError("The local classroom address is busy. Close the other server and try again.")


def open_pair(kit, ids, states, notify):
    require(all(status in STOPPED or status == "running" for status in states), CHANGED)
    if states != ["running", "running"]:
        notify("Starting the saved classroom. This may take a few minutes…")
        if states[1] != "running":
            wait_for_ports()
        for service, status in zip(ids, states, strict=True):
            if status != "running":
                pod("start", service)
        # Wait for the original pair only. Never create replacements on return.
        certificate.run(*guided.COMPOSE, "start", "--wait", timeout=180)
    record, statuses = identity(kit)
    require(record["services"] == ids and statuses == ["running", "running"], CHANGED)


def start(notify=print, *, existing=False, locked=False):
    """Only an explicit new family choice may create a blank classroom."""
    with nullcontext() if locked else exclusive():
        require(not restore_pending(), RESTORE_WARNING)
        notify("Checking the installation and saved classroom…")
        kit = verified_kit()
        saved = os.path.lexists(record_path())
        require(not existing or saved, CHANGED)
        restore_stop = False
        try:
            if saved:
                ids, states = current(kit)
                restore_stop = all(s in STOPPED for s in states)
                open_pair(kit, ids, states, notify)
            else:
                pending = pending_path()
                intent = dict(folder=str(ROOT), revision=kit["revision"])
                if os.path.lexists(pending):
                    require(private(pending) == intent and not os.path.lexists(preflight.account_file()), CHANGED)
                else:
                    require(not has_records(), CHANGED)
                if identifiers():
                    # Only resume a new, interrupted blank install from this exact folder.
                    require(os.path.lexists(pending), CHANGED)
                    record, states = identity(kit)
                    open_pair(kit, record["services"], states, notify)
                    if not os.path.lexists(certificate.default_output()):
                        require(guided.check_classroom(True, allow_first=True) == "LAMP_EMPTY", CHANGED)
                else:
                    check_unused()
                    preflight.check_file_watchers()
                    setup = wizard.Setup()
                    setup.perform("check")
                    require(setup.portable and setup.stage == "choose",
                            "Cannot start a blank classroom. Check free space, ports and installed software. "
                            "If you have existing records, reopen the original installation.")
                    save(pending, intent)
                    notify("Preparing the blank classroom and checking HTTPS…")
                    setup.perform("blank")
                    require(setup.stage == "ready", "Setup paused. Keep your files and choose Retry.")
            notify("Verifying HTTPS and classroom accounts before sign-in…")
            result = wizard.run("classroom/start.py", "--wizard-check")
            require(result.returncode == 0, CHANGED)
            details = wizard.check_details(result.stdout, True)
            wizard.public_copy(details["message"])
            require(details["classroom"] in ("empty", "configured"), CHANGED)
            if saved:
                current(kit)
            else:
                remember(kit)
                pending.unlink()
            ensure_plan()
            return details["classroom"]
        except Exception:
            # A verified, previously stopped household must not stay open after
            # a failed return. stop() rechecks the exact pair before acting.
            if restore_stop:
                try:
                    stop(locked=True)
                except Exception as exc:
                    raise ValueError("The classroom may still be running. Keep this computer private. "
                                     "Choose Stop classroom. If that fails, shut it down and ask for help.") from exc
            raise


def stop(*, locked=False):
    with nullcontext() if locked else exclusive():
        ids, states = current(verified_kit())
        require(all(s in STOPPED or s == "running" for s in states), CHANGED)
        for service, status in reversed(list(zip(ids, states, strict=True))):
            if status == "running":
                pod("stop", service)
