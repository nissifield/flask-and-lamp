"""Run only on a disposable Android 15 emulator with the test PIN 384195."""
from contextlib import ExitStack
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from playwright.sync_api import expect
from trial import ROOT, rehearsal

PACKAGE = "org.flaskandlamp.parent"


def adb(*args):
    reply = subprocess.run(["adb", *map(str, args)], capture_output=True, timeout=20)
    if reply.returncode:
        raise RuntimeError("The test emulator did not complete an ADB action.")
    return reply.stdout.decode().strip()


def screen():
    text = adb("exec-out", "uiautomator", "dump", "/dev/tty")
    if "<hierarchy " not in text or "</hierarchy>" not in text:
        return []
    text = text[text.index("<hierarchy "):]
    nodes = ET.fromstring(text.split("</hierarchy>")[0] + "</hierarchy>")
    return [("EditText" if n.get("class","").endswith("EditText") else n.get("text") or n.get("content-desc") or n.get("class", "").split(".")[-1],
             list(map(int, re.findall("[0-9]+", n.get("bounds", ""))))) for n in nodes.iter("node")]


def find(label, tap=False, scroll=False):
    for attempt in range(6):
        nodes = screen()
        for title, (left, top, right, bottom) in nodes:
            if title.casefold() == label.casefold() and top < bottom and left < right:
                if tap:
                    adb("shell", "input", "tap", (left+right)//2, (top+bottom)//2)
                return
        if scroll:
            adb("shell", "input", "swipe", 350, 1150, 350, 390, 380)
        time.sleep(.4)
    raise AssertionError("Missing Android control " + label)


def unlock():
    time.sleep(2)
    adb("shell", "input", "text", "384195")
    adb("shell", "input", "keyevent", "ENTER")
    time.sleep(5)


def phone_trial(home, page, container, endpoint, execute, http, router, tablet, adult, site, lan, wan):
    outside = endpoint(site, wan)["IPAddress"]
    classroom = endpoint(adult, lan)["IPAddress"]
    page.check("#pair-both")
    page.get_by_role("button", name="Pair for manual pauses · Toy tablet").click()
    expect(page.locator("#week-pair")).to_be_visible()
    line = page.input_value("#week-line")
    execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=line+"\n")
    page.click("#week-verify")
    page.check("#week-consent")
    page.click("#week-enable")
    expect(page.locator("#week-state")).to_have_text("Ready to pause")
    page.click("#logout")
    time.sleep(1.2)

    # Only the disposable test child accepts the router lab's loopback SSH port.
    (home / "dashboard.py").write_text(f"""import sys
sys.path.insert(0, {str(ROOT / "parent")!r})
import dashboard, router, schedule
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
schedule.timer_running = lambda: True
dashboard.main()
""")
    script = """from ipaddress import IPv4Network
import phone, pathlib
phone.PRIVATE += (IPv4Network('127.0.0.0/8'),)
phone.ROOT = pathlib.Path.home()
phone.HOME.mkdir(mode=0o700)
phone.save(phone.HOME/'address.json','10.0.2.2')
fingerprint = phone.certificate('10.0.2.2')
with phone.Gateway('127.0.0.1') as server:
    server.host = '10.0.2.2:8843'
    phone.invite('10.0.2.2', fingerprint)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.planner.close()
"""
    import signal
    gateway = subprocess.Popen([sys.executable, "-u", "-c", script], stdout=subprocess.PIPE,
                               cwd=ROOT / "parent", text=True, env=dict(os.environ, HOME=str(home)))
    try:
        for value in gateway.stdout:
            if value.startswith("FL1:"):
                invitation = value.strip()
                break
        else:
            raise RuntimeError("Test gateway did not start")
        adb("shell", "am", "start", "-W", "-n", PACKAGE+"/.MainActivity")
        find("EditText", tap=True)
        # Wait for the input connection on software-rendered emulators.
        time.sleep(2)
        for offset in range(0, len(invitation), 20):
            adb("shell", "input", "text", invitation[offset:offset+20])
        time.sleep(1)
        adb("shell", "input", "keyevent", "BACK")
        find("Use invitation", tap=True)
        find("Pair", tap=True)
        unlock()
        find("Pause 30 minutes", tap=True)
        find("OK", tap=True)
        find("Resume now")
        assert http(tablet, outside) is None
        assert http(tablet, classroom) == "offline-lesson"
        assert http(adult, outside) == "outside-page"
        find("Resume now", tap=True)
        find("Ready to pause")
        assert http(tablet, outside) == "outside-page"
        print("Android pause, LAN access, adult access and resume verified", flush=True)
        find("Refresh devices", tap=True, scroll=True)
        leases = home / ".local/share/flask-and-lamp/parent/leases.json"
        for _ in range(50):
            if leases.exists():
                break
            time.sleep(.1)
        assert leases.exists()
        adb("shell", "input", "keyevent", "BACK")
        find("Sign out", tap=True)
        find("Family Link guide", tap=True, scroll=True)
        find("Open Family Link", tap=True, scroll=True)
        find("Stay here", tap=True)
        find("Back to planner", tap=True)
        adb("shell", "input", "swipe", 350, 420, 350, 1230, 350)
        find("Unlock planner", tap=True)
        unlock()
        find("Ready to pause")
        find("Sign out", tap=True)
        find("Unlock planner")
        print("Lease refresh, sign-out, Family Link cancellation, Keystore reconnect and saved controls verified", flush=True)
        find("Unlock options", tap=True)
        unlock()
        find("Set app PIN", tap=True)
        find("Confirm app PIN")
        adb("shell", "input", "text", "492718")
        adb("shell", "input", "keyevent", "TAB")
        adb("shell", "input", "text", "492718")
        find("Save PIN", tap=True)
        find("Use phone lock")
        for pin in ("555555", "492718"):
            find("Unlock planner", tap=True)
            find("App PIN")
            adb("shell", "input", "text", pin)
            find("Unlock", tap=True)
            if pin == "555555":
                find("Incorrect app PIN. Try again or use your phone lock.")
        find("Ready to pause")
        find("Sign out", tap=True)
        find("Unlock planner")
        print("App PIN setup, rejection, successful unlock and sign-out passed", flush=True)
    finally:
        gateway.send_signal(signal.SIGINT)
        gateway.wait(timeout=16)


if __name__ == "__main__":
    if not re.fullmatch(r"emulator-[0-9]+", os.environ.get("ANDROID_SERIAL", "")) or adb("shell", "getprop", "ro.kernel.qemu") != "1":
        raise SystemExit("Use a dedicated test emulator.")
    if os.getenv("LAMP_DISPOSABLE_AVD") != "yes":
        raise SystemExit("This test clears the app on the disposable emulator. Set LAMP_DISPOSABLE_AVD=yes.")
    apk = Path(os.environ.get("LAMP_TEST_APK", ROOT / "android/build/Flask-and-Lamp.apk"))
    with ZipFile(apk) as bundle:
        for source in ("parent/app.js", "parent/learning.js", "parent/providers.js", "parent/app.css",
                       "portal/theme.css", "portal/theme.js", "android/bridge.js"):
            if bundle.read("assets/" + Path(source).name) != (ROOT / source).read_bytes():
                raise SystemExit("Rebuild the APK before testing the current planner.")
    adb("install", "--no-incremental", "-r", apk)
    adb("shell", "pm", "clear", PACKAGE)
    try:
        with ExitStack() as cleanup:
            rehearsal(cleanup, Path(cleanup.enter_context(tempfile.TemporaryDirectory())), scenario=phone_trial)
    finally:
        adb("shell", "pm", "clear", PACKAGE)
