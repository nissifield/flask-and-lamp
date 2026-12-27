"""Attended USB test for the signed Pixel 6 Pro pilot. No credential entry."""
import argparse
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from pixel_lab import gateway

BASE = "org.flaskandlamp.parent"
PACKAGE = BASE
ACTIVITY = PACKAGE + "/.MainActivity"
REFRESH = "Refresh devices"
UNLOCK = "Unlock planner"
INTERRUPTED = "Connection interrupted. Check the planner status before retrying."


class Blocked(RuntimeError):
    pass


def adb(*args):
    serial = os.environ.get("ANDROID_SERIAL", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", serial):
        raise Blocked("Set ANDROID_SERIAL explicitly for the USB Pixel.")
    result = subprocess.run(["adb", "-s", serial, *map(str, args)], capture_output=True, timeout=20)
    if result.returncode:
        raise Blocked("Check the selected USB phone, cable and ADB authorization.")
    return result.stdout.decode(errors="replace").strip()


def preflight(apk):
    if (adb("get-state") != "device" or not adb("get-devpath").startswith("usb:")
            or adb("shell", "getprop", "ro.product.model") != "Pixel 6 Pro"
            or adb("shell", "getprop", "ro.product.device") != "raven"):
        raise Blocked("Expected the authorized USB Pixel 6 Pro.")
    try:
        path = adb("shell", "pm", "path", "--user", "current", PACKAGE)
    except Blocked:
        raise Blocked("Check the USB connection and installed pilot package.") from None
    if not re.fullmatch(r"package:/data/app/[A-Za-z0-9_~+=./-]+/base\.apk", path):
        raise Blocked("Install the signed pilot on the selected user first.")
    installed = adb("shell", "sha256sum", path.removeprefix("package:"))
    if not installed.startswith(hashlib.sha256(apk.read_bytes()).hexdigest() + " "):
        raise Blocked("Installed package differs from the selected trusted pilot APK.")


def foreground(auth=False):
    info = adb("shell", "dumpsys", "window")
    match = re.search(r"mCurrentFocus=Window\{[^}]*? u\d+ ([^}]+)\}", info)
    focus = match[1] if match else ""
    if focus in (ACTIVITY, PACKAGE + "/" + BASE + ".MainActivity"):
        return True
    if auth and (focus.startswith("com.android.settings/.password.") or
                 focus in ("BiometricPrompt", "BiometricDialog", "BiometricPromptView")):
        return False
    raise Blocked("Planner lost focus. Check the unlocked phone before restarting.")


def parse_screen(xml):
    start, end = xml.find("<hierarchy"), xml.find("</hierarchy>")
    if start < 0 or end < start:
        raise Blocked("UI Automator could not read the planner controls.")
    root = ET.fromstring(xml[start:end+len("</hierarchy>")])
    nodes = []
    for node in root.iter("node"):
        if node.get("package") != PACKAGE:
            raise Blocked("Another window is present.")
        bounds = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
        if not bounds or node.get("password") == "true":
            continue
        box = tuple(map(int, bounds.groups()))
        if box[0] >= box[2] or box[1] >= box[3]:
            continue
        label = node.get("text") or node.get("content-desc") or ""
        button = (node.get("class") == "android.widget.Button" and
                  node.get("clickable") == "true" and node.get("enabled") == "true")
        nodes.append((label, box, button, node.get("class")))
    if not nodes:
        raise Blocked("No accessible planner controls.")
    return nodes


def screen():
    foreground()
    return parse_screen(adb("exec-out", "uiautomator", "dump", "/dev/tty"))


def button(nodes, label):
    matches = [box for title, box, enabled, _ in nodes if enabled and title.casefold() == label.casefold()]
    if len(matches) > 1:
        raise Blocked("Ambiguous control.")
    return matches[0] if matches else None


def tap(nodes, label):
    box = button(nodes, label)
    if not box or label not in (REFRESH, UNLOCK, "Sign out"):
        raise Blocked("Expected control unavailable.")
    left, top, right, bottom = box
    foreground()
    adb("shell", "input", "tap", (left+right)//2, (top+bottom)//2)


def wait_screen(check, timeout=25, auth=False):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if foreground(auth):
            nodes = screen()
            if check(nodes):
                return nodes
        time.sleep(.4)
    raise Blocked("Timed out waiting for the owner or accessible planner controls.")


def launch(restart=False):
    if restart:
        foreground()
    args = ["--activity-clear-top"] if restart else []
    result = adb("shell", "am", "start", "-W", *args, "-n", ACTIVITY)
    if "Status: ok" not in result:
        raise Blocked("The signed pilot could not be launched.")
    return wait_screen(lambda n: button(n, UNLOCK) or button(n, "Scan invitation"), timeout=10)


def enter(nodes, lab, first):
    if button(nodes, UNLOCK):
        if lab and not lab.paired():
            raise Blocked("This phone already has a pairing. Leave it intact.")
        print("Authenticate on the phone when prompted.", flush=True)
        tap(nodes, UNLOCK)
        time.sleep(1)
    elif first and lab and not lab.paired():
        print("Scan the private test invitation, verify its address and authenticate.", flush=True)
        lab.invite()
    else:
        raise Blocked("Expected a saved pairing. Do not replace the live pairing.")
    wait_screen(lambda n: any(cls == "android.webkit.WebView" for _, _, _, cls in n),
                timeout=150, auth=True)
    if lab and not lab.planner.session:
        raise Blocked("This session did not open on the isolated gateway.")


def find_refresh():
    for _ in range(7):
        nodes = screen()
        if button(nodes, REFRESH):
            return nodes
        web = next((box for _, box, _, cls in nodes if cls == "android.webkit.WebView"), None)
        if not web:
            break
        left, top, right, bottom = web
        x, dy = (left+right)//2, (bottom-top)//4
        foreground()
        adb("shell", "input", "swipe", x, bottom-dy, x, top+dy, 400)
    raise Blocked("Refresh devices is not accessible.")


def successes(nodes):
    return {text for text, *_ in nodes if text.startswith("Updated at ")
            and "suggestion" in text and "previous list" not in text}


def refresh(lab=None, offline=False):
    nodes = find_refresh()
    previous = successes(nodes)
    if lab:
        before = lab.snapshot.stat().st_mtime_ns if lab.snapshot.exists() else None
        dropped = lab.dropped
        lab.offline = offline
    try:
        tap(nodes, REFRESH)

        def complete(current):
            interrupted = any(text.startswith(INTERRUPTED) for text, *_ in current)
            updated = bool(successes(current) - previous)
            if (interrupted and not offline) or (updated and offline):
                raise AssertionError("Unexpected refresh result.")
            return interrupted if offline else updated

        wait_screen(complete)
        if lab and offline and lab.dropped == dropped:
            raise AssertionError("The test connection was not interrupted.")
        if lab and not offline and (not lab.snapshot.exists() or lab.snapshot.stat().st_mtime_ns == before):
            raise AssertionError("Missing fresh test snapshot.")
    finally:
        if lab:
            lab.offline = False


def sign_out(lab):
    nodes = screen()
    if not button(nodes, "Sign out"):
        foreground()
        adb("shell", "input", "keyevent", "BACK")
        nodes = wait_screen(lambda n: button(n, "Sign out") and button(n, "Stay"))
    tap(nodes, "Sign out")
    wait_screen(lambda n: button(n, UNLOCK) and any(t == "Signed out." for t, *_ in n))
    if lab and lab.planner.session:
        raise AssertionError("Test session is still open.")


def step(name, action, *args):
    print("Checking", name, flush=True)
    result = action(*args)
    print("PASS", name, flush=True)
    return result


def android_transport(info):
    # Classify only validated physical internet connections. A hotspot is still Wi-Fi.
    found = set()
    for line in info.splitlines():
        if "NetworkAgentInfo{" not in line or "Transports:" not in line:
            continue
        transports = line.split("Transports:", 1)[1].split("Capabilities:", 1)[0].strip()
        if transports in ("WIFI", "CELLULAR") and re.search(r"\bVALIDATED\b", line) and re.search(r"\bINTERNET\b", line):
            found.add(transports)
    return found.pop() if len(found) == 1 else "UNKNOWN"


def check_transport(required):
    packages = adb("shell", "pm", "list", "packages", "--user", "current", "com.tailscale.ipn")
    if "package:com.tailscale.ipn" not in packages.splitlines():
        raise Blocked("Install Tailscale and connect the Pixel first.")
    info = adb("shell", "dumpsys", "connectivity")
    transport = android_transport(info)
    print("Android internet transport", transport, flush=True)
    if required and transport != "CELLULAR":
        raise Blocked("Expected a validated mobile data connection without Wi-Fi.")
    if not any("NetworkAgentInfo{" in line and re.search(r"Transports: [A-Z_|]*VPN", line)
               for line in info.splitlines()):
        raise Blocked("Connect Tailscale on the Pixel.")
    status = subprocess.run(["tailscale", "status", "--json"], capture_output=True, timeout=8, check=True)
    if not json.loads(status.stdout).get("Self", {}).get("Online"):
        raise Blocked("The laptop is offline on Tailscale.")


def main():
    global PACKAGE, ACTIVITY
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path, required=True, help="Trusted signed pilot APK")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--lab", metavar="LAN_IP", help="Dedicated test Pixel and private test gateway")
    mode.add_argument("--paired", action="store_true", help="Owner-confirmed existing household pairing")
    mode.add_argument("--tailnet-test", action="store_true", help="Separate test app and Tailscale-only lab")
    parser.add_argument("--require-cellular", action="store_true", help="Require mobile data on the Pixel")
    args = parser.parse_args()
    if args.require_cellular and not args.tailnet_test:
        parser.error("--require-cellular needs --tailnet-test")
    if args.tailnet_test:
        PACKAGE = BASE + ".tailtest"
        ACTIVITY = PACKAGE + "/" + BASE + ".MainActivity"
    step("USB model and installed pilot", preflight, args.apk)
    home = Path.home() / ".local/share/flask-and-lamp/pixel-test"
    if args.tailnet_test:
        home = home.with_name("pixel-tailnet-test")
        step("phone connectivity", check_transport, args.require_cellular)
    fixture = nullcontext() if args.paired else gateway(args.lab, home, tailnet=args.tailnet_test)
    with fixture as lab:
        for run in (1, 2):
            print("Run", run, flush=True)
            for attempt in (1, 2):
                first = run == attempt == 1
                nodes = step("launch" if first else "relaunch", launch, not first)
                step("owner unlock" if first else "saved pairing", enter, nodes, lab, first)
                step("fresh device list", refresh, lab)
                if lab and attempt == 2:
                    step("connection error", refresh, lab, True)
                    step("retry", refresh, lab)
                step("signed out and locked", sign_out, lab)
                if args.tailnet_test:
                    step("phone connectivity", check_transport, args.require_cellular)


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        sys.exit("FAIL " + str(error))
    except RuntimeError as error:
        sys.exit("BLOCKED " + str(error))
    except (OSError, subprocess.SubprocessError, ET.ParseError, ValueError, ImportError) as error:
        sys.exit("BLOCKED Check ADB, lab setup and dependencies (" + type(error).__name__ + ").")
    except KeyboardInterrupt:
        sys.exit("BLOCKED Stopped by operator.")
