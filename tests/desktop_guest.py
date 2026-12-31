"""Run inside a disposable guest under Xvfb with the actual installed desktop package."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import zipfile

APP = Path("/usr/lib/flask-and-lamp-rc102")


def graphical_install():
    """Drive the installed GTK action inside its own isolated interpreter."""
    launcher = r"""
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
import bootstrap
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

def fields(widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from fields(child)

def press():
    widgets = [z for w in Gtk.Window.list_toplevels() for z in fields(w)]
    label = "Fedora Linux 45" if Path("/etc/fedora-release").exists() else "Ubuntu Desktop 24.04"
    if not any(isinstance(z, Gtk.Label) and label in z.get_text() for z in widgets):
        return True
    button = next(z for z in widgets if isinstance(z, Gtk.Button) and z.get_label() == "_Install and open")
    button.clicked()
    return False

GLib.timeout_add(300, press)
bootstrap.main()
"""
    trial = subprocess.Popen(["/usr/bin/python3", "-I", "-B", "-c", launcher, str(APP)])
    try:
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            assert trial.poll() is None
            if b"classroom/desktop.py" in Path(f"/proc/{trial.pid}/cmdline").read_bytes().split(b"\0"):
                time.sleep(2)
                assert trial.poll() is None
                print("STEP graphical Install and open handed over to the desktop")
                return
            time.sleep(0.5)
        raise AssertionError("No desktop handover")
    finally:
        if trial.poll() is None:
            trial.terminate()
        trial.wait(timeout=10)


def check_resources(family, returning):
    """Exercise a supplied disposable bundle with separately provisioned approvals."""
    import desktop_resources as ui
    from desktop_resources import Gtk

    plan = family.record_path().parent / "parent/plan.json"
    previous = json.loads(plan.read_text())
    if not returning:
        assert not previous.get("providers")
        w = ui.Window()

        def click(button):
            assert button.is_sensitive()
            button.clicked()
            end = time.monotonic() + 30
            while w.busy:
                assert time.monotonic() < end
                while Gtk.events_pending():
                    Gtk.main_iteration()
                time.sleep(0.02)

        w.mode.set_active(1)
        w.source.path.set_text("/var/tmp/Resources")
        click(w.check)
        assert w.choices and not w.selected(), w.status.get_text()
        click(w.choices[0][2])
        assert not w.confirm.is_sensitive()
        click(w.agree)
        click(w.confirm)
        assert "Saved" in w.status.get_text(), w.status.get_text()
        before = plan.read_bytes()
        click(w.check)
        assert not w.choices and plan.read_bytes() == before
        w.destroy()
    data = json.loads(plan.read_text())
    assert [unit["id"] for unit in data.pop("providers")] == ["paper-bridges"]
    previous.pop("providers", None)
    assert data == previous and not plan.stat().st_mode & 0o077
    print("STEP verified optional resource in private family planner, reboot", returning)


def test(revision, returning, resources=False):
    import bootstrap
    from playwright.sync_api import sync_playwright, expect

    home = Path.home()
    receipt = home / ".review-fixture"
    config = json.loads((APP / "release.json").read_text())
    assert config["revision"] == revision
    assert Path("/usr/share/applications/flask-and-lamp-rc102.desktop").is_file()
    if returning:
        assert receipt.read_text() == revision
        assert os.listdir("/sys/class/net") == ["lo"]
    else:
        assert not receipt.exists()
        assert not list((home / ".local/share").glob("flask-and-lamp*"))
        assert not bootstrap.BASE.exists()
        assert not subprocess.check_output(["podman", "ps", "-aq"])
        assert not subprocess.check_output(["podman", "images", "-q"])
        assert not subprocess.check_output(["podman", "volume", "ls", "-q"])
    print("STEP installer", revision[:8], "upstream", config["upstream"], "reboot", returning)
    bootstrap.preflight(config)
    if not returning:
        graphical_install()
    root = bootstrap.install(config, print, threading.Event())
    os.chdir(root)
    # The real launcher execs a separate process after installing.
    sys.modules.pop("portable", None)
    sys.path.insert(0, str(root / "classroom"))
    import desktop
    import desktop_family as family
    import live_demo as demo
    from present import planner, profile
    assert family.portable.ROOT == root
    sys.path.append(str(root / "tests"))
    from pilot import browser_test
    office = desktop.desktop_office
    for extension in ("docx", "xlsx", "pptx"):
        saved_blank = home / office.FOLDER / office.save_blank(extension)
        assert zipfile.is_zipfile(saved_blank) and saved_blank.stat().st_mode & 0o077 == 0
    rule = desktop.desktop_devices.practice("books.games.example", False, False)
    assert "Tablet · Blocked" in rule and "Sibling · No matching list" in rule and "Guest · No matching list" in rule
    print("STEP installed Office blanks and fictional tablet, sibling and guest rules")
    assert family.start(existing=returning) == "empty"
    family.stop()
    assert family.start(existing=True) == "empty"
    family.stop()
    print("STEP blank setup, stop and immediate open")
    if resources:
        check_resources(family, returning)
    folder = desktop.EXAMPLE
    demo.start(folder=folder)
    ca = folder / "classroom.crt"
    saved = home / "example-issuer.crt"
    if returning:
        assert saved.read_bytes() == ca.read_bytes()
    else:
        saved.write_bytes(ca.read_bytes())
    with profile(folder) as command:
        screenshot = home / "example.png"
        subprocess.run([*command, "--headless", "--screenshot", str(screenshot), demo.BASE + "/"],
                       timeout=60, capture_output=True, check=True)
        assert screenshot.stat().st_size > 10000
    with sync_playwright() as pw, planner(folder) as link:
        browser = pw.chromium.launch()
        page = browser.new_page()
        with page.expect_response(lambda r: r.url.endswith("/open") and r.status == 200):
            page.goto(link)
        expect(page.locator("#heading")).to_have_text("Alex")
        page.press("#learning > summary", "Enter")
        task = "Check the saved example"
        if not returning:
            page.fill("#task", task)
            page.fill("#target", date.today().isoformat())
            with page.expect_response(lambda r: r.url.endswith("/save") and r.status == 200):
                page.press("#add-goal button", "Enter")
        expect(page.locator("#learning")).to_contain_text(task)
        with desktop.browser.session() as ui:
            tools = browser.new_page(offline=True)
            tools.goto(desktop.browser.learning_pages(ui, family.verified_kit()))
            expect(tools.locator("h1")).to_have_text("Learning tools")
            tools.locator('a[href="evidence-review.html"]').press("Enter")
            expect(tools.locator("h1").first).to_be_visible()
            tools.close()
            print("STEP installed learning tools to evidence organiser offline")
        browser.close()
    # Use a dedicated Chromium trust database only in this disposable test account.
    trust = home / "chromium-fixture"
    if not returning:
        for db in (trust / ".pki/nssdb", trust / ".local/share/pki/nssdb"):
            db.mkdir(mode=0o700, parents=True)
            cmd = ["certutil", "-d", "sql:" + str(db)]
            subprocess.run([*cmd, "-N", "--empty-password"], check=True)
            subprocess.run([*cmd, "-A", "-n", "Guest", "-t", "C,,", "-i", ca], check=True)
    env = dict(os.environ, HOME=str(trust), XDG_DATA_HOME=str(trust / ".local/share"),
               XDG_CONFIG_HOME=str(trust / ".config"))
    for coach in (False, True):
        browser_test(demo.accounts(folder), coach, base=demo.BASE, env=env,
                     score=50, revisit=returning, books=False)
    demo.stop(folder)
    print("STEP example, planner, learner and coach 50 percent")
    if not returning:
        receipt.write_text(revision)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--disposable-guest", action="store_true", required=True)
    cli.add_argument("--revision", required=True)
    cli.add_argument("--reboot", action="store_true")
    cli.add_argument("--resources", action="store_true",
                     help="Check the signed paper-bridges test bundle on both boots.")
    args = cli.parse_args()
    if (not __debug__ or not os.getuid() or not Path("/run/lamp-disposable-guest").is_file()
            or subprocess.run(["systemd-detect-virt", "--vm"], capture_output=True).returncode):
        raise SystemExit("Only run on a fresh disposable virtual machine.")
    sys.path.insert(0, str(APP))
    test(args.revision, args.reboot, args.resources)
