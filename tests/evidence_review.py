"""Use only invented evidence, a disposable file and an offline browser."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "docs/evidence-review.html"


def print_copy(page, engine, include, exclude):
    page.emulate_media(media="print")
    visible = page.locator("body").inner_text()
    assert all(value in visible for value in include), visible
    assert all(value not in visible for value in exclude), visible
    if engine == "chromium":
        content = page.pdf(format="A4", print_background=False, tagged=True)
        assert len(re.findall(rb"/Type\s*/Page\b", content)) == 1
        if shutil.which("pdftotext"):
            text = subprocess.check_output(["pdftotext", "-", "-"], input=content).decode()
            text = " ".join(text.split())
            assert all(value in text for value in include), text
            assert all(value not in text for value in exclude), text
    else:
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    page.emulate_media(media="screen")
    expect(page.locator("#print")).to_be_disabled()


def upload(page, record):
    page.set_input_files("#load", {"name": "record.json", "mimeType": "application/json",
                                  "buffer": json.dumps(record).encode()})


def download(page):
    if not page.locator("#files").evaluate("(el) => el.open"):
        page.press("#files summary", "Enter")
    with page.expect_download() as event:
        page.press("#save", "Enter")
    return json.loads(event.value.path().read_text())


def check_copies(page, record):
    # Strict shape checks must fail without registering a learner or replacing the current one.
    sample = record["samples"][0]
    row = sample["criteria"][0]
    invalid_rows = [
        None, [dict(row, judgement="100")], [dict(row, criterion=" ")],
        [dict(row, feedback="a" * 301)], [dict(row, private=True)],
        [row, dict(row, criterion=row["criterion"].upper())],
        [dict(row, criterion=str(i)) for i in range(9)],
    ]
    legacy = {k: v for k, v in sample.items() if k != "criteria"}
    invalid = [dict(record, samples=[dict(sample, criteria=rows)]) for rows in invalid_rows]
    invalid.extend([
        dict(record, samples=[legacy]), dict(record, schema="flask-lamp-evidence-1"),
        dict(record, samples=[dict(sample, includeCriteria=True)]),
    ])
    before = page.locator("#who option").count()
    for rejected in invalid:
        page.eval_on_selector("#status", "(el) => el.textContent = ''")
        upload(page, rejected)
        expect(page.locator("#status")).to_contain_text("No records changed")
        expect(page.locator("#who option")).to_have_count(before)
    assert download(page) == record
    upload(page, dict(record, label="Older file", schema="flask-lamp-evidence-1", samples=[legacy]))
    expect(page.locator("#who option")).to_have_count(before + 1)
    assert download(page) == dict(record, label="Older file", samples=[dict(legacy, criteria=[])])
    record = dict(record, label="Reopened")
    upload(page, record)
    expect(page.locator("#who option")).to_have_count(before + 2)
    expect(page.locator("#preview article")).to_have_count(0)
    assert download(page) == record


def check(page, path, engine):
    errors = []
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith(("file:", "blob:", "data:")) else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(path.as_uri())
    page.set_default_timeout(5000)
    expect(page.locator("#areas input")).to_have_count(8)
    expect(page.locator("#print")).to_be_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.press("#example", "Enter")
    expect(page.locator("#cards article")).to_have_count(2)
    choices = page.locator("#cards article > label:first-child input")
    choices.nth(1).check()
    choices.nth(0).check()
    expect(page.locator("#preview h3")).to_have_text(["Paper bridge · first trial", "Paper bridge · repeat"])
    page.fill("#from", "2028-03-06")
    page.fill("#through", "2028-03-09")
    expect(page.locator("#preview article")).to_have_count(2)
    page.fill("#from", "2028-03-09")
    expect(page.locator("#preview article")).to_have_count(1)
    expect(page.locator("#preview")).to_contain_text("From 9 March 2028")
    page.fill("#through", "2028-03-08")
    expect(page.locator("#rangeError")).to_be_visible()
    expect(page.locator("#ack")).to_be_disabled()
    page.fill("#through", "2028-03-09")
    expect(choices.first).not_to_be_checked()
    choices.first.check()
    page.check("#intro")
    print_copy(page, engine, ["confirm the privacy check"], ["Paper bridge", "Finch", "Envelope 3"])
    page.check("#ack")
    print_copy(page, engine, ["Paper bridge", "9 March 2028", "twice a week", "10 cm"],
               ["Finch", "first trial", "Fictional reminder", "Envelope 3", "Try a different span", "Private note"])

    page.press("#new", "Enter")
    expect(page.locator("#intro")).not_to_be_checked()
    expect(page.locator("#from")).to_have_value("")
    expect(page.locator("#through")).to_have_value("")
    expect(page.locator("#cards article")).to_have_count(0)
    page.fill("#nickname", "Private alias")
    page.press("#nickname", "Tab")
    page.fill("#date", "2028-04-21")
    page.fill("#title", "Rain gauge")
    page.fill("#activity", "Compare readings after rain.")
    page.fill("#resources", "Two trials using a jar")
    page.fill("#observation", "Read 18 mm without prompting.")
    page.press("#add", "Enter")
    expect(page.locator("#error")).to_contain_text("learning area")
    page.get_by_label("Sciences", exact=True).check()
    page.press("#support > summary", "Enter")
    page.fill("#reference", "Folder seven")
    page.set_input_files("#photo", {"name": "active.png", "mimeType": "image/png",
                                    "buffer": b'<svg onload="window.unwanted=true"></svg>'})
    expect(page.locator("#error")).to_contain_text("valid JPEG or PNG")
    expect(page.locator("#imagebox")).to_be_hidden()
    # Use an existing decorative graphic as a fictional local picture.
    png = page.locator("header .kicker").screenshot()
    page.set_input_files("#photo", {"name": "never-share-name.png", "mimeType": "image/png", "buffer": png})
    expect(page.locator("#imagebox")).to_be_visible()
    assert page.locator("#thumb").get_attribute("src").startswith("data:image/jpeg;")
    page.fill("#caption", "Illustration for a sample")
    page.press("#rubric > summary", "Enter")
    page.select_option("#judgement", index=2)
    names = page.locator("#criteria input")
    ratings = page.locator("#criteria select")
    feedback = page.locator("#criteria textarea")
    page.press("#criterionAdd", "Enter")
    names.first.fill("Read the scale")
    ratings.first.select_option(index=1)
    feedback.first.fill("Start at the bottom mark.")
    page.press("#criterionAdd", "Enter")
    names.last.fill("Read the scale")
    page.press("#add", "Enter")
    expect(page.locator("#error")).to_contain_text("different description")
    names.last.fill("Use the same interval")
    for _ in range(6):
        page.press("#criterionAdd", "Enter")
    expect(page.locator("#criterionAdd")).to_be_disabled()
    for _ in range(6):
        page.locator("#criteria button").last.press("Enter")
    expect(page.locator("#criterionAdd")).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.fill("#next", "Repeat in winter")
    page.fill("#note", "Hidden drawer")
    page.press("#add", "Enter")
    choices.first.check()
    expect(page.locator("#preview img")).to_have_count(0)
    page.check("#ack")
    print_copy(page, engine, ["Rain gauge", "18 mm"], ["Hidden drawer", "Folder seven", "Finch",
               "Private alias", "Repeat in winter", "Independent", "Illustration", "never-share-name"])
    page.check("#ack")
    page.check("#refs")
    expect(page.locator("#print")).to_be_disabled()
    page.check("#steps")
    page.check("#levels")
    private = ["Read the scale", "With guidance", "Start at the bottom mark.", "Use the same interval"]
    page.check("#ack")
    print_copy(page, engine, ["Rain gauge", "Independent"], private)
    include = page.locator("#cards .rubric-choice input")
    page.check("#ack")
    include.check()
    expect(page.locator("#print")).to_be_disabled()
    page.uncheck("#levels")
    page.check("#ack")
    print_copy(page, engine, private, ["Independent", "Hidden drawer"])
    choices.first.uncheck()
    choices.first.check()
    expect(include).not_to_be_checked()
    include.check()
    page.fill("#from", "2028-04-22")
    page.press("#allDates", "Enter")
    expect(choices.first).not_to_be_checked()
    choices.first.check()
    expect(include).not_to_be_checked()
    page.check("#levels")
    page.check("#cards .photo input")
    expect(page.locator("#preview img")).to_have_attribute("alt", "Illustration for a sample")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.check("#ack")
    print_copy(page, engine, ["21 April 2028", "Illustration for a sample", "Folder seven", "Independent",
               "Repeat in winter"], ["Hidden drawer", "Paper bridge", "Private alias", "never-share-name"])

    page.press("#files summary", "Enter")
    with page.expect_download() as event:
        page.press("#save", "Enter")
    data = event.value.path().read_text()
    record = json.loads(data)
    assert record["label"] == "Private alias" and len(record["samples"]) == 1
    assert "Hidden drawer" in data and "Finch" not in data
    assert not any(word in data for word in ("caption", "picked", "picture", "data:image", "never-share-name"))
    assert record["schema"] == "flask-lamp-evidence-2" and "includeCriteria" not in data
    assert record["samples"][0]["criteria"][0]["feedback"] == private[2]
    include.check()
    page.check("#ack")
    page.select_option("#who", "1")
    expect(page.locator("#ack")).not_to_be_checked()
    expect(page.locator("#cards article")).to_have_count(2)
    expect(page.locator("#preview")).not_to_contain_text("Rain gauge")
    expect(page.locator("#refs")).not_to_be_checked()
    page.press("#files summary", "Enter")
    upload(page, dict(record, samples=[{"date": "bad", "picture": "https://example.invalid/sample"}]))
    expect(page.locator("#status")).to_contain_text("No records changed")
    expect(page.locator("#cards article")).to_have_count(2)
    record["samples"][0]["title"] = '<img src="https://example.invalid" onerror="window.unwanted=true">'
    upload(page, record)
    expect(page.locator("#status")).to_contain_text("Opened as a separate learner")
    expect(page.locator("#cards article")).to_have_count(1)
    expect(page.locator("#cards img")).to_have_count(0)
    expect(page.locator("#cards")).to_contain_text("<img")
    choices.first.check()
    expect(page.locator("#preview img")).to_have_count(0)
    assert page.evaluate("!window.unwanted")
    page.press("#cards button:first-child", "Enter")
    expect(page.locator("#note")).to_have_value("Hidden drawer")
    expect(names.first).to_have_value(private[0])
    expect(feedback.first).to_have_value(private[2])
    names.last.fill("Use equal intervals")
    page.fill("#title", "Corrected title")
    page.press("#add", "Enter")
    expect(page.locator("#cards")).to_contain_text("Corrected title")
    expect(choices.first).not_to_be_checked()
    choices.first.check()
    expect(include).not_to_be_checked()
    include.check()
    page.locator("#cards button", has_text="Another attempt").press("Enter")
    expect(page.locator("#preview article")).to_have_count(0)
    expect(page.locator("#title")).to_have_value("Corrected title")
    expect(page.get_by_label("Sciences", exact=True)).to_be_checked()
    for key in ["date", "activity", "observation", "note", "reference", "judgement", "next"]:
        expect(page.locator("#" + key)).to_have_value("")
    for i, name in enumerate(["Read the scale", "Use equal intervals"]):
        expect(names.nth(i)).to_have_value(name)
        expect(feedback.nth(i)).to_have_value("")
        expect(ratings.nth(i)).to_have_value("")
    page.fill("#date", "2028-04-28")
    page.fill("#activity", "Compare two jars")
    page.fill("#observation", "Checked units.")
    page.press("#add", "Enter")
    attempts = download(page)
    first, second = attempts["samples"]
    assert first["criteria"][0]["feedback"] == private[2]
    assert second["criteria"] == [dict(row, judgement="", feedback="") for row in first["criteria"]]
    check_copies(page, attempts)
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.press("#clear", "Enter")
    expect(page.locator("#cards article")).to_have_count(2)
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#clear", "Enter")
    expect(page.locator("#cards article")).to_have_count(0)
    expect(page.locator("#who option")).to_have_count(1)
    expect(page.locator("#print")).to_be_disabled()
    assert not page.locator("#thumb").get_attribute("src")
    assert "Corrected title" not in page.content() and "Hidden drawer" not in page.content()
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        copy = Path(directory) / SOURCE.name
        shutil.copyfile(SOURCE, copy)
        engine = os.getenv("LAMP_BROWSER", "chromium")
        browser = pw[engine].launch()
        check(browser.new_page(offline=True, viewport={"width": 320, "height": 760}), copy, engine)
        browser.close()
    print("Offline evidence, rubrics, repeated attempts, private files, printing and reset passed")
