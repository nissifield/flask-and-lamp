"""Rehearse a private handover across two full teaching years and two learners."""
import json
import os
import sys
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from held_route import expect_held_route
from parent import ROOT, start, validate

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
    revision = dict(first, ref="Revised test", date="2028-01-21", status="Reviewed", score=70,
                    declaration=dict(use="Unsure", contribution="Private explanation",
                                     description="Paper source", links=[]))
    goals[2]["records"] = [first, revision]
    goals[30]["records"] = [dict(first, date="2028-10-12", followup="2028-10-13",
                                ref="Practice model", score=0, note="Private model notes")]
    assert len(goals) == 36
    week = dict(start="2029-01-29", days=[0, 3], review=3, tasks=[
        dict(name="Sam", task="Private appointment", material="", day=3, mode="Fixed",
             optional=False, done=False, minutes=25)])
    return validate(dict(lists=[], week=week, people=[
        dict(name="Sam", devices=[], lists=[], pauses=[], goals=goals),
        dict(name="Robin", devices=[], lists=[], pauses=[], goals=[])]))


def open_term(page):
    page.press("#learning > summary", "Enter")
    page.press("#term-plan > summary", "Enter")


def next_review(page, path):
    """Select one return for an end-of-year copy, then begin a fresh goal."""
    page.press("#portfolio > summary", "Enter")
    for index, day, task, state in [
        (9, "2028-03-10", "Lost sheet", "Unreturned"),
        (10, "2028-03-31", "Harbour draft", "Attempted"),
        (39, "2028-11-17", "Final model", "Reviewed"),
    ]:
        page.select_option("#work-goal", str(index))
        page.fill("#work-ref", task)
        page.fill("#work-date", day)
        page.select_option("#work-status", state)
        if state == "Reviewed":
            page.fill("#work-score", "82")
            page.fill("#work-note", "Private shelf")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Saved " + task)
    expect(page.locator("#work-count")).to_have_text("3 records shown")
    page.locator("#work-list article").filter(has_text="Final model").locator("input").check()
    page.check("#work-tasks")
    page.check("#work-marks")
    with page.expect_download() as event:
        page.click("#work-export")
    report = event.value.path().read_text()
    assert "Final model" in report and "82%" in report
    assert not any(x in report for x in ("Private shelf", "Lost sheet", "Harbour draft", "Sam", "Robin"))
    before = json.loads(path.read_text())["people"]
    page.fill("#task", "New year design review")
    page.fill("#target", "2029-01-12")
    page.press("#add-goal button", "Enter")
    expect(page.locator("#goal-target-40")).to_have_value("2029-01-12")
    after = json.loads(path.read_text())["people"]
    assert after[0] == before[0]
    goals = after[1]["goals"]
    assert goals[:-1] == before[1]["goals"]
    assert goals[39]["records"][0]["score"] == 82
    assert goals[-1]["stage"] == "Planned" and not goals[-1].get("records")


def interrupt_save(page, path, button):
    """Simulate loss of the connection before the private plan reaches the server."""
    before = path.read_bytes()
    held = []
    page.route("**/save", lambda route: held.append(route), times=1)
    with expect_held_route(page, "**/save", held):
        button.press("Enter")
    held.pop().abort()
    expect(page.locator("#message")).not_to_be_empty()
    assert path.read_bytes() == before


def handover(page, path, terms):
    """Carry only two unfinished projects. Keep the earlier period intact."""
    page.locator("#people button").first.press("Enter")
    expect(page.locator("#heading")).to_have_text("Sam")
    page.press("#learning > summary", "Enter")
    page.press("#period-start > summary", "Enter")
    first, upcoming = "2028-01-01", "2029-02-01"
    before = path.read_bytes()
    page.fill("#period-first", first)
    page.fill("#period-next", upcoming)
    page.press('#period-pending input[value="30"]', "Space")
    page.press("#period-cancel", "Enter")
    expect(page.locator("#period-start > summary")).to_be_focused()
    assert path.read_bytes() == before
    page.press("#period-start > summary", "Enter")
    expect(page.locator("#period-next")).to_have_value("")
    page.fill("#period-first", first)
    page.fill("#period-next", first)
    expect(page.locator("#period-commit")).to_be_disabled()
    page.fill("#period-next", upcoming)
    choices = page.locator("#period-pending input")
    # Thirty completed milestones are ineligible. Leave most unfinished work behind too.
    expect(choices).to_have_count(16)
    assert choices.evaluate_all("inputs => inputs.every(i => !i.checked && Number(i.value) >= 30)")
    for i in (30, 32):
        page.press(f'#period-pending input[value="{i}"]', "Space")
    expect(page.locator("#period-preview")).to_contain_text("Sam · 2 milestones")
    expect(page.locator("#period-preview")).to_contain_text("44 spaces")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert path.read_bytes() == before
    old, sibling = json.loads(path.read_text())["people"]
    commit = page.locator("#period-commit")
    interrupt_save(page, path, commit)
    expect(page.locator("#period-next")).to_have_value(upcoming)
    expect(page.locator("#period-pending input:checked")).to_have_count(2)
    expect(page.locator("#goal-spaces")).to_contain_text("0 of 46")
    commit.press("Enter")
    expect(page.locator("#period-current")).to_contain_text(upcoming)
    expect(page.locator("#period-current")).to_be_focused()
    expect(page.locator("#goal-spaces")).to_contain_text("44 of 46")
    current, other = json.loads(path.read_text())["people"]
    assert other == sibling
    assert json.loads(path.read_text())["week"] == json.loads(before)["week"]
    assert current["period"] == upcoming
    assert current["history"] == [dict(period=first, goals=old["goals"])]
    carried = current["goals"]
    assert [g["task"] for g in carried] == [old["goals"][i]["task"] for i in (30, 32)]
    assert all(g["target"] == upcoming and g["stage"] == "Planned" and not g.get("records") for g in carried)
    expect(page.locator("#work-list article")).to_have_count(0)

    # A February start allows the fourth term to end in the following calendar year.
    for n, term in enumerate(terms):
        page.press("#term-plan > summary", "Enter")
        page.select_option("#review-term", term)
        start_day = date.fromisoformat(upcoming) + timedelta(weeks=13*n)
        page.fill("#first-review", str(start_day))
        expect(page.locator("#term-preview li")).to_have_count(10)
        page.press("#add-term button", "Enter")
        expect(page.locator(f"#goal-target-{2+n*10}")).to_have_value(str(start_day))
    expect(page.locator("#goal-target-41")).to_have_value("2030-01-03")
    page.press("#term-plan > summary", "Enter")
    page.select_option("#review-term", terms[0])
    expect(page.locator("#add-term button")).to_be_disabled()
    expect(page.locator("#term-status")).to_contain_text("already has Willow Bend")
    page.press("#term-plan > summary", "Enter")
    for i in range(4):
        page.fill("#task", f"Second year project {i+1}")
        page.fill("#target", "2030-01-15")
        page.press("#add-goal button", "Enter")
        expect(page.locator(f"#goal-task-{42+i}")).to_have_value(f"Second year project {i+1}")
    expect(page.locator("#add-goal button")).to_be_disabled()

    # Same edition name in a repeated term, but new work, mark and feedback.
    page.press("#portfolio > summary", "Enter")
    page.select_option("#work-goal", "4")
    page.fill("#work-ref", "Revised test")
    page.fill("#work-date", "2029-02-15")
    page.fill("#work-score", "92")
    page.fill("#work-feedback", "New bridge trial")
    page.press("#work-save", "Enter")
    expect(page.locator("#work-message")).to_have_text("Saved Revised test")
    saved, other = json.loads(path.read_text())["people"]
    assert other == sibling and saved["history"] == current["history"]
    assert len(saved["goals"]) == 46 and saved["goals"][:2] == carried
    assert saved["goals"][4]["task"] == old["goals"][2]["task"]
    assert saved["goals"][4]["records"][0]["score"] == 92
    return saved, sibling


def selected_copy(page, row):
    page.press(row + " input[type=checkbox]", "Space")
    page.press("#work-tasks", "Space")
    page.press("#work-marks", "Space")
    expect(page.locator("#work-sharing input:checked")).to_have_count(0)
    page.press("#work-sharing input[id$=-feedback]", "Space")
    with page.expect_download() as event:
        page.press("#work-export", "Enter")
    text = event.value.path().read_text().strip()
    assert text == page.locator("#work-preview").text_content()
    assert "Revised test" in text
    for omitted in ("Bridge, first try", "Private drawer", "Private explanation", "Private shelf",
                    "Private model notes", "Private appointment", "Sam", "Robin", "Final model"):
        assert omitted not in text
    return text


def correct_previous(page, path, saved, sibling):
    """After a restart, correct a past attempt without affecting the current one."""
    page.press("#learning > summary", "Enter")
    view = page.locator("#period-view")
    expect(view).to_have_value("")
    expect(page.locator("#period-current")).to_contain_text("2029-02-01")
    # Dismissing keeps the unsaved edit and the period. Accepting drops only the draft.
    page.fill("#goal-task-4", "Unsaved milestone")
    page.once("dialog", lambda dialog: dialog.dismiss())
    view.select_option("2028-01-01")
    expect(view).to_have_value("")
    expect(page.locator("#goal-task-4")).to_have_value("Unsaved milestone")
    page.once("dialog", lambda dialog: dialog.accept())
    view.select_option("2028-01-01")
    expect(view).to_have_value("2028-01-01")
    view.select_option("")
    expect(page.locator("#goal-task-4")).to_have_value(saved["goals"][4]["task"])
    page.press("#portfolio > summary", "Enter")
    expect(page.locator("#work-list article")).to_have_count(1)
    page.check("#work-row-4-0 input")
    page.fill("#work-note", "Unsaved new period note")
    page.once("dialog", lambda dialog: dialog.dismiss())
    view.select_option("2028-01-01")
    expect(view).to_have_value("")
    expect(page.locator("#work-note")).to_have_value("Unsaved new period note")
    expect(page.locator("#work-export")).to_be_enabled()
    page.once("dialog", lambda dialog: dialog.accept())
    view.select_option("2028-01-01")
    expect(view).to_be_focused()
    expect(page.locator("#portfolio")).not_to_have_attribute("open", "")
    expect(page.locator("#term-plan")).to_be_hidden()
    expect(page.locator("#add-goal")).to_be_hidden()
    expect(page.locator("#work-export")).to_be_disabled()
    expect(page.locator("#work-note")).to_have_value("")
    expect(page.locator("#goal-target-45")).to_have_value("2028-11-17")
    page.press("#portfolio > summary", "Enter")
    expect(page.locator("#work-count")).to_have_text("3 records shown")
    revision = page.locator("#work-row-2-1")
    expect(revision).to_contain_text("Private drawer")
    expect(revision).to_contain_text("Private explanation")
    expect(page.get_by_role("button", name="Plan next step")).to_have_count(0)
    revision.get_by_role("button", name="Edit record").press("Enter")
    expect(page.locator("#work-score")).to_have_value("70")
    page.fill("#work-score", "73")
    page.fill("#work-feedback", "Earlier trial corrected")
    page.press("#work-save", "Enter")
    expect(revision).to_contain_text("Earlier trial corrected")
    expect(view).to_have_value("2028-01-01")
    expected = deepcopy(saved)
    expected["history"][0]["goals"][2]["records"][1].update(score=73, feedback="Earlier trial corrected")
    assert json.loads(path.read_text())["people"] == [expected, sibling]
    before = path.read_bytes()
    old = selected_copy(page, "#work-row-2-1")
    assert "73%" in old and "Earlier trial corrected" in old
    assert "92%" not in old and "New bridge trial" not in old
    with page.expect_download() as earlier:
        page.press("#progress-export", "Enter")
    report = earlier.value.path().read_text()
    assert "Teaching year starting 2028-01-01" in report
    assert "Willow Bend · 10 of 10 complete" in report and "Second year project" not in report
    view.select_option("")
    expect(page.locator("#work-export")).to_be_disabled()
    expect(page.locator("#work-preview")).not_to_contain_text("Earlier trial corrected")
    page.press("#portfolio > summary", "Enter")
    fresh = selected_copy(page, "#work-row-4-0")
    assert "92%" in fresh and "New bridge trial" in fresh
    assert "73%" not in fresh and "Earlier trial corrected" not in fresh
    with page.expect_download() as current:
        page.press("#progress-export", "Enter")
    report = current.value.path().read_text()
    assert "Teaching year starting 2029-02-01" in report
    assert "Willow Bend · 0 of 10 complete" in report and "Second year project 4" in report
    assert "Individual project 2" not in report and "Private drawer" not in report
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    view.select_option("2028-01-01")
    page.locator("#people button").last.press("Enter")
    expect(page.locator("#heading")).to_have_text("Robin")
    expect(page.locator("#work-list")).to_contain_text("Final model")
    assert "Earlier trial corrected" not in page.content() and "Private drawer" not in page.content()
    assert path.read_bytes() == before
    page.press("#logout", "Enter")
    expect(page.locator("#locked")).to_be_visible()
    for text in ("New bridge trial", "Private shelf", "Earlier trial corrected", "Private drawer"):
        assert text not in page.content()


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

        interrupt_save(page, path, add)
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
        next_review(page, path)
        current, sibling = handover(page, path, terms)
        assert path.stat().st_size < 1024 * 1024
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert "Private drawer" not in page.content()
    finally:
        server.terminate()
        server.wait()

    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Sam")
        correct_previous(page, path, current, sibling)
        assert json.loads(path.read_text())["week"] == prior["week"]
    finally:
        server.terminate()
        server.wait()


def oversized_handover(page, path):
    """Use multibyte text to cross the save limit in bytes, not character count."""
    def encode(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    archived = [dict(task=f"Project {i}", target="2028-11-01", stage="Complete", records=[])
                for i in range(46)]
    goals = [dict(task=f"Draft {i} " + "星" * 108, target="2029-02-28", stage="Planned")
             for i in range(6)]
    person = dict(name="Lou", devices=[], lists=[], pauses=[], goals=goals, period="2029-02-01",
                  history=[dict(period="2028-01-01", goals=archived)])
    plan = dict(people=[person], lists=[])
    # Leave enough room for one repeated goal but not six. Every record is valid.
    limit = 1024 * 1024
    remaining = limit - 600 - len(encode(plan))
    for goal in archived:
        for i in range(24):
            entry = dict(ref=f"Return {i}", date="2028-10-11", status="Reviewed", kind="Paper",
                         note="記" * 240, score=None, feedback="返" * 60, role="Parent", next="", followup="")
            cost = len(encode(entry)) + (1 if i else 0)
            if cost > remaining:
                break
            goal["records"].append(entry)
            remaining -= cost
    before = encode(validate(plan))
    assert 600 <= limit - len(before) < 2000
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_bytes(before)
    path.chmod(0o600)
    saves = []
    page.on("request", lambda req: saves.append(req.method) if req.url.endswith("/save") else None)
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#heading")).to_have_text("Lou")
        page.press("#learning > summary", "Enter")
        page.press("#period-start > summary", "Enter")
        expect(page.locator("#period-first")).to_be_disabled()
        expect(page.locator("#period-first")).to_have_value("2029-02-01")
        page.fill("#period-next", "2030-02-01")
        choices = page.locator("#period-pending input")
        for i in range(6):
            choices.nth(i).press("Space")
        page.press("#period-commit", "Enter")
        expect(page.locator("#message")).to_contain_text("exceeds 1 MiB. Nothing was saved.")
        assert not saves and path.read_bytes() == before
        expect(page.locator("#period-pending input:checked")).to_have_count(6)
        for i in range(1, 6):
            choices.nth(i).press("Space")
        page.press("#period-commit", "Enter")
        expect(page.locator("#period-current")).to_contain_text("2030-02-01")
        assert saves == ["POST"]
        saved = json.loads(path.read_text())["people"][0]
        assert saved["history"] == person["history"] + [dict(period=person["period"], goals=goals)]
        assert saved["goals"] == [dict(goals[0], target="2030-02-01")]
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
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
        with tempfile.TemporaryDirectory() as isolated, patch.dict(os.environ, HOME=isolated):
            oversized_handover(page, Path(isolated) / ".local/share/flask-and-lamp/parent/plan.json")
        assert not errors, errors
        browser.close()
    print("Two full periods, interrupted saves, historical correction, exports and sibling checks passed")
