"""Live setup and return in an empty disposable Linux guest. Never run on a family installation.

Prepare rootless Podman and Playwright Chromium in a throwaway VM. Disconnect all
network adapters. From a verified extracted portable kit, run:
  python -B tests/wizard_live.py --disposable-guest
Discard the guest after the run. It deliberately retains fictional data and
interrupts setup. The demo fixture reproduces accounts, not the online book import.
"""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import secrets
import shlex
import shutil
import ssl
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path.cwd()
HOME = Path.home()
LAUNCH = ["/bin/sh", str(ROOT / "Start Flask and Lamp.sh")]
ENTRY = HOME / ".local/share/applications/flask-and-lamp-classroom.desktop"
PRIVATE = HOME / ".local/share/flask-and-lamp"
CA = PRIVATE / "classroom.crt"
LOGINS = PRIVATE / "accounts.json"
COMPOSE = ("podman-compose", "-f", "compose.yaml", "-f", "compose.https.yaml")


def run(*args, data=None):
    return subprocess.run(args, check=True, capture_output=True, text=True, input=data, timeout=210).stdout.strip()


def require_guest():
    if not __debug__ or sys.argv[1:] != ["--disposable-guest"] or os.geteuid() == 0:
        raise SystemExit(__doc__)
    assert run("systemd-detect-virt", "--vm") in {"kvm", "qemu"}
    assert os.listdir("/sys/class/net") == ["lo"]
    assert (ROOT / "portable.json").is_file()
    assert not any(os.path.lexists(path) for path in (PRIVATE, ENTRY))
    assert not any(os.environ.get(key) for key in (
        "CONTAINER_HOST", "CONTAINER_CONNECTION", "DOCKER_HOST", "FLASK_LAMP_ENGINE",
        "COMPOSE_FILE", "COMPOSE_PROJECT_NAME", "XDG_DATA_HOME", "PORTAL_IP"))
    assert run("podman", "--remote=false", "info", "--format", "{{.Host.Security.Rootless}}") == "true"
    for args in (("ps", "-aq"), ("images", "-q"), ("volume", "ls", "-q")):
        assert not run("podman", "--remote=false", *args)


def over_capacity():
    # Request more than the entire guest has, without exhausting RAM or disk.
    print("Check a workload larger than this guest", flush=True)
    mib = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // (1 << 20)
    gib = shutil.disk_usage(HOME).total // (1 << 30)
    denied = subprocess.run([sys.executable, "-B", "classroom/preflight.py",
                             "--memory-mib", str(mib + 1), "--storage-gib", str(gib + 1)],
                            capture_output=True, text=True, timeout=90)
    assert denied.returncode == 1
    assert "Installed memory is below" in denied.stdout and "Available storage is below" in denied.stdout
    assert not os.path.lexists(PRIVATE)


@contextmanager
def launch(browser, shortcut=False):
    command = LAUNCH
    if shortcut:
        line = next(line for line in ENTRY.read_text().splitlines() if line.startswith("Exec="))
        command = shlex.split(line[5:])
        assert command == [*LAUNCH, "--return"]
    process = subprocess.Popen(command, env=dict(os.environ, BROWSER="/bin/true"),
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        process.stdout.readline()
        link = process.stdout.readline().strip()
        target = urlsplit(link)
        assert target.scheme == "http" and target.hostname == "127.0.0.1" and target.port and target.fragment
        base = "http://" + target.netloc
        page = browser.new_page(service_workers="block")
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                   else route.abort())
        if not shortcut:
            page.goto(link)
        with page.expect_response(base + "/check", timeout=120000) as reply:
            if shortcut:
                page.goto(link)
            else:
                page.locator("#check").click()
        yield page, reply.value.json()
        # Let Playwright dispatch the routed close request before blocking on the launcher.
        with page.expect_response(base + "/finish") as closed:
            page.locator("#finish").click()
        assert closed.value.ok and closed.value.json()["stage"] == "done"
        page.get_by_role("heading", name="Setup closed", exact=True).wait_for(state="visible")
        process.wait(timeout=10)
        assert process.returncode == 0
        page.close()
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
        process.stdout.close()


def step(page, selector, action):
    with page.expect_response(page.url.split("#")[0] + action, timeout=300000) as reply:
        page.locator(selector).click()
    assert reply.value.ok
    return reply.value.json()


def result(page, data, stage, classroom=None):
    assert data["stage"] == stage and data["portable"]
    assert data["classroom"] == classroom
    target = "#check" if stage == "paused" else "#" + stage
    page.locator(target).wait_for(state="visible")
    link = page.locator("#open")
    assert link.is_hidden() and link.get_attribute("href") is None
    assert page.locator("#install").is_visible() == (stage == "choose")
    expected = True if stage == "choose" else None
    assert data["gpg"] is expected and data["recovery"] is expected
    if stage != "ready":
        assert data["certificate"] is None and data["fingerprint"] is None
        assert page.locator("#certificate").is_hidden()
        return
    unfinished = classroom == "empty" and data["returning"]
    headings = {"configured": "Welcome back", "demo": "Demo classroom ready",
                "empty": "Finish setting up" if unfinished else "Blank classroom ready"}
    assert page.locator("#heading").inner_text() == headings[classroom]
    assert page.locator("#continue-blank").is_visible() == unfinished
    if unfinished:
        assert page.locator("#trust").is_hidden() and page.locator("#certificate").is_hidden()
        page.locator("#continue-blank").click()
    der = ssl.PEM_cert_to_DER_cert(CA.read_text())
    assert data["fingerprint"] == sha256(der).digest().hex(":").upper()
    assert page.locator("#fingerprint").text_content() == data["fingerprint"]
    assert ssl.PEM_cert_to_DER_cert(data["certificate"]) == der
    assert not page.locator("#trust").is_checked()
    with page.expect_download() as download:
        page.locator("#certificate").click()
    assert ssl.PEM_cert_to_DER_cert(download.value.path().read_text()) == der
    # Exercise the confirmation gate only. No browser or system trust changes.
    page.locator("#trust").check()
    assert link.is_visible() and link.get_attribute("href") == "https://localhost:8080/"
    assert page.locator("#blank-help").is_visible() == (classroom == "empty")
    page.locator("#trust").uncheck()
    assert link.is_hidden() and link.get_attribute("href") is None


def return_check(browser, classroom, *, shortcut=True, stopped=False):
    before = tuple(path.read_bytes() if path.exists() else None for path in (CA, LOGINS, ENTRY))
    with launch(browser, shortcut) as (page, reply):
        result(page, reply, "ready" if classroom else "paused", classroom)
        command = " ".join(("timeout", "180s", *COMPOSE, "start", "--wait"))
        assert (command in page.locator("#report").text_content()) == stopped
    assert before == tuple(path.read_bytes() if path.exists() else None for path in (CA, LOGINS, ENTRY))


def kolibri(code):
    from install import MANAGE
    source = """
from kolibri.core.auth.models import Classroom, DEFERRED, Facility, FacilityUser
from kolibri.core.device.utils import setup_device_and_facility, set_device_settings
from django.utils.timezone import now
""" + code + "\nprint('FIXTURE_OK')\n"
    reply = run(*COMPOSE, "exec", "-T", "kolibri", *MANAGE, "shell", data=source)
    assert "FIXTURE_OK" in reply.splitlines()


def exercise(browser):
    from install import save_accounts
    print("Clean check, blank only and new certificate", flush=True)
    with launch(browser) as (page, check):
        result(page, check, "choose")
        assert page.locator("[value=demo]").is_hidden()
        assert page.locator("#collaboration").is_disabled()
        page.locator("#office summary").click()
        with page.context.expect_page() as opened:
            page.locator("#office-guide a").click()
        guide = opened.value
        guide.locator("h1").wait_for(state="visible")
        assert guide.url == page.url + "docs/office-start.html"
        assert guide.evaluate("window.opener === null")
        guide.close()
        assert page.locator("[value=blank]").is_checked()
        result(page, step(page, "#install", "blank"), "ready", "empty")
        step(page, "#shortcut", "shortcut")
    original = CA.read_bytes()
    print("Empty return via shortcut and existing launcher", flush=True)
    return_check(browser, "empty")
    return_check(browser, "empty", shortcut=False)
    print("Stopped services stay stopped, then manual start", flush=True)
    run(*COMPOSE, "stop")
    return_check(browser, None, stopped=True)
    assert not run("podman", "ps", "-q")
    run("timeout", "180s", *COMPOSE, "start", "--wait")
    print("Missing certificate and unrelated certificate", flush=True)
    CA.rename(PRIVATE / "original.crt")
    return_check(browser, None)
    return_check(browser, None, shortcut=False)
    run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
        "-keyout", os.devnull, "-subj", "/CN=Unrelated test root", "-out", CA)
    return_check(browser, None)
    (PRIVATE / "original.crt").replace(CA)
    print("Interrupted account fixture, then retry on the same page", flush=True)
    passwords = {name: secrets.token_urlsafe(15) for name in ("admin", "parent", "learner")}
    save_accounts(LOGINS, passwords)
    credentials = LOGINS.read_bytes()
    with launch(browser, True) as (page, reply):
        result(page, reply, "paused")
        assert LOGINS.read_bytes() == credentials
        LOGINS.rename(PRIVATE / "fixture.json")
        result(page, step(page, "#check", "check"), "ready", "empty")
    print("Real Kolibri users without an administrator", flush=True)
    kolibri(f"""
setup_device_and_facility(None, "Test", "nonformal", {{}}, dict(language_id="en", device_name="Test",
                          allow_guest_access=False), None, None)
school = Facility.objects.get()
set_device_settings(default_facility=school)
group = Classroom.objects.create(name="Test", parent=school)
def member(name, password):
    return FacilityUser.objects.create_user(name, full_name=name, facility=school,
                                           password=password, gender=DEFERRED, birth_year=DEFERRED)

group.add_coach(member("parent", {passwords['parent']!r}))
group.add_member(member("learner", {passwords['learner']!r}))
""")
    return_check(browser, None)
    print("Established administrator and starter login fixture", flush=True)
    kolibri(f'FacilityUser.objects.create_superuser("admin", {passwords["admin"]!r}, facility=Facility.objects.get())')
    return_check(browser, "configured", shortcut=False)
    (PRIVATE / "fixture.json").rename(LOGINS)
    print("Saved starter file but missing active learner", flush=True)
    kolibri('u = FacilityUser.objects.get(username="learner"); u.date_deleted = now(); u.save()')
    return_check(browser, None)
    kolibri('u = FacilityUser.soft_deleted_objects.get(username="learner"); u.date_deleted = None; u.save()')
    return_check(browser, "demo")
    print("Soft-deleted administrator cannot authorise a return", flush=True)
    kolibri('u = FacilityUser.objects.get(username="admin"); u.date_deleted = now(); u.save()')
    return_check(browser, None)
    kolibri('assert FacilityUser.soft_deleted_objects.filter(username="admin").exists()')
    assert CA.read_bytes() == original and LOGINS.read_bytes() == credentials
    assert len(run("podman", "ps", "-aq").splitlines()) == 2
    print("Verified setup, interruptions, return and account states", flush=True)


def main():
    require_guest()
    over_capacity()
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(ROOT / "classroom"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            exercise(browser)
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Browser errors may contain setup keys, local paths or private reports.
        raise SystemExit("Live setup check stopped at the last step (" + type(error).__name__ + ").") from None
