"""Check adult-selected file versions with a temporary planner and fictional learners."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from evidence_review import print_copy
from parent import ROOT, start, validate, validate_records


def household():
    return dict(lists=[], people=[
        dict(name=name, lists=[], devices=[], pauses=[], goals=[
            dict(task="Compare results", target="2026-09-30", stage="Practising")])
        for name in ("Robin", "Casey")])


def check_reader(path, current):
    cmd = [sys.executable, "-B", str(ROOT / "parent/upgrade.py"), str(path)]
    assert subprocess.run(cmd, capture_output=True).returncode == 0
    assert subprocess.run([*cmd, "--previous"], capture_output=True).returncode == 3
    first = current[0]
    for invalid in [dict(first, kind="Paper"), dict(first, office=None),
                    dict(first, office={"format": "docx", "sha256": "x" * 64}),
                    dict(first, office=dict(first['office'], format='docm')),
                    dict(first, office=dict(first['office'], path='private.docx'))]:
        try:
            validate_records([invalid])
        except ValueError:
            continue
        raise AssertionError("Invalid office details accepted")


def exercise(page, home, edited=None):
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(mode=0o700, parents=True)
    path.write_text(json.dumps(household()))
    path.chmod(0o600)
    errors, outside, posts = [], [], []
    server, link = start()
    origin = link.split("/#")[0]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: outside.append(r.url) if not r.url.startswith((origin + "/", "blob:")) else None)
    page.on("request", lambda r: posts.append(r.post_data or "") if r.method == "POST" else None)

    def records():
        data = json.loads(path.read_text())
        validate(data)
        assert not data["people"][1]["goals"][0].get("records")
        return data["people"][0]["goals"][0].get("records", [])

    def choose(data, suffix):
        page.set_input_files("#office-file", {"name": "do-not-share." + suffix,
                                              "mimeType": "application/octet-stream", "buffer": data})
        expect(page.locator("#office-file")).to_have_value("")

    def save(name):
        page.fill("#work-ref", name)
        page.fill("#work-date", "2026-09-01")
        page.press("#work-save", "Enter")

    state = page.locator("#office-state")
    try:
        page.goto(link)
        page.wait_for_selector("#workspace:visible")
        page.select_option("#jump-to", "work-ref")
        page.press("#planner-jump button", "Enter")
        page.press("#office-tools > summary", "Enter")
        expect(page.locator("#office-file")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        versions = {}
        for suffix in ("docx", "xlsx", "pptx"):
            with page.expect_download() as event:
                page.press(f'#office-desktop a[href$=".{suffix}"]', "Enter")
            file = event.value
            assert file.suggested_filename == "blank." + suffix
            versions[suffix] = file.path().read_bytes()
            if edited is not None:
                assert versions[suffix] != edited[suffix]
                versions[suffix] = edited[suffix]

        choose(b"Invalid", "docx")
        expect(state).to_contain_text("Choose another")
        save("First try")
        expect(page.locator("#message")).to_contain_text("clear the file choice")
        assert not records()
        choose(versions["xlsx"], "docx")
        expect(state).to_contain_text("Check the format")
        page.press("#office-clear", "Enter")
        expect(page.locator("#office-file")).to_be_focused()

        # A cancelled new file, even after a failed replacement, preserves the original source.
        for kind in ("Paper", "Kolibri"):
            page.select_option("#work-kind", kind)
            choose(versions["docx"], "docx")
            expect(state).to_contain_text("DOCX selected")
            choose(b"Invalid", "xlsx")
            expect(state).to_contain_text("Choose another")
            page.press("#office-clear", "Enter")
            expect(page.locator("#work-kind")).to_have_value(kind)
            expect(page.locator("#work-kind")).to_be_enabled()

        # A late file read must not leak into a new form.
        page.evaluate("""() => {
          const read = File.prototype.arrayBuffer;
          File.prototype.arrayBuffer = function() {
            File.prototype.arrayBuffer = read;
            return new Promise(resolve => window.finishRead = () => resolve(read.call(this)));
          };
        }""")
        choose(versions["docx"], "docx")
        expect(state).to_contain_text("Checking")
        save("Not ready")
        expect(page.locator("#message")).to_contain_text("Wait for the file check")
        page.once("dialog", lambda d: d.accept())
        page.press("#work-new", "Enter")
        page.evaluate("finishRead()")
        expect(state).to_be_empty()
        expect(page.locator("#work-kind")).to_have_value("Paper")

        page.press("#office-tools > summary", "Enter")
        choose(versions["docx"], "docx")
        expect(state).to_contain_text("DOCX selected")
        page.select_option("#work-status", "Assigned")
        page.fill("#work-note", "Private location")
        save("Plan first")
        expect(page.locator("#work-message")).to_have_text("Saved Plan first")
        first, = records()
        assert first["office"] == {"format": "docx", "sha256": sha256(versions["docx"]).hexdigest()}
        assert first["score"] is None and first["status"] == "Assigned"
        check_reader(path, records())

        original = page.locator("#work-row-0-0")
        original.get_by_text("Edit record", exact=True).click()
        choose(versions["xlsx"], "xlsx")
        expect(state).to_contain_text("Different version")
        choose(versions["docx"], "docx")
        expect(state).to_contain_text("matches the saved")
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Updated Plan first")
        assert records()[0] == first

        original.get_by_text("Record submission", exact=True).click()
        choose(versions["docx"], "docx")
        expect(state).to_contain_text("DOCX selected")
        save("Duplicate")
        expect(page.locator("#message")).to_contain_text("already recorded for this milestone")
        assert records() == [first]
        for i, suffix in enumerate(("xlsx", "pptx"), 1):
            if i == 2:
                page.locator("#work-row-0-1").get_by_text("Record another attempt", exact=True).click()
            choose(versions[suffix], suffix)
            expect(state).to_contain_text(suffix.upper() + " selected")
            save("Try " + str(i))
            expect(page.locator("#work-message")).to_have_text("Saved Try " + str(i))
            saved = records()
            assert len(saved) == i + 1 and saved[0] == first
            assert saved[-1]["office"] == {"format": suffix, "sha256": sha256(versions[suffix]).hexdigest()}
            assert saved[-1]["status"] == "Attempted"
            assert not saved[-1]["note"] and saved[-1]["score"] is None

        page.select_option("#work-kind", "Reviewer comment")
        page.fill("#work-feedback", "Reviewer feedback stays private")
        save("Adult note")
        expect(page.locator("#work-message")).to_have_text("Saved Adult note")
        page.locator("#work-row-0-3").get_by_text("Edit record", exact=True).click()
        page.press("#office-tools > summary", "Enter")
        choose(versions["xlsx"], "xlsx")
        expect(state).to_contain_text("Keep a reviewer comment separate")
        page.press("#office-clear", "Enter")
        expect(page.locator("#work-kind")).to_have_value("Reviewer comment")
        expect(page.locator("#work-score")).to_be_disabled()
        page.press("#work-save", "Enter")
        expect(page.locator("#work-message")).to_have_text("Updated Adult note")
        assert records()[-1]["kind"] == "Reviewer comment" and "office" not in records()[-1]

        page.select_option("#jump-to", "adult-transfer")
        page.press("#planner-jump button", "Enter")
        page.fill("#transfer-from", "2026-09-01")
        page.fill("#transfer-through", "2026-09-01")
        page.press("#transfer-form button", "Enter")
        choices = page.locator("#transfer-options")
        expect(choices).not_to_contain_text("Plan first")
        expect(choices).not_to_contain_text("Adult note")
        choices.locator("label.check", has_text="Try 2").locator("input").check()
        page.check("#transfer-check")
        with page.expect_download() as event:
            page.press("#transfer-save", "Enter")
        text = event.value.path().read_text()
        assert "Try 2" in text and "Office file" in text
        private = ["Try 1", "Casey", "Private location", "do-not-share", "sha256", "Reviewer feedback", "Adult note",
                   "River edit", "Garden edit", "Presenter only", "Bridge study",
                   *(x["office"]["sha256"] for x in saved)]
        for secret in private:
            assert secret not in text
        page.locator("#people button").last.press("Enter")
        expect(state).to_be_empty()
        expect(page.locator("#work-list")).not_to_contain_text("Try 2")
        page.press("#logout", "Enter")
        expect(page.locator("#office-tools")).to_have_count(0)
        assert "do-not-share" not in "".join(posts) and not errors and not outside, (errors, len(outside))
    finally:
        server.terminate()
        server.wait()

    # Use the actual download offline, with no editor or planner running.
    page.context.set_offline(True)
    page.goto((ROOT / "docs/evidence-review.html").as_uri())
    page.press("#adult > summary", "Enter")
    page.set_input_files("#adultFile", dict(name="adult.json", mimeType="application/json", buffer=text.encode()))
    page.select_option("#adultRecord", "0")
    expect(page.locator("#adultPreview")).to_contain_text("Office file")
    expect(page.locator("#adultPreview")).to_contain_text("Try 2")
    page.once("dialog", lambda d: d.accept())
    page.click("#adultUse")
    expect(page.locator("#kind")).to_have_value("App extract")
    page.get_by_label("Mathematics", exact=True).check()
    expect(page.locator("#observation")).to_have_value("")
    page.fill("#observation", "New detail in this revision")
    page.fill("#note", "Personal observation")
    page.click("#add")
    expect(page.locator("#cards article")).to_have_count(1)
    page.press("#adult > summary", "Enter")
    page.select_option("#adultRecord", "0")
    expect(page.locator("#adultMessage")).to_contain_text("Already linked")
    expect(page.locator("#adultUse")).to_be_disabled()
    page.fill("#from", "2026-09-01")
    page.fill("#through", "2026-09-01")
    page.locator("#cards article input").first.check()
    page.check("#ack")
    print_copy(page, os.getenv("LAMP_BROWSER", "chromium"), ["Try 2", "1 September 2026", "Mathematics"],
               [*private, "Robin", "Personal observation", "New detail in this revision", json.loads(text)["learnerId"]])
    assert not errors and all(url.startswith("file:") for url in outside), (errors, len(outside))


def run(edited=None):
    engine = os.environ.get("LAMP_BROWSER", "chromium")
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, HOME=directory):
            page = browser.new_page(viewport={"width": 320, "height": 740})
            page.set_default_timeout(5000)
            exercise(page, directory, edited)
        browser.close()
    print("Office files, version checks, repeated attempts and selective handoff passed")


if __name__ == "__main__":
    run()
