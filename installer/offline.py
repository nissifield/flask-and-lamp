#!/usr/bin/python3 -I
"""Install only the signed local repository shipped by the offline package."""
from hashlib import sha256
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys

PACKAGE = "flask-and-lamp-rc101"
ROOT = Path(f"/usr/lib/{PACKAGE}-offline")
APP = Path("/usr/lib") / PACKAGE / "bootstrap.py"
SOURCES = ROOT / "offline.list"
INVENTORY = "offline-files.json"
OPEN = "_Open Flask and Lamp RC10.1"
CONFLICT = ("The installed app is online, incomplete or from a different build. "
            "Keep it and your records. Use the original launcher, or try this offline kit on a clean computer.")


def digest(path):
    with path.open("rb") as stream:
        h = sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def application_files(folder, expected=None):
    # Inspect only fixed paths. Never import or run the package being checked.
    files = {}
    if folder.is_symlink() or (folder / "bin").is_symlink():
        raise ValueError("Unexpected application link.")
    for name in ("release.json", "bootstrap.py", "portable.py", "bin/podman-compose",
                 "podman_compose.py", "classroom.zip"):
        path = folder / name
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError("Incomplete offline application.")
        files[name] = digest(path)
        if expected is not None and expected.get(name) != files[name]:
            raise ValueError("Offline application differs from this kit.")
    if not os.access(folder / "bin/podman-compose", os.X_OK):
        raise ValueError("Missing executable compose helper.")
    return files


def ready():
    # The two editions share a package name. APT can return success when a
    # different delivery method is already installed at the same version.
    try:
        expected = json.loads((ROOT / INVENTORY).read_text())
        if not isinstance(expected, dict) or application_files(APP.parent, expected) != expected:
            return False
        status = subprocess.check_output(["/usr/bin/dpkg-query", "-W", "-f=${Status}", PACKAGE],
                                         stderr=subprocess.DEVNULL, timeout=10)
        return status == b"install ok installed"
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def install():
    if os.geteuid() != 0 or Path(__file__).resolve() != ROOT / "offline.py" or os.path.lexists(APP.parent):
        return 1
    os.umask(0o022)
    os.chdir("/")
    env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/root",
           "LANG": "C.UTF-8", "DEBIAN_FRONTEND": "noninteractive"}
    lists = Path(f"/var/lib/{PACKAGE}-offline/lists")
    lists.mkdir(parents=True, exist_ok=True)
    apt = ["/usr/bin/apt-get", "-o", f"Dir::Etc::sourcelist={SOURCES}",
           "-o", "Dir::Etc::sourceparts=-", "-o", f"Dir::State::lists={lists}/",
           "-o", "Acquire::Languages=none", "-o", "Acquire::Retries=0",
           "-o", "Acquire::AllowInsecureRepositories=false",
           "-o", "Acquire::AllowDowngradeToInsecureRepositories=false",
           "-o", "DPkg::Lock::Timeout=30"]
    for action in (["update", "--error-on=any"], ["install", "-y", "--no-remove",
                                                "--no-install-recommends", PACKAGE]):
        if subprocess.run(apt + action, env=env, stdin=subprocess.DEVNULL).returncode:
            return 1
    return 0 if ready() else 1


def main():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, GLib

    win = Gtk.Window(title="Flask and Lamp RC10.1 · Offline setup")
    win.set_border_width(28)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
    win.add(box)
    box.pack_start(Gtk.Label(label="Set up Flask and Lamp RC10.1 on this computer", xalign=0), False, False, 0)
    status = Gtk.Label(xalign=0, selectable=True, wrap=True, max_width_chars=52)
    status.set_text("Install the classroom and its required software from this kit. "
                    "This needs computer administrator approval. The classroom runs under your own account. "
                    "This step may take several minutes. Keep this window open.")
    box.add(status)
    action = Gtk.Button.new_with_mnemonic("_Install offline")
    box.add(action)
    running = False

    def finish(proc, result):
        nonlocal running
        running = False
        action.set_sensitive(True)
        try:
            ok = proc.wait_check_finish(result)
        except GLib.Error:
            ok = False
        if ok and ready():
            status.set_text("Ready. Open Flask and Lamp RC10.1 from your applications after a restart.")
            action.set_label(OPEN)
        elif os.path.lexists(APP.parent):
            status.set_text(CONFLICT)
            action.set_sensitive(False)
        else:
            status.set_text("Installation stopped. Check that you approved the request and that no other "
                            "software installer is running. Retry or ask a helper to check the kit and available space. "
                            "Do not delete classroom records.")
            action.set_label("_Retry")

    def start(button):
        nonlocal running
        if os.path.lexists(APP.parent) or button.get_label() == OPEN:
            if not ready():
                status.set_text(CONFLICT)
                action.set_sensitive(False)
                return
            if button.get_label() == OPEN:
                os.execl("/usr/bin/python3", "python3", "-I", "-B", str(APP))
            status.set_text("This offline edition is already installed. Setup has made no changes.")
            action.set_label(OPEN)
            return
        if shutil.disk_usage("/usr").free < 2**30 or shutil.disk_usage(Path.home()).free < 3 * 2**30:
            status.set_text("Free at least 1 GiB on the system drive and 3 GiB in your home folder, then retry.")
            return
        status.set_text("Approve the system prompt to install verified files from this computer. Please wait…")
        try:
            proc = Path("/usr/bin/pkexec").is_file()
            if not proc:
                raise OSError
            from gi.repository import Gio
            job = Gio.Subprocess.new(["/usr/bin/pkexec", str(ROOT / "offline.py"), "--install"],
                                     Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
            running = True
            action.set_sensitive(False)
            job.wait_check_async(None, finish)
        except (GLib.Error, OSError):
            status.set_text("Could not request system approval. Check the desktop installation guide.")

    action.connect("clicked", start)
    win.connect("delete-event", lambda *_: running)
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    if sys.argv[1:] == ["--install"]:
        sys.exit(install())
    if sys.argv[1:] or os.geteuid() == 0:
        sys.exit(1)
    main()
