"""Send a shared plan and individual saved work to the offline organiser."""
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from evidence_review import print_copy
from parent import ROOT, start, validate
from period_report import sample


def exercise(page, home):
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    household = json.loads(json.dumps(sample()).replace("2028-", "2024-").replace("2027-", "2023-"))
    goal = household["people"][0]["goals"][0]
    goal["records"][0]["kind"] = "Kolibri"
    path.write_text(json.dumps(household))
    path.chmod(0o600)
    original = path.read_bytes()
    server, link = start()
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(e.stack))
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith(
        ("file:", "http://127.0.0.1:", "blob:")) else None)

    def prepare():
        page.select_option("#jump-to", "adult-transfer")
        page.press("#planner-jump button", "Enter")
        expect(page.locator("#adult-transfer > summary")).to_be_focused()
        page.fill("#transfer-from", "2024-02-28")
        page.fill("#transfer-through", "2024-03-05")
        page.press("#transfer-form button", "Enter")
        choices = page.locator("#transfer-options")
        for private in ("Private", "Sibling", "After range", "Before range", "Earlier goal", "Missing model"):
            expect(choices).not_to_contain_text(private)
        expect(page.locator("#transfer-message")).to_contain_text("2 assigned or unreturned")
        for task in ("Household plans", "First bridge", "Revised bridge"):
            label = choices.locator("label.check", has_text=task)
            label.locator("input").check()
            fields = label.locator("+ div")
            if task == "Household plans":
                fields.locator("select").select_option(label="Compare bridge designs")
            else:
                fields.locator("select").select_option(index=3)
        expect(page.locator("#transfer-check")).to_be_disabled()
        choices.locator("input[type=date]").fill("2024-03-04")
        expect(page.locator("#transfer-check")).to_be_disabled()
        choices.locator("input[type=date]").fill("2024-03-05")
        page.check("#transfer-check")
        expect(page.locator("#transfer-save")).to_be_enabled()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def export():
        preview = page.text_content("#transfer-file")
        with page.expect_download() as result:
            page.press("#transfer-save", "Enter")
        assert result.value.suggested_filename == "adult-evidence.json"
        assert result.value.path().read_text() == preview
        expect(page.locator("#transfer-file")).to_be_empty()
        return preview

    try:
        page.goto(link)
        prepare()
        exact = page.locator("#transfer-exact > summary")
        exact.press("Enter")
        expect(page.locator("#transfer-file")).to_be_visible()
        page.press("#transfer-clear", "Enter")
        expect(page.locator("#transfer-from")).to_be_focused()
        expect(page.locator("#transfer-file")).to_be_empty()
        expect(page.locator("#transfer-save")).to_be_disabled()
        assert path.read_bytes() == original
        prepare()
        expect(page.locator("#transfer-file")).to_be_hidden()
        exact.press("Enter")
        page.fill("#transfer-through", "2024-02-28")
        expect(page.locator("#transfer-save")).to_be_disabled()
        expect(page.locator("#transfer-file")).to_be_empty()
        assert path.read_bytes() == original
        prepare()
        expect(page.locator("#transfer-file")).to_be_hidden()
        exact.press("Enter")
        page.locator("#people button").last.click()
        expect(page.locator("#transfer-options")).to_be_empty()
        expect(page.locator("#transfer-file")).to_be_empty()
        page.locator("#people button").first.click()
        prepare()
        expect(page.locator("#transfer-file")).to_be_hidden()
        raw = export()
        data = json.loads(raw)
        assert data["learner"] == "Ari" and data["schema"] == "lamp-adult-evidence-v1"
        assert all(bad not in raw for bad in ("Private", "Sibling", "02:00:", "Before range", "After range",
                                            "Lou", "Paper reply", "Missing model", "Fold a beam", "Not started"))
        plan, second, first = data["records"]
        assert plan["type"] == "plan" and not plan["date"] and not plan["observation"]
        assert first["activityId"] == second["activityId"] == plan["id"]
        assert plan["goal"] == first["goal"] == second["goal"] == goal["task"]
        assert first["source"] == "Paper" and first["activity"].endswith("0%")
        assert second["source"] == "Kolibri" and second["activity"].endswith("81%")
        assert second["checkedDate"] == second["date"] == "2024-03-05"
        assert second["observation"] == "Compare the diagrams" and second["resources"] == "Shared supplies"
        assert second["id"] != first["id"]
        saved = validate(json.loads(path.read_text()))
        assert "evidenceId" not in saved["people"][1]
        assert "evidenceId" not in saved["week"]["tasks"][0]
        prepare()
        assert export() == raw
        # A corrected title still identifies the original attempt.
        page.press("#portfolio > summary", "Enter")
        page.locator("#work-list article").filter(has_text="First bridge").get_by_text("Edit record").click()
        page.fill("#work-ref", "First bridge v2")
        page.click("#work-save")
        expect(page.locator("#work-message")).to_contain_text("Updated")
        prepare()
        assert json.loads(export())["records"][2]["id"] == first["id"]
        page.press("#logout", "Enter")
        expect(page.locator("#locked")).to_be_visible()
        assert data["learnerId"] not in page.content()
    finally:
        server.terminate()
        server.wait()

    # Verify actual bytes in the offline reader with the planner and network gone.
    page.context.set_offline(True)
    page.goto((ROOT / "docs/evidence-review.html").as_uri())
    page.press("#adult > summary", "Enter")
    page.set_input_files("#adultFile", dict(name="adult-evidence.json", mimeType="application/json", buffer=raw.encode()))
    page.select_option("#adultRecord", "1")
    expect(page.locator("#adultPreview")).to_contain_text("Revised bridge")
    page.once("dialog", lambda d: d.accept())
    page.click("#adultUse")
    expect(page.locator("#observation")).to_have_value(second["observation"])
    expect(page.locator("#date")).to_have_value(second["date"])
    expect(page.locator("#planned")).to_have_value(plan["plannedDate"])
    # Finish the parent review using real bytes from the planner. A selected picture
    # must not silently opt the observation, sibling or private note into the PDF.
    page.get_by_label("Mathematics", exact=True).check()
    page.fill("#note", "Keep this reminder private")
    page.press("#support > summary", "Enter")
    picture = page.locator("header .kicker").screenshot()
    page.set_input_files("#photo", {"name": "private-bridge.png", "mimeType": "image/png", "buffer": picture})
    expect(page.locator("#imagebox")).to_be_visible()
    page.fill("#caption", "Second bridge drawing")
    page.click("#add")
    page.fill("#from", second["date"])
    page.fill("#through", second["date"])
    page.locator("#cards article input").first.check()
    page.check("#cards .photo input")
    expect(page.locator("#preview img")).to_have_count(1)
    expect(page.locator("#cards .observation-choice input")).not_to_be_checked()
    page.check("#ack")
    print_copy(page, os.getenv("LAMP_BROWSER", "chromium"),
               ["81%", "Second bridge drawing", "5 March 2024", "Mathematics"],
               ["Ari", "Lou", first["title"], second["observation"], "Keep this reminder private",
                data["learnerId"], "private-bridge.png"])
    assert not errors and not external, (errors, external)
    for bad in (saved["people"][0]["evidenceId"], "short", 1):
        saved["people"][1]["evidenceId"] = bad
        try:
            validate(saved)
        except ValueError:
            continue
        raise AssertionError("Invalid or duplicate evidence identifier accepted")


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        page = browser.new_page(viewport={"width": 320, "height": 760})
        page.set_default_timeout(5000)
        exercise(page, home)
        browser.close()
    print("Adult transfer, private selection, stable attempts and offline handoff passed")
