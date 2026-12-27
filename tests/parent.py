"""Use fictional households and an isolated home directory for the private planner."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import urlopen, Request

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "parent"))
from plans import preview, validate, windows
from trial import target
from unittest.mock import patch

cli = [sys.executable, str(ROOT / "parent/dashboard.py"), "--port", "0"]
mac = "02:00:00:00:00:01"
lease = f"0 {mac} 192.168.4.38 Desk client-id\n"


def start(fake_router=False):
    command = cli
    if fake_router:
        # Substitute only the SSH transport in the isolated server process.
        command = [sys.executable, "-c", """
import sys
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch
sys.path.insert(0, str(Path(sys.argv.pop(1)).parent))
import dashboard

def ssh(args, **kwargs):
    assert args[-2:] == ['root@192.168.4.1', '/bin/cat /tmp/dhcp.leases']
    assert 'StrictHostKeyChecking=yes' in args and 'IdentityAgent=none' in args
    assert kwargs['timeout'] <= 10 and not kwargs.get('shell')
    data = (dashboard.DATA / 'fixture').read_bytes()
    if data == b'error':
        return CompletedProcess(args, 255, b'', b'Permission denied. private diagnostic')
    if data == b'timeout':
        raise TimeoutExpired(args, 8)
    return CompletedProcess(args, 0, data, b'')

with patch('router.subprocess.run', ssh):
    dashboard.main()
""", *cli[1:]]
    server = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    server.stdout.readline()
    link = server.stdout.readline().strip()
    assert link.startswith("http://127.0.0.1:")
    return server, link


def rejected(base, status, **headers):
    try:
        urlopen(Request(base + "/open", data=b"{}",
                        headers={"Content-Type": "application/json", "Origin": base, **headers}), timeout=5)
    except HTTPError as error:
        assert error.code == status, error.code
    else:
        raise AssertionError("Unexpected access")


def plan_checks():
    p = dict(name="Learner", devices=[dict(mac=mac, name="Tablet")], pauses=[
        dict(days="weekdays", start="20:00", end="07:00")], lists=["Games", "Exceptions"])
    plan = validate(dict(people=[p], lists=[
        dict(name="Games", kind="block", sites=["games.example", "GAMES.example."]),
        dict(name="Exceptions", kind="allow", sites=["read.games.example"])]))

    for due, task, stage in [("2027-02-29", "Read", "Planned"), ("2027-01-01", "", "Complete"),
                                ("2027-01-01", "Read", "Unknown")]:
        try:
            validate(dict(people=[dict(p, goals=[dict(task=task, target=due, stage=stage)])],
                          lists=plan["lists"]))
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid milestone accepted")
    with patch("trial.fetch_leases", return_value={"devices": {mac: {"ip": "192.168.4.38"}}}):
        with patch.dict(os.environ, SSH_CONNECTION="192.168.4.38 5555 192.168.4.30 22"):
            try:
                target(None, plan, mac)
            except ValueError as error:
                assert "parent session" in str(error)
            else:
                raise AssertionError("Offered to pause the management computer")
        try:
            target(None, plan, "02:00:00:00:00:02")
        except ValueError as error:
            assert "assigned device" in str(error)
        else:
            raise AssertionError("Unassigned device accepted")

    def test(day, at, host="games.example"):
        return preview(plan, 0, day, at, host)["result"]

    assert "paused" in test("Fri", "20:00")
    assert "paused" in test("Sat", "06:59", "read.games.example")
    assert "Blocked" in test("Sat", "07:00", "more.games.example")
    assert "Allowed" in test("Mon", "06:59", "read.games.example")
    assert "No matching" in test("Sun", "21:00", "moregames.example")
    assert "Blocked" in test("Mon", "19:59")
    assert len(list(windows(dict(days="daily", start="16:00", end="00:00")))) == 1
    for bad in ["01:00:00:00:00:01", "00:00:00:00:00:00", mac + "'"]:
        try:
            validate(dict(people=[dict(p, devices=[dict(name="Test", mac=bad)])], lists=plan["lists"]))
        except ValueError:
            continue
        raise AssertionError("Invalid device accepted")


def check(browser, directory):
    raw = lease + f"1 02:00:00:00:00:03 192.168.4.11 Expired *\n" + (
        "0 02:00:00:00:00:04 192.168.4.1 Router *\n"
        "0 02:00:00:00:00:05 192.168.4.2 <script> *\n")
    subprocess.run(cli + ["--leases", "--exclude", "192.168.4.1"], input=raw, check=True, text=True)
    private = Path(directory) / ".local/share/flask-and-lamp/parent"
    snapshot = private / "leases.json"
    assert snapshot.stat().st_mode & 0o777 == 0o600
    assert not any(value in snapshot.read_text() for value in ["client-id", "script", "Expired", "Router"])
    server, link = start(fake_router=True)
    errors = []
    page = browser.new_page()
    page.set_default_timeout(4000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    base, secret = link.split("/#")
    try:
        rejected(base, 401)
        rejected(base, 403, Origin="https://example.org", Authorization="Bearer " + secret)
        rejected(base, 403, Host="example.org", Authorization="Bearer " + secret)
        page.goto(base)
        expect(page.locator("#workspace")).to_be_hidden()
        page.goto("about:blank")
        page.goto(link)
        expect(page.locator("#count")).to_contain_text("2 recent leases")
        assert page.url == base + "/"
        rejected(base, 401, Authorization="Bearer " + secret)
        page.keyboard.press("Tab")
        expect(page.locator("#logout")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator("#person")).to_be_focused()
        page.fill("#person", "Sam")
        page.keyboard.press("Enter")
        expect(page.locator("#heading")).to_have_text("Sam")
        page.click("#assign summary")
        page.select_option("#lease", mac)
        expect(page.locator("#device")).to_have_value("Desk")
        original = snapshot.read_bytes()
        page.click("#refresh")
        expect(page.locator("#refresh-status")).to_contain_text("Set up")
        assert snapshot.read_bytes() == original
        router = private / "router"
        router.mkdir(mode=0o700)
        for filename in ("leases_ed25519", "known_hosts"):
            (router / filename).touch(mode=0o600)
        (router / "config.json").write_text(json.dumps({"host": "192.168.4.1", "exclude": ["192.168.4.30"]}))
        fixture = private / "fixture"
        fixture.write_text(raw + "0 02:00:00:00:00:09 192.168.4.18 NewTablet xyz\n"
                           "0 02:00:00:00:00:30 192.168.4.30 Server xyz\n")
        page.fill("#device", "Reading desk")
        page.click("#refresh")
        expect(page.locator("#refresh-status")).to_contain_text("1 new suggestion")
        expect(page.locator("#lease option").nth(1)).to_contain_text("New · NewTablet")
        expect(page.locator("#lease")).to_have_value(mac)
        expect(page.locator("#device")).to_have_value("Reading desk")
        assert "NewTablet" in snapshot.read_text()
        assert not any(word in snapshot.read_text() for word in ("Server", "Router", "xyz", "Expired"))
        latest = snapshot.read_bytes()
        for content, message in [("error", "denied access"), ("timeout", "too long"), ("malformed", "No usable")]:
            fixture.write_text(content)
            page.click("#refresh")
            expect(page.locator("#refresh-status")).to_contain_text(message)
            assert "private diagnostic" not in page.content()
            assert snapshot.read_bytes() == latest
            expect(page.locator("#device")).to_have_value("Reading desk")
        page.press("#add-device button", "Enter")
        expect(page.locator("#devices")).to_contain_text(mac)
        expect(page.locator("#assign summary")).to_be_focused()
        feed = private / "hagezi"
        feed.mkdir(mode=0o700)
        conf = feed / "unbound.conf"
        conf.write_text('# HaGeZi NSFW 2026.1227.0800.28 315077 192.168.4.30\n'
                        '    local-zone: "demo-example.com." always_nxdomain\n')
        conf.chmod(0o600)
        option = page.get_by_role("checkbox", name="Block adult sites with HaGeZi NSFW")
        expect(option).not_to_be_checked()
        page.fill("#site", "sub.demo-example.com")
        option.press("Space")
        expect(option).to_be_enabled()
        expect(page.locator("#verdict")).to_contain_text("Blocked by HaGeZi NSFW")
        expect(page.locator("#sites-choices")).to_contain_text("Filter sites for Reading desk")
        assert json.loads((private / "plan.json").read_text())["people"][0]["hagezi"] is True
        option.uncheck()
        expect(option).to_be_enabled()
        expect(page.locator("#verdict")).to_contain_text("No matching list")
        page.set_viewport_size({"width": 320, "height": 680})
        social = page.locator("#social")
        expect(social).not_to_be_checked()
        social.press("Space")
        expect(page.locator("#verdict")).to_contain_text("Set up")
        folder = private / "hagezi-social"
        folder.mkdir(mode=0o700)
        cache = folder / "unbound.conf"
        cache.write_text('# HaGeZi SOCIAL 2026.1227.0800.28 8200 192.168.4.30\n'
                         '    local-zone: "social.example." always_nxdomain\n')
        cache.chmod(0o600)
        page.fill("#site", "www.social.example")
        page.press("#site", "Enter")
        expect(page.locator("#verdict")).to_contain_text("Blocked by HaGeZi Social")
        page.click("#scopes summary")
        scope = page.locator("#scope-options select").nth(1)
        page.once("dialog", lambda d: d.accept() if "Reading desk" in d.message else d.dismiss())
        scope.select_option("all")
        expect(social).to_be_disabled()
        expect(page.locator("#effective")).to_contain_text("Inherited · HaGeZi Social")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.once("dialog", lambda d: d.accept())
        scope.select_option("selected")
        expect(social).to_be_enabled()
        expect(social).to_be_checked()
        social.uncheck()
        expect(page.locator("#verdict")).to_contain_text("No matching list")
        page.set_viewport_size({"width": 1280, "height": 720})
        page.fill("#site", "games.example")
        before = (private / "plan.json").read_bytes()
        fixture.write_text(lease.replace("4.38", "4.29"))
        page.click("#refresh")
        expect(page.locator("#devices")).to_contain_text("192.168.4.29")
        expect(page.locator("#devices")).to_contain_text("Reading desk")
        assert (private / "plan.json").read_bytes() == before
        assert not page.locator(f'#lease option[value="{mac}"]').count()
        page.click("#assign summary")
        page.click("#add-pause button")
        expect(page.locator("#pauses")).to_contain_text("ends next day")
        page.click("#new-list")
        page.fill("#title", "Games")
        page.fill("#domains", "https://bad.example/test")
        page.click("#edit-list .primary")
        expect(page.locator("#problem")).to_contain_text("domain")
        page.fill("#domains", "GAMES.example")
        page.set_input_files("#file", dict(name="list.txt", mimeType="text/plain",
                                           buffer=b"# Games\nother.example\ngames.example\n"))
        expect(page.locator("#domains")).to_have_value(re.compile(r"other\.example"))
        page.click("#edit-list .primary")
        expect(page.locator("#choices")).to_contain_text("Games")
        page.locator("#choices input").check()
        expect(page.locator("#verdict")).to_contain_text("Blocked by Games")
        page.click("#exports summary")
        for kind, text in [("block", "Blocked domains"), ("router", "OpenWrt draft")]:
            with page.expect_download() as event:
                page.get_by_text("Download " + text).click()
            contents = event.value.path().read_text()
            if kind == "block":
                assert contents == "games.example\nother.example\n"
            else:
                assert contents.count("enabled '0'") == 2
                assert contents.count(mac) == 2 and "Sam" not in contents
                assert "Tue Wed Thu Fri Sat" in contents and "06:59:59" in contents
        page.select_option("#day", "Sat")
        page.fill("#at", "06:30")
        page.click("#test button")
        expect(page.locator("#verdict")).to_contain_text("paused")
        page.click("#assign summary")
        for width in [320, 375, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 920})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        page.set_viewport_size({"width": 320, "height": 720})
        page.press("#library button", "Enter")
        expect(page.locator("#title")).to_be_focused()
        page.fill("#title", "Recreation")
        page.press("#edit-list .primary", "Enter")
        expect(page.locator("#library button")).to_be_focused()
        expect(page.locator("#choices input")).to_be_checked()
        expect(page.locator("#choices")).to_contain_text("Recreation")
        page.press("#coverage summary", "Enter")
        page.select_option("#path-type", "home")
        page.select_option("#ip-type", "dual")
        page.select_option("#resolver-type", "other")
        expect(page.locator("#coverage-result")).to_contain_text("IPv6 can continue")
        expect(page.locator("#coverage-result")).to_contain_text("Other DNS services")
        page.select_option("#ip-type", "v6")
        expect(page.locator("#coverage-result")).to_contain_text("Coverage unconfirmed")
        page.select_option("#ip-type", "v4")
        page.select_option("#resolver-type", "router")
        expect(page.locator("#coverage-result")).to_contain_text("Cached answers")
        page.select_option("#path-type", "other")
        expect(page.locator("#coverage-result")).to_contain_text("Coverage unconfirmed")
        page.press("#learning summary", "Enter")
        page.fill("#task", "Sketch two seedlings")
        page.fill("#target", "2027-02-28")
        page.press("#add-goal button", "Enter")
        expect(page.locator("#progress-note")).to_contain_text("Next review on 2027-02-28")
        page.fill("#goal-task-0", "Sketch three seedlings")
        page.select_option("#goal-stage-0", "Complete")
        page.press("#milestones button:first-of-type", "Enter")
        expect(page.locator("#progress-note")).to_contain_text("1 of 1 complete")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # Exercise enlarged text as well as a narrow viewport.
        page.set_viewport_size({"width": 640, "height": 900})
        page.evaluate("document.documentElement.style.fontSize = '200%'")
        assert page.evaluate("getComputedStyle(document.documentElement).fontSize === '32px'")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("document.documentElement.style.fontSize = ''")
        page.set_viewport_size({"width": 320, "height": 720})
        with page.expect_download() as event:
            page.click("#progress-export")
        report = event.value.path().read_text()
        assert "Sam" in report and "Complete · Sketch three seedlings" in report
        assert mac not in report and "Recreation" not in report
        page.press("#term-plan summary", "Enter")
        page.fill("#first-review", "2028-02-25")
        expect(page.locator("#term-preview li")).to_have_count(10)
        expect(page.locator("#term-preview li").last).to_contain_text("2028-04-28")
        page.press("#add-term button", "Enter")
        expect(page.locator("#progress-note")).to_contain_text("1 of 11 complete")
        expect(page.locator("#goal-stage-0")).to_have_value("Complete")
        expect(page.locator("#goal-target-1")).to_have_value("2028-02-25")
        expect(page.locator("#goal-target-10")).to_have_value("2028-04-28")
        expect(page.locator("#term-plan summary")).to_be_focused()
        page.press("#term-plan summary", "Enter")
        page.fill("#first-review", "2028-04-01")
        expect(page.locator("#add-term button")).to_be_disabled()
        expect(page.locator("#term-status")).to_contain_text("already")
        page.fill("#task", "Private draft")
        page.fill("#person", "Adult")
        page.click("#add-person button")
        expect(page.locator("#heading")).to_have_text("Adult")
        expect(page.locator("#task")).to_have_value("")
        expect(page.locator("#first-review")).to_have_value("")
        expect(page.locator("#term-preview li")).to_have_count(0)
        expect(page.locator("#path-type")).to_have_value("")
        expect(page.locator("#milestones input")).to_have_count(0)
        expect(page.locator("#progress-export")).to_be_disabled()
        expect(page.locator("#verdict")).to_contain_text("No matching")
        if not page.locator("#assign").evaluate("e=>e.open"):
            page.click("#assign summary")
        assert not page.locator(f'#lease option[value="{mac}"]').count()
        page.fill("#mac", mac)
        page.fill("#device", "Other")
        page.click("#add-device button")
        expect(page.locator("#message")).to_contain_text("already")
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("#forget")
        expect(page.locator("#forget")).to_be_hidden()
        assert not snapshot.exists()
        page.press("#logout", "Enter")
        expect(page.get_by_role("heading", name="Planner locked")).to_be_focused()
        assert mac not in page.content() and "seedlings" not in page.content()
        server.wait(timeout=5)
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()
    assert (private / "plan.json").stat().st_mode & 0o777 == 0o600
    snapshot.write_text(json.dumps(dict(taken=int(time.time()) - 86500, devices={})))
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#devices")).to_contain_text("No current lease")
        assert not snapshot.exists()
        expect(page.locator("#verdict")).to_contain_text("Blocked by Recreation")
        expect(page.locator("#goal-task-0")).to_have_value("Sketch three seedlings")
        expect(page.locator("#goal-stage-0")).to_have_value("Complete")
        expect(page.locator("#goal-task-10")).to_have_value(
            "Willow Bend · Week 10 · Present evidence, respond to questions and revise a design.")
        # Hold a fictional save response until after the owner signs out.
        pending = []
        page.route("**/save", lambda route: pending.append(route))
        page.fill("#person", "Late profile")
        with page.expect_request("**/save"):
            page.press("#person", "Enter")
        page.press("#logout", "Enter")
        expect(page.get_by_role("heading", name="Planner locked")).to_be_focused()
        pending[0].fulfill(status=200, json=pending[0].request.post_data_json)
        # Poll from the test process. The planner forbids eval inside the page.
        deadline = time.monotonic() + 5
        while page.evaluate("busy") and time.monotonic() < deadline:
            page.wait_for_timeout(10)
        assert not page.evaluate("busy")
        assert page.evaluate("plan === null && leases === null && pairings === null")
        assert mac not in page.content() and "seedlings" not in page.content()
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    plan_checks()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as directory:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        os.environ["HOME"] = directory
        check(browser, directory)
        browser.close()
    print("Private planner checks passed")
