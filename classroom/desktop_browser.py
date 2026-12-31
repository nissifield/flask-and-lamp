"""A temporary Firefox trust and storage boundary for each desktop session."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

import certificate
from desktop_family import private_folder
import live_demo as demo
from present import planner, profile


def browser_folder():
    """Firefox snap can read its common folder, not the hidden installation path."""
    program = shutil.which("firefox")
    demo.require(program, "Firefox is missing. Restore the browser before opening a classroom.")
    path = Path(program)
    with path.open("rb") as handle:
        wrapper = handle.read(8192)
    if str(path).startswith("/snap/") or b"/snap/bin/firefox" in wrapper:
        folder = Path.home() / "snap/firefox/common/flask-and-lamp"
    else:
        folder = Path.home() / ".local/share/flask-and-lamp-browser"
    private_folder(folder)
    return folder


def clean_interrupted(folder):
    """Only clean our own marked folders after both controller and Firefox exit."""
    for home in folder.glob("session-*"):
        if home.is_symlink() or not home.is_dir():
            continue
        marker = home / "controller.lock"
        if marker.is_symlink() or not marker.is_file():
            continue
        with marker.open("r+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            # Firefox itself holds a POSIX lock on .parentlock while open.
            for path in home.glob("browser-*/.parentlock"):
                if path.parent.is_symlink() or not stat.S_ISREG(path.lstat().st_mode):
                    break
                try:
                    with path.open("r+") as handle:
                        fcntl.lockf(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    break
            else:
                shutil.rmtree(home)


@contextmanager
def session():
    folder = browser_folder()
    clean_interrupted(folder)
    with tempfile.TemporaryDirectory(prefix="session-", dir=folder) as tmp:
        home = Path(tmp)
        with (home / "controller.lock").open("x") as marker:
            fcntl.flock(marker, fcntl.LOCK_EX)
            yield home


def launch(command, pages, notify, ready):
    with subprocess.Popen([*command, *pages], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL) as browser:
        notify(ready)
        if browser.wait():
            raise ValueError("Firefox closed unexpectedly. Reopen from this window. "
                             "Never continue through a certificate warning.")


def family(notify, *, blank):
    folder = certificate.default_output().parent
    with session() as home, profile(folder, home_dir=home) as command:
        ready = ("Family classroom · Choose Open classroom, then Group learning. Create the first "
                 "administrator privately. Turn off guest access and self-registration." if blank else
                 "Family classroom · Use your existing account. Sign out, then close this Firefox window to return.")
        launch(command, ["https://localhost:8080/"], notify, ready)


def family_planner(notify):
    folder = certificate.default_output().parent
    with session() as home, profile(folder, home_dir=home, trust=False) as command, \
            planner(folder, redirect_home=home, family=True) as link:
        launch(command, [link], notify, "Private parent planner · Sign out and close Firefox before sharing the computer.")


def example_pages(home):
    """Keep the educator pages and their offline links together inside the browser session."""
    pages = {}
    for name in ("educator-demo", "mixed-age", "evidence-review", "victoria-plan",
                 "state-review", "guides/feedback"):
        relative = Path(name + ".html")
        target = home / relative
        target.parent.mkdir(exist_ok=True, mode=0o700)
        shutil.copyfile(demo.ROOT / "docs" / relative, target)
        pages[name] = target.as_uri()
    return pages


def example(folder, notify):
    """Reuse the RC9 fictional content in an independent browser and planner."""
    demo.start(notify, folder)
    with demo.exclusive(folder), session() as home, profile(folder, home_dir=home) as command, \
            planner(folder, redirect_home=home) as link:
        docs = example_pages(home)
        launch(command, [demo.BASE + "/", link, docs["educator-demo"], docs["mixed-age"],
                         demo.BASE + "/coop.html", docs["evidence-review"]], notify, demo.accounts(folder))


def learning_pages(home, manifest):
    """Mirror only shipped learning resources into Firefox's temporary, Snap-readable tree."""
    folder = home / "resources"
    folder.mkdir(mode=0o700)
    for name, digest in manifest["files"].items():
        path = Path(name)
        if (path.is_absolute() or ".." in path.parts or len(path.parts) < 2
                or path.parts[0] not in {"docs", "materials"}
                or path.suffix.lower() not in {".html", ".md", ".pdf", ".css", ".svg", ".png", ".js", ".zip"}):
            continue
        dest = folder / path
        dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(demo.ROOT / path, dest)
        demo.require(demo.portable.checksum(dest) == digest, "Learning files changed. Check the installation.")
    start = folder / "docs/desktop-tools.html"
    demo.require(start.is_file(), "Learning tools are missing. Check your installer.")
    return start.as_uri()


def learning_tools(notify, manifest):
    with session() as home, profile(home, home_dir=home, trust=False) as command:
        launch(command, [learning_pages(home, manifest)], notify,
               "Private learning tools · Save each copy outside this window before closing Firefox.")
