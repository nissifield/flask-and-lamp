"""First launch of the installed desktop application. Run only as the desktop user."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
from threading import Event, Thread
import urllib.request
import zipfile

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
import portable
from portable import require

TITLE = "Flask and Lamp RC10.2"
# Keep the same per-account revision lock and guard as RC9.1 and RC9.1.1.
# Both launchers must see the other's revision before accessing shared data.
BASE = Path.home() / ".local/opt/flask-and-lamp"
GIB = 1024 ** 3


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def verify(root, config):
    require(not root.is_symlink() and root.is_dir(), "Check the original application folder.")
    manifest = root / "portable.json"
    require(not manifest.is_symlink() and manifest.is_file()
            and hash_bytes(manifest.read_bytes()) == config["manifest"],
            "The installed kit has changed. Keep your records and check the original installer.")
    require(portable.verify(root=root, quiet=True)["revision"] == config["revision"],
            "The classroom and its installer are different versions.")


def extract(kit, stage, config, cancelled=None):
    # The OS-installed manifest and kit hashes anchor both routes. Use a single
    # descriptor from hashing to extraction, then verify the files independently.
    require(not kit.is_symlink() and kit.is_file(), "Check the original classroom kit.")
    with kit.open("rb") as source:
        require(os.fstat(source.fileno()).st_size == config["size"]
                and portable.stream_hash(source) == config["sha256"],
                "This copy is incomplete or changed. Try the verified installer again.")
        with zipfile.ZipFile(source) as archive:
            raw = archive.read(portable.PREFIX + "portable.json")
            require(hash_bytes(raw) == config["manifest"], "The classroom manifest has changed.")
            manifest = json.loads(raw, object_pairs_hook=portable.unique_keys)
            names = {portable.PREFIX + name for name in (*manifest["files"], "portable.json")}
            entries = archive.infolist()
            require(len(entries) == len(names) and set(archive.namelist()) == names
                    and sum(item.file_size for item in entries) == config["extracted"],
                    "The classroom kit contains unexpected files.")
            for entry in entries:
                if cancelled and cancelled.is_set():
                    raise ValueError("Setup cancelled. Your saved records are unchanged.")
                path = PurePosixPath(entry.filename)
                mode = entry.external_attr >> 16
                require(entry.filename == entry.orig_filename == str(path)
                        and not path.is_absolute() and ".." not in path.parts
                        and not entry.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG),
                        "Unexpected path in the classroom kit.")
                target = stage / path
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with archive.open(entry) as src, target.open("xb") as dest:
                    shutil.copyfileobj(src, dest, length=1024 * 1024)
                target.chmod(0o700 if mode & 0o111 else 0o600)
    root = stage / "Flask-and-Lamp"
    verify(root, config)
    return root


class SecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(newurl.lower().startswith("https://"), "Download stopped. Use the secure release link.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(config, target, progress, cancelled):
    require(config["url"].startswith("https://"), "Check the download address.")
    amount = 0
    last = -1
    try:
        with urllib.request.build_opener(SecureRedirect()).open(config["url"], timeout=30) as source, \
                target.open("xb") as dest:
            for data in iter(lambda: source.read(1024 * 256), b""):
                if cancelled.is_set():
                    raise ValueError("Download cancelled. You can start again.")
                amount += len(data)
                require(amount <= config["size"], "Unexpected download size. Check this release.")
                dest.write(data)
                percent = amount * 100 // config["size"]
                if percent != last:
                    progress(f"Downloading classroom files · {percent}%")
                    last = percent
    except OSError as exc:
        raise ValueError("Download stopped. Check your internet connection and free space, then try again.") from exc


def target(base, config):
    require(re.fullmatch("[0-9a-f]{40}", config["revision"]), "Unrecognised application version.")
    return base / config["revision"] / "Flask-and-Lamp"


def check_base(base, root):
    for path in (base.parent.parent, base.parent, base, root.parent):
        if os.path.lexists(path):
            info = path.lstat()
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
                    and not info.st_mode & 0o022, "Check your private application folders.")
    if base.is_dir():
        other = sorted(p.name[:12] for p in base.iterdir()
                       if re.fullmatch("[0-9a-f]{40}", p.name) and p != root.parent)
        if other:
            builds = ", ".join(other[:3])
            raise ValueError(f"An earlier version has files in this account (build {builds}). "
                             "Keep them. Use its original launcher if available. If it is missing, ask for help "
                             "with the exact installer for that build. Try RC10.2 on another computer or "
                             "a separate desktop account.")
    if not os.path.lexists(root):
        # An older kit may have been removed while leaving personal records.
        share = base.parent.parent / "share"
        for name in ("flask-and-lamp", "flask-and-lamp-example", "flask-and-lamp-rc9"):
            require(not os.path.lexists(share / name),
                    "Existing classroom files found. Keep them and use the original installation. "
                    "If it is missing, ask for help recovering it. Do not delete the files or start over. "
                    "Try RC10.2 on another computer or a separate desktop account.")


@contextmanager
def install_lock(base):
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    # Lock the directory rather than creating a permanent lock file.
    fd = os.open(base, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another installation is running. Wait for it to finish.") from None
        yield
    finally:
        os.close(fd)


def install(config, progress, cancelled, base=BASE):
    root = target(base, config)
    check_base(base, root)
    with install_lock(base):
        check_base(base, root)
        if os.path.lexists(root):
            progress("Checking your installed classroom…")
            verify(root, config)
            return open_ready(root, config, progress, cancelled)
        require(not root.parent.exists(), "An incomplete installation needs review. Keep its files.")
        with tempfile.TemporaryDirectory(prefix=".preparing-", dir=base) as folder:
            stage = Path(folder)
            kit = APP / "classroom.zip"
            if config["url"]:
                kit = stage / "classroom.zip"
                download(config, kit, progress, cancelled)
            progress("Checking and installing your classroom…")
            source = extract(kit, stage, config, cancelled)
            require(not cancelled.is_set(), "Setup cancelled. You can start again.")
            # Publish the complete revision in a single rename, even on interruption.
            revision = stage / "revision"
            revision.mkdir(mode=0o700)
            source.rename(revision / root.name)
            revision.rename(root.parent)
        return open_ready(root, config, progress, cancelled)


def open_ready(root, config, progress, cancelled):
    if config["upstream"]:
        portable.fetch_images(root, progress, cancelled=cancelled)
    return root


def preflight(config):
    os_version = platform.freedesktop_os_release()
    require(os.getuid() != 0, "Open Flask and Lamp from Applications under your regular desktop account.")
    editions = {"ubuntu-24.04": ("ubuntu", "24.04", "Ubuntu Desktop 24.04"),
                "fedora-45": ("fedora", "45", "Fedora Linux 45")}
    edition = config.get("platform", "ubuntu-24.04")
    require(edition in editions, "Unknown desktop package. Check the original installer.")
    distro, version, label = editions[edition]
    require(os_version.get("ID") == distro and os_version.get("VERSION_ID") == version
            and platform.machine() == "x86_64", f"This edition needs {label} on an x86-64 computer.")
    require(shutil.which("firefox"), "Install the system version of Firefox and open it once, then retry.")
    root = target(BASE, config)
    check_base(BASE, root)
    if os.path.lexists(root):
        return None
    free = shutil.disk_usage(Path.home()).free
    memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    download_size = config["size"] if config["url"] else 0
    required = 2 * GIB + config["extracted"] + download_size
    require(free >= required, f"Setup needs {required/GIB:.2f} GiB free. You have {free/GIB:.2f} GiB. "
            "Free space without deleting classroom records, then retry.")
    route = (f"Download {download_size / 2**20:.1f} MiB using the internet." if download_size
             else "The classroom files are included. No internet connection is needed.")
    if config["upstream"]:
        route = (f"Internet is needed to download missing classroom images from their publishers. "
                 f"Image archives are about {config['image_bytes'] / 2**20:.0f} MiB. Download size varies.")
    notes = []
    for port in (8080, 8081):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                notes.append(f"Port {port} is busy. Check for an existing classroom before starting another.")
    return (f"{label} · x86-64 · {os.cpu_count()} processors\n"
            f"{memory/GIB:.1f} GiB memory · {free/GIB:.1f} GiB free\n"
            f"Setup needs {required/GIB:.2f} GiB free. For a small trial plan for 4 GiB memory and 20 GiB free.\n\n"
            f"{route} Install for this user. Your classroom runs locally with no optional services."
            + "".join("\n\n" + note for note in notes))


def launch(root):
    env = dict(os.environ, PATH=f"{APP}/bin:/usr/bin:/bin:/snap/bin")
    os.chdir(root)
    os.execve("/usr/bin/python3", ["/usr/bin/python3", "-E", "-s", "-B", "classroom/desktop.py"], env)


def main():
    os.umask(0o077)
    os.environ["PATH"] = f"{APP}/bin:/usr/bin:/bin:/snap/bin"
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Atk, Gtk, GLib

    window = Gtk.Window(title=TITLE)
    monitor = window.get_display().get_primary_monitor() or window.get_display().get_monitor(0)
    bounds = monitor.get_workarea()
    window.set_default_size(min(500, bounds.width - 32), min(460, max(240, bounds.height - 90)))
    pane = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin=24)
    window.add(pane)
    pane.add(Gtk.Label(label=f"<big><b>{TITLE}</b></big>", use_markup=True, xalign=0))
    label = Gtk.Label(label="Checking this computer…", wrap=True, max_width_chars=54, xalign=0)
    # At high desktop zoom the full message may be taller than the display.
    # Scroll the message alone so both decisions stay visible and reachable.
    status = Gtk.ScrolledWindow()
    status.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    label.set_can_focus(True)
    label.get_accessible().set_role(Atk.Role.STATUSBAR)
    status.add(label)
    pane.pack_start(status, True, True, 0)
    buttons = Gtk.Box(spacing=12)
    pane.add(buttons)
    next_button = Gtk.Button.new_with_mnemonic("_Install and open")
    back = Gtk.Button.new_with_mnemonic("_Cancel")
    buttons.add(next_button)
    buttons.add(back)
    stop = Event()
    busy = False

    def close(*args):
        if busy:
            stop.set()
            label.set_text("Cancelling safely…")
            return True
        Gtk.main_quit()
        return False

    def finish(reason):
        nonlocal busy
        busy = False
        if stop.is_set():
            Gtk.main_quit()
            return
        if isinstance(reason, Path):
            try:
                launch(reason)
            except OSError:
                reason = "Cannot open the desktop application. Reinstall the same release and try again."
        label.set_text(reason)
        next_button.set_label("_Try again")
        next_button.set_sensitive(True)
        next_button.grab_focus()

    def run(*args):
        nonlocal busy
        try:
            config = json.loads((APP / "release.json").read_text())
            details = preflight(config)
        except ValueError as exc:
            finish(str(exc))
            return
        except (OSError, KeyError, TypeError):
            finish("Check the installed package and your home folder before trying again.")
            return
        if details and not args:
            label.set_text(details)
            return

        def work():
            try:
                result = install(config, lambda msg: GLib.idle_add(label.set_text, msg), stop)
            except ValueError as exc:
                result = str(exc)
            except subprocess.SubprocessError:
                result = "Could not start the local classroom or download its images. Check internet access and retry."
            except (OSError, KeyError, TypeError, zipfile.BadZipFile, RuntimeError):
                result = "Setup stopped. Check your installer and free space. Existing records have been kept."
            GLib.idle_add(finish, result)

        busy = True
        next_button.set_sensitive(False)
        Thread(target=work, daemon=True).start()

    next_button.connect("clicked", run)
    back.connect("clicked", close)
    window.connect("delete-event", close)
    window.show_all()
    GLib.idle_add(run)
    Gtk.main()


if __name__ == "__main__":
    main()
