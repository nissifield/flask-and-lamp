"""Check local trial prerequisites, then optionally open two disposable adult views."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import socket
import sys
import time
from urllib.parse import urlsplit

from runtime import lab

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
from office import DOWNLOADS

FORMATS = ("docx", "xlsx", "pptx")
GUIDE = "docs/workspace-runtime.md"


def check():
    """Inspect local tools and cache only. Do not fetch, listen or launch a service."""
    errors = []
    if sys.platform != "linux" or os.geteuid() == 0:
        return ["Use a normal user account on Linux x86-64."]
    for tool in ("certutil", "openssl", "podman"):
        if not shutil.which(tool):
            errors.append(f"Install {tool} from your system packages.")
    if shutil.which("podman"):
        try:
            details = lab.pod("info", "--format", "{{.Host.Security.Rootless}} {{.Host.Arch}} {{.Store.GraphRoot}}")
            rootless, arch, storage = details.decode().strip().split(" ", 2)
            if (rootless, arch) != ("true", "amd64"):
                errors.append("Use local rootless Podman on Linux x86-64.")
            else:
                space = shutil.disk_usage(storage).free / (1 << 30)
                memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / (1 << 30)
                cpu = len(os.sched_getaffinity(0))
                print(f"Host total memory {memory:.1f} GiB. Available logical CPUs {cpu}. Free Podman space {space:.1f} GiB.")
                sizes = []
                for label, image in (("Files", lab.NEXT), ("Editor", lab.DOCS), ("Proxy", lab.PROXY)):
                    try:
                        info = json.loads(lab.pod("image", "inspect", image))[0]
                        if info["Architecture"] != "amd64" or info["Os"] != "linux":
                            raise ValueError()
                        sizes.append(int(info["Size"]))
                    except (KeyError, ValueError, RuntimeError, IndexError):
                        errors.append(f"Prepare the pinned {label} image.")
                if len(sizes) == 3:
                    print(f"Sum of local image sizes {sum(sizes) / (1 << 30):.1f} GiB before shared layers.")
        except Exception:
            errors.append("Check local Podman and access to its image store.")
    try:
        data = (lab.CACHE / lab.CONNECTOR).read_bytes()
        apps = json.loads((lab.CACHE / "apps.json").read_bytes())
        if sha256(data).hexdigest() != lab.EXPECTED or not any(
            app["id"] == "eurooffice" and any(r["version"] == "11.0.7" for r in app["releases"])
            for app in apps
        ):
            raise ValueError()
    except (OSError, ValueError, TypeError, KeyError):
        errors.append("Prepare the pinned connector and matching catalogue. Signature verification runs at start.")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            if not os.access(pw.chromium.executable_path, os.X_OK):
                errors.append("Install the matching Playwright Chromium browser in the trial environment.")
    except Exception:
        errors.append("Activate the trial environment with Python Playwright.")
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        errors.append("Use a local graphical desktop to see both windows.")
    return errors


def ports_available():
    # Bind briefly without listening. The runtime verifies the actual published ports again.
    try:
        with ExitStack() as sockets:
            for url in (lab.Session.files, lab.Session.office):
                sock = sockets.enter_context(socket.socket())
                sock.bind((lab.HOST, urlsplit(url).port))
        return True
    except OSError:
        return False


class EditorConnection:
    """Observe the local editor connection without reading messages or changing routing."""

    def __init__(self, page, origin):
        self.opened = False
        self.lost = False
        self.endpoint = origin.replace("https:", "wss:") + "/"
        page.on("websocket", self.observe)

    def observe(self, channel):
        if channel.url.startswith(self.endpoint):
            self.opened = True
            channel.on("close", self.interrupted)
            channel.on("socketerror", self.interrupted)

    def interrupted(self, *_):
        # A new connection cannot confirm which keystrokes survived.
        self.lost = True


def writers_ready(pages, connections):
    """Keep watching both sockets while the two participant counts settle."""
    counts = [page.frame_locator("iframe").locator(".btn-users").filter(
        has_text=re.compile(r"^\s*2\s*$")).first for page in pages]
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if any(c.lost for c in connections) or any(p.is_closed() for p in pages):
            return False
        if all(count.is_visible() for count in counts):
            return not any(c.lost for c in connections)
        pages[0].wait_for_timeout(200)
    return False


def wait_for_finish(pages, connections, connected=None):
    if (len(connections) != 2 or not all(c.opened and not c.lost for c in connections)
            or any(p.is_closed() for p in pages)):
        return False
    if connected:
        connected()
    else:
        print("River and Garden are connected. Use fictional text only. Try typing in each window.")
        print("Press Enter here to discard this session. It also ends on a detected disconnect, "
              "window close or after 15 minutes.", flush=True)
    deadline = time.monotonic() + 900
    while not any(p.is_closed() for p in pages):
        if any(c.lost for c in connections):
            return False
        if time.monotonic() >= deadline:
            break
        if select.select([sys.stdin], [], [], 0)[0]:
            sys.stdin.readline()
            break
        # Pump Playwright events while serving the two restricted browser contexts.
        pages[0].wait_for_timeout(200)
    # A window close and a socket error can arrive in the same event batch.
    return not any(c.lost for c in connections)


def open_pair(session, client, suffix, connected=None):
    from runtime.browser import editor, reader
    name, _, create = DOWNLOADS["/office/blank." + suffix]
    session.upload(name, create())
    if session.dav("GET", name, "garden")[0] != 404 or session.dav("GET", name, "guest")[0] != 404:
        raise RuntimeError("The trial file is not private")
    grant = session.share(name)

    def revoke():
        session.revoke(grant)
        if session.dav("GET", name, "garden")[0] != 404:
            raise RuntimeError("Could not confirm share removal")

    pages = []
    connections = []
    with ExitStack() as cleanup:
        # Attempt both context closures and revocation even if one browser fails.
        cleanup.callback(revoke)
        adults = ("river", "garden")
        # Finish both sign-ins before opening either editor connection.
        for adult in adults:
            page = reader(client, session, adult)
            cleanup.callback(page.context.close)
            pages.append(page)
        for adult, page in zip(adults, pages):
            if any(c.lost for c in connections) or any(p.is_closed() for p in pages):
                return False
            connections.append(EditorConnection(page, session.office))
            editor(session, page, adult, name)
        if not writers_ready(pages, connections):
            return False
        if session.dav("GET", name, "guest")[0] != 404:
            raise RuntimeError("The trial file was shared with an unrelated account")
        return wait_for_finish(pages, connections, connected)


def cancel(_signal, _frame):
    raise KeyboardInterrupt()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="only inspect local prerequisites (default)")
    mode.add_argument("--try", dest="suffix", choices=FORMATS, help="open a temporary blank for two fictional adults")
    args = parser.parse_args()
    print("Optional adult trial. The minimum and recommended hardware for a family workspace are unknown.")
    errors = check()
    if errors:
        print("The trial is unavailable. You can still use the planner and print.")
        for error in errors:
            print("-", error)
        print("Preparation guide in", GUIDE)
        return 1
    if not args.suffix:
        print("Local prerequisites found. Nothing started. To opt in, run this command with --try docx instead.")
        return 0
    print("Only on an isolated test computer. Two temporary local windows will share a blank", args.suffix.upper())
    print("All edits are discarded. Never upload a real file or enter personal details.")
    print("Wait for the terminal to confirm both writers before typing.")
    print("A detected connection loss ends both test windows, even during startup.")
    print("If a window disconnects, stop the trial. It may say “All changes saved” even if edits are missing.")
    print("For work you need to keep, edit a separate copy in your desktop app and reopen it to check.")
    print("Uses loopback HTTPS ports 18443 and 19443. Stop the trial to remove its containers and accounts.")
    if not sys.stdin.isatty() or input("Type TRY to start, or press Enter to cancel. ").strip() != "TRY":
        print("Cancelled. Nothing started.")
        return 0
    return run_confirmed(args.suffix)


def run_confirmed(suffix, connected=None):
    """Run after the caller checks prerequisites and gets explicit local consent."""
    if suffix not in FORMATS:
        raise ValueError("Choose a supported blank format.")
    if not ports_available():
        print("A trial port is unavailable. Leave other services alone. Check for an older trial using", GUIDE)
        return 1
    from runtime.browser import browser_for
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, cancel)
    print("Starting local Files and the editor. Checking the connector, permissions and both connections…", flush=True)
    with lab.running() as session, browser_for(session, headless=False) as client:
        finished = open_pair(session, client, suffix, connected)
    if not finished:
        print("Trial stopped. An editor connection was lost or could not be confirmed.")
        print("Edits may be incomplete. The temporary workspace was removed. Start again with a blank file.")
        return 1
    print("Trial ended. The temporary workspace was removed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit("Trial interrupted. Check for leftover trial containers as described in " + GUIDE)
    except Exception:
        # Do not print browser requests, credentials, launch links or local paths.
        sys.exit("Trial stopped. Edits may be incomplete. Check the local display, cache, free ports and cleanup steps in " + GUIDE)
