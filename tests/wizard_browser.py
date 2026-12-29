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
        page.locator("#finish").click()
        expect(page.locator("h1")).to_have_text("Setup closed")
        worker.join(timeout=3)
        assert not worker.is_alive()
        page.close()


with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home), sync_playwright() as driver:
    browser = getattr(driver, os.environ.get("LAMP_BROWSER", "chromium")).launch()
    with patch.object(wizard, "run", return_value=subprocess.CompletedProcess([], 0, "SHA-256 " + "AA:"*32)):
        for offline in [False, True]:
            exercise(browser, offline)
    browser.close()
