"""Upgrade a full three-term plan and rehearse four terms with a second learner."""
import json
import os
from datetime import date, timedelta
from pathlib import Path
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from held_route import expect_held_route
from parent import ROOT, start, validate
import sys

sys.path.insert(0, str(ROOT / "classroom"))
from week_templates import TERMS, extract


def prior_plan():
    goals = []
    for term in TERMS[:3]:
        for i, row in enumerate(extract(ROOT / "portal" / term), 1):
            goals.append(dict(task=f"{row[4]} · Week {i} · {row[5]}", stage="Complete",
                              target=str(date(2028, 1, 7) + timedelta(weeks=len(goals)))))
    for i in range(6):
        goals.append(dict(task=f"Individual project {i + 1}", stage="Practising", target="2028-10-13"))
    first = dict(ref="Bridge, first try", date="2028-01-20", kind="Paper", status="Needs revision",
                 score=None, feedback="Control the gap", note="Private drawer", next="Repeat the test",
                 role="Learner", followup="2028-01-21")
    goals[2]["records"] = [first, dict(first, ref="Revised test", date="2028-01-21", status="Reviewed")]
    assert len(goals) == 36
    return validate(dict(lists=[], people=[
        dict(name="Sam", devices=[], lists=[], pauses=[], goals=goals),
        dict(name="Robin", devices=[], lists=[], pauses=[], goals=[])]))


def open_term(page):
    page.press("#learning > summary", "Enter")
    page.press("#term-plan > summary", "Enter")


def rehearse(page, path):
    prior = prior_plan()
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(prior))
    path.chmod(0o600)
    before = path.read_bytes()
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Sam")
        open_term(page)
        terms = page.locator("#review-term option").all_text_contents()
        assert terms == ["Willow Bend", "Harbour Lights", "The Clockwork Fair", "Mountain Mail"]
        expect(page.locator("#goal-spaces")).to_contain_text("10 of 46")
        page.select_option("#review-term", terms[-1])
        page.fill("#first-review", "2028-09-01")
        page.press("#term-holidays summary", "Enter")
        field = page.get_by_label("Weeks off before week 5", exact=True)
        add = page.locator("#add-term button")
        for invalid in ("-1", "0.5", "9999999"):
            field.fill(invalid)
            expect(add).to_be_disabled()
            expect(page.locator("#term-preview li")).to_have_count(0)
        field.fill("2")
        preview = page.locator("#term-preview li")
        expect(preview).to_have_count(10)
        expect(preview.nth(3)).to_contain_text("2028-09-22")
        expect(preview.nth(4)).to_contain_text("2028-10-13")
        expect(preview.last).to_contain_text("2028-11-17")
        expect(page.locator("#term-status")).to_contain_text("0 spaces will remain")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert path.read_bytes() == before

        held = []
        page.route("**/save", lambda route: held.append(route), times=1)
        with expect_held_route(page, "**/save", held):
            add.press("Enter")
        held.pop().abort()
        expect(page.locator("#message")).not_to_be_empty()
        assert path.read_bytes() == before
        expect(page.locator("#goal-spaces")).to_contain_text("10 of 46")
        add.press("Enter")
        expect(page.locator("#goal-spaces")).to_contain_text("0 of 46")
        expect(page.locator("#add-goal button")).to_be_disabled()
        saved = json.loads(path.read_text())
        assert saved["people"][0]["goals"][:36] == prior["people"][0]["goals"]
        assert len(saved["people"][0]["goals"]) == 46
        assert saved["people"][1] == prior["people"][1]
        page.press("#term-plan > summary", "Enter")
        page.select_option("#review-term", terms[-1])
        expect(add).to_be_disabled()
        expect(page.locator("#term-status")).to_contain_text("already has Mountain Mail")
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
    finally:
        server.terminate()
        server.wait()

    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Sam")
        expect(page.locator("#goal-target-45")).to_have_value("2028-11-17")
        page.press("#learning > summary", "Enter")
        with page.expect_download() as event:
            page.click("#progress-export")
        summary = event.value.path().read_text()
        assert "Mountain Mail · 0 of 10 complete" in summary
        assert "Willow Bend · 10 of 10 complete" in summary
        assert not any(s in summary for s in ("Robin", "Private drawer", "Control the gap"))
        page.locator("#people button").last.click()
        open_term(page)
        expect(page.locator("#first-review")).to_have_value("")
        expect(page.locator("#term-breaks input").nth(3)).to_have_value("0")
        for n, index in enumerate((3, 1, 0, 2)):
            page.select_option("#review-term", terms[index])
            start_day = date(2028, 1, 7) + timedelta(weeks=12*n)
            page.fill("#first-review", str(start_day))
            page.press("#add-term button", "Enter")
            expect(page.locator("#goal-target-" + str(n*10))).to_have_value(str(start_day))
            page.press("#term-plan > summary", "Enter")
        expect(page.locator("#goal-spaces")).to_contain_text("6 of 46")
        end = json.loads(path.read_text())
        assert end["people"][0] == saved["people"][0]
        robin = end["people"][1]["goals"]
        assert len(robin) == 40 and all(g["stage"] == "Planned" and not g.get("records") for g in robin)
        assert path.stat().st_size < 1024 * 1024
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert "Private drawer" not in page.content()
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport={"width": 320, "height": 760})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        with patch.dict(os.environ, HOME=home):
            rehearse(page, Path(home) / ".local/share/flask-and-lamp/parent/plan.json")
        assert not errors, errors
        browser.close()
    print("Four-term plan, interruption, holiday, restart and sibling checks passed")
