"""Swap unfinished tasks for one child and print only the selected work."""
import json
import os
from pathlib import Path
import re
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from parent import start, validate


def check(page, home, engine):
    def task(title, day, mode="Independent", learner="Finch", done=False):
        return dict(name=learner, day=day, task=title, mode=mode, minutes=12, optional=False,
                    done=done, material="Folder " + title)

    week = dict(start="2028-03-06", days=[0, 1], review=1, tasks=[
        task("Bridge", 0), task("Nature walk", 1, "Adult help"),
        task("Museum", 0, "Fixed"), task("Story", 0, "Together", ""),
        task("Hidden", 0, "Adult help", "Pipit"), task("Returned", 0, done=True)])
    people = [dict(name=n, goals=[], devices=[], lists=[], pauses=[]) for n in ["Finch", "Pipit"]]
    data = validate(dict(people=people, lists=[], week=week))
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    path.write_text(json.dumps(data))
    path.chmod(0o600)
    server, link = start()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    try:
        page.goto(link)
        page.click("#week-panel > summary")
        page.select_option("#teach-person", "Finch")
        page.select_option("#teach-view", "0")
        page.click("#teach-swap summary")
        expect(page.locator("#teach-swap-first option")).to_have_count(2)
        page.select_option("#teach-swap-first", "0")
        expect(page.locator("#teach-swap-second option")).to_have_count(2)
        page.select_option("#teach-swap-second", "1")
        preview = page.locator("#teach-swap-preview")
        for expected in ["48 min", "12 min", "Museum", "separate adult help"]:
            expect(preview).to_contain_text(expected)
        expect(preview).not_to_contain_text("Hidden")
        assert json.loads(path.read_text()) == data
        page.click("#teach-swap-apply")
        expect(page.locator("#teach-note")).to_contain_text("swapped")
        assert [t["day"] for t in json.loads(path.read_text())["week"]["tasks"]] == [1, 0, 0, 0, 0, 0]
        page.click("#teach-undo")
        expect(page.locator("#teach-note")).to_contain_text("undone")
        assert json.loads(path.read_text()) == data
        page.click("#teach-paper summary")
        choices = page.locator("#teach-paper-pick input")
        for box in choices.all():
            box.check()
        expect(page.locator("#teach-paper-checked")).to_be_disabled()
        choices.last.uncheck()
        page.check("#teach-paper-checked")
        choices.nth(1).uncheck()
        expect(page.locator("#teach-paper-print")).to_be_disabled()
        choices.nth(1).check()
        expect(page.locator("#teach-paper-preview")).to_be_visible()
        assert page.locator("#teach-paper-preview").evaluate(
            "el => el.scrollHeight <= el.clientHeight && el.scrollWidth <= el.clientWidth")
        page.check("#teach-paper-checked")
        page.evaluate("window.print = () => {window.printed=document.body.innerText}")
        page.click("#teach-paper-print")
        text = page.evaluate("window.printed")
        assert "Folder Bridge" in text and "Story" in text and "Museum" in text
        assert not any(s in text for s in ["Finch", "Pipit", "Returned", "Hidden", "Nature walk", "Sign out"])
        expect(page.locator("#teach-paper-print")).to_be_disabled()
        if engine == "chromium":
            page.evaluate("""() => {const p=document.createElement('pre'); p.id='handover-print';
              p.textContent=window.printed;document.body.append(p);document.body.classList.add('print-handover');}""")
            pdf = page.pdf(format="A4", tagged=True)
            assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
            page.evaluate("document.querySelector('#handover-print').remove();document.body.classList.remove('print-handover')")
        page.select_option("#teach-person", "Pipit")
        expect(page.locator("#teach-paper-pick")).not_to_contain_text("Bridge")
        expect(page.locator("#teach-paper-preview")).not_to_contain_text("Museum")
        expect(page.locator("#teach-swap-preview")).not_to_contain_text("Bridge")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.click("#logout")
        expect(page.locator("#locked")).to_be_visible()
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        browser = pw[engine].launch()
        check(browser.new_page(viewport={"width": 320, "height": 760}), home, engine)
        browser.close()
    print("Selected short day, two-day swap, isolation and undo passed")
