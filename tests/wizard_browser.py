"""Drive the browser wizard without starting a classroom or changing trust."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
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
import wizard


def facts():
    output = StringIO()
    with (redirect_stdout(output), patch("platform.system", return_value="Linux"),
          patch("platform.machine", return_value="x86_64"), patch("os.cpu_count", return_value=4),
          patch("platform.freedesktop_os_release", return_value={"PRETTY_NAME": "Linux trial"}),
          patch("os.sysconf", side_effect=[2**20, 4096])):
        preflight.computer(SimpleNamespace(memory_mib=None), lambda *_: None)
    return output.getvalue() + "Free classroom storage · 20.0 GiB\n"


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
    with page.expect_popup() as popup:
        page.locator("#office-guide a").press("Enter")
    guide = popup.value
    guide.wait_for_load_state()
    assert guide.url == page.url + "docs/workspace.md"
    assert guide.evaluate("!window.opener && !document.referrer")
    expect(guide.locator("body")).to_contain_text(wizard.OFFICE_GUIDE.read_text().splitlines()[0])
    guide.close()
    expect(option).not_to_be_checked()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 640, "height": 800})
    page.evaluate("document.documentElement.style.zoom = '2'")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("document.documentElement.style.zoom = ''")
    page.set_viewport_size({"width": 320, "height": 620})


def exercise(browser, offline):
    with wizard.create_server() as server:
        server.session.portable = offline
        worker = threading.Thread(target=wizard.serve, args=(server,), daemon=True)
        worker.start()
        page = browser.new_page(viewport={"width": 320, "height": 620})
        page.goto("http://" + server.address + "/#" + server.key)
        assert server.key not in page.url
        page.locator("#check").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#choose")).to_be_visible()
        expect(page.locator("#heading")).to_be_focused()
        expect(page.locator("#status")).to_contain_text("Nothing installed")
        expect(page.locator("#start-choice legend")).to_be_in_viewport()
        page.keyboard.press("Tab")
        expect(page.locator("[value=blank]")).to_be_focused()
        expect(page.locator("[value=blank]")).to_be_checked()
        page.keyboard.press("Tab")
        expect(page.locator("#install")).to_be_focused()
        workspace(page, ["Linux trial", "x86_64 · 4 logical processors", "4.0 GiB", "20.0 GiB"])
        expect(page.locator("#certificate")).to_be_hidden()
        if offline:
            expect(page.locator("#trial")).to_be_hidden()
        else:
            page.locator("[value=demo]").check()
            expect(page.locator("#install")).to_have_text("Set up demo classroom")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#install").press("Space")
        expect(page.locator("#certificate")).to_be_visible()
        with page.expect_download() as result:
            page.locator("#certificate").press("Enter")
        assert result.value.suggested_filename == "classroom.crt"
        assert result.value.path().read_text() == "fictional certificate"
        expect(page.locator("#open")).to_be_hidden()
        expect(page.locator("#trust")).not_to_be_checked()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#trust").press("Space")
        expect(page.locator("#workspace")).to_be_hidden()
        expect(page.locator("#hardware dd")).to_have_text(["Unknown"] * 4)
        expect(page.locator("#open")).to_have_attribute("href", "https://localhost:8080/")
        expect(page.locator("#open")).to_be_visible()
        if offline:
            expect(page.locator("#blank-help")).to_be_visible()
        else:
            expect(page.locator("#blank-help")).to_be_hidden()
        page.locator("#shortcut").press("Enter")
        expect(page.locator("#shortcut-status")).to_contain_text("Applications")
        assert (Path.home() / ".local/share/applications/flask-and-lamp-classroom.desktop").is_file()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#finish").click()
        expect(page.locator("h1")).to_have_text("Setup closed")
        worker.join(timeout=3)
        assert not worker.is_alive()
        page.close()


def check_paused(browser):
    with wizard.create_server() as server:
        worker = threading.Thread(target=wizard.serve, args=(server,), daemon=True)
        worker.start()
        page = browser.new_page(viewport={"width": 320, "height": 620})
        page.goto("http://" + server.address + "/#" + server.key)
        report = subprocess.CompletedProcess([], 1, "Free classroom storage · Less than 1 GiB")
        with patch.object(wizard, "run", return_value=report) as run:
            page.locator("#check").press("Enter")
            expect(page.locator("h1")).to_have_text("Setup paused")
            expect(page.locator("#start-choice")).to_be_hidden()
            expect(page.locator("#check")).to_be_visible()
            workspace(page, ["Unknown", "Unknown", "Unknown", "Less than 1 GiB"])
            expect(page.locator("#install")).to_be_hidden()
            page.locator("#finish").press("Enter")
            expect(page.locator("#workspace")).to_be_hidden()
            expect(page.locator("#hardware dd")).to_have_text(["Unknown"] * 4)
            run.assert_called_once_with("classroom/start.py", "--check")
        worker.join(timeout=3)
        assert not worker.is_alive()
        page.close()


def check_return(browser):
    with wizard.create_server(return_only=True) as server:
        worker = threading.Thread(target=wizard.serve, args=(server,), daemon=True)
        worker.start()
        page = browser.new_page(viewport={"width": 320, "height": 620})
        page.clock.install()
        page.goto("http://" + server.address + "/#" + server.key)
        expect(page.locator("h1")).to_have_text("Setup paused")
        expect(page.locator("#report")).to_contain_text("certificate is missing")
        expect(page.locator("#choose")).to_be_hidden()
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True, exist_ok=True)
        cert.touch()
        proceed = threading.Event()

        def slow_check(*args):
            assert args == ("classroom/start.py", "--check")
            assert proceed.wait(10)
            return subprocess.CompletedProcess([], 0, "Existing classroom verified")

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
        expect(page.locator("#blank-help")).to_be_hidden()
        expect(page.locator("#trust")).not_to_be_checked()
        expect(page.locator("#open")).to_be_hidden()
        page.locator("#trust").check()
        expect(page.locator("#open")).to_be_visible()
        page.clock.fast_forward((wizard.IDLE + 1) * 1000)
        expect(page.locator("#open")).to_be_hidden()
        expect(page.locator("#report")).to_have_text("")
        assert page.locator("#certificate").get_attribute("href") is None
        page.reload()
        expect(page.locator("h1")).to_have_text("Reopen the launcher")
        expect(page.locator("#check")).to_be_hidden()
        page.close()
        server.session.stage = "done"
        worker.join(timeout=3)
        assert not worker.is_alive()


with (tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home, XDG_DATA_HOME=""),
      patch.object(wizard, "public_copy", return_value="fictional certificate"), sync_playwright() as driver):
    browser = getattr(driver, os.environ.get("LAMP_BROWSER", "chromium")).launch()
    with patch.object(wizard, "run", return_value=subprocess.CompletedProcess([], 0, facts() + "SHA-256 " + "AA:"*32)):
        for offline in [False, True]:
            exercise(browser, offline)
    check_paused(browser)
    check_return(browser)
    browser.close()
