"""A day planned for one learner becomes two separate observations and a reviewed copy."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from australia import kit
from evidence_review import download, print_copy
from my_lamp_day import check as prepare_day


def rehearse(page, folder, engine):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    document = prepare_day(page, folder)
    kit(folder)
    page.context.set_offline(True)
    page.goto((folder / "docs/evidence-review.html").as_uri())
    page.press("#day summary", "Enter")

    def choose(text):
        page.set_input_files("#dayFile", {"name": "my-lamp-day.json", "mimeType": "application/json",
                                         "buffer": text.encode()})

    for bad in [document.replace("02-29", "02-30"), document.replace("25", "0"),
                document.replace("Test the bridge", "https://example.org"),
                document.replace('{"schema"', '{"extra":true,"schema"'),
                document.replace('{"schema"', '{"schema":"duplicate","schema"'),
                " " * 98305]:
        choose(bad)
        expect(page.locator("#dayMessage")).to_contain_text("original My Lamp day")
        expect(page.locator("#dayPick")).to_be_hidden()

    choose(document)
    expect(page.locator("#dayTask option")).to_have_count(3)
    page.press("#new", "Enter")
    expect(page.locator("#dayTask")).to_be_empty()
    page.fill("#nickname", "Finch")
    page.press("#day summary", "Enter")
    choose(document)
    page.select_option("#dayTask", "Test the bridge")
    expect(page.locator("#dayPreview")).to_contain_text("Finch")
    page.once("dialog", lambda d: d.dismiss())
    page.click("#dayUse")
    expect(page.locator("#title")).to_have_value("")
    page.once("dialog", lambda d: d.accept())
    page.click("#dayUse")
    expect(page.locator("#title")).to_have_value("Test the bridge")
    expect(page.locator("#date")).to_have_value("2028-02-29")
    expect(page.locator("#dayTask")).to_be_empty()
    for key in ("observation", "judgement", "activity", "next", "note"):
        expect(page.locator("#" + key)).to_have_value("")
    expect(page.locator("#cards article")).to_have_count(0)
    page.locator("#areas input").nth(2).check()
    page.fill("#activity", "Load the bridge")
    page.fill("#observation", "The books moved")
    page.fill("#note", "Kept in drawer")
    page.click("#rubric summary")
    page.click("#criterionAdd")
    page.fill("#criteria input", "Same span")
    page.select_option("#criteria select", index=1)
    page.click("#add")
    page.locator("#cards button").filter(has_text="Another attempt").click()
    expect(page.locator("#criteria select")).to_have_value("")
    page.fill("#date", "2028-03-01")
    page.fill("#activity", "Repeat with pencil marks")
    page.fill("#observation", "The supports stayed still")
    page.select_option("#criteria select", index=2)
    page.click("#add")
    page.locator("#cards article").filter(has_text="stayed still").locator("label").first.click()
    page.locator("#cards .observation-choice input:visible").check()
    page.locator("#cards .rubric-choice input:visible").check()
    page.check("#ack")
    print_copy(page, engine, ["Same span", "Independent", "The supports stayed still"],
               ["The books moved", "Finch", "Good work", "Draw the span", "Kept in drawer"])
    data = download(page)
    assert len(data["samples"]) == 2
    assert not any(s in json.dumps(data) for s in ["Draw the span", "Good work", "Explain on Thursday"])
    page.goto((folder / "docs/australia.html").as_uri())
    page.fill("#learner", "Finch")
    page.locator("#areas summary").filter(has_text="Compare").press("Enter")
    page.once("dialog", lambda d: d.accept())
    page.set_input_files("#compare", {"name": "evidence.json", "mimeType": "application/json",
                                      "buffer": json.dumps(data).encode()})
    expect(page.locator("#coverage article").nth(2)).to_contain_text("2 dated samples")
    expect(page.locator("#coverage select").nth(2)).to_have_value("Needs planning")
    assert not errors, errors


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with sync_playwright() as pw, TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        browser = pw[engine].launch()
        rehearse(browser.new_page(viewport={"width": 320, "height": 740}), Path(home), engine)
        browser.close()
    print("Planner day to offline evidence, second attempt, selective review and area map passed")
