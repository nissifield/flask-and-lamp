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

from held_route import expect_held_route
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "parent"))
from plans import preview, validate, validate_records, windows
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


EXPIRED = "https://expired.invalid/reference?part=1#example"
PRIVATE = ("expired.invalid", "Private reference", "Private explanation", "Checked the private draft",
           "Used for ideas or editing", "AI generated part or all of the work")


def no_declaration(text):
    assert all(value not in text for value in PRIVATE)


def plan_checks():
    p = dict(name="Learner", devices=[dict(mac=mac, name="Tablet")], pauses=[
        dict(days="weekdays", start="20:00", end="07:00")], lists=["Games", "Exceptions"])
    plan = validate(dict(people=[p], lists=[
        dict(name="Games", kind="block", sites=["games.example", "GAMES.example."]),
        dict(name="Exceptions", kind="allow", sites=["read.games.example"])]))

    goals = [dict(task="Read", target="2028-02-29", stage="Planned") for _ in range(46)]
    validate(dict(people=[dict(p, goals=goals)], lists=plan["lists"]))
    try:
        validate(dict(people=[dict(p, goals=goals + goals[:1])], lists=plan["lists"]))
    except ValueError as error:
        assert "46 milestones" in str(error)
    else:
        raise AssertionError("Too many milestones accepted")

    for due, task, stage in [("2027-02-29", "Read", "Planned"), ("2027-01-01", "", "Complete"),
                                ("2027-01-01", "Read", "Unknown")]:
        try:
            validate(dict(people=[dict(p, goals=[dict(task=task, target=due, stage=stage)])],
                          lists=plan["lists"]))
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid milestone accepted")
    entry = dict(ref="Quiz A", date="2028-02-29", kind="Paper", status="Reviewed", score=0,
                 feedback="", note="", next="", role="Learner", followup="2028-03-01")
    validate_records([entry])
    link = dict(label="Private reference", url=EXPIRED)
    statement = dict(use="Unsure", contribution="", description="Private explanation", links=[link])
    for use in ("", "No AI used", "Used for ideas or editing", "AI generated part or all of the work", "Unsure"):
        validate_records([dict(entry, declaration=dict(statement, use=use))])
    invalid = [None, {}, dict(statement, use="assessed"), dict(statement, score=100),
               dict(statement, contribution="x" * 401), dict(statement, description="two\nlines"),
               dict(statement, links=[link] * 4), dict(statement, links=[dict(link, label=" ")]),
               dict(statement, links=[dict(link, label="x" * 81)])]
    for url in ("javascript:void(0)", "data:text/plain,abc", "http://expired.invalid", "file:///tmp",
                "https://user:password@expired.invalid/leaf", "https://@expired.invalid",
                "https://expired.invalid/path with spaces", "https://expired.invalid:99999/",
                "https:///no-host", "https://bad%20host.invalid/", EXPIRED + "x" * 513):
        invalid.append(dict(statement, links=[dict(link, url=url)]))
    for declaration in invalid:
        try:
            validate_records([dict(entry, declaration=declaration)])
        except ValueError as error:
            assert "expired.invalid" not in str(error)
        else:
            raise AssertionError("Accepted unsafe declaration")
    p["goals"] = [dict(task="Read", target="2028-02-29", stage="Planned",
                       records=[dict(entry, declaration=statement)])]
    files = preview(plan, 0, "Tue", "21:00", "games.example")["exports"]
    assert set(files) == {"router", "block", "allow"}
    no_declaration(json.dumps(files))
    del p["goals"]
    for bad in [dict(score=False), dict(score=101), dict(score=-1), dict(score="0"),
                dict(kind="Reviewer comment"), dict(status="Assigned"), dict(status="Unreturned"),
                dict(note="hidden\nline"), dict(feedback="x"*241), dict(next="x"*121),
                dict(ref="  "), dict(date="2027-02-29"), dict(followup="2028-02-28"), dict(extra="x")]:
        try:
            validate_records([{**entry, **bad}])
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid record accepted {bad}")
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


def check_sheet_privacy(page):
    # Add throwaway sheets to this tab only, with a private declaration still open.
    page.evaluate("""pack => {
        plan.providers = [pack];
        plan.week = {start:'2027-02-22', days:[0], review:0, tasks:[]};
        providerLibrary.render();
        learningWeek.render();
        el('provider-library').open = true;
        el('week-panel').open = true;
        window.print = () => { window.printText = document.body.innerText; };
    }""", json.loads((ROOT / "portal/sample-provider.json").read_text()))
    saved = page.locator("#provider-saved")
    saved.locator(":scope > details > summary").click()
    saved.locator("summary", has_text="Which bridge").click()
    for button, printable, expected in [
        (page.locator("#teach-save"), page.locator("#teach-print"), "2027-02-22"),
        (saved.get_by_text("Save learner sheet").first, saved.get_by_text("Print learner sheet").first,
         "Which bridge holds more?"),
    ]:
        with page.expect_download() as event:
            button.click()
        sheet = event.value.path().read_text()
        assert expected in sheet
        no_declaration(sheet)
        printable.click()
        printed = page.evaluate("window.printText")
        assert expected in printed
        no_declaration(printed)
    page.evaluate("""() => {
        delete plan.providers;
        delete plan.week;
        el('provider-library').open = el('week-panel').open = false;
        providerLibrary.render();
        learningWeek.render();
    }""")


def review_work(page):
    # A manual review and its export must stay on the private planner.
    origin = page.evaluate('location.origin')
    requests = []

    def record(request):
        requests.append(request.url)

    page.on('request', record)
    page.press("#portfolio summary", "Enter")
    page.fill("#work-ref", "Seed quiz A")
    page.fill("#work-date", "2027-02-23")
    page.fill("#work-score", "0")
    page.fill("#work-note", "Private folder seven https://reference.invalid/private")
    page.press("#declaration summary", "Enter")
    expect(page.locator("#declaration-use")).to_have_value("")
    page.select_option("#declaration-use", "Used for ideas or editing")
    page.fill("#declaration-contribution", "Checked the private draft")
    page.fill("#declaration-description", "Private explanation")
    fields = page.locator("#declaration-links input")
    fields.nth(0).fill("Private reference")
    fields.nth(1).fill("javascript:void(0)")
    page.press("#work-save", "Enter")
    expect(page.locator("#message")).to_contain_text("HTTPS reference")
    expect(page.locator("#work-list article")).to_have_count(0)
    expect(page.locator("#work-score")).to_have_value("0")
    fields.nth(1).fill(EXPIRED)
    fields.nth(2).fill("Second source")
    fields.nth(3).fill("https://second.invalid/notes")
    page.fill("#work-feedback", "Explain leaf shape")
    page.fill("#work-next", "Draw a leaf")
    page.fill("#work-followup", "2027-02-27")
    page.select_option("#work-role", "Learner")
    page.press("#work-save", "Enter")
    expect(page.locator("#work-message")).to_have_text("Saved Seed quiz A")
    expect(page.locator("#work-list")).to_contain_text("Attempted · 0%")
    expect(page.locator("#work-list a")).to_have_count(0)
    page.click("#work-list .private-declaration summary")
    expect(page.locator("#work-list")).to_contain_text(EXPIRED)
    expect(page.locator("#work-list")).to_contain_text("Second source")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_sheet_privacy(page)
    page.emulate_media(media="print")
    expect(page.locator("#declaration")).to_be_hidden()
    expect(page.locator("#work-list .private-note")).to_be_hidden()
    expect(page.locator("#work-list .private-declaration")).to_be_hidden()
    page.emulate_media(media="screen")
    page.fill("#work-ref", "seed QUIZ a")
    page.select_option("#work-kind", "Kolibri")
    page.click("#work-save")
    expect(page.locator("#message")).to_contain_text("Already recorded")
    expect(page.locator("#work-list article")).to_have_count(1)
    page.fill("#work-ref", "Leaf ID B")
    page.fill("#work-date", "2027-02-25")
    page.select_option("#work-kind", "Paper")
    page.select_option("#work-status", "Unreturned")
    expect(page.locator("#work-score")).to_be_disabled()
    page.press("#work-save", "Enter")
    expect(page.locator("#work-list article")).to_have_count(2)
    pending = page.locator("#work-list article").first
    expect(pending).to_contain_text("Unreturned")
    expect(pending).not_to_contain_text("%")

    page.select_option("#work-milestone", "0")
    expect(page.locator("#work-list article")).to_have_count(2)
    page.select_option("#work-filter", "Attempted")
    page.get_by_role("button", name="Edit record").click()
    expect(page.locator("#work-score")).to_have_value("0")
    expect(fields.nth(1)).to_have_value(EXPIRED)
    page.select_option("#declaration-use", "AI generated part or all of the work")
    fields.nth(2).fill("")
    fields.nth(3).fill("")
    expect(page.locator("#work-score")).to_have_value("0")
    page.select_option("#work-status", "Needs revision")
    page.press("#work-save", "Enter")
    expect(page.locator("#work-list")).to_contain_text("Needs revision · 0%")
    expect(page.locator("#work-list")).not_to_contain_text("Second source")
    expect(page.locator("#work-list")).to_contain_text("AI generated part or all")
    page.fill("#work-through", "2027-02-24")
    expect(page.locator("#work-list article")).to_have_count(1)
    page.select_option("#work-recipient", "Educator handover")
    expect(page.locator("#work-print")).to_be_disabled()
    page.select_option("#work-phase", "Ready for review")
    page.fill("#handover-role", "School coordinator")
    page.fill("#handover-goals", "Write a clear comparison")
    page.fill("#handover-responsibility", "Reviewer checks the conclusion")
    page.fill("#handover-return", "2027-03-01")
    page.fill("#handover-questions", "Which example needs detail?")
    page.check("#work-list input")
    shared = page.locator("#work-preview")
    expect(shared).not_to_contain_text("Explain leaf shape")
    expect(shared).not_to_contain_text("2027-02-27")
    expect(page.locator("#work-sharing")).not_to_contain_text("Private folder")
    page.check("#share-0-0-feedback")
    expect(shared).to_contain_text("Explain leaf shape")
    expect(shared).not_to_contain_text("Draw a leaf")
    page.check("#share-0-0-followup")
    preview = shared.text_content()
    for included in ("Educator handover · Ready for review", "Explain leaf shape",
                     "Learner · 2027-02-27 · Draw a leaf", "Review period · 2027-02-23 to 2027-02-24",
                     "School coordinator", "Write a clear comparison", "Reviewer checks the conclusion",
                     "Return by · 2027-03-01", "Which example needs detail?", "Reviewer comments"):
        assert included in preview
    for excluded in ("Sam", "Seed quiz A", "Private folder", "Leaf ID B", "0%", "seedlings", mac):
        assert excluded not in preview
    with page.expect_download() as event:
        page.click("#work-export")
    assert event.value.suggested_filename == "family-portfolio.txt"
    assert event.value.path().read_text().strip() == preview
    no_declaration(preview)
    page.click("#work-print")
    assert page.evaluate("window.printText").strip() == preview
    assert not page.locator("#handover-print").count()
    assert not page.evaluate("document.body.classList.contains('print-handover')")
    with page.expect_download() as report:
        page.click("#progress-export")
    assert "School coordinator" not in report.value.path().read_text()
    no_declaration(report.value.path().read_text())
    page.check("#work-marks")
    page.check("#work-tasks")
    expect(page.locator("#work-preview")).to_contain_text("Seed quiz A")
    expect(page.locator("#work-preview")).to_contain_text("0%")
    expect(page.locator("#work-preview")).not_to_contain_text("Private folder")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    no_declaration(page.locator("#work-preview").text_content())
    # Inspect each mobile save payload as well as the browser downloads above.
    page.evaluate("""() => {
        window.LampNative = {save: (name, text) => { window.savedCopy = {name, text}; }};
    }""")
    for recipient in ("Family portfolio", "Learner feedback", "Educator handover"):
        page.select_option("#work-recipient", recipient)
        page.click("#work-export")
        copy = page.evaluate("window.savedCopy")
        assert copy and copy["name"] == "family-portfolio.txt", recipient
        assert copy["text"].startswith(recipient + " · Draft")
        no_declaration(copy["text"])
        expect(page.locator("#work-sharing input:checked")).to_have_count(0)
        for excluded in ("School coordinator", "Reviewer checks", "Which example", "0%", "Seed quiz A",
                         "Draw a leaf", "2027-02-27", "Explain leaf shape"):
            assert excluded not in copy["text"]
        expect(page.locator("#work-phase")).to_have_value("Draft")
        expect(page.locator("#handover-role")).to_have_value("")
        expect(page.locator("#work-print")).to_be_hidden()
        if recipient != "Educator handover":
            expect(page.locator("#handover")).to_be_hidden()
    page.evaluate("() => { delete window.LampNative; delete window.savedCopy; }")
    page.get_by_role("button", name="Plan next step").click()
    expect(page.locator("#task")).to_have_value("Draw a leaf")
    expect(page.locator("#target")).to_have_value("2027-02-27")
    page.get_by_role("button", name="Reuse feedback").click()
    expect(page.locator("#work-note")).to_have_value("")
    expect(page.locator("#work-feedback")).to_have_value("Explain leaf shape")
    expect(fields.nth(1)).to_have_value("")
    expect(page.locator("#declaration-description")).to_have_value("")
    page.press("#declaration summary", "Enter")
    page.select_option("#declaration-use", "No AI used")
    page.fill("#work-ref", "Seed quiz A revision")
    page.fill("#work-date", "2027-02-27")
    page.select_option("#work-kind", "Oral")
    page.select_option("#work-status", "Reviewed")
    page.click("#work-save")
    expect(page.locator("#work-list article")).to_have_count(3)
    expect(page.locator("#work-export")).to_be_disabled()
    expect(page.locator("#work-preview")).not_to_contain_text("Seed quiz")
    revision = page.locator("#work-list article").first
    expect(revision).to_contain_text("No AI used")
    revision.get_by_role("button", name="Edit record").click()
    page.click("#declaration-clear")
    # Removing a saved declaration is also an unsaved correction.
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.press("#work-new", "Enter")
    expect(page.locator("#work-ref")).to_have_value("Seed quiz A revision")
    expect(page.locator("#declaration-use")).to_have_value("")
    page.click("#work-save")
    expect(revision.locator(".private-declaration")).to_have_count(0)
    assert page.evaluate("!('declaration' in plan.people[0].goals[0].records[2])")
    # Transcribe a returned paper review and schedule a follow-up. Never create a reviewer account.
    page.fill("#work-ref", "Coordinator return")
    page.fill("#work-date", "2027-03-01")
    page.select_option("#work-kind", "Reviewer comment")
    expect(page.locator("#work-score")).to_be_disabled()
    page.select_option("#work-status", "Needs revision")
    page.fill("#work-feedback", "Add one comparison in the conclusion")
    page.fill("#work-next", "Revise the comparison")
    page.fill("#work-followup", "2027-03-04")
    page.select_option("#work-role", "Learner")
    page.click("#work-save")
    returned = page.locator("#work-list article").first
    expect(returned).to_contain_text("Learner · 2027-03-04 · Revise the comparison")
    returned.get_by_role("button", name="Plan next step").click()
    expect(page.locator("#target")).to_have_value("2027-03-04")
    expect(page.locator("#task")).to_have_value("Revise the comparison")
    page.press("#add-goal button", "Enter")
    expect(page.locator("#goal-task-1")).to_have_value("Revise the comparison")
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#milestones form").last.get_by_text("Remove milestone").click()
    expect(page.locator("#goal-task-1")).to_have_count(0)
    page.once("dialog", lambda dialog: dialog.accept())
    returned.get_by_text("Remove record").click()
    expect(page.locator("#work-list article")).to_have_count(3)
    # Saving the milestone again must preserve its history.
    page.press("#milestones button:first-of-type", "Enter")
    expect(page.locator("#goal-stage-0")).to_be_focused()
    expect(page.locator("#work-list article")).to_have_count(3)

    page.remove_listener('request', record)
    assert origin + '/save' in requests
    assert all(u.startswith((origin + '/', 'blob:' + origin + '/')) for u in requests)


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
        expect(page.get_by_role("combobox", name="Theme")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator("#person")).to_be_focused()
        page.fill("#person", "Sam")
        picker = page.get_by_role("combobox", name="Theme", exact=True)
        for colour, background in (("dark", "rgb(16, 25, 22)"), ("white", "rgb(247, 249, 245)"),
                                   ("olive", "rgb(223, 238, 227)")):
            picker.select_option(colour)
            expect(page.locator("body")).to_have_css("background-color", background)
            expect(page.locator("#person")).to_have_value("Sam")
        page.locator("#person").focus()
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
        review_work(page)
        page.press("#term-plan > summary", "Enter")
        page.fill("#first-review", "2028-02-25")
        expect(page.locator("#term-preview li")).to_have_count(10)
        expect(page.locator("#term-preview li").last).to_contain_text("2028-04-28")
        page.press("#add-term button", "Enter")
        expect(page.locator("#progress-note")).to_contain_text("1 of 11 complete")
        expect(page.locator("#goal-stage-0")).to_have_value("Complete")
        expect(page.locator("#goal-target-1")).to_have_value("2028-02-25")
        expect(page.locator("#goal-target-10")).to_have_value("2028-04-28")
        expect(page.locator("#term-plan > summary")).to_be_focused()
        page.press("#term-plan > summary", "Enter")
        page.fill("#first-review", "2028-04-01")
        expect(page.locator("#add-term button")).to_be_disabled()
        expect(page.locator("#term-status")).to_contain_text("already")
        for term, due, count, objective in [
                ("Harbour Lights", "2028-05-05", 21, "Separate a count from a guess"),
                ("The Clockwork Fair", "2028-07-14", 31, "Separate a promise from a clue")]:
            page.fill("#first-review", due)
            page.select_option("#review-term", term)
            expect(page.locator("#term-preview li").first).to_contain_text(objective)
            page.press("#add-term button", "Enter")
            expect(page.locator("#progress-note")).to_contain_text(f"1 of {count} complete")
            expect(page.locator(f"#goal-target-{count-10}")).to_have_value(due)
            page.press("#term-plan > summary", "Enter")
            page.select_option("#review-term", term)
            expect(page.locator("#add-term button")).to_be_disabled()
            expect(page.locator("#term-status")).to_contain_text("already has " + term)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.select_option("#work-recipient", "Educator handover")
        page.fill("#handover-role", "School coordinator")
        page.fill("#handover-questions", "Private question")
        page.fill("#work-note", "Private draft")
        page.press("#declaration summary", "Enter")
        page.fill("#declaration-description", "Private explanation")
        page.locator("#declaration-links input").nth(1).fill(EXPIRED)
        page.check("#work-list article:first-child input")
        page.fill("#task", "Private draft")
        page.fill("#person", "Adult")
        # Adding a profile also switches learners. A cancelled switch must not
        # save a new profile or erase the work and handover still being written.
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.press("#person", "Enter")
        expect(page.locator("#work-note")).to_have_value("Private draft")
        expect(page.locator("#handover-questions")).to_have_value("Private question")
        expect(page.locator("#person")).to_have_value("Adult")
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("#add-person button")
        expect(page.locator("#heading")).to_have_text("Adult")
        expect(page.locator("#work-note")).to_have_value("")
        expect(page.locator("#handover-role")).to_have_value("")
        expect(page.locator("#handover-questions")).to_have_value("")
        assert "School coordinator" not in page.locator("#work-preview").text_content()
        expect(page.locator("#work-print")).to_be_disabled()
        expect(page.locator("#work-list article")).to_have_count(0)
        expect(page.locator("#declaration-description")).to_have_value("")
        expect(page.locator("#declaration-links input").nth(1)).to_have_value("")
        no_declaration(page.locator("#work-list").text_content())
        assert "expired.invalid" not in page.content()
        expect(page.locator("#work-export")).to_be_disabled()
        assert "Seed quiz A" not in page.content() and "Private folder" not in page.content()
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
        assert "Private folder" not in page.content() and "expired.invalid" not in page.content()
        assert page.evaluate("referenceRows.length === 0")
        server.wait(timeout=5)
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()
    assert (private / "plan.json").stat().st_mode & 0o777 == 0o600
    assert "School coordinator" not in (private / "plan.json").read_text()
    snapshot.write_text(json.dumps(dict(taken=int(time.time()) - 86500, devices={})))
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#devices")).to_contain_text("No current lease")
        assert not snapshot.exists()
        expect(page.locator("#verdict")).to_contain_text("Blocked by Recreation")
        expect(page.locator("#goal-task-0")).to_have_value("Sketch three seedlings")
        expect(page.locator("#goal-stage-0")).to_have_value("Complete")
        expect(page.locator("#goal-task-30")).to_have_value(
            "The Clockwork Fair · Week 10 · Solve the key mystery and defend a toy demonstration with evidence.")
        expect(page.locator("#goal-target-30")).to_have_value("2028-09-15")
        expect(page.locator("#goal-task-10")).to_have_value(
            "Willow Bend · Week 10 · Present evidence, respond to questions and revise a design.")
        expect(page.locator("#work-list article")).to_have_count(3)
        expect(page.locator("#work-list")).to_contain_text("Private folder seven")
        expect(page.locator("#work-list")).to_contain_text(EXPIRED)
        expect(page.locator("#work-list")).to_contain_text("AI generated part or all of the work")
        # Hold a fictional save response until after the owner signs out.
        pending = []
        page.route("**/save", lambda route: pending.append(route))
        page.fill("#person", "Late profile")
        with expect_held_route(page, "**/save", pending):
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
        assert "Private folder" not in page.content() and "expired.invalid" not in page.content()
        assert page.evaluate("referenceRows.length === 0")
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()


def overview(browser, home):
    """Read the same work across periods and siblings without changing a record."""
    def evidence(ref, date, status, kind="Paper", score=None, step="", followup=""):
        return dict(ref=ref, date="2027-03-" + date, status=status, kind=kind, score=score,
                    note="Private filing note", feedback="Check your diagram", role="Learner",
                    next=step, followup=followup)

    goal = dict(task="Build a bridge", stage="Practising", target="2027-03-10", records=[
        evidence("Missing sheet", "09", "Unreturned"),
        evidence("New sheet", "10", "Assigned"),
        evidence("Spoken explanation", "11", "Attempted", "Oral"),
        evidence("Practice run", "12", "Needs revision", "Practical", 0, "Measure again", "2027-03-14"),
        evidence("Quiz edition", "13", "Reviewed", "Kolibri", 70, "Try another example", "2027-03-16"),
        evidence("Reply", "14", "Reviewed", "Reviewer comment"),
    ])
    other = dict(task="Share results", stage="Planned", target="2027-03-15", records=[
        evidence("First draft", "07", "Attempted", step="Prepare slides")])
    old = dict(task="Sketch a tower", stage="Complete", target="2027-03-01", records=[
        evidence("Old task", "01", "Reviewed", "Kolibri", 90, "Already done", "2027-03-02")])
    sibling = dict(goal, target="2027-03-20", records=[
        evidence("Second learner only", "11", "Attempted", step="Try a model")])
    group = [dict(name=name, devices=[], lists=[], pauses=[], goals=goals)
             for name, goals in [("Jay", [goal, other, old]), ("Kim", [sibling])]]
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(validate(dict(people=group, lists=[]))))
    path.chmod(0o600)
    before = path.read_bytes()
    page = browser.new_page(viewport={"width": 320, "height": 720}, timezone_id="UTC")
    page.clock.set_fixed_time("2027-03-15T12:00:00Z")
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Jay")
        page.press("#learning > summary", "Enter")
        expect(page.locator("#progress-review")).to_contain_text("1 overdue review · 1 review due today")
        page.press("#progress-review button", "Enter")
        expect(page.locator("#goal-stage-0")).to_be_focused()
        page.press("#portfolio > summary", "Enter")
        expect(page.locator("#work-count")).to_have_text("8 records shown")
        page.press("#work-week", "Enter")
        expect(page.locator("#work-from")).to_have_value("2027-03-09")
        expect(page.locator("#work-through")).to_have_value("2027-03-15")
        expect(page.locator("#work-count")).to_have_text("6 records shown")
        assert page.locator("#work-totals dd").all_text_contents() == ["1"] * 6
        expect(page.locator("#work-totals dt").last).to_have_text("Reviewer comments")
        expect(page.locator("#work-overview-title")).to_contain_text("Jay")
        page.press("#work-entry-jump", "Enter")
        expect(page.locator("#work-ref")).to_be_focused()
        expect(page.locator("#work-marks-summary")).to_contain_text(
            "1 without a mark · 1 scored zero · 1 scored above zero")
        expect(page.locator("#work-kolibri")).to_contain_text("2027-03-13")
        reminder = page.locator("#work-next-review")
        expect(reminder).to_contain_text("Follow-up date passed · 2027-03-14")
        expect(reminder).to_contain_text("Learner · Measure again · Practice run")
        expect(page.locator("#work-overview")).not_to_contain_text("Private filing note")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.press("#work-next-review button", "Enter")
        expect(page.locator("#work-row-0-3")).to_be_focused()
        page.check("#work-row-0-3 input")
        page.evaluate("() => { window.print = () => { window.printed = document.body.innerText; }; }")
        for audience, label in (("Family portfolio", "Print selected portfolio"),
                                ("Learner feedback", "Print feedback slip")):
            page.select_option("#work-recipient", audience)
            expect(page.locator("#work-print")).to_have_text(label)
            expect(page.locator("#work-sharing input:checked")).to_have_count(0)
            page.click("#work-print")
            plain = page.evaluate("window.printed").strip()
            assert "Practical" in plain
            assert "Check your diagram" not in plain and "Measure again" not in plain
            page.press("#share-0-3-followup", "Space")
            page.check("#work-tasks")
            page.check("#work-marks")
            page.check("#work-row-0-4 input")
            expect(page.locator("#work-tasks")).not_to_be_checked()
            expect(page.locator("#work-marks")).not_to_be_checked()
            expect(page.locator("#share-0-3-followup")).to_be_checked()
            expect(page.locator("#share-0-4-followup")).not_to_be_checked()
            page.check("#share-0-4-feedback")
            expect(page.locator("#work-sharing-count")).to_contain_text("Jay · 2 records selected · 2 of 4")
            with page.expect_download() as event:
                page.click("#work-export")
            partial = event.value.path().read_text()
            assert "Measure again" in partial and "Try another example" not in partial
            assert partial.count("Check your diagram") == 1
            for excluded in ("Jay", "2 of 4", "Private filing note", "Quiz edition", "70%", "Practice run"):
                assert excluded not in partial
            page.uncheck("#work-row-0-4 input")
            page.check("#work-row-0-4 input")
            expect(page.locator("#share-0-4-feedback")).not_to_be_checked()
            expect(page.locator("#work-preview")).not_to_contain_text("Check your diagram")
            page.uncheck("#work-row-0-4 input")
            page.check("#share-0-3-feedback")
            page.click("#work-print")
            printed = page.evaluate("window.printed").strip()
            assert printed == page.locator("#work-preview").text_content()
            assert "Check your diagram" in printed and "Measure again" in printed
            for omitted in ("Jay", "Kim", "Private filing note", "Second learner", "Practice run",
                            "scored zero", "0%", "Missing sheet", "Progress by work date"):
                assert omitted not in printed
        page.emulate_media(media="print")
        expect(page.locator("#work-overview")).to_be_hidden()
        expect(page.locator("#progress-review")).to_be_hidden()
        page.emulate_media(media="screen")
        page.select_option("#work-filter", "Unreturned")
        expect(page.locator("#work-sharing")).to_be_empty()
        expect(page.locator("#work-export")).to_be_disabled()
        expect(page.locator("#work-print")).to_be_disabled()
        expect(page.locator("#work-count")).to_have_text("1 record shown")
        expect(page.locator("#work-marks-summary")).to_contain_text("No attempted work")
        expect(page.locator("#work-kolibri")).to_contain_text("No matching Kolibri")
        page.fill("#work-from", "2027-03-17")
        expect(page.locator("#work-count")).to_contain_text("Choose an end date")
        expect(page.locator("#work-results")).to_be_hidden()
        expect(reminder).to_have_text("")
        page.click("#work-all")
        page.select_option("#work-milestone", "1")
        expect(reminder).to_contain_text("Prepare slides")
        page.press("#work-jump", "Enter")
        expect(page.locator("#work-history-title")).to_be_focused()
        page.select_option("#work-milestone", "2")
        expect(reminder).not_to_contain_text("Already done")
        page.locator("#people button").last.click()
        expect(page.locator("#heading")).to_have_text("Kim")
        expect(page.locator("#progress-review")).to_be_hidden()
        expect(page.locator("#work-count")).to_have_text("1 record shown")
        expect(reminder).to_contain_text("Try a model")
        assert "Measure again" not in page.content() and "Quiz edition" not in page.content()
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert "Try a model" not in page.content()
        assert path.read_bytes() == before
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()
        page.close()


def reconcile(browser, home):
    """Compare only an adult's observations. Never connect to a classroom from this test."""
    paper = dict(ref="Bridge · A · First", date="2027-03-10", kind="Paper", status="Reviewed",
                 score=85, note="Folder 17", feedback="Explain one choice", next="Try a span",
                 role="Parent", followup="2027-03-15")
    goal = dict(task="Observe structures", stage="Practising", target="2027-03-17", records=[paper])
    second = dict(task="Revisit a bridge", stage="Planned", target="2027-03-20")
    sibling = dict(goal, records=[dict(paper, note="Sibling folder", score=92)])
    group = [dict(name=name, devices=[], lists=[], pauses=[], goals=goals)
             for name, goals in [("Lou", [goal, second]), ("Kai", [sibling])]]
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(validate(dict(people=group, lists=[]))))
    path.chmod(0o600)
    before = path.read_bytes()
    page = browser.new_page(viewport={"width": 320, "height": 740})
    page.set_default_timeout(5000)
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))

    def open_coach():
        for panel in ("learning", "portfolio", "coach-check"):
            if not page.locator("#" + panel).evaluate("item => item.open"):
                page.press("#" + panel + " > summary", "Enter")

    def compare(task, attempt, date="2027-03-10", result="Submitted", score="", source="Quiz"):
        open_coach()
        page.select_option("#coach-goal", "1")
        page.fill("#coach-task", task)
        page.fill("#coach-edition", "A")
        page.fill("#coach-attempt", attempt)
        page.select_option("#coach-source", source)
        page.select_option("#coach-result", result)
        if date:
            page.fill("#coach-date", date)
        else:
            expect(page.locator("#coach-date")).to_have_value("")
        if result == "Submitted":
            page.fill("#coach-score", score)
        page.press("#coach-compare", "Enter")
        expect(page.locator("#coach-message")).to_be_focused()
        expect(page.locator("#coach-preview")).to_be_visible()

    def separate():
        expect(page.locator("#coach-prepare")).to_be_disabled()
        page.check("#coach-distinct")
        page.press("#coach-prepare", "Enter")
        expect(page.locator("#work-ref")).to_be_focused()
        expect(page.locator("#work-kind")).to_have_value("Kolibri")

    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Lou")
        page.wait_for_load_state("networkidle")
        requests.clear()
        for result in ("No attempt seen", "Unknown or stale"):
            compare("Bridge", "First", result=result)
            expect(page.locator("#coach-message")).to_contain_text("No confirmed attempt")
            expect(page.locator("#coach-score")).to_be_disabled()
            expect(page.locator("#coach-new")).to_be_hidden()
            expect(page.locator("#coach-note")).to_be_hidden()
        # Start with an untouched optional date. Clearing a populated date via
        # Playwright can leave a partially edited native control in WebKit.
        page.press("#coach-clear", "Enter")
        expect(page.locator("#coach-preview")).to_be_hidden()
        compare("Bridge", "First", date="")
        expect(page.locator("#coach-message")).to_contain_text("Confirm the work date")
        expect(page.locator("#coach-new")).to_be_hidden()
        compare("Bridge", "First", score="0")
        expect(page.locator("#coach-observation")).to_contain_text("Lou · Revisit a bridge")
        expect(page.locator("#coach-observation")).to_contain_text("Submitted · 0%")
        expect(page.locator("#coach-detail")).to_contain_text("Paper · Reviewed · 85%")
        expect(page.locator("#coach-new")).to_be_hidden()
        expect(page.locator("#coach-candidates")).not_to_contain_text("92%")
        page.fill("#coach-task", "Reworded")
        expect(page.locator("#coach-preview")).to_be_hidden()
        expect(page.locator("#coach-observation")).to_have_text("")
        page.click("#coach-clear")
        expect(page.locator("#coach-task")).to_have_value("")
        compare("Reworded", "First", score="0")
        expect(page.locator("#coach-match")).to_contain_text("Possible match")
        expect(page.locator("#coach-existing")).to_contain_text("Same date")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.emulate_media(media="print")
        expect(page.locator("#coach-check")).to_be_hidden()
        page.emulate_media(media="screen")
        page.press("#coach-note", "Enter")
        expect(page.locator("#work-score")).to_have_value("85")
        expect(page.locator("#work-note")).to_have_value(re.compile(r"Folder 17 / .*Reworded.*Submitted · 0%"))
        assert path.read_bytes() == before and not requests, requests
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Updated Bridge · A · First")
        first = json.loads(path.read_text())["people"][0]["goals"][0]["records"]
        assert len(first) == 1 and dict(first[0], note=paper["note"]) == paper
        page.check("#work-list input")
        copy = page.locator("#work-preview").text_content()
        for private in ("Folder 17", "Bridge", "Reworded", "0%", "85%", "Kai"):
            assert private not in copy
        compare("REWORDED", "first")
        expect(page.locator("#coach-existing")).to_contain_text("Source recorded")
        expect(page.locator("#coach-note")).to_be_hidden()
        expect(page.locator("#coach-new")).to_be_hidden()
        page.press("#coach-inspect", "Enter")
        page.fill("#work-feedback", "Explain both choices")
        page.click("#work-save")
        expect(page.locator("#work-list")).to_contain_text("Explain both choices")
        compare("Bridge", "Revision", date="2027-03-11", score="0")
        separate()
        page.fill("#work-ref", "BRIDGE · A · first")
        page.press("#work-save", "Enter")
        expect(page.locator("#message")).to_contain_text("Already recorded")
        page.fill("#work-ref", "Bridge · A · Revision")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-list article")).to_have_count(2)
        compare("Story quiz", "First", date="2027-03-12")
        expect(page.locator("#coach-observation")).to_contain_text("No mark recorded")
        separate()
        expect(page.locator("#work-score")).to_have_value("")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-list article")).to_have_count(3)
        compare("Reading", "First", date="2027-03-13", source="Lesson", result="Completed")
        expect(page.locator("#coach-score")).to_be_disabled()
        separate()
        expect(page.locator("#work-note")).to_have_value(re.compile(r"Kolibri Lesson.*Completed"))
        page.press("#work-save", "Enter")
        expect(page.locator("#work-list article")).to_have_count(4)
        compare("Secret draft", "Third")
        page.locator("#people button").last.click()
        expect(page.locator("#heading")).to_have_text("Kai")
        expect(page.locator("#coach-task")).to_have_value("")
        expect(page.locator("#coach-preview")).to_be_hidden()
        expect(page.locator("#work-list article")).to_have_count(1)
        assert "Reworded" not in page.content() and "Secret draft" not in page.content()
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        server.wait(timeout=5)
        assert all(url.startswith(link.split("/#")[0] + "/") for url in requests)
    finally:
        server.terminate()
        server.wait()

    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Lou")
        expect(page.locator("#work-count")).to_have_text("4 records shown")
        expect(page.locator("#work-marks-summary")).to_contain_text(
            "2 without a mark · 1 scored zero · 1 scored above zero")
        expect(page.locator("#work-list")).to_contain_text("Explain both choices")
        assert json.loads(path.read_text())["people"][1] == group[1]
        compare("Pending draft", "Fourth")
        separate()
        pending = []
        page.route("**/save", lambda route: pending.append(route))
        with expect_held_route(page, "**/save", pending):
            page.press("#work-save", "Enter")
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        pending[0].fulfill(status=200, json=pending[0].request.post_data_json)
        deadline = time.monotonic() + 5
        while page.evaluate("busy") and time.monotonic() < deadline:
            page.wait_for_timeout(10)
        assert page.evaluate("!busy && plan === null")
        assert "Pending draft" not in page.content() and "Reworded" not in page.content()
        assert "Pending draft" not in path.read_text()
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()
        page.close()


if __name__ == "__main__":
    plan_checks()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as directory:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        os.environ["HOME"] = directory
        check(browser, directory)
        with tempfile.TemporaryDirectory() as isolated, patch.dict(os.environ, HOME=isolated):
            overview(browser, isolated)
        with tempfile.TemporaryDirectory() as isolated, patch.dict(os.environ, HOME=isolated):
            reconcile(browser, isolated)
        browser.close()
    print("Private planner checks passed")
