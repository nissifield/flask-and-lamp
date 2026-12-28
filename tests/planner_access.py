"""Reach the last goal and selected work from a keyboard without changing any record."""
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from parent import start, validate


def sample():
    goals = [dict(task=f"Practice task {i}", target="2028-12-11", stage="Practising")
             for i in range(1, 47)]
    goals[-1]["records"] = [dict(ref="Trial two", date="2028-12-10", kind="Paper",
                                 status="Reviewed", score=0, feedback="Repeat the count",
                                 note="Private storage", next="", role="Parent", followup="")]
    return validate(dict(people=[
        dict(name="Ari", goals=goals, devices=[], lists=[], pauses=[]),
        dict(name="Lou", goals=[], devices=[], lists=[], pauses=[])], lists=[]))


def check(page, directory):
    path = Path(directory) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    saved = json.dumps(sample()).encode()
    path.write_bytes(saved)
    path.chmod(0o600)
    server, link = start()
    picker = page.locator("#jump-to")

    def jump(value, focus):
        picker.select_option(value)
        page.press("#planner-jump button", "Enter")
        expect(page.locator(focus)).to_be_focused()

    try:
        page.goto(link)
        expect(picker).to_have_accessible_name("Jump to · Ari")
        page.keyboard.press("Tab")
        expect(page.locator("#logout")).to_be_focused()
        page.keyboard.press("Tab")
        expect(picker).to_be_focused()
        picker.press("End")
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        expect(page.locator("#goal-task-45")).to_be_focused()
        expect(page.locator("#goal-task-45")).to_have_accessible_name("Milestone 46")
        jump("progress-export", "#progress-export")
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        expect(picker).to_be_focused()
        jump("week-panel", "#week-panel > summary")
        jump("work-ref", "#work-ref")
        page.fill("#work-ref", "Private draft")
        jump("work-history-title", "#work-history-title")
        action = page.get_by_role("button", name="Edit record", exact=True)
        expect(action).to_have_accessible_description("Select Trial two · Practice task 46")
        page.once("dialog", lambda dialog: dialog.dismiss())
        action.press("Enter")
        expect(page.locator("#work-ref")).to_have_value("Private draft")
        page.once("dialog", lambda dialog: dialog.accept())
        action.press("Enter")
        expect(page.locator("#work-ref")).to_have_value("Trial two")
        page.check("#work-list input")
        jump("work-recipient", "#work-recipient")
        expect(page.locator("#work-export")).to_be_enabled()
        for zoom in ("100%", "200%"):
            page.evaluate("z => document.documentElement.style.zoom = z", zoom)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), zoom
        page.evaluate("document.documentElement.style.zoom = '100%'")
        page.emulate_media(media="print")
        expect(page.locator("#workspace")).to_be_hidden()
        assert "Private planner" in page.evaluate("getComputedStyle(document.body,'::before').content")
        assert "Private storage" not in page.locator("body").inner_text()
        page.emulate_media(media="screen")
        jump("people", "#people button[aria-current]")
        page.locator("#people button").last.press("Enter")
        expect(picker).to_have_accessible_name("Jump to · Lou")
        expect(picker).not_to_contain_text("Practice task")
        expect(picker.locator('option[value="progress-export"]')).to_have_count(0)
        jump("task", "#task")
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert "Practice task" not in page.content() and path.read_bytes() == saved
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport=dict(width=320, height=760))
        with patch.dict(os.environ, HOME=home):
            check(page, home)
        browser.close()
    print("Planner shortcuts, private printing, keyboard focus and draft protection passed")
