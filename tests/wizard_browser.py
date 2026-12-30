"""Drive the browser wizard without starting a classroom or changing trust."""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
from unittest.mock import patch

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import preflight
import start
import wizard


def facts():
    output = StringIO()
    with (redirect_stdout(output), patch("platform.system", return_value="Linux"),
          patch("platform.machine", return_value="x86_64"), patch("os.cpu_count", return_value=4),
          patch("platform.freedesktop_os_release", return_value={"PRETTY_NAME": "Linux trial"}),
          patch("os.sysconf", side_effect=[2**20, 4096])):
        preflight.computer(SimpleNamespace(memory_mib=None), lambda *_: None)
    return output.getvalue() + "Free classroom storage · 20.0 GiB\n"


FINGERPRINT = ":".join(f"{pair:02X}" for pair in range(32))
NARROW = {"width": 320, "height": 640}


def result(message, code=0):
    return subprocess.CompletedProcess([], code, message)


def check(classroom=None, recovery=True, gpg=True):
    return result(json.dumps(dict(message=facts(), classroom=classroom,
                                  recovery=None if classroom else recovery, gpg=None if classroom else gpg)))


@contextmanager
def wizard_page(browser, *, offline=False, shortcut=False):
    with wizard.create_server(return_only=shortcut) as server:
        server.session.portable = offline
        worker = threading.Thread(target=wizard.serve, args=(server,), daemon=True)
        worker.start()
        page = browser.new_page(viewport=NARROW)
        page.set_default_timeout(5000)
        page.clock.install()
        try:
            page.goto("http://" + server.address + "/#" + server.key)
            assert server.key not in page.url
            main = page.get_by_role("main")
            expect(main).to_have_count(1)
            expect(page.get_by_role("banner")).to_have_count(1)
            for area in ("heading", "intro", "setup-flow", "help", "finish"):
                expect(main.locator("#" + area)).to_have_count(1)
            yield page
        finally:
            page.close()
            server.session.stage = "done"
            worker.join(timeout=3)
            assert not worker.is_alive()


def within_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def together(page, control, detail=None):
    expect(page.locator(control)).to_be_focused()
    expect(page.locator(control)).to_be_in_viewport(ratio=1)
    if detail:
        expect(page.locator(detail)).to_be_in_viewport(ratio=1)
    within_width(page)


def cleared(page):
    expect(page.locator("#fingerprint")).to_have_text("")
    expect(page.locator("#trust")).not_to_be_checked()
    expect(page.locator("#open")).to_be_hidden()
    for link in ("#certificate", "#open"):
        assert page.locator(link).get_attribute("href") is None


def workspace(page, values):
    option = page.get_by_role("checkbox", name="Add collaborative documents, chat and video", exact=True)
    expect(option).to_be_disabled()
    expect(option).not_to_be_checked()
    expect(option).to_have_attribute("aria-describedby", "workspace-status")
    expect(page.locator("#workspace-status")).to_contain_text("Unavailable")
    expect(option).to_have_accessible_description(
        "Unavailable in setup. Minimum requirements for collaboration are unknown. "
        "The classroom works without it. Setup adds no workspace services or accounts.")
    page.locator("#compare summary").press("Enter")
    expect(page.locator("#workspace h2").first).to_have_text("Your computer")
    expect(page.locator("#workspace-limits dd")).to_have_text(["Unknown for collaboration"] * 2)
    expect(page.locator("#compare")).to_contain_text("classroom alone")
    expect(page.locator("#hardware dd")).to_have_text(values)
    page.locator("#office summary").press("Enter")
    expect(page.locator("#office")).to_contain_text("Adults only")
    expect(page.locator("#office")).to_contain_text("Keep your original file unchanged")
    expect(page.locator("#office")).to_contain_text("check form fields, chart bars and slide titles")
    with page.expect_popup() as popup:
        page.locator("#office-guide a").press("Enter")
    guide = popup.value
    guide.wait_for_load_state()
    assert guide.url == page.url + "docs/office-start.html"
    assert guide.evaluate("!window.opener && !document.referrer")
    expect(guide.locator("h1")).to_have_text("Try Office files offline")
    within_width(guide)
    guide.close()
    expect(option).not_to_be_checked()
    within_width(page)


def trust(page, *, blank=False):
    expect(page.locator("#trust")).not_to_be_checked()
    expect(page.locator("#next")).to_be_hidden()
    assert page.locator("#open").get_attribute("href") is None
    expect(page.locator("#mismatch")).to_contain_text("Stop")
    assert page.locator("#fingerprint").text_content() == FINGERPRINT
    expect(page.locator("#trust")).to_have_accessible_description(
        page.locator("#mismatch").inner_text() + " SHA-256 fingerprint " + FINGERPRINT)
    page.keyboard.press("Tab")
    expect(page.locator("#certificate")).to_be_focused()
    with page.expect_download() as download:
        page.keyboard.press("Enter")
    assert download.value.suggested_filename == "classroom.crt"
    assert download.value.path().read_text() == "fictional certificate"
    page.keyboard.press("Tab")
    together(page, "#trust", "#fingerprint")
    page.keyboard.press("Space")
    expect(page.locator("#open")).to_have_attribute("href", "https://localhost:8080/")
    assert page.locator("#blank-help").is_visible() == blank
    page.keyboard.press("Tab")
    expect(page.locator("#open")).to_be_focused()
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Space")
    expect(page.locator("#open")).to_be_hidden()
    assert page.locator("#open").get_attribute("href") is None


def exercise(browser, *, mode, offline=False, recovery=True, gpg=True, zoom=None):
    def response(*args):
        return check(recovery=recovery, gpg=gpg) if args[1] == "--wizard-check" else result("Creation verified")

    with patch.object(wizard, "run", side_effect=response) as run, wizard_page(browser, offline=offline) as page:
        if zoom:
            page.set_viewport_size({"width": 1280, "height": 900})
            page.evaluate("scale => document.documentElement.style.zoom = scale", zoom)
        page.keyboard.press("Tab")
        expect(page.locator("#check")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("#choose")).to_be_visible()
        expect(page.locator("#heading")).to_be_focused()
        expect(page.locator("#status")).to_contain_text("Nothing installed")
        expect(page.locator("#start-choice legend")).to_be_in_viewport()
        expect(page.locator("#report")).to_be_hidden()
        page.keyboard.press("Tab")
        expect(page.locator("[value=blank]")).to_be_focused()
        expect(page.locator("[value=blank]")).to_be_checked()
        if mode == "demo":
            page.keyboard.press("ArrowDown")
        if offline:
            expect(page.locator("#trial")).to_be_hidden()
        page.keyboard.press("Tab")
        together(page, "#install", None if recovery and gpg else "#recovery-warning")
        expect(page.locator("#install")).to_have_text(f"Set up {mode} classroom")
        assert page.locator("#temporary").is_visible() == (not recovery)
        assert page.locator("#gpg").is_visible() == (not gpg)
        if not recovery:
            expect(page.locator("#install")).to_have_accessible_description(
                page.locator("#recovery-warning").inner_text().strip().replace("\n", " ") +
                " " + page.locator("#summary").inner_text())
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        expect(page.locator("#report")).to_be_visible()
        workspace(page, ["Linux trial", "x86_64 · 4 logical processors", "4.0 GiB", "20.0 GiB"])
        run.assert_called_once_with("classroom/start.py", "--wizard-check")
        expect(page.locator(f"[value={mode}]")).to_be_checked()
        expect(page.locator("#certificate")).to_be_hidden()
        page.locator("#install").press("Space")
        expect(page.locator("h1")).to_have_text(f"{mode.title()} classroom ready")
        assert run.call_args.args == ("classroom/start.py", "--create", mode)
        expect(page.locator("#workspace")).to_be_hidden()
        expect(page.locator("#hardware dd")).to_have_text(["Unknown"] * 4)
        trust(page, blank=mode == "blank")
        page.locator("#shortcut").press("Enter")
        expect(page.locator("#shortcut-status")).to_contain_text("Applications")
        assert (Path.home() / ".local/share/applications/flask-and-lamp-classroom.desktop").is_file()
        within_width(page)
        page.locator("#finish").press("Enter")
        expect(page.locator("h1")).to_have_text("Setup closed")
        cleared(page)


def check_paused(browser):
    paused = result("Free classroom storage · Less than 1 GiB", 1)
    with patch.object(wizard, "run", return_value=paused) as run, wizard_page(browser) as page:
        page.locator("#check").press("Enter")
        expect(page.locator("h1")).to_have_text("Setup paused")
        expect(page.locator("#report")).to_be_visible()
        expect(page.locator("#start-choice")).to_be_hidden()
        expect(page.locator("#check")).to_be_visible()
        workspace(page, ["Unknown", "Unknown", "Unknown", "Less than 1 GiB"])
        expect(page.locator("#install")).to_be_hidden()
        page.locator("#finish").press("Enter")
        expect(page.locator("h1")).to_have_text("Setup closed")
        expect(page.locator("#workspace")).to_be_hidden()
        expect(page.locator("#hardware dd")).to_have_text(["Unknown"] * 4)
        run.assert_called_once_with("classroom/start.py", "--wizard-check")


def check_stopped_kit(browser):
    cert = wizard.certificate.default_output()
    cert.parent.mkdir(parents=True, exist_ok=True)
    cert.touch()
    try:
        replies = [result(facts() + start.STOPPED_KIT, 1), result("Only partly available", 1)]
        with patch.object(wizard, "run", side_effect=replies) as run, wizard_page(browser, offline=True, shortcut=True) as page:
            expect(page.locator("#report")).to_be_visible()
            expect(page.locator("#report")).to_contain_text("Only if you deliberately paused")
            expect(page.locator("#report")).to_contain_text("compose.https.yaml start --wait")
            expect(page.locator("#heading")).to_be_focused()
            expect(page.locator("#install")).to_be_hidden()
            cleared(page)
            within_width(page)
            page.locator("#check").press("Enter")
            expect(page.locator("#report")).to_contain_text("Only partly available")
            expect(page.get_by_role("main")).not_to_contain_text("start --wait")
            assert [call.args for call in run.call_args_list] == [("classroom/start.py", "--wizard-check")] * 2
            cleared(page)
    finally:
        cert.unlink()


def check_return(browser):
    # Missing certificate, stopped service, uncertain state and mismatch. Never offer fresh creation.
    with wizard_page(browser, shortcut=True) as page:
        expect(page.locator("h1")).to_have_text("Setup paused")
        expect(page.locator("#report")).to_contain_text("certificate is missing")
        expect(page.locator("#status")).not_to_contain_text("Start only")
        expect(page.locator("#choose")).to_be_hidden()
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True, exist_ok=True)
        cert.touch()
        for reply, message in [(result("Classroom stopped", 1), "Classroom stopped"),
                               (check("unknown"), "Could not confirm"), (check("demo"), "could not be matched")]:
            with patch.object(wizard, "run", return_value=reply), patch.object(wizard, "public_copy", side_effect=ValueError):
                page.locator("#check").press("Enter")
                expect(page.locator("#report")).to_contain_text(message)
                expect(page.get_by_role("main")).not_to_contain_text("start --wait")
                expect(page.locator("#status")).to_contain_text("If unsure, stop")
                expect(page.locator("#install")).to_be_hidden()
                cleared(page)

        proceed = threading.Event()

        def slow_check(*args):
            assert args == ("classroom/start.py", "--wizard-check")
            assert proceed.wait(10)
            return check("configured")

        with patch.object(wizard, "run", side_effect=slow_check):
            page.locator("#check").press("Enter")
            try:
                expect(page.locator("#status")).to_contain_text("existing classroom")
                expect(page.locator("#elapsed")).to_contain_text("sec elapsed")
                expect(page.locator("#finish")).to_be_disabled()
                expect(page.locator("#install")).to_be_hidden()
            finally:
                proceed.set()
            expect(page.locator("h1")).to_have_text("Welcome back")
        expect(page.locator("#return-help")).to_be_visible()
        expect(page.locator("#workspace")).to_be_hidden()
        trust(page)
        page.locator("#trust").check()
        expect(page.locator("#signin")).to_contain_text("existing administrator account")
        page.clock.fast_forward((wizard.IDLE + 1) * 1000)
        cleared(page)
        expect(page.locator("#report")).to_have_text("")
        page.reload()
        expect(page.locator("h1")).to_have_text("Reopen the launcher")
        expect(page.locator("#check")).to_be_hidden()


def return_account(browser, classroom, shortcut):
    with patch.object(wizard, "run", return_value=check(classroom)) as run, wizard_page(browser, shortcut=shortcut) as page:
        if not shortcut:
            page.locator("#check").press("Enter")
        expect(page.locator("#ready")).to_be_visible()
        expect(page.locator("#install")).to_be_hidden()
        if classroom == "empty":
            expect(page.locator("h1")).to_have_text("Finish setting up")
            expect(page.locator("#incomplete")).to_contain_text("Expected demo logins")
            expect(page.locator("#trust")).to_be_hidden()
            expect(page.locator("#open")).to_be_hidden()
            page.keyboard.press("Tab")
            expect(page.locator("#continue-blank")).to_be_focused()
            expect(page.locator("#continue-blank")).to_have_accessible_description(
                " ".join(page.locator("#incomplete p").all_inner_texts()))
            page.keyboard.press("Enter")
            expect(page.locator("#trust-heading")).to_be_focused()
        else:
            expect(page.locator("h1")).to_have_text("Demo classroom ready" if classroom == "demo" else "Welcome back")
            expect(page.locator("#incomplete")).to_be_hidden()
        trust(page, blank=classroom == "empty")
        page.locator("#trust").check()
        if classroom == "demo":
            expect(page.locator("#signin")).to_contain_text("accounts.json")
        page.locator("#finish").press("Enter")
        expect(page.locator("h1")).to_have_text("Setup closed")
        cleared(page)
        run.assert_called_once_with("classroom/start.py", "--wizard-check")


def incomplete_reply(browser):
    # Missing fingerprint on an otherwise successful return must not unlock access.
    with (patch.object(wizard, "run", return_value=check("configured")),
          patch.object(wizard, "public_copy", return_value=("fictional certificate", FINGERPRINT[:-1])),
          wizard_page(browser) as page):
        page.press("#check", "Enter")
        expect(page.locator("h1")).to_have_text("Setup is unavailable")
        expect(page.locator("#install")).to_be_hidden()
        cleared(page)

    # The launcher can expire before the tab timer fires, e.g. after laptop sleep.
    with patch.object(wizard, "run", return_value=check("demo")), wizard_page(browser) as page:
        page.press("#check", "Enter")
        page.locator("#trust").check()
        expect(page.locator("#open")).to_be_visible()
        page.route("**/shortcut", lambda route: route.fulfill(status=410))
        page.press("#shortcut", "Enter")
        expect(page.locator("h1")).to_have_text("Reopen the launcher")
        cleared(page)


with (tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home, XDG_DATA_HOME=""),
      patch.object(wizard, "public_copy", return_value=("fictional certificate", FINGERPRINT)),
      patch.object(wizard, "run", side_effect=AssertionError("No live commands")), sync_playwright() as driver):
    browser = getattr(driver, os.environ.get("LAMP_BROWSER", "chromium")).launch()
    exercise(browser, mode="blank", offline=True)
    exercise(browser, mode="demo")
    exercise(browser, mode="blank", recovery=False)
    exercise(browser, mode="demo", recovery=False, gpg=False)
    exercise(browser, mode="blank", gpg=False, zoom=1)
    exercise(browser, mode="demo", recovery=False, zoom=2)
    check_paused(browser)
    check_stopped_kit(browser)
    check_return(browser)
    for state in ("empty", "configured", "demo"):
        for shortcut in (False, True):
            return_account(browser, state, shortcut)
    incomplete_reply(browser)
    browser.close()
