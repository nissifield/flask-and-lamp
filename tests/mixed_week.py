"""Rehearse one bridge week in a disposable planner. No network devices or real learners."""
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from parent import start

# The BR1-C reading adjustment changes the delivery and preserves the maths.
GROUP = [
    ("Sam", "BR1-A", "Pair two rows and explain the extra pencil", "Adult help", 10,
     "I paired two and had one left for folded.",
     "You matched two pairs and found the extra pencil.", "Compare rows of three and five."),
    ("Robin", "BR1-B", "Find equal overlaps and hold the gap fixed", "Independent", 15,
     "Each end is 2 cm. Trial two favours the fold by one pencil.",
     "Your two ends match.", "Repeat with the same gap and paper."),
    ("Jules", "BR1-C", "Calculate both means and challenge a claim", "Adult help", 20,
     "Read aloud. Means 1 1/3 and 3 2/3, difference 2 1/3. Kit’s largest load of four exceeds the mean. The 8 cm and 10 cm gaps differ.",
     "You distinguished a mean from a single load.", "What if both trials reach six?"),
]


def open_panel(page, panel):
    if not page.locator(panel).evaluate("node => node.open"):
        page.press(panel + " > summary", "Enter")


def prepare(page):
    for name, code, task, *_ in GROUP:
        page.fill("#person", name)
        page.press("#person", "Enter")
        expect(page.locator("#heading")).to_have_text(name)
        open_panel(page, "#learning")
        page.fill("#task", f"{code} · {task}")
        page.fill("#target", "2028-03-10")
        page.press("#add-goal button", "Enter")
        expect(page.locator("#goal-task-0")).to_have_value(f"{code} · {task}")

    open_panel(page, "#week-panel")
    page.fill("#teach-start", "2028-03-06")
    page.select_option("#teach-review", "4")
    page.select_option("#teach-template", "2")
    page.press("#week-settings button:not(#teach-apply)", "Enter")
    expect(page.locator("#teach-preview")).to_contain_text("Willow Bend 3")
    page.press("#teach-apply", "Enter")
    output = page.locator("#teach-output")
    expect(output.locator("article")).to_have_count(5)
    open_panel(page, "#teach-prep")
    expect(page.locator("#teach-items select")).to_have_count(3)
    page.get_by_label("Shared · two books of equal height").select_option("sample")
    expect(output).to_contain_text("use a worked example")
    # A missed Wednesday moves the shared measurement ahead of Thursday's test.
    measure = output.locator("article").filter(has_text="Measure a span")
    measure.locator("select").select_option("3")
    measure.get_by_text("Move", exact=True).click()
    expect(output).to_contain_text("2028-03-09 · 50 min")
    page.select_option("#teach-view", "3")
    expect(measure).to_be_visible()
    page.select_option("#teach-view", "week")
    open_panel(page, "#teach-add")
    for name, code, task, mode, minutes, *_ in GROUP:
        page.select_option("#teach-who", name)
        page.select_option("#teach-goal", f"{code} · {task}")
        page.fill("#teach-material", f"{code} sheet")
        page.select_option("#teach-day", "4")
        page.select_option("#teach-mode", mode)
        page.fill("#teach-minutes", str(minutes))
        page.press("#teach-task button", "Enter")
        expect(output).to_contain_text(task)
    page.get_by_label("Jules · BR1-C sheet").select_option("oral")
    expect(output).to_contain_text("explain aloud")
    for who in ["", *(row[0] for row in GROUP)]:
        page.select_option("#teach-person", who)
        expect(output.locator("article")).to_have_count(6 if who else 5)
        expect(page.locator("#teach-items select")).to_have_count(4 if who else 3)
        with page.expect_download() as event:
            page.press("#teach-save", "Enter")
        text = event.value.path().read_text()
        assert "use a worked example" in text
        assert ("explain aloud" in text) == (who == "Jules")
        for name, code, task, *_ in GROUP:
            assert (code in text) == (who == name)
            assert (task in text) == (who == name)
            if name != who:
                assert name not in text
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def review(page):
    for index, (name, code, _, _, _, evidence, feedback, next_step) in enumerate(GROUP):
        page.locator("#people button").nth(index).click()
        expect(page.locator("#heading")).to_have_text(name)
        open_panel(page, "#learning")
        open_panel(page, "#portfolio")
        expect(page.locator("#work-list article")).to_have_count(0)
        if name == "Robin":
            page.fill("#work-ref", "BR1-B first")
            page.fill("#work-date", "2028-03-09")
            page.select_option("#work-status", "Needs revision")
            page.fill("#work-note", "The books moved between tests.")
            page.press("#work-save", "Enter")
            expect(page.locator("#work-message")).to_have_text("Saved BR1-B first")
        page.fill("#work-ref", code + " review")
        page.fill("#work-date", "2028-03-10")
        page.select_option("#work-kind", "Paper" if name == "Robin" else "Oral")
        page.select_option("#work-status", "Reviewed")
        page.fill("#work-note", evidence)
        page.fill("#work-feedback", feedback)
        page.fill("#work-next", next_step)
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Saved " + code + " review")
        page.locator("#work-list article").filter(has_text=feedback).locator("input").check()
        page.select_option("#work-recipient", "Learner feedback")
        expect(page.locator("#work-sharing input:checked")).to_have_count(0)
        page.get_by_label("Include feedback · " + feedback, exact=True).check()
        page.get_by_label("Include follow-up · ", exact=False).check()
        with page.expect_download() as event:
            page.press("#work-export", "Enter")
        slip = event.value.path().read_text()
        assert feedback in slip and next_step in slip
        for sibling, ref, _, _, _, note, comment, _ in GROUP:
            assert sibling not in slip and ref not in slip and note not in slip
            if sibling != name:
                assert comment not in slip
        assert "The books moved" not in slip


def run(page, home):
    server, link = start()
    try:
        page.goto(link)
        prepare(page)
        review(page)
        saved = json.loads((home / ".local/share/flask-and-lamp/parent/plan.json").read_text())
        assert len(saved["week"]["tasks"]) == 8
        for person, sample in zip(saved["people"], GROUP, strict=True):
            name, code, objective, mode, minutes, evidence, feedback, next_step = sample
            assert person["name"] == name
            goal, = person["goals"]
            assert goal["task"] == f"{code} · {objective}"
            task, = [item for item in saved["week"]["tasks"] if item["name"] == name]
            assert (task["task"], task["mode"], task["minutes"]) == (goal["task"], mode, minutes)
            if code == "BR1-C":
                assert task["supplies"] == ["oral"]
            history = goal["records"]
            assert len(history) == (2 if name == "Robin" else 1)
            if name == "Robin":
                assert history[0]["status"] == "Needs revision"
            latest = history[-1]
            assert (latest["note"], latest["feedback"], latest["next"]) == (evidence, feedback, next_step)
            assert latest["score"] is None and latest["date"] == "2028-03-10"
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert all(code not in page.content() for _, code, *_ in GROUP)
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport={"width": 320, "height": 760})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        with patch.dict(os.environ, HOME=directory):
            run(page, Path(directory))
        assert not errors, errors
        browser.close()
    print("Shared bridge prep, three individual goals, revision and private feedback passed")
