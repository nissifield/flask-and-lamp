"""Parent-reviewed one-day handover. No upload, progress sync or personal data."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from playwright.sync_api import expect, sync_playwright
from parent import start, validate


def check(page, home):
    names = ["Ari", "Lou"]
    people = [dict(name=n, goals=[], devices=[], lists=[], pauses=[]) for n in names]
    people[0]["paperwork"] = "ph-school"
    def task(title, name="", day=1, done=False, optional=False):
        return dict(task=title, name=name, day=day, optional=optional, mode="Independent",
                    minutes=25, material="Private supply note", done=done)
    week = dict(start="2028-02-28", days=[0, 1], review=1, tasks=[
        task("Test the bridge"), task("Draw the span", "Ari"), task("Other work", "Lou"),
        task("Old", done=True), task("Monday", day=0), task("Extra", optional=True),
        task("Visit https://example.org")])
    file = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    file.parent.mkdir(mode=0o700, parents=True)
    saved = json.dumps(validate(dict(people=people, lists=[], week=week, paperwork="au-vic"))).encode()
    file.write_bytes(saved)
    file.chmod(0o600)
    server, link = start()
    try:
        page.goto(link)
        page.click("#week-panel > summary")
        page.click("#teach-copy > summary")
        expect(page.locator("#teach-copy-form")).to_be_hidden()
        page.select_option("#teach-person", "Ari")
        page.select_option("#teach-view", "1")
        page.check("#teach-short")
        page.locator("#teach-copy > summary").press("Enter")
        picks = page.locator("#teach-pick")
        expect(picks.locator("input")).to_have_count(3)
        for excluded in ("Other work", "Monday", "Old", "Extra", "Private"):
            expect(picks).not_to_contain_text(excluded)
        picks.locator("input").last.check()
        review = page.locator("#teach-copy-checked")
        expect(review).to_be_disabled()
        picks.locator("input").last.uncheck()
        picks.locator("input").first.check()
        picks.locator("input").nth(1).check()
        page.fill("#teach-assessment", "Explain on Thursday")
        page.fill("#teach-feedback", "name@example.org")
        expect(review).to_be_disabled()
        page.fill("#teach-feedback", "0412 345 678")
        expect(review).to_be_disabled()
        page.fill("#teach-feedback", "Good work")
        review.check()
        page.fill("#teach-feedback", "Good work 🌱")
        expect(review).not_to_be_checked()
        save = page.locator("#teach-copy-save")
        expect(save).to_be_disabled()
        review.check()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_download() as pending:
            save.press("Enter")
        copy = pending.value
        assert copy.suggested_filename == "my-lamp-day.json"
        document = copy.path().read_text()
        assert json.loads(document) == dict(schema="my-lamp-day-1", day="2028-02-29",
            tasks=[dict(title=t, minutes=25) for t in ("Test the bridge", "Draw the span")],
            assessment="Explain on Thursday", feedback="Good work 🌱")
        expect(save).to_be_disabled()
        page.evaluate("window.LampNative={close:()=>{},save:(name,text)=>window.dayFile=[name,text]}")
        review.check()
        save.click()
        assert page.evaluate("window.dayFile") == [copy.suggested_filename, document.strip()]
        page.select_option("#teach-person", "Lou")
        page.click("#teach-copy > summary")
        expect(page.locator("#teach-feedback")).to_have_value("")
        expect(picks).not_to_contain_text("Draw the span")
        expect(review).to_be_disabled()
        expect(page.locator("#teach-copy-preview")).not_to_contain_text("Good work")
        page.click("#logout")
        expect(page.locator("#workspace")).to_be_hidden()
        assert file.read_bytes() == saved
        return document
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with sync_playwright() as pw, TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        browser = pw[os.environ.get("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport={"width": 320, "height": 740})
        page.set_default_timeout(5000)
        check(page, home)
        browser.close()
    print("One-day transfer, privacy and reset passed")
