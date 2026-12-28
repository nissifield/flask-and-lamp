"""Rehearse dated learner reports with a full earlier year and a partial current term."""
from datetime import date, timedelta
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from parent import start, validate


def sample():
    def record(ref, day, status="Reviewed", score=None, kind="Paper", step="", followup=""):
        return dict(ref=ref, date=day, kind=kind, status=status, score=score, note="Private drawer",
                    feedback="Compare the diagrams", role="Learner", next=step, followup=followup,
                    declaration=dict(use="Unsure", contribution="Private explanation",
                                     description="Private source", links=[]))

    first = "2027-02-01"
    previous = [dict(task=f"Earlier goal {i + 1}", stage="Complete",
                     target=str(date.fromisoformat(first) + timedelta(weeks=i)))
                for i in range(46)]
    previous[-1]["records"] = [record("Old return", "2028-01-31", score=59),
                               record("Late return held in old year", "2028-03-05", score=63)]
    goals = [
        dict(task="Compare bridge designs", stage="Practising", target="2028-03-05", records=[
            record("Revised bridge", "2028-03-05", score=81, step="Try a larger span", followup="2028-03-12"),
            record("Missing model", "2028-03-01", status="Unreturned"),
            record("First bridge", "2028-02-28", status="Needs revision", score=0, step="Redo the fold"),
            record("Paper reply", "2028-02-29", kind="Reviewer comment"),
            record("Not started", "2028-03-02", status="Assigned"),
            record("After range", "2028-03-06", score=100),
            record("Before range", "2028-02-27", score=10)]),
        dict(task="Measure length", stage="Complete", target="2028-02-28"),
        dict(task="Explain the method", stage="Practising", target="2028-05-04",
             records=[record("Oral explanation", "2028-02-29", status="Attempted", kind="Oral")])]
    people = [
        dict(name="Ari", period="2028-02-01", goals=goals, history=[dict(period=first, goals=previous)],
             devices=[dict(name="Private laptop", mac="02:00:00:00:00:01")], lists=[], pauses=[]),
        dict(name="Lou", goals=[dict(task="Sibling review", stage="Planned", target="2028-03-01")],
             devices=[], lists=[], pauses=[])]
    week = dict(start="2028-02-28", days=[0, 1, 2, 5], review=5, tasks=[
        dict(name=name, task=task, material=material, day=day, mode="Independent",
             optional=False, done=True, minutes=15)
        for name, task, material, day in [("Ari", "Fold a beam", "Recycled card", 0),
                                         ("Ari", "Sketch a support", "Extra ruler", 5),
                                         ("Lou", "Sibling activity", "Sibling supplies", 1),
                                         ("", "Household plans", "Shared supplies", 2)]])
    return validate(dict(lists=[], people=people, week=week))


def exercise(page, home):
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    original = json.dumps(sample()).encode()
    path.write_bytes(original)
    path.chmod(0o600)
    server, link = start()
    preview = page.locator("#report-preview")
    save = page.locator("#report-save")
    checked = page.locator("#report-checked")
    message = page.locator("#report-message")
    errors, external = [], []
    page.on("pageerror", lambda error: errors.append(error))
    page.on("request", lambda req: external.append(req.url) if not req.url.startswith(("http://127.0.0.1:", "blob:")) else None)

    def generate():
        page.press("#report-form button", "Enter")
        expect(message).to_be_focused()

    def private_copy():
        text = preview.inner_text()
        for excluded in ("Private", "02:00:", "Lou", "Sibling", "Shared supplies", "Household plans",
                         "Old return", "Late return", "Earlier goal", "Before range", "After range"):
            assert excluded not in text, excluded
        return text

    try:
        page.goto(link)
        page.select_option("#jump-to", "period-report")
        page.press("#planner-jump button", "Enter")
        expect(page.locator("#period-report > summary")).to_be_focused()
        expect(page.locator("#report-context")).to_contain_text("Ari · Teaching year starting 2028-02-01")
        # A separate portfolio selection and its status filter stay independent.
        page.press("#portfolio > summary", "Enter")
        page.select_option("#work-filter", "Unreturned")
        page.check("#work-list input")
        portfolio = page.inner_text("#work-preview")
        page.fill("#report-from", "2028-02-28")
        expect(page.locator("#report-through")).to_have_value("2028-03-05")
        generate()
        expect(save).to_be_disabled()
        text = private_copy()
        for expected in ("Week progress report · Ari", "2028-02-28 through 2028-03-05 inclusive",
                         "1 of 2 currently complete", "No work recorded in this range.",
                         "Assigned · 1 · Unreturned · 1 · Reviewer comments · 1",
                         "Attempts · 3 · Unscored · 1 · Scored zero · 1 · Above zero · 1",
                         "Oral explanation · Oral · Attempted · Unscored", "Review date outside this range"):
            assert expected in text, expected
        assert text.index("First bridge") < text.index("0%") < text.index("Revised bridge") < text.index("81%")
        assert all(word not in text for word in ("Redo the fold", "Try a larger span", "Compare the diagrams",
                                                "Recycled card", "Extra ruler"))
        checked.press("Space")
        expect(save).to_be_enabled()
        page.check("#report-feedback")
        expect(save).to_be_disabled()
        page.locator("#report-activities input").first.check()
        page.locator("#report-carry input").last.check()
        text = private_copy()
        for expected in ("Compare the diagrams", "Fold a beam", "Recycled card", "2028-03-12", "Try a larger span"):
            assert expected in text
        assert "Extra ruler" not in text and "Redo the fold" not in text
        for zoom in ("100%", "200%"):
            page.evaluate("z => document.documentElement.style.zoom=z", zoom)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("document.documentElement.style.zoom='100%'")
        checked.check()
        with page.expect_download() as event:
            save.press("Enter")
        assert event.value.suggested_filename == "family-progress.txt"
        assert event.value.path().read_text().split() == text.split()
        page.evaluate("""() => { window.print = () => {
            window.printed = Array.from(document.body.children)
              .filter(item => getComputedStyle(item).display !== 'none')
              .map(item => [item.id, item.innerText]);
        }; }""")
        # Plain print is blocked. The explicit report action temporarily isolates the reviewed copy.
        page.emulate_media(media="print")
        expect(page.locator("#workspace")).to_be_hidden()
        page.evaluate("document.getElementById('report-print').click()")
        printed = page.evaluate("window.printed")
        assert len(printed) == 1 and printed[0][0] == "report-printout"
        assert printed[0][1].split() == text.split()
        expect(page.locator("#report-printout")).to_have_count(0)
        page.emulate_media(media="screen")
        # Reuse the same saved work for two anonymous, independently reviewed copies.
        subject = page.locator("#report-subject")
        style = page.locator("#report-format")
        style.select_option("summary")
        expect(checked).not_to_be_checked()
        expect(page.locator("#report-feedback")).not_to_be_checked()
        expect(page.locator("#report-details")).to_be_hidden()
        expect(subject).to_be_empty()
        subject.fill("Design <study>")
        expect(preview.locator("study")).to_have_count(0)
        concise = private_copy()
        for expected in ("Family summary · Week", "Subject · Design <study>", "Attempts · 3", "Unreturned · 1"):
            assert expected in concise
        for omitted in ("Ari", "81%", "First bridge", "Compare the diagrams", "Try a larger span", "Fold a beam"):
            assert omitted not in concise
        checked.check()
        with page.expect_download() as event:
            save.press("Enter")
        assert event.value.path().read_text().split() == concise.split()
        page.press("#report-print", "Enter")
        assert page.evaluate("window.printed[0][1]").split() == concise.split()

        style.select_option("index")
        expect(subject).to_have_value("")
        expect(preview).to_be_empty()
        expect(save).to_be_disabled()
        expect(page.locator("#report-pick input:checked")).to_have_count(0)
        for reference in ("First bridge", "Missing model", "Revised bridge"):
            page.locator("#report-pick label").filter(has_text=reference).locator("input").press("Space")
        subject.fill("Engineering")
        page.fill("#report-folder", "Folio B")
        page.fill("#report-reflection", "A wider base helped.")
        page.fill("#report-support", "An adult read the prompt.")
        assert "Try a larger span" not in private_copy()
        checked.check()
        page.check("#report-next")
        expect(save).to_be_disabled()
        checked.check()
        subject.fill("Bridge design")
        expect(checked).not_to_be_checked()
        index = private_copy()
        for expected in ("Evidence index · Week", "Subject · Bridge design", "Paper folder · Folio B",
                         "A wider base helped.", "An adult read the prompt.", "Unreturned · Missing sample",
                         "Try a larger span", "Redo the fold"):
            assert expected in index
        assert index.index("First bridge") < index.index("Missing model") < index.index("Revised bridge")
        for omitted in ("Ari", "Engineering", "81%", "0%", "Paper reply", "Oral explanation",
                        "Not started", "Compare the diagrams", "Recycled card"):
            assert omitted not in index
        checked.check()
        with page.expect_download() as event:
            save.press("Enter")
        assert event.value.path().read_text().split() == index.split()
        page.emulate_media(media="print")
        page.evaluate("document.getElementById('report-print').click()")
        assert page.evaluate("window.printed[0][1]").split() == index.split()
        expect(page.locator("#report-printout")).to_have_count(0)
        page.emulate_media(media="screen")
        style.select_option("full")
        expect(subject).to_have_value("")
        expect(page.locator("#report-pick input:checked")).to_have_count(0)
        for field in ("folder", "support", "reflection"):
            expect(page.locator("#report-" + field)).to_have_value("")
        expect(preview).not_to_contain_text("Folio B")
        expect(preview).to_contain_text("81%")
        expect(page.locator("#work-filter")).to_have_value("Unreturned")
        expect(page.locator("#work-list input")).to_be_checked()
        assert page.inner_text("#work-preview") == portfolio
        page.select_option("#report-kind", "Term")
        expect(save).to_be_disabled()
        expect(preview).to_be_empty()
        page.fill("#report-from", "2028-02-29")
        page.fill("#report-through", "2028-02-28")
        generate()
        expect(message).to_contain_text("valid range")
        page.fill("#report-through", "2028-03-01")
        generate()
        text = private_copy()
        assert "Term progress report" in text and "Missing model" in text and "Paper reply" in text
        assert all(ref not in text for ref in ("First bridge", "Revised bridge", "Not started", "Compare the diagrams"))
        # An activity on its own requires deliberate inclusion.
        page.fill("#report-from", "2028-03-03")
        page.fill("#report-through", "2028-03-03")
        generate()
        expect(message).to_contain_text("No review dates")
        page.fill("#report-from", "2028-03-04")
        page.fill("#report-through", "2028-03-04")
        generate()
        expect(preview).to_be_empty()
        expect(save).to_be_disabled()
        page.check("#report-activities input")
        expect(preview).to_contain_text("Extra ruler")
        expect(preview).not_to_contain_text("Recycled card")
        page.fill("#report-from", "2028-03-07")
        page.fill("#report-through", "2028-03-07")
        generate()
        expect(message).to_contain_text("No review dates")
        expect(preview).to_be_empty()

        page.select_option("#period-view", "2027-02-01")
        expect(page.locator("#report-review")).to_be_hidden()
        page.press("#period-report > summary", "Enter")
        page.select_option("#report-kind", "Year")
        expect(page.locator("#report-from")).to_have_value("2027-02-01")
        expect(page.locator("#report-through")).to_have_value("2028-01-31")
        generate()
        expect(preview).to_contain_text("46 of 46 currently complete")
        expect(preview).to_contain_text("Earlier goal 46")
        expect(preview).to_contain_text("Old return")
        expect(preview).not_to_contain_text("Late return")
        page.fill("#report-through", "2028-03-05")
        generate()
        expect(preview).to_contain_text("Late return")
        expect(preview).not_to_contain_text("Revised bridge")
        expect(page.locator("#report-activities input")).to_have_count(0)
        style.select_option("summary")
        subject.fill("Previous-year topic")
        checked.check()
        page.select_option("#period-view", "")
        expect(subject).to_have_value("")
        expect(style).to_have_value("full")
        expect(preview).to_be_empty()
        expect(checked).not_to_be_checked()

        page.press("#period-report > summary", "Enter")
        page.select_option("#report-kind", "Year")
        generate()
        style.select_option("index")
        subject.fill("Ari only")
        page.locator("#report-pick input").first.check()
        page.evaluate("window.LampNative = {save:(name, text) => { window.copy = {name, text}; }}")
        page.locator("#people button").last.press("Enter")
        page.press("#learning > summary", "Enter")
        page.press("#period-report > summary", "Enter")
        page.select_option("#report-kind", "Year")
        page.fill("#report-from", "2028-01-01")
        generate()
        expect(page.locator("#report-print")).to_be_hidden()
        expect(preview).to_contain_text("Sibling review")
        expect(subject).to_have_value("")
        expect(style).to_have_value("full")
        expect(page.locator("#report-pick input")).to_have_count(0)
        checked.check()
        save.press("Enter")
        saved = page.evaluate("window.copy")
        assert saved["name"] == "family-progress.txt" and "Lou" in saved["text"]
        assert all(word not in saved["text"] for word in ("Ari", "bridge", "Earlier goal", "Private"))
        page.press("#report-clear", "Enter")
        expect(preview).to_be_empty()
        page.evaluate("() => { delete window.LampNative; delete window.copy; delete window.printed; }")
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert "Earlier goal" not in page.content() and "Sibling review" not in page.content()
        assert path.read_bytes() == original
        assert not errors and not external, (errors, external)
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport={"width": 320, "height": 760}, timezone_id="Australia/Melbourne")
        page.set_default_timeout(5000)
        exercise(page, home)
        browser.close()
    print("Dated reports, attempts, selected follow-up, private export and teaching period isolation passed")
