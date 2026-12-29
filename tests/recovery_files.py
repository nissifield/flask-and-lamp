"""Open the fictional recovery sheet's separate downloads in a fresh offline browser context."""
import base64
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from evidence_review import download

DOCS = Path(__file__).resolve().parents[1] / "docs"
LEARNERS = [("Alex", "Bridge", "Used a ruler"), ("Sam", "Drawing", "Explained a drawing")]


def open_page(browser, name):
    page = browser.new_page(offline=True)
    page.set_default_timeout(7000)
    page.goto((DOCS / name).as_uri())
    return page


def original(page):
    # A full fictional PNG is kept separately from the organiser's JPEG preview.
    encoded = page.evaluate("""() => {
        const c = document.createElement("canvas");
        c.width=240; c.height=100;
        const p = c.getContext("2d");
        p.fillStyle="white"; p.fillRect(0,0,240,100);
        p.lineWidth=6; p.beginPath(); p.moveTo(10,90); p.lineTo(120,10); p.lineTo(230,90); p.stroke();
        return c.toDataURL("image/png").split(",")[1];
    }""")
    return base64.b64decode(encoded)


def save_samples(page, folder):
    for name, title, observation in LEARNERS:
        if name == "Sam":
            page.press("#new", "Enter")
        page.fill("#nickname", name)
        page.press("#nickname", "Tab")
        page.fill("#date", "2026-03-06")
        page.fill("#title", title)
        page.fill("#activity", title)
        page.fill("#observation", observation)
        page.locator("#areas input").first.check()
        if name == "Alex":
            page.press("#support > summary", "Enter")
            page.fill("#reference", "span.png")
            image = folder / "span.png"
            image.write_bytes(original(page))
            page.set_input_files("#photo", image)
            expect(page.locator("#imagebox")).to_be_visible()
            page.fill("#caption", "Folded span")
        page.press("#add", "Enter")
        expect(page.locator("#cards article")).to_have_count(1)
        page.locator("#cards article > label:first-child input").check()
        if not page.locator("#backup").evaluate("el => el.open"):
            page.press("#backup summary", "Enter")
        for entry in ("#secret", "#repeatSecret"):
            page.fill(entry, "practice only for " + name)
        if name == "Alex":
            page.check("#withPictures")
        with page.expect_download() as event:
            page.press("#protect", "Enter")
        assert event.value.suggested_filename.endswith(".lamp")
        event.value.save_as(folder / (name + ".lamp"))
    page.close()


def compare_samples(page, folder):
    for name, title, observation in LEARNERS:
        if not page.locator("#backup").evaluate("el => el.open"):
            page.press("#backup summary", "Enter")
        page.set_input_files("#protectedFile", folder / (name + ".lamp"))
        page.fill("#secret", "practice only for " + name)
        page.press("#recover", "Enter")
        expect(page.locator("#status")).to_contain_text("Backup opened")
        expect(page.locator("#nickname")).to_have_value(name)
        expect(page.locator("#preview article")).to_have_count(0)
        expect(page.locator("#print")).to_be_disabled()
        expect(page.locator("#cards img")).to_have_count(int(name == "Alex"))
        record = download(page)
        sample, = record["samples"]
        assert record["label"] == name and sample["date"] == "2026-03-06"
        assert sample["title"] == title and sample["observation"] == observation
        if name == "Alex":
            assert sample["reference"] == "span.png"
            expect(page.locator("#cards img")).to_have_attribute("alt", "Folded span")
            assert page.locator("#cards img").get_attribute("src").startswith("data:image/jpeg;")
            # The organiser reopened successfully before the original was copied.
            assert not (folder / "span.png").exists()
        else:
            assert sample["reference"] == ""
    page.close()


def portfolio(browser, before, after):
    page = open_page(browser, "educator-demo.html")
    page.press("nav [data-step=family]", "Enter")
    page.select_option("#area", "vic")
    page.fill("#alias", "Alex")
    page.fill("#privateNote", "Blue folder")
    page.fill("#goal", "Compare lengths")
    page.press("nav [data-step=review]", "Enter")
    page.select_option("#kind", "plan")
    page.check("[value=goal]")
    page.press("nav [data-step=family]", "Enter")
    page.press("#vault summary", "Enter")
    phrase = "portfolio rehearsal only"
    for field in ("#key", "#repeat"):
        page.fill(field, phrase)
    with page.expect_download() as event:
        page.press("#save", "Enter")
    assert event.value.suggested_filename.endswith(".lamp-family")
    event.value.save_as(before)
    page.close()

    after.write_bytes(before.read_bytes())
    page = open_page(browser, "educator-demo.html")
    page.press("nav [data-step=family]", "Enter")
    page.select_option("#area", "ph")
    page.press("#vault summary", "Enter")
    page.set_input_files("#file", after)
    page.fill("#key", phrase)
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#open", "Enter")
    expect(page.locator("#saved")).to_contain_text("Opened the saved draft")
    expect(page.locator("#area")).to_have_value("vic")
    expect(page.locator("#alias")).to_have_value("Alex")
    expect(page.locator("#privateNote")).to_have_value("Blue folder")
    expect(page.locator("#goal")).to_have_value("Compare lengths")
    page.press("nav [data-step=review]", "Enter")
    page.select_option("#kind", "plan")
    expect(page.locator("[value=goal]")).not_to_be_checked()
    expect(page.locator("#paper")).not_to_contain_text("Blue folder")
    page.close()


def rehearse(browser, home):
    before = home / "before"
    after = home / "after"
    before.mkdir()
    after.mkdir()
    portfolio(browser, before / "Alex.lamp-family", after / "Alex.lamp-family")
    save_samples(open_page(browser, "evidence-review.html"), before)
    frozen = {p.name: p.read_bytes() for p in before.iterdir()}
    for name in ("Alex.lamp", "Sam.lamp"):
        (after / name).write_bytes(frozen[name])
    compare_samples(open_page(browser, "evidence-review.html"), after)
    drawing = after / "span.png"
    drawing.write_bytes(frozen["span.png"])
    page = browser.new_page(offline=True)
    page.goto(drawing.as_uri())
    assert page.locator("img").evaluate("img => img.naturalWidth === 240 && img.naturalHeight === 100")
    page.close()
    assert {p.name: p.read_bytes() for p in before.iterdir()} == frozen


if __name__ == "__main__":
    with TemporaryDirectory() as work, sync_playwright() as driver:
        browser = getattr(driver, os.environ.get("LAMP_BROWSER", "chromium")).launch()
        rehearse(browser, Path(work))
        browser.close()
    print("Two private learner copies, portfolio, observations, picture and missing original checked offline")
