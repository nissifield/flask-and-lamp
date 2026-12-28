"""Compare the printable and Kolibri starter editions. No private records or real assignments."""
import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile
from uuid import UUID, uuid5

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import assessment
import resources


def check_sources(work):
    code, learner = assessment.learner_page()
    assert learner == assessment.PAGE.read_text(encoding="utf-8"), "Run python3 classroom/assessment.py --refresh"
    assert learner.count(code) == 4
    folder = assessment.archive(work, code, learner)
    guide = (folder / "guide.html").read_text(encoding="utf-8")
    archived = (folder / "learner.html").read_text(encoding="utf-8")
    assert code in guide and code in archived
    # Match the starter references without loading Kolibri or executing its setup code.
    channel = (ROOT / "classroom/channel.py").read_text()
    installer = (ROOT / "classroom/install.py").read_text()
    starter = re.search(r'CHANNEL = UUID\("([0-9a-f]+)"\)', channel)[1]
    assert starter in archived and 'version=1,' in channel
    for filename, title in ast.literal_eval(re.search(r'RESOURCES = (\[.*?\])', channel, re.S)[1]):
        assert uuid5(UUID(starter), filename).hex in archived and title in archived
    assert re.search(r'BOOKS = "([0-9a-f]+)"', installer)[1] in archived
    readings = ast.literal_eval(re.search(r'READINGS = (\[.*?\])', installer, re.S)[1])
    assert len(readings) == 3 and list(map(archived.index, readings)) == sorted(map(archived.index, readings))
    assert folder.stat().st_mode & 0o077 == 0
    assert 'href="/' not in archived and 'src="/' not in archived
    assert "Adult marking guide" not in archived and "correct" not in archived
    resources.build(assessment.PORTAL, work / "channel")
    with ZipFile(work / "channel/review.perseus") as quiz:
        settings = json.loads(quiz.read("exercise.json"))
        assert settings["randomize"] is False
        ids = settings["assessment_item_ids"]
        assert len(ids) == 6
        for item_id, (prompt, answers, correct) in zip(ids, resources.questions, strict=True):
            item = json.loads(quiz.read(item_id + ".json"))["question"]
            assert item["content"].startswith(prompt)
            options = item["widgets"]["radio 1"]["options"]
            assert options["randomize"] is False
            assert [choice["content"] for choice in options["choices"]] == answers
            assert [i for i, choice in enumerate(options["choices"]) if choice["correct"]] == [correct]
            key = f"{chr(65 + correct)} · {answers[correct]}"
            assert key in guide and key not in archived
    changed = [("Changed task", ["One", "Two"], 0), *resources.questions[1:]]
    with patch.object(assessment, "questions", changed):
        revision, newer = assessment.learner_page()
        assert revision != code
        assert assessment.archive(work, revision, newer) != folder
        assert (folder / "guide.html").read_text(encoding="utf-8") == guide
        assert (folder / "learner.html").read_text(encoding="utf-8") == archived
    return folder, code, revision


def check_print(page, code, expect):
    large = page.get_by_role("checkbox", name="Larger type")
    for bigger in (False, True):
        large.set_checked(bigger)
        for pack, count in (("all", 5 if bigger else 3), ("questions", 2 if bigger else 1),
                            ("alternatives", 2 if bigger else 1)):
            page.select_option("#pack", pack)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if pack == "questions":
                expect(page.locator("section:visible")).to_have_count(1)
                expect(page.locator("#questions")).to_contain_text("exercise book")
            if os.environ["LAMP_BROWSER"] != "chromium":
                continue
            for size in ("A4", "Letter"):
                pdf = page.pdf(format=size, print_background=False, tagged=True)
                assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == count, (pack, bigger, size)
                if not shutil.which("pdftotext"):
                    continue
                text = subprocess.check_output(["pdftotext", "-", "-"], input=pdf).decode()
                sheets = [" ".join(p.split()) for p in text.split("\f") if p.strip()]
                assert len(sheets) == count and code in text and "Adult marking guide" not in text
                for number, sheet in enumerate(sheets, 1):
                    assert f"{number} / {count}" in sheet
                if pack == "alternatives":
                    assert "Observe change" in sheets[-1] and "Keep for later" in sheets[-1]
                    continue
                for i, (prompt, choices, _) in enumerate(resources.questions):
                    matches = [sheet for sheet in sheets if prompt in sheet]
                    assert len(matches) == 1, prompt
                    for letter, choice in zip("ABC", choices, strict=True):
                        assert f"{letter}. {choice}" in matches[0], (i, letter)
                assert ("My review" in text) == (pack == "all")
    large.uncheck()
    page.select_option("#pack", "all")
    expect(page.locator("#questions")).to_contain_text("answer sheet")


def check_mixed(page, code, expect):
    page.select_option("#pack", "mixed")
    expect(page.locator("section:visible")).to_have_count(5)
    expect(page.locator("#register")).to_contain_text("Printable 4 · Alternative 3 · Deferred 0")
    page.get_by_role("button", name="Add a resource").press("Enter")
    items = page.locator(".manual-resource")
    pdf = items.first
    pdf.get_by_label("Resource title").fill("Map PDF")
    pdf.get_by_label("Resource ID").fill("Atlas-8 v2")
    pdf.get_by_label("Creator and permission").fill("Elm Press · sample grant")
    pdf.locator("select").select_option("attach")
    pdf.get_by_label("Printable file").fill("Map B page 3")
    verified = pdf.get_by_role("checkbox")
    page.press("#print", "Enter")
    expect(verified).to_be_focused()
    expect(pdf.locator(".resource-summary")).to_contain_text("Deferred")
    verified.check()
    expect(pdf.locator(".resource-summary")).to_contain_text("Printable")
    pdf.get_by_label("Resource ID").fill("Atlas-8 v3")
    expect(verified).not_to_be_checked()
    page.emulate_media(media="print")
    expect(pdf).to_contain_text("Deferred")
    assert "Map B page 3" not in pdf.inner_text()
    page.emulate_media(media="screen")
    verified.check()
    page.get_by_role("button", name="Add a resource").press("Enter")
    video = items.nth(1)
    video.get_by_label("Resource title").fill("Cloud video")
    video.get_by_label("Resource ID").fill("CLD 4")
    video.get_by_label("Creator and permission").fill("Oak · viewing only")
    video.locator("select").select_option("custom")
    video.locator("textarea").fill("Sketch <two> cloud shapes and compare them.")
    video.get_by_label("Digital skill").fill("Scrub the timeline")
    page.get_by_role("button", name="Add a resource").press("Enter")
    unclear = items.last
    unclear.get_by_label("Resource title").fill("Wildlife booklet")
    unclear.get_by_label("Creator and permission").fill("Rights unclear")
    expect(page.locator("#register")).to_contain_text("Printable 5 · Alternative 4 · Deferred 1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.emulate_media(media="print")
    expect(page.locator("select:visible, input:visible, textarea:visible")).to_have_count(0)
    expected = [code, "The Good Samaritan", "Flask and Lamp originals", "Book Dash and CC BY",
                "Wendy Shelembe", "Printable · Map PDF", "Atlas-8 v3", "Elm Press", "Map B page 3",
                "Alternative · Cloud video", "Sketch <two> cloud shapes", "Scrub the timeline",
                "Deferred · Wildlife booklet", "Rights unclear", "Keep for later"]
    def check_text(text):
        flat = " ".join(text.split())
        for marker in expected:
            assert marker in flat, marker
        for marker in ("Adult marking guide", "Atlas-8 v2", "Remove resource"):
            assert marker not in flat, marker
    check_text(page.locator("body").inner_text())
    if os.environ["LAMP_BROWSER"] == "chromium" and shutil.which("pdftotext"):
        for size in ("A4", "Letter"):
            doc = page.pdf(format=size, print_background=False, tagged=True)
            check_text(subprocess.check_output(["pdftotext", "-", "-"], input=doc).decode())
    page.emulate_media(media="screen")
    page.once("dialog", lambda dialog: dialog.accept())
    unclear.locator("button").press("Enter")
    expect(items).to_have_count(2)
    page.select_option("#pack", "alternatives")
    expect(page.locator("#register")).to_be_hidden()


def check_browser(folder, code, revision):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw[os.environ["LAMP_BROWSER"]].launch()
        page = browser.new_page(viewport={"width": 320, "height": 740})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
        page.context.set_offline(True)
        page.goto((folder / "learner.html").as_uri())
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("section:visible")).to_have_count(3)
        for i, (prompt, answers, _) in enumerate(resources.questions):
            question = page.locator(".questions > li").nth(i)
            expect(question).to_contain_text(prompt)
            expect(question.locator("li")).to_have_text(answers)
        check_print(page, code, expect)
        check_mixed(page, code, expect)
        page.select_option("#pack", "answers")
        expect(page.locator("section:visible")).to_have_count(1)
        expect(page.locator(".blanks li")).to_have_count(6)
        page.select_option("#pack", "alternatives")
        activities = page.locator("article")
        expect(page.locator("textarea:visible")).to_have_count(0)
        activities.nth(0).locator("select").select_option("defer")
        activities.nth(1).locator("select").select_option("custom")
        field = activities.nth(1).locator("textarea")
        page.press("#print", "Enter")
        expect(field).to_be_focused()
        field.fill("Draw <two> groups of four.")
        page.emulate_media(media="print")
        expect(activities.nth(0).locator(".task")).to_contain_text("Deferred")
        expect(activities.nth(1).locator(".task")).to_have_text("Draw <two> groups of four.")
        expect(activities.nth(2).locator(".task")).to_contain_text("fictional observations")
        expect(page.locator("select:visible")).to_have_count(0)
        page.emulate_media(media="screen")
        page.goto((folder / "guide.html").as_uri())
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#code", revision)
        expect(page.locator("#match")).to_contain_text("mismatch")
        expect(page.locator("button")).to_be_disabled()
        page.emulate_media(media="print")
        expect(page.locator("main")).to_be_hidden()
        page.emulate_media(media="screen")
        page.fill("#code", code)
        expect(page.locator("button")).to_be_enabled()
        expect(page.locator("main li")).to_have_count(6)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        result = check_sources(Path(directory))
        if os.getenv("LAMP_BROWSER"):
            check_browser(*result)
    print("Starter review and guide checks passed")
