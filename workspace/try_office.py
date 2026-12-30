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


def wait_for_finish(pages):
    print("River and Garden are connected. Use fictional text only. Try typing in each window.")
    print("Press Enter here to discard this session. It also ends when a window closes or after 15 minutes.",
          flush=True)
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline and not any(p.is_closed() for p in pages):
        if select.select([sys.stdin], [], [], 0)[0]:
            sys.stdin.readline()
            break
        # Pump Playwright events while serving the two restricted browser contexts.
        pages[0].wait_for_timeout(200)


def open_pair(session, client, suffix):
    from runtime.browser import editor, reader
    name, _, create = DOWNLOADS["/office/blank." + suffix]
    session.upload(name, create())
    if session.dav("GET", name, "garden")[0] != 404 or session.dav("GET", name, "guest")[0] != 404:
        raise RuntimeError("The trial file is not private")
    grant = session.share(name)
    pages = []
    try:
        for adult in ("river", "garden"):
            page = reader(client, session, adult)
            pages.append(page)
            editor(session, page, adult, name)
        for page in pages:
            participants = page.frame_locator("iframe").locator(".btn-users")
            participants.filter(has_text=re.compile(r"^\s*2\s*$")).first.wait_for(timeout=60000)
        if session.dav("GET", name, "guest")[0] != 404:
            raise RuntimeError("The trial file was shared with an unrelated account")
        wait_for_finish(pages)
    finally:
        for page in pages:
            if not page.is_closed():
                page.context.close()
        session.revoke(grant)
        if session.dav("GET", name, "garden")[0] != 404:
            raise RuntimeError("Could not confirm share removal")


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
    print("If a window disconnects, stop the trial. It may say “All changes saved” even if edits are missing.")
    print("For work you need to keep, edit a separate copy in your desktop app and reopen it to check.")
    print("Uses loopback HTTPS ports 18443 and 19443. Stop the trial to remove its containers and accounts.")
    if not sys.stdin.isatty() or input("Type TRY to start, or press Enter to cancel. ").strip() != "TRY":
        print("Cancelled. Nothing started.")
        return 0
    if not ports_available():
        print("A trial port is unavailable. Leave other services alone. Check for an older trial using", GUIDE)
        return 1
    from runtime.browser import browser_for
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, cancel)
    print("Starting local Files and the editor. Checking the connector, permissions and both connections…", flush=True)
    with lab.running() as session, browser_for(session, headless=False) as client:
        open_pair(session, client, args.suffix)
    print("Trial ended. The temporary workspace was removed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit("Trial interrupted. Check for leftover trial containers as described in " + GUIDE)
    except Exception:
        # Do not print browser requests, credentials, launch links or local paths.
        sys.exit("Trial stopped. Check the local display, cache, free ports and cleanup steps in " + GUIDE)
