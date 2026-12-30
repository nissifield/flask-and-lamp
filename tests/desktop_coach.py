"""Installed planners must never open Coach in an untrusted profile or the wrong classroom."""
from datetime import date
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
from present import planner


def check(browser, folder, family):
    folder.mkdir(mode=0o700, parents=True)
    if not family:
        (folder / "session.json").touch()
    for returning in (False, True):
        with planner(folder, family=family) as link:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(link)
            if family and not returning:
                page.fill("#person", "Pat")
                page.press("#add-person button", "Enter")
            expect(page.locator("#heading")).to_have_text("Pat" if family else "Alex")
            page.press("#learning > summary", "Enter")
            if family and not returning:
                page.fill("#task", "First milestone")
                page.fill("#target", date.today().isoformat())
                with page.expect_response(lambda r: r.url.endswith("/save") and r.status == 200):
                    page.press("#add-goal button", "Enter")
            page.press("#portfolio > summary", "Enter")
            page.press("#coach-check > summary", "Enter")
            notice = page.locator("#coach-local")
            expect(notice).to_be_visible()
            expect(notice).to_contain_text("Reopen classroom" if family else "fictional classroom tab")
            expect(notice).to_contain_text("Parent planner" if family else "sign in as parent")
            expect(page.locator("#coach-local a, #coach-link-panel, #coach-address, #coach-report-link")).to_have_count(0)
            # The manual comparison form remains usable without the address controls.
            page.fill("#coach-task", "First attempt")
            page.press("#coach-clear", "Enter")
            expect(page.locator("#coach-task")).to_have_value("")
            assert not errors, errors
            page.close()


if __name__ == "__main__":
    # Resolve the installed Chromium executable before isolating the family home.
    with sync_playwright() as pw, TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        browser = pw.chromium.launch()
        check(browser, Path(home) / ".local/share/flask-and-lamp", True)
        check(browser, Path(home) / "example", False)
        browser.close()
    print("Family and example Coach guidance passed on first use and reopen")
