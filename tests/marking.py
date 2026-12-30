"""Review only explicitly selected outstanding attempts from one fictional learner."""
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from parent import ROOT, start, validate

sys.path.insert(0, str(ROOT / "classroom"))
from week_templates import TERMS, extract


def guides():
    result = {}
    for filename in TERMS:
        page = ROOT / "portal" / filename
        notes = re.findall(r"<h3>Review and record</h3><p>([^<]+)</p>", page.read_text())
        assert len(notes) == 10
        for i, (week, note) in enumerate(zip(extract(page), notes), 1):
            result[f"{week[4]} · Week {i} · {week[5]}"] = html.unescape(note)
    assert len(result) == 40
    return result


def sample(task):
    def record(day, ref, kind="Practical", status="Attempted", feedback="", score=None):
        return dict(date="2028-04-0" + str(day), ref=ref, kind=kind, status=status, score=score,
                    feedback=feedback, note="Private drawer", next="", role="Parent", followup="")

    goal = dict(task=task, target="2028-04-08", stage="Practising", records=[
        record(2, "Folded", feedback="Keep this draft"),
        record(1, "Flat"),
        record(3, "Missing", "Paper", "Unreturned"),
        record(4, "Local quiz", "Kolibri", score=0),
        record(5, "Already reviewed", status="Reviewed"),
        record(6, "Paper reply", "Reviewer comment")])
    goal["records"][0]["next"] = "Try a stronger fold"
    custom = dict(goal, task=task + " Edited", records=[record(7, "New challenge", "Kolibri")])
    sibling = dict(goal, records=[record(1, "Sibling model")])
    earlier = dict(goal, records=[record(1, "Archived work")])
    return validate(dict(week=dict(start="2028-04-01", days=[0, 2, 3], review=3, tasks=[
        dict(task="Count books", name="Lou", day=0, mode="Fixed", minutes=15,
             material="", done=True, optional=False)]), people=[
        dict(name="Ari", goals=[goal, custom], devices=[], lists=[], pauses=[], period="2028-01-01",
             history=[dict(period="2027-01-01", goals=[earlier])]),
        dict(name="Lou", goals=[sibling], devices=[], lists=[], pauses=[])], lists=[]))


def exercise(page, home, apply_week):
    expected = guides()
    task = list(expected)[2]
    baseline = sample(task)
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(baseline))
    path.chmod(0o600)
    server, link = start()
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(error))
    page.on("request", lambda req: requests.append(req.url) if not req.url.startswith(("http://127.0.0.1:", "blob:")) else None)

    def jump():
        page.select_option("#jump-to", "marking")
        page.press("#planner-jump button", "Enter")
        expect(page.locator("#marking > summary")).to_be_focused()

    position = page.locator("#mark-position")
    guide = page.locator("#mark-guide")
    feedback = page.locator("#work-feedback")
    score = page.locator("#work-score")
    picks = page.locator("#mark-pick input")
    try:
        page.goto(link)
        jump()
        assert page.evaluate("Object.fromEntries(reviewGuides)") == expected
        expect(page.locator("#mark-context")).to_contain_text("Ari · 5 outstanding records")
        expect(picks).to_have_count(4)
        expect(page.locator("#mark-start")).to_be_disabled()
        for value in ("Already reviewed", "Sibling model", "Archived work", "Paper reply", "Private drawer"):
            expect(page.locator("#mark-pick")).not_to_contain_text(value)
        for field in picks.all():
            field.press("Space")
        page.press("#mark-start", "Enter")
        expect(position).to_be_focused()
        expect(position).to_contain_text("1 of 4 · Flat")
        page.press("#mark-guide > summary", "Enter")
        expect(guide).to_contain_text(expected[task])
        page.select_option("#mark-choice", label="Evidence")
        prompt = page.inner_text("#mark-preview")
        assert prompt.startswith("Point to one detail")
        expect(feedback).to_have_value("")
        assert json.loads(path.read_text()) == baseline
        page.press("#mark-use", "Enter")
        expect(feedback).to_have_value(prompt)
        feedback.fill("Flat paper needed a shorter span")
        page.select_option("#work-status", "Reviewed")
        # A failed save keeps the draft and never advances to another learner or attempt.
        page.route("**/save", lambda route: route.fulfill(status=400, json={"error": "Retry this save"}), times=1)
        page.press("#work-save", "Enter")
        expect(page.locator("#message")).to_contain_text("Retry this save")
        expect(position).to_contain_text("Flat")
        assert json.loads(path.read_text()) == baseline
        page.press("#work-save", "Enter")
        expect(position).to_contain_text("2 of 4 · Folded")
        expect(page.locator("#mark-criterion")).to_be_visible()
        expect(feedback).to_have_value("Keep this draft")
        expect(page.locator("#mark-preview")).to_have_text(prompt)
        # Queue selection is independent of the printable slip. Even with a
        # guide open and a prompt previewed, only an explicitly selected return leaves.
        expect(page.locator("#work-export")).to_be_disabled()
        page.select_option("#work-recipient", "Learner feedback")
        page.check("#work-row-0-1 input")
        expect(page.locator("#work-preview")).not_to_contain_text("Flat paper needed a shorter span")
        page.check("#share-0-1-feedback")
        with page.expect_download() as event:
            page.press("#work-export", "Enter")
        copy = event.value.path().read_text()
        assert "Flat paper needed a shorter span" in copy
        for secret in (expected[task], prompt, "Private drawer", "Keep this draft", "Sibling model", "Ari"):
            assert secret not in copy
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.press("#mark-use", "Enter")
        expect(feedback).to_have_value("Keep this draft")
        page.once("dialog", lambda dialog: dialog.accept())
        page.press("#mark-use", "Enter")
        expect(feedback).to_have_value(prompt)
        feedback.fill("Explain how the fold helped")
        page.select_option("#work-status", "Needs revision")
        page.press("#work-save", "Enter")
        expect(position).to_contain_text("3 of 4 · Missing")
        expect(score).to_be_disabled()
        expect(feedback).to_have_value("")
        page.press("#mark-skip", "Enter")
        expect(position).to_contain_text("4 of 4 · Local quiz")
        expect(guide).to_contain_text("may be stale")
        expect(guide).to_contain_text("Recorded score 0%")
        page.press("#mark-coach", "Enter")
        expect(page.locator("#coach-check > summary")).to_be_focused()
        coach = page.locator("#coach-local a")
        expect(coach).to_be_visible()
        expect(coach).to_have_attribute("href", "https://localhost:8080/en/coach/")
        expect(coach).to_have_attribute("rel", "noopener noreferrer")
        expect(coach).to_have_attribute("target", "_blank")
        page.press("#coach-link-panel > summary", "Enter")
        address, report = page.locator("#coach-address"), page.locator("#coach-report-link")
        route = ":8080/en/coach/#/" + "b" * 32 + "/quizzes/" + "c" * 32
        for host in ("localhost", "127.0.0.1", "192.168.0.8", "172.16.0.10", "10.0.0.8"):
            summary = "https://" + host + route
            address.fill(summary + "/tabReport")
            expect(report).to_have_attribute("href", summary)
            expect(report).to_have_attribute("rel", "noopener noreferrer")
            expect(report).to_have_attribute("target", "_blank")
            expect(report).to_contain_text(host)
        for invalid in ("https://example.org" + route, "http://localhost" + route,
                        "https://192.168.0.256" + route, summary + "/learners/" + "a" * 32,
                        summary + "?extra=1", summary.replace("8080", "8443")):
            address.fill(invalid)
            expect(report).to_be_hidden()
            assert report.get_attribute("href") is None
        address.fill(summary.replace("quizzes", "lessons") + "/tabReports")
        expect(report).to_have_attribute("href", summary.replace("quizzes", "lessons"))
        # Intercept the tab before navigation. No classroom or network needed.
        def mock_coach(route):
            route.fulfill(content_type="text/html", body="<p>Fictional classroom</p>")

        page.context.route("https://**/*", mock_coach)
        try:
            with page.context.expect_page() as opened:
                report.press("Enter")
            classroom = opened.value
            expect(classroom.locator("p")).to_have_text("Fictional classroom")
            assert classroom.evaluate("!window.opener && !document.referrer")
            classroom.close()
        finally:
            page.context.unroute("https://**/*", mock_coach)
        page.press("#coach-clear", "Enter")
        expect(address).to_have_value("")
        assert report.get_attribute("href") is None
        expect(page.locator("#work-kolibri")).to_contain_text("No score recorded")
        page.select_option("#work-filter", "Unreturned")
        expect(page.locator("#work-kolibri")).to_contain_text("Classroom progress is unknown")
        expect(score).to_have_value("0")
        page.select_option("#work-status", "Reviewed")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_contain_text("Last response saved")
        expect(guide).to_be_hidden()
        records = baseline["people"][0]["goals"][0]["records"]
        records[1].update(status="Reviewed", feedback="Flat paper needed a shorter span")
        records[0].update(status="Needs revision", feedback="Explain how the fold helped")
        records[3].update(status="Reviewed")
        assert json.loads(path.read_text()) == baseline
        jump()
        page.select_option("#mark-goal", "1")
        picks.first.check()
        page.press("#mark-start", "Enter")
        page.press("#mark-guide > summary", "Enter")
        expect(guide).to_contain_text("No exact weekly guide")
        expect(guide).not_to_contain_text(expected[task])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        feedback.fill("Temporary response")
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.press("#mark-stop", "Enter")
        expect(feedback).to_have_value("Temporary response")
        page.once("dialog", lambda dialog: dialog.accept())
        page.press("#mark-stop", "Enter")
        expect(feedback).to_have_value("")
        page.select_option("#jump-to", "practice-review")
        page.press("#planner-jump button", "Enter")
        expect(page.locator("#practice-review > summary")).to_be_focused()
        actions = page.locator("#practice-list select")
        save = page.locator("#practice-save")
        summary = page.locator("#practice-preview")
        expect(actions).to_have_count(6)
        expect(save).to_be_disabled()
        expect(page.locator("#practice-context")).to_contain_text("Ari · 2028-04-01 to 2028-04-07")
        for i, action in enumerate(("Keep", "Practise", "Defer", "Drop")):
            actions.nth(i).select_option(action)
            expect(summary).to_contain_text(action)
            if i == 0:
                expect(page.locator("#practice-message")).to_contain_text("Review only")
                expect(save).to_be_disabled()
        for secret in ("Private drawer", "Archived work", "Sibling model", "Paper reply", "New challenge"):
            expect(summary).not_to_contain_text(secret)
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.press("#practice-previous", "Enter")
        expect(page.locator("#practice-start")).to_have_value("2028-04-01")
        expect(page.locator("#practice-list input:visible")).to_have_value("Try a stronger fold")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#practice-target", "2028-04-07")
        expect(save).to_be_disabled()
        page.fill("#practice-target", "2028-04-14")
        page.check("#practice-week")
        page.fill("#practice-minutes", "481")
        expect(save).to_be_disabled()
        expect(page.locator("#practice-timetable")).to_have_count(0)
        page.fill("#practice-minutes", "20")
        expect(save).to_be_enabled()
        timetable = page.locator("#practice-timetable")
        expect(timetable).to_contain_text("replaces the whole working week")
        expect(timetable).to_contain_text("20 min")
        expect(timetable).not_to_contain_text("Count books")
        suggestion = timetable.inner_text()
        page.fill("#goal-task-0", "Milestone draft")
        save.press("Enter")
        expect(page.locator("#practice-message")).to_contain_text("Finish your milestone edits")
        expect(page.locator("#goal-task-0")).to_have_value("Milestone draft")
        page.fill("#goal-task-0", task)
        assert json.loads(path.read_text()) == baseline
        page.route("**/save", lambda route: route.fulfill(status=400, json={"error": "Retry practice"}), times=1)
        save.press("Enter")
        expect(page.locator("#message")).to_contain_text("Retry practice")
        expect(summary).to_contain_text("Try a stronger fold")
        assert json.loads(path.read_text()) == baseline
        save.press("Enter")
        expect(page.locator("#practice-message")).to_contain_text("Added 1 practice milestone")
        baseline["people"][0]["goals"].append(dict(task="Try a stronger fold", target="2028-04-14", stage="Planned"))
        assert json.loads(path.read_text()) == baseline
        expect(summary).to_be_empty()
        proposed = page.locator("#teach-preview")
        expect(page.locator("#teach-start")).to_have_value("2028-04-08")
        expect(proposed).to_contain_text("Try a stronger fold")
        expect(proposed).to_contain_text("20 min")
        expect(proposed).to_contain_text("2028-04-14")
        assert proposed.inner_text() == suggestion
        for text in ("Lou", "Count books", "Archived work", "Private drawer", "Local quiz"):
            expect(proposed).not_to_contain_text(text)
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.press("#teach-apply", "Enter")
        assert json.loads(path.read_text()) == baseline
        if apply_week:
            page.once("dialog", lambda dialog: dialog.accept())
            page.press("#teach-apply", "Enter")
            expect(page.locator("#teach-note")).to_contain_text("Week saved")
            expect(page.locator("#teach-person")).to_have_value("Ari")
            expect(page.locator("#teach-output")).to_contain_text("Try a stronger fold")
            current = json.loads(path.read_text())
            assert current["people"] == baseline["people"]
            assert current["week"]["start"] == "2028-04-08" and len(current["week"]["tasks"]) == 1
            entry = current["week"]["tasks"][0]
            assert entry["name"] == "Ari" and entry["task"] == "Try a stronger fold"
            assert not entry["done"] and entry["minutes"] == 20
            page.press("#teach-undo", "Enter")
            expect(page.locator("#teach-note")).to_contain_text("Last change undone")
            assert json.loads(path.read_text()) == baseline
            assert not errors and not requests, (errors, requests)
            return
        actions.nth(1).select_option("Practise")
        expect(save).to_be_disabled()
        expect(page.locator("#practice-message")).to_contain_text("distinct wording")
        page.fill("#practice-start", "2028-04-07")
        expect(proposed).to_be_empty()
        expect(page.locator("#teach-apply")).to_be_hidden()
        expect(actions).to_have_count(1)
        expect(summary).to_be_empty()
        expect(page.locator("#practice-list")).to_contain_text("New challenge")
        page.select_option("#period-view", "2027-01-01")
        jump()
        expect(page.locator("#practice-review")).to_be_hidden()
        expect(actions).to_have_count(0)
        expect(picks).to_have_count(1)
        picks.first.check()
        page.press("#mark-start", "Enter")
        expect(position).to_contain_text("Archived work")
        expect(proposed).to_be_empty()
        expect(page.locator('#teach-template option[value="practice"]')).to_have_count(0)
        page.select_option("#mark-choice", label="Method")
        page.locator("#people button").last.press("Enter")
        jump()
        expect(position).to_be_empty()
        expect(page.locator("#mark-preview")).to_be_empty()
        expect(page.locator("#mark-pick")).to_contain_text("Sibling model")
        expect(page.locator("#mark-pick input:checked")).to_have_count(0)
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert "Sibling model" not in page.content()
        assert json.loads(path.read_text()) == baseline
        assert not errors and not requests, (errors, requests)
    finally:
        server.terminate()
        server.wait()


def practice_plan(page, home):
    """Exercise proposed practice next to the private records on another learner's sheet."""
    baseline = sample("Current project")
    sheet = baseline["week"]
    sheet.update(start="2028-04-08", windows={"2": "Afternoon"})
    sheet["tasks"].extend([
        dict(task="Library visit", name="", day=0, mode="Fixed", at="10:00", minutes=30,
             material="Bag", supplies=["later"], done=False, optional=False),
        dict(task="Measure the shelf", name="Ari", day=3, mode="Independent", minutes=30,
             material="Tape", supplies=["ready"], alternative="Private adaptation", done=False, optional=True),
        dict(task="First attempt", name="Ari", day=3, mode="Independent", minutes=10,
             material="Used paper", done=True, optional=False),
        dict(task="Sibling recording", name="Lou", day=2, mode="Adult help", at="14:30", minutes=30,
             material="Recorder, Private supplies", supplies=["ready", "later"], done=False, optional=False)])
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(validate(baseline)))
    path.chmod(0o600)
    server, link = start()
    try:
        page.goto(link)
        page.press("#week-panel > summary", "Enter")
        page.select_option("#teach-person", "Lou")
        page.select_option("#jump-to", "practice-review")
        page.press("#planner-jump button", "Enter")
        page.press("#practice-previous", "Enter")
        choices = page.locator("#practice-list select")
        choices.nth(1).select_option("Practise")
        choices.nth(3).select_option("Practise")
        page.locator("#practice-list input").nth(3).fill("Check the graph")
        page.fill("#practice-target", "2028-04-10")
        page.check("#practice-week")
        timetable = page.locator("#practice-timetable")
        for label in ("2028-04-08", "2028-04-10", "Afternoon only", "Library visit",
                      "New practice · Ari · Try a stronger fold", "Check the graph",
                      "Plan separate adult help times", "Done · Ari · First attempt", "Still missing · Bag"):
            expect(timetable).to_contain_text(label)
        for secret in ("Lou", "Sibling recording", "Private", "Used paper", "14:30", "Local quiz"):
            expect(timetable).not_to_contain_text(secret)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert json.loads(path.read_text()) == baseline
        page.emulate_media(media="print")
        expect(timetable).to_be_hidden()
        page.emulate_media(media="screen")
        page.uncheck("#practice-week")
        expect(timetable).to_have_count(0)
        page.check("#practice-week")
        suggestion = timetable.inner_text()
        page.press("#practice-save", "Enter")
        expect(page.locator("#practice-message")).to_contain_text("Added 2 practice milestones")
        initial = json.loads(path.read_text())
        assert initial["week"] == sheet
        first, second = page.locator("#teach-slots fieldset").all()
        preview = page.locator("#teach-preview")
        assert preview.inner_text() == suggestion
        apply = page.locator("#teach-apply")
        submit = page.locator("#week-settings button:not(#teach-apply)")
        expect(first.locator("option")).to_have_count(2)  # day 3 is after the deadline
        expect(first.locator("select")).to_have_value("0")
        expect(second.locator("select")).to_have_value("2")
        first.get_by_label("Practice day").select_option("2")
        expect(apply).to_be_hidden()
        second.get_by_label("Practice day").select_option("0")
        clock = first.get_by_label("Start time")
        clock.fill("23:50")
        submit.press("Enter")
        expect(clock).to_be_focused()
        expect(page.locator("#teach-note")).to_contain_text("past midnight")
        expect(apply).to_be_hidden()
        clock.fill("14:45")
        first.get_by_label("Materials").fill("Recorder, Ruler")
        second.get_by_label("Start time").fill("10:15")
        submit.press("Enter")
        expect(preview).to_be_focused()
        for message in ("New practice · Ari · Try a stronger fold", "14:45 · 15 min",
                        "Saved · Shared · Library visit", "Done · Ari · First attempt",
                        "Saved · Ari · Measure the shelf", "Still missing · Bag",
                        "Ari · Tape · Ready", "Used on separate sheets · Recorder",
                        "Ari · Ruler · To gather", "A fixed event overlaps", "Adult help overlaps"):
            expect(preview).to_contain_text(message)
        private = ("Lou", "Sibling recording", "Private", "Used paper", "14:30", "Local quiz")
        for secret in private:
            expect(preview).not_to_contain_text(secret)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.emulate_media(media="print")
        expect(preview).to_be_hidden()
        expect(first).to_be_hidden()
        page.emulate_media(media="screen")
        prompts = []

        def stay(dialog):
            prompts.append(dialog.message)
            dialog.dismiss()

        page.once("dialog", stay)
        page.locator("#people button").last.press("Enter")
        page.once("dialog", stay)
        page.select_option("#period-view", "2027-01-01")
        assert len(prompts) == 2 and all("practice schedule" in text for text in prompts)
        expect(page.locator("#period-view")).to_have_value("")
        expect(first.get_by_label("Start time")).to_have_value("14:45")
        expect(first.get_by_label("Materials")).to_have_value("Recorder, Ruler")
        expect(preview).to_contain_text("Try a stronger fold")
        assert json.loads(path.read_text()) == initial
        # Changing the available days keeps the typed details and forces another preview.
        page.locator("#teach-days input").nth(0).uncheck()
        expect(second.locator("select")).to_have_value("2")
        expect(first.get_by_label("Materials")).to_have_value("Recorder, Ruler")
        expect(apply).to_be_hidden()
        clock.fill("15:15")
        second.get_by_label("Start time").fill("15:10")
        submit.press("Enter")
        expect(preview).to_contain_text("overlap for the same learner")
        expect(preview).not_to_contain_text("arrange another adult")
        second.get_by_label("Start time").fill("15:00")
        expect(apply).to_be_hidden()
        submit.press("Enter")
        expect(preview).not_to_contain_text("overlap")
        expect(preview.get_by_role("heading", name="2028-04-10")).to_be_visible()
        text = preview.inner_text()
        assert text.index("15:00") < text.index("15:15")
        expect(preview).to_contain_text("Saved · Shared · Library visit")
        assert json.loads(path.read_text()) == initial
        page.once("dialog", lambda dialog: dialog.accept())
        apply.press("Enter")
        expect(page.locator("#teach-note")).to_contain_text("Week saved")
        expect(page.locator("#teach-slots")).to_be_empty()
        assert page.locator("#teach-practice").is_hidden()
        saved = json.loads(path.read_text())
        added = saved["week"]["tasks"][-2:]
        assert [(t["task"], t["day"], t["at"], t["material"]) for t in added] == [
            ("Try a stronger fold", 2, "15:15", "Recorder, Ruler"), ("Check the graph", 2, "15:00", "")]
        del saved["week"]["tasks"][-2:]
        assert saved == initial
        with page.expect_download() as event:
            page.press("#teach-save", "Enter")
        copy = event.value.path().read_text()
        assert "Ruler" in copy and "15:00" in copy
        assert all(word not in copy for word in ("Lou", "Private", "Sibling recording", "Local quiz", "14:30"))
        page.press("#teach-undo", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Last change undone")
        assert json.loads(path.read_text()) == initial
    finally:
        server.terminate()
        server.wait()


def saved_week(page, home, scenario):
    """One learner's new practice must not displace the rest of the household."""
    baseline = sample("Current project")
    sheet = baseline["week"]
    sheet.update(start="2028-04-08", windows={"2": "Afternoon"})
    sheet["tasks"].append(dict(task="Another activity", name="Lou", day=2, mode="Adult help",
                               at="14:30", minutes=30, material="Private supplies", supplies=["ready"],
                               done=False, optional=False, alternative="Private alternative"))
    if scenario == "full":
        sheet["tasks"].extend(dict(sheet["tasks"][0], task="Entry " + str(i)) for i in range(58))
    elif scenario == "late":
        sheet.update(days=[4, 6], windows={"4": "Afternoon"}, review=6)
        for task in sheet["tasks"]:
            task["day"] = 4
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(validate(baseline)))
    path.chmod(0o600)
    server, link = start()
    try:
        page.goto(link)
        page.select_option("#jump-to", "practice-review")
        page.press("#planner-jump button", "Enter")
        page.press("#practice-previous", "Enter")
        expect(page.locator("#practice-start")).to_have_value("2028-04-01")
        expect(page.locator("#practice-start")).to_be_focused()
        expect(page.locator("#practice-previous")).to_be_disabled()
        page.locator("#practice-list select").nth(1).select_option("Practise")
        target = "2028-04-14"
        if scenario == "late":
            target = "2028-04-09"
            page.fill("#practice-target", target)
        page.check("#practice-week")
        reason = {"full": "60 activities", "late": "No teaching day falls on or before " + target}.get(scenario)
        if reason:
            expect(page.locator("#practice-timetable")).to_contain_text(reason)
            assert json.loads(path.read_text()) == baseline
        page.press("#practice-save", "Enter")
        expect(page.locator("#practice-message")).to_contain_text("Added 1 practice milestone")
        baseline["people"][0]["goals"].append(dict(task="Try a stronger fold", target=target, stage="Planned"))
        assert json.loads(path.read_text()) == baseline
        apply = page.locator("#teach-apply")
        if reason:
            expect(apply).to_be_hidden()
            expect(page.locator("#practice-message")).to_be_focused()
            expect(page.locator("#practice-message")).to_contain_text("Saved but not scheduled")
            expect(page.locator("#practice-message")).to_contain_text(reason)
            expect(page.locator("#teach-slots")).to_be_empty()
            return
        preview = page.locator("#teach-preview")
        expect(apply).to_have_text("Add practice to saved week")
        expect(page.locator("#teach-review")).to_be_disabled()
        expect(page.locator("#teach-review")).to_have_value("3")
        expect(page.locator("#teach-window-2")).to_be_disabled()
        expect(page.locator("#teach-days input").nth(1)).to_be_disabled()
        page.locator("#teach-days input").nth(0).uncheck()
        page.locator("#teach-days input").nth(3).uncheck()
        expect(apply).to_be_hidden()
        page.press("#week-settings button:not(#teach-apply)", "Enter")
        expect(preview).to_contain_text("Afternoon only · 45 min")
        expect(preview).to_contain_text("Plan separate adult help times")
        expect(preview).to_contain_text("Try a stronger fold")
        private = ("Lou", "Another activity", "Private", "Count books", "14:30")
        for secret in private:
            expect(preview).not_to_contain_text(secret)
        page.once("dialog", lambda dialog: dialog.dismiss())
        apply.press("Enter")
        assert json.loads(path.read_text()) == baseline
        page.once("dialog", lambda dialog: dialog.accept())
        apply.press("Enter")
        expect(page.locator("#teach-note")).to_contain_text("Week saved")
        expected = json.loads(path.read_text())
        assert expected["week"]["tasks"].pop() == dict(task="Try a stronger fold", name="Ari",
            day=2, minutes=15, material="", mode="Adult help", optional=False, done=False)
        assert expected == baseline
        with page.expect_download() as event:
            page.press("#teach-save", "Enter")
        copy = event.value.path().read_text()
        assert "Try a stronger fold" in copy and all(word not in copy for word in private)
        page.press("#teach-next", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Try a stronger fold")
        page.select_option("#teach-person", "Lou")
        expect(page.locator("#teach-note")).to_be_empty()
        expect(page.locator("#teach-output")).not_to_contain_text("Try a stronger fold")
        page.press("#teach-next", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Another activity")
        page.press("#week-panel > summary", "Enter")
        expect(page.locator("#teach-note")).to_be_empty()
        page.press("#week-panel > summary", "Enter")
        expect(page.locator("#teach-note")).to_be_empty()
        page.press("#teach-undo", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Last change undone")
        assert json.loads(path.read_text()) == baseline
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.press("#teach-next", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Another activity")
        page.click("#logout")
        expect(page.locator("#locked")).to_be_visible()
        assert "Another activity" not in page.content()
    finally:
        server.terminate()
        server.wait()


def current_goals(page, home):
    """Plan two same-title milestones around a saved family week."""
    original = sample("Compare lengths")
    first, second = original["people"][0]["goals"]
    first["target"] = "2028-04-01"
    second.update(task=first["task"], target="2028-04-04")
    original["people"][0]["goals"] += [
        dict(task="Done already", target="2028-04-03", stage="Complete"),
        dict(task="Earlier review", target="2028-03-31", stage="Planned")]
    original["week"]["windows"] = {"3": "Afternoon"}
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(validate(original)))
    path.chmod(0o600)
    server, link = start()
    try:
        page.goto(link)
        page.select_option("#jump-to", "work-ref")
        page.press("#planner-jump button", "Enter")
        page.fill("#work-note", "Private draft")
        page.press("#teach-from-goals", "Enter")
        expect(page.locator("#teach-start")).to_be_focused()
        expect(page.locator("#teach-for")).to_contain_text("Ari")
        choices = page.locator("#teach-choices")
        expect(choices.locator("input")).to_have_count(3)
        expect(choices.locator("input:checked")).to_have_count(0)
        expect(choices).not_to_contain_text("Done already")
        submit = page.get_by_role("button", name="Preview week", exact=True)
        apply = page.locator("#teach-apply")
        preview = page.locator("#teach-preview")
        submit.press("Enter")
        expect(apply).to_be_hidden()
        for check in choices.locator("input").all():
            check.press("Space")
        slots = page.locator("#teach-slots fieldset")
        expect(slots.first).to_contain_text("on or before 2028-03-31")
        submit.press("Enter")
        expect(apply).to_be_hidden()
        choices.locator("input").first.uncheck()
        expect(slots.first.locator("option")).to_have_count(1)
        expect(slots.last.locator("option")).to_have_count(3)
        slots.last.locator("select").select_option("3")
        slots.last.get_by_label("Start time").fill("10:00")
        submit.press("Enter")
        expect(preview).to_contain_text("outside the teaching window")
        slots.last.get_by_label("Start time").fill("13:00")
        expect(apply).to_be_hidden()
        submit.press("Enter")
        expect(preview).to_be_focused()
        expect(preview).not_to_contain_text("outside the teaching window")
        expect(preview).to_contain_text("Afternoon only")
        for text in ("Lou", "Count books", "Sibling model", "Private", "Archived work"):
            expect(preview).not_to_contain_text(text)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Tab")
        expect(apply).to_be_focused()
        expect(apply).to_have_text("Add activities to saved week")
        page.once("dialog", lambda dialog: dialog.dismiss())
        apply.press("Enter")
        assert json.loads(path.read_text()) == original
        page.once("dialog", lambda dialog: dialog.accept())
        apply.press("Enter")
        expect(page.locator("#teach-note")).to_contain_text("Week saved")
        expect(page.locator("#teach-person")).to_have_value("Ari")
        expect(page.locator("#work-note")).to_have_value("Private draft")
        saved = json.loads(path.read_text())
        added = saved["week"]["tasks"][-2:]
        del saved["week"]["tasks"][-2:]
        assert saved == original
        activity = dict(name="Ari", task="Compare lengths", day=0, minutes=20, mode="Adult help",
                        material="", done=False, optional=False)
        assert added == [activity, dict(activity, day=3, at="13:00")]
        page.press("#teach-undo", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Last change undone")
        assert json.loads(path.read_text()) == original
        page.press("#teach-setup summary", "Enter")
        page.select_option("#teach-template", "milestones")
        page.fill("#teach-start", "2028-03-28")
        choices.locator("input").first.check()
        slots.first.get_by_label("Start time").fill("13:00")
        slots.first.get_by_label("Materials").fill("Card")
        submit.press("Enter")
        expect(apply).to_have_text("Replace family week")
        expect(preview).not_to_contain_text("Count books")
        prompts = []

        def stay(dialog):
            prompts.append(dialog.message)
            dialog.dismiss()

        page.once("dialog", stay)
        page.locator("#people button").last.press("Enter")
        page.once("dialog", stay)
        page.select_option("#period-view", "2027-01-01")
        assert len(prompts) == 2 and all("milestone schedule" in text for text in prompts)
        expect(page.locator("#period-view")).to_have_value("")
        expect(page.locator("#teach-start")).to_have_value("2028-03-28")
        expect(slots.first.get_by_label("Start time")).to_have_value("13:00")
        expect(slots.first.get_by_label("Materials")).to_have_value("Card")
        expect(preview).to_contain_text("13:00")
        page.once("dialog", lambda dialog: dialog.accept())
        page.select_option("#period-view", "2027-01-01")
        expect(preview).to_be_empty()
        expect(choices).to_be_empty()
        expect(apply).to_be_hidden()
        expect(page.locator("#teach-from-goals")).to_be_hidden()
        assert json.loads(path.read_text()) == original
        page.press("#logout", "Enter")
    finally:
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            page = browser.new_page(viewport={"width": 320, "height": 740})
            page.set_default_timeout(4500)
            current_goals(page, home)
            page.context.close()
        for apply_week in (False, True):
            with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
                page = browser.new_page(viewport={"width": 320, "height": 740})
                page.set_default_timeout(4500)
                exercise(page, home, apply_week)
                page.context.close()
        for scenario in ("normal", "full", "late"):
            with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
                page = browser.new_page(viewport={"width": 320, "height": 740})
                page.set_default_timeout(4500)
                saved_week(page, home, scenario)
                page.context.close()
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            page = browser.new_page(viewport={"width": 320, "height": 740})
            page.set_default_timeout(4500)
            practice_plan(page, home)
            page.context.close()
        browser.close()
    print("Matched guides, private queue, Coach link, selected practice, save retry and isolation passed")
