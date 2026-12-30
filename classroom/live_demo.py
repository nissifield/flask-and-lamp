"""A private, persistent RC9 presentation classroom, separate from the family installation."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import secrets
import socket
import shutil
import stat
import subprocess
import tempfile
import time

import certificate
import install
import portable
import preflight

ROOT = certificate.ROOT
HOST = "127.0.0.19"
BASE = f"https://{HOST}:8080"
DATA = Path.home() / ".local/share/flask-and-lamp-rc9"
LABEL = "org.flask-and-lamp.presentation"
ROLES = ("learner", "parent", "admin")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pod(*args, stdin=None):
    if isinstance(stdin, str):
        stdin = stdin.encode()
    return subprocess.run(["podman", "--remote=false", *args], input=stdin or b"",
                          capture_output=True, check=True, timeout=180).stdout.decode().strip()


def private(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "Check the private presentation files with the owner.")
    return json.loads(path.read_text())


def save(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(data, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def verify_host():
    require(os.getuid() != 0 and not preflight.custom_config(),
            "Use your regular desktop account with local Podman settings.")
    missing = [cmd for cmd in ("podman", "curl", "firefox", "certutil") if not shutil.which(cmd)]
    require(not missing, "Missing software: " + ", ".join(missing) + ". See docs/live-demo.md.")
    portable.local_store()
    require(portable.architecture() == "amd64", "This build needs an x86-64 Linux desktop.")


@contextmanager
def exclusive(folder):
    folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    info = folder.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "Check the private presentation folder with its owner.")
    with (folder / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another presentation window is working. Wait and try again.") from None
        yield


def check_ports():
    for port in (8080, 8081):
        with socket.socket() as test:
            test.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                test.bind((HOST, port))
                test.listen(1)
            except OSError:
                raise ValueError(f"Presentation port {port} is busy. Close the earlier demo and try again.") from None


def inspect_pair(data):
    """Refuse replacement containers, different images and changed bindings before start or stop."""
    items = json.loads(pod("inspect", "--type", "container", data["class"], data["web"]))
    require(len(items) == 2, "Missing presentation services.")
    network, = json.loads(pod("network", "inspect", data["name"]))
    require(network.get("internal") is True and network["labels"].get(LABEL) == data["name"],
            "The demonstration network has changed. Check with the owner.")
    states = []
    for obj, key, service in zip(items, ("class", "web"), ("kolibri", "portal"), strict=True):
        expected = {f"{p}/tcp": [{"HostIp": HOST, "HostPort": str(p)}] for p in (8080, 8081)}
        ports = obj["HostConfig"]["PortBindings"] or {}
        mount, suffix = ("/kolibri", "-records") if key == "class" else ("/data", "-tls")
        volumes = [m.get("Name") for m in obj["Mounts"] if m["Destination"] == mount]
        require(volumes == [data["name"] + suffix] and obj["Id"] == data[key] and obj["Image"] == data["images"][service]
                and obj["Config"]["Labels"].get(LABEL) == data["name"]
                and ports == (expected if key == "web" else {}),
                "The saved classroom has changed. Leave it stopped and check with the owner.")
        states.append(obj["State"]["Status"])
    return states


def prepare_class(name, image, folder, progress):
    # No host ports until the private accounts and lessons are complete.
    identity = pod("run", "-d", "--pull=never", "--name", name + "-class", "--network", name,
                   "--network-alias", "kolibri", "--label", LABEL + "=" + name,
                   "-e", "KOLIBRI_DISABLE_PING=true", "-e", "KOLIBRI_ZEROCONF_ENABLED=false",
                   "-v", name + "-records:/kolibri", image, "sh", "-c",
                   "while [ ! -f /kolibri/.ready ]; do sleep 1; done; exec kolibri start --foreground")

    def execute(*args, stdin=None):
        return pod("exec", "-i", identity, *args, stdin=stdin)

    def manage(*args, stdin=None):
        return execute(*install.MANAGE, *args, stdin=stdin)

    progress("Preparing the three existing lessons and six-question quiz…")
    manage("migrate", "--noinput")
    channel = install.import_local(execute, manage)
    passwords = {role: secrets.token_urlsafe(12) for role in ROLES}
    install.save_accounts(folder / "accounts.json", passwords)
    code = (ROOT / "classroom/provision.py").read_text()
    reply = manage("shell", stdin=code + f"\nprovision({passwords!r}, {channel!r}, [])\nprint('LAMP_READY')\n")
    require("LAMP_READY" in reply.splitlines(), "Lesson setup did not finish. Keep the presentation folder.")
    execute("touch", "/kolibri/.ready")
    return identity


def prepare_web(name, image):
    args = ["run", "-d", "--pull=never", "--name", name + "-web", "--network", name,
            "--label", LABEL + "=" + name, "-v", name + "-tls:/data",
            "-e", "AUTO_HTTPS=disable_redirects", "-e", "PORTAL_IP=" + HOST]
    for port, key in ((8080, "CLASSROOM_SITE"), (8081, "RESOURCE_SITE")):
        args += ["-p", f"{HOST}:{port}:{port}", "-e",
                 f"{key}=https://{HOST}:{port}, https://localhost:{port}, https://:{port}"]
    for src, dest in (("Caddyfile", "/etc/caddy/Caddyfile"), ("classroom/portal.sh", "/etc/caddy/portal.sh"),
                      ("portal", "/srv")):
        args += ["-v", f"{ROOT / src}:{dest}:ro,z"]
    return pod(*args, image, "sh", "/etc/caddy/portal.sh")


def verify_ready(data, folder, first=False):
    for _ in range(90):
        try:
            pod("exec", data["web"], "curl", "-fsS", "--max-time", "3", "--cacert",
                certificate.PUBLIC_CA, "-o", "/dev/null", "https://localhost:8080/status/")
            break
        except subprocess.CalledProcessError:
            time.sleep(1)
    else:
        raise ValueError("The classroom is still starting. Wait a minute and choose Open again.")
    certificate.verify(data["web"], HOST, folder / "classroom.crt", require_saved=not first)


def start(progress=print, folder=DATA):
    with exclusive(folder):
        progress("Checking this computer and the offline kit…")
        verify_host()
        manifest = portable.verify(quiet=True)
        images = {k: v["id"] for k, v in manifest["images"].items()}
        state = folder / "session.json"
        pending = folder / "pending.json"
        if state.exists() or pending.exists():
            initial = not state.exists()
            data = private(pending if initial else state)
            require("web" in data and "class" in data, "The first setup stopped. Keep the files and see docs/live-demo.md.")
            require(data["folder"] == str(ROOT) and data["images"] == images,
                    "Open the original presentation folder. This one is different.")
            states = inspect_pair(data)
            require((initial or (folder / "classroom.crt").is_file()) and set(private(folder / "accounts.json")) == set(ROLES),
                    "Keep the original sign-in files and classroom certificate together.")
            progress("Reopening your saved presentation and checking HTTPS…")
            if all(s in ("exited", "stopped") for s in states):
                check_ports()
                pod("start", data["class"], data["web"])
            else:
                require(states == ["running", "running"], "Only part of the classroom is running. Check with the owner.")
            verify_ready(data, folder, first=initial)
            if initial:
                pending.rename(state)
            return data
        require(not any(x.name != "lock" for x in folder.iterdir()),
                "Unfinished setup found. Keep the files and check docs/live-demo.md.")
        check_ports()
        require(shutil.disk_usage(folder).free >= 2**31, "Free at least 2 GiB for the presentation.")
        progress("Checking the two classroom images…")
        for service, identity in images.items():
            if subprocess.run(["podman", "--remote=false", "image", "exists", identity]).returncode:
                pod("load", "--quiet", "--input", str(ROOT / portable.archive_name(service)))
            require(portable.image_id(identity, manifest["architecture"]) == identity,
                    "The classroom image does not match the kit.")
        name = "lamp-rc9-" + secrets.token_hex(8)
        data = dict(name=name, folder=str(ROOT), images=images)
        save(folder / "pending.json", data)
        pod("network", "create", "--internal", "--label", LABEL + "=" + name, name)
        for suffix in ("records", "tls"):
            pod("volume", "create", "--label", LABEL + "=" + name, name + "-" + suffix)
        data["class"] = prepare_class(name, images["kolibri"], folder, progress)
        save(folder / "pending.json", data)
        progress("Starting the local classroom and verifying both HTTPS addresses…")
        data["web"] = prepare_web(name, images["portal"])
        save(folder / "pending.json", data)
        inspect_pair(data)
        verify_ready(data, folder, first=True)
        pending.rename(state)
        return data


def stop(folder=DATA):
    with exclusive(folder):
        verify_host()
        data = private(folder / "session.json")
        inspect_pair(data)
        pod("stop", data["web"], data["class"])
