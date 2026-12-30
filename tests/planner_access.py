"""Reach the last goal and selected work from a keyboard without changing any record."""
import json
import os
import re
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


def first_profile(page):
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator("#profile-hint")).to_be_visible()
        page.fill("#person", "Alex")
        page.press("#person", "Enter")
        expect(page.locator("#jump-to")).to_be_focused()
        expect(page.locator("#week-panel > summary")).to_be_in_viewport()
        expect(page.locator("#profile-hint")).to_be_hidden()
        page.fill("#person", "Sam")
        page.press("#person", "Enter")
        expect(page.locator("#heading")).to_be_focused()
        expect(page.locator("#heading")).to_have_text("Sam")
        page.click("#logout")
        expect(page.locator("#workspace")).to_have_count(0)
    finally:
        server.terminate()
        server.wait()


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
        expect(page.get_by_role("combobox", name="Theme", exact=True)).to_be_focused()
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
        page.fill("#work-feedback", "Unfinished learner feedback")
        original = page.locator("#work-feedback").element_handle()
        for target in ("#work-new", "#people button[aria-current]", "#people button:last-child"):
            page.once("dialog", lambda dialog: dialog.dismiss())
            page.press(target, "Enter")
            expect(page.locator("#heading")).to_have_text("Ari")
            expect(page.locator("#work-ref")).to_have_value("Private draft")
            expect(page.locator("#work-feedback")).to_have_value("Unfinished learner feedback")
            assert original.evaluate("field => field.isConnected")
        assert path.read_bytes() == saved
        jump("work-history-title", "#work-history-title")
        action = page.get_by_role("button", name="Edit record", exact=True)
        expect(action).to_have_accessible_description("Select Trial two · Practice task 46")
        page.once("dialog", lambda dialog: dialog.dismiss())
        action.press("Enter")
        expect(page.locator("#work-ref")).to_have_value("Private draft")
        page.once("dialog", lambda dialog: dialog.accept())
        action.press("Enter")
        assert original.evaluate("field => !field.isConnected")
        expect(page.locator("#work-feedback")).to_have_value("Repeat the count")
        expect(page.locator("#work-ref")).to_have_value("Trial two")
        page.select_option("#work-filter", "Reviewed")
        page.check("#work-list input")
        jump("work-recipient", "#work-recipient")
        expect(page.locator("#work-export")).to_be_enabled()
        page.select_option("#work-recipient", "Educator handover")
        page.fill("#handover-role", "Tutor")
        page.fill("#handover-questions", "Try again?")
        page.select_option("#work-phase", "Ready for review")
        page.check("#work-marks")
        page.check("#work-tasks")
        preview = page.locator("#work-preview")
        share = page.get_by_label("Include feedback · Repeat the count", exact=True)
        expect(preview).not_to_contain_text("Repeat the count")
        share.press("Space")
        expect(share).to_be_focused()
        copy = preview.text_content()
        assert "Try again?" in copy and "0%" in copy and "Trial two" in copy
        assert "Private storage" not in copy
        clear = page.get_by_role("button", name="Clear copy draft")
        expect(clear).to_have_accessible_description(
            "Clearing the draft removes your selection and copy details. "
            "Saved records, downloads and printouts stay in place.")
        for zoom in ("100%", "200%"):
            page.evaluate("z => document.documentElement.style.zoom = z", zoom)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), zoom
        page.evaluate("document.documentElement.style.zoom = '100%'")
        page.emulate_media(media="print")
        expect(page.locator("#workspace")).to_be_hidden()
        assert "Private planner" in page.evaluate("getComputedStyle(document.body,'::before').content")
        assert "Private storage" not in page.locator("body").inner_text()
        page.emulate_media(media="screen")
        # Export is a separate readable file. Keep it only in this disposable browser.
        with page.expect_download() as export:
            page.press("#work-export", "Enter")
        assert export.value.path().read_text().strip() == copy
        # Cancel keeps the draft. Clearing it leaves the record editor and filter alone.
        page.once("dialog", lambda dialog: dialog.dismiss())
        clear.press("Enter")
        expect(preview).to_have_text(copy)
        page.once("dialog", lambda dialog: dialog.accept())
        clear.press("Enter")
        expect(page.locator("#work-history-title")).to_be_focused()
        expect(page.locator("#work-list input:checked")).to_have_count(0)
        expect(page.locator("#work-export")).to_be_disabled()
        expect(page.locator("#work-print")).to_be_disabled()
        expect(page.locator("#work-phase")).to_have_value("Draft")
        expect(page.locator("#work-recipient")).to_have_value("Family portfolio")
        expect(page.locator("#handover-questions")).to_have_value("")
        expect(page.locator("#handover-role")).to_have_value("")
        expect(page.locator("#work-filter")).to_have_value("Reviewed")
        expect(page.locator("#work-ref")).to_have_value("Trial two")
        page.press("#work-list input", "Space")
        expect(preview).not_to_contain_text("Repeat the count")
        share.press("Space")
        expect(preview).to_contain_text("Repeat the count")
        assert all(text not in preview.text_content() for text in
                   ("Try again?", "Tutor", "0%", "Trial two", "Private storage"))
        page.fill("#work-feedback", "Discard this private response")
        jump("people", "#people button[aria-current]")
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#people button").last.press("Enter")
        expect(page.locator("#work-feedback")).to_have_value("")
        expect(picker).to_have_accessible_name("Jump to · Lou")
        expect(page.locator("#work-sharing")).to_be_empty()
        expect(page.locator("#work-sharing-count")).to_be_empty()
        expect(picker).not_to_contain_text("Practice task")
        expect(picker.locator('option[value="progress-export"]')).to_have_count(0)
        jump("task", "#task")
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        expect(page.locator("#locked h1")).to_have_accessible_description(
            re.compile("Signing out leaves saved copies in place"))
        assert "Practice task" not in page.content() and path.read_bytes() == saved
        assert export.value.path().read_text().strip() == copy
        export.value.delete()
    finally:
        server.terminate()
        server.wait()


def check_attempts(page, directory):
    path = Path(directory) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    original = sample()
    record = original["people"][0]["goals"][-1]["records"][0]
    record["kind"] = "Practical"
    path.write_text(json.dumps(original))
    path.chmod(0o600)
    server, link = start()
    try:
        page.goto(link)
        page.select_option("#jump-to", "work-history-title")
        page.press("#planner-jump button", "Enter")
        button = page.get_by_role("button", name="Record another attempt")
        expect(button).to_have_accessible_description("Select Trial two · Practice task 46")
        button.press("Enter")
        expect(page.locator("#work-ref")).to_be_focused()
        expect(page.locator("#work-goal")).to_have_value("45")
        expect(page.locator("#work-kind")).to_have_value("Practical")
        expect(page.locator("#work-status")).to_have_value("Attempted")
        for name in ("ref", "note", "feedback", "score", "next", "followup"):
            expect(page.locator("#work-" + name)).to_have_value("")
        page.fill("#work-ref", "Trial three")
        page.select_option("#work-status", "Assigned")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Saved Trial three")
        page.get_by_role("button", name="Record submission").press("Enter")
        page.fill("#work-ref", "Third submission")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Saved Third submission")
        after = json.loads(path.read_text())
        saved = after["people"][0]["goals"][-1]["records"]
        assert len(saved) == 3 and saved[0] == record
        assert saved[1]["status"] == "Assigned" and saved[2]["status"] == "Attempted"
        assert all(r["score"] is None and not r["note"] for r in saved[1:])
        assert original["people"][1] == after["people"][1]
        page.press("#logout", "Enter")
    finally:
        server.terminate()
        server.wait()


def check_week_drafts(page, directory):
    expected = sample()
    expected["week"] = dict(start="2028-04-01", days=[0, 2, 3], review=3, tasks=[
        dict(task="Count books", name="Lou", day=0, mode="Fixed", minutes=15,
             material="", done=True, optional=False)])
    expected = validate(expected)
    path = Path(directory) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    path.write_text(json.dumps(expected))
    path.chmod(0o600)
    drafts = {"#work-ref": "Ari draft", "#work-feedback": "Unfinished feedback",
              "#goal-task-0": "Revised milestone"}
    prompts = []

    def confirm(dialog):
        prompts.append(dialog.message)
        if len(prompts) == 1:
            dialog.dismiss()
        else:
            dialog.accept()

    def check_drafts():
        for field, value in drafts.items():
            assert page.input_value(field) == value, field
        assert json.loads(path.read_text()) == expected

    server, link = start()
    page.on("dialog", confirm)
    try:
        page.goto(link)
        page.select_option("#jump-to", "work-ref")
        page.press("#planner-jump button", "Enter")
        for field, value in drafts.items():
            page.fill(field, value)
        page.select_option("#jump-to", "week-panel")
        page.press("#planner-jump button", "Enter")
        page.select_option("#teach-person", "Lou")
        page.locator("#teach-output").get_by_role("button", name="Reopen", exact=True).press("Enter")
        expect(page.locator("#teach-note")).to_contain_text("Activity updated.")
        expected["week"]["tasks"][0]["done"] = False
        check_drafts()
        page.press("#teach-undo", "Enter")
        expect(page.locator("#teach-note")).to_contain_text("Last change undone.")
        expected["week"]["tasks"][0]["done"] = True
        check_drafts()
        assert not prompts

        page.select_option("#jump-to", "goal-task-0")
        page.press("#planner-jump button", "Enter")
        before = path.read_bytes()
        page.press("#goal-task-0", "Enter")
        assert len(prompts) == 1
        check_drafts()
        assert path.read_bytes() == before
        page.press("#goal-task-0", "Enter")
        expect(page.locator("#goal-stage-0")).to_be_focused()
        assert len(prompts) == 2
        expected["people"][0]["goals"][0]["task"] = drafts["#goal-task-0"]
        assert json.loads(path.read_text()) == expected
        expect(page.locator("#work-ref")).to_have_value("")
        expect(page.locator("#work-feedback")).to_have_value("")
        page.press("#logout", "Enter")
    finally:
        page.remove_listener("dialog", confirm)
        server.terminate()
        server.wait()


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport=dict(width=320, height=760))
        with tempfile.TemporaryDirectory() as empty, patch.dict(os.environ, HOME=empty):
            first_profile(page)
        with patch.dict(os.environ, HOME=home):
            check(page, home)
        with tempfile.TemporaryDirectory() as attempts, patch.dict(os.environ, HOME=attempts):
            check_attempts(page, attempts)
        with tempfile.TemporaryDirectory() as week, patch.dict(os.environ, HOME=week):
            check_week_drafts(page, week)
        browser.close()
    print("Planner shortcuts, private printing, keyboard focus and draft protection passed")
