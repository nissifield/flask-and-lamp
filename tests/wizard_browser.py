"""Drive the browser wizard without starting a classroom or changing trust."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import wizard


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
        expect(page.locator("[value=blank]")).to_be_checked()
        expect(page.locator("[disabled][type=checkbox]")).not_to_be_checked()
        if offline:
            expect(page.locator("#trial")).to_be_hidden()
        else:
            page.locator("[value=demo]").check()
            expect(page.locator("#install")).to_have_text("Set up demo classroom")
        for selector in ["#install", "#trust"]:
            expect(page.locator(selector)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator(selector).focus()
            page.keyboard.press("Space")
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
        expect(page.locator("#blank-help")).to_be_hidden()
        expect(page.locator("#trust")).not_to_be_checked()
        expect(page.locator("#open")).to_be_hidden()
        page.locator("#trust").check()
        expect(page.locator("#open")).to_be_visible()
        page.clock.fast_forward((wizard.IDLE + 1) * 1000)
        expect(page.locator("#open")).to_be_hidden()
        expect(page.locator("#report")).to_have_text("")
        page.reload()
        expect(page.locator("h1")).to_have_text("Reopen the launcher")
        expect(page.locator("#check")).to_be_hidden()
        page.close()
        server.session.stage = "done"
        worker.join(timeout=3)
        assert not worker.is_alive()


with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home, XDG_DATA_HOME=""), sync_playwright() as driver:
    browser = getattr(driver, os.environ.get("LAMP_BROWSER", "chromium")).launch()
    with patch.object(wizard, "run", return_value=subprocess.CompletedProcess([], 0, "SHA-256 " + "AA:"*32)):
        for offline in [False, True]:
            exercise(browser, offline)
    check_return(browser)
    browser.close()
