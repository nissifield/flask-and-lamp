"""Install the starter unit on an empty, running Flask and Lamp server."""
import io
import json
import os
from pathlib import Path
import secrets
from subprocess import run
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
BOOKS = "2d7b056d668a58ee9244ccf76108cbdb"
READINGS = [
    "c0f6535c46a752a58ac7224d4d6a6fd5",
    "d1e3f4a5b8375358bf45b945de9e6030",
    "910d41b30d9b5891bcdf483c30c84272",
]


def compose(*args, stdin=None):
    engine = os.environ.get("FLASK_LAMP_ENGINE", "podman")
    if engine == "podman":
        command = ["podman-compose"]
    elif engine == "docker":
        command = ["docker", "compose"]
    else:
        raise ValueError("FLASK_LAMP_ENGINE must be podman or docker")
    if isinstance(stdin, str):
        stdin = stdin.encode()
    return run([*command, *args], cwd=HERE.parent, check=True,
               input=stdin, stdout=-1).stdout.decode().strip()


def execute(*args, stdin=None):
    return compose("exec", "-T", "kolibri", *args, stdin=stdin)


# Compose exec does not inherit what the pinned image's /entrypoint.sh
# exports for Morango. Read the same saved ID inside the container. Leave
# stdin for Kolibri, and keep the ID out of the host command and output.
MANAGE = ("python", "-IB", "-c", r"""
import os, stat, sys, uuid
try:
    fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError
        # The image saves a 36-byte Linux random UUID. Read past an optional final LF.
        node = source.read(38).removesuffix(b"\n").decode("ascii")
    saved = uuid.UUID(node)
    if saved.version != 4 or str(saved) != node:
        raise ValueError
except (OSError, ValueError):
    sys.exit("Cannot verify the saved classroom identity. Keep the volume and check recovery before retrying.")
os.environ["MORANGO_SYSTEM_ID"] = os.environ["MORANGO_NODE_ID"] = node
os.execvp("kolibri", ["kolibri", "manage", *sys.argv[2:]])
""", "/kolibri/.node_id")


def manage(*args, stdin=None):
    return execute(*MANAGE, *args, stdin=stdin)


def copy_resources(work, execute=execute):
    # podman-compose has no cp command. Both providers support binary stdin with -T.
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        for name in ("resources.py", "channel.py"):
            archive.add(HERE / name, arcname="scripts/" + name)
        for name in ("lessons.html", "home.css", "lessons.css"):
            archive.add(HERE.parent / "portal" / name, arcname="portal/" + name)
    execute("tar", "-xf", "-", "-C", work, stdin=data.getvalue())


def save_accounts(credentials, passwords):
    # A power loss must not leave a half-written file blocking a fresh setup.
    with tempfile.NamedTemporaryFile(mode="w", dir=credentials.parent) as pending:
        json.dump(passwords, pending, indent=2)
        pending.write("\n")
        pending.flush()
        os.fsync(pending.fileno())
        os.link(pending.name, credentials)  # Publish only if still absent.
        directory = os.open(credentials.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def import_local(execute, manage):
    """Install the bundled activities and quiz without fetching any books."""
    work = execute("mktemp", "-d", "/tmp/lamp.XXXXXXXX")
    try:
        copy_resources(work, execute)
        execute("python", work + "/scripts/resources.py", work + "/portal", work + "/input")
        channel = execute("python", work + "/scripts/channel.py", work + "/input", work + "/stage")
        manage("importchannel", "disk", channel, work + "/stage")
        manage("importcontent", "--fail-on-error", "disk", channel, work + "/stage")
    finally:
        if work.startswith("/tmp/lamp.") and "/" not in work[5:]:
            execute("rm", "-r", "--", work)
    return channel


def install(destination):
    provision = (HERE / "provision.py").read_text()
    manage("shell", stdin=provision + "\ncheck_empty()\n")
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    credentials = destination / "accounts.json"
    if credentials.exists() or credentials.is_symlink():
        raise FileExistsError(f"Refusing to replace {credentials}")

    channel = import_local(execute, manage)
    manage("importchannel", "network", BOOKS)
    manage("importcontent", "--fail-on-error", "--node_ids", ",".join(READINGS), "network", BOOKS)
    passwords = {user: secrets.token_urlsafe(15) for user in ("admin", "parent", "learner")}
    save_accounts(credentials, passwords)
    # Send credentials on stdin only. No passwords in command arguments or container files.
    manage("shell", stdin=provision + f"\nprovision({passwords!r}, {channel!r}, {READINGS!r})\n")
    print(f"Family classroom ready. Save the private logins from {credentials}.")


if __name__ == "__main__":
    install(Path.home() / ".local/share/flask-and-lamp")
