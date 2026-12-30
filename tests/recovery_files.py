"""Open the fictional recovery sheet's separate downloads in a fresh offline browser context."""
import base64
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from evidence_review import download
from recovery_example import OFFICE_FILES, compare_planner, fixture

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


def save_worksheets(browser, folder):
    page = open_page(browser, "victoria-plan.html")
    page.fill("#where", "Library on Thursday")
    page.check("#identify")
    page.fill("#child", "Leave this out")
    page.press("#draft summary", "Enter")
    for field in ("#draft-secret", "#draft-repeat"):
        page.fill(field, "fictional subject draft")
    with page.expect_download() as saved:
        page.press("#draft-save", "Enter")
    saved.value.save_as(folder / "Thursday.lamp-plan")
    page.close()

    page = open_page(browser, "state-review.html")
    page.select_option("#region", "qld")
    page.fill("#note0", "Compare lengths")
    page.check("#progress")
    page.fill("#note2", "Sketch B")
    page.fill("#alias", "Separate private alias")
    page.press("#draft summary", "Enter")
    for field in ("#secret", "#repeat"):
        page.fill(field, "fictional progress draft")
    with page.expect_download() as saved:
        page.press("#save-draft", "Enter")
    saved.value.save_as(folder / "Review.lamp-state")
    page.close()


def compare_worksheets(browser, folder):
    page = open_page(browser, "victoria-plan.html")
    page.press("#draft summary", "Enter")
    page.fill("#draft-secret", "fictional subject draft")
    page.set_input_files("#draft-file", folder / "Thursday.lamp-plan")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#draft-open", "Enter")
    expect(page.locator("#draft-status")).to_contain_text("Draft opened")
    expect(page.locator("#where")).to_have_value("Library on Thursday")
    expect(page.locator("#child")).to_have_value("")
    expect(page.locator("#draft-secret")).to_have_value("")
    page.close()

    page = open_page(browser, "state-review.html")
    page.select_option("#region", "tas")
    page.press("#draft summary", "Enter")
    page.fill("#secret", "fictional progress draft")
    page.set_input_files("#draft-file", folder / "Review.lamp-state")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#open-draft", "Enter")
    expect(page.locator("#draft-status")).to_contain_text("Opened")
    expect(page.locator("#region")).to_have_value("qld")
    expect(page.locator("#progress")).to_be_checked()
    expect(page.locator("#note2")).to_have_value("Sketch B")
    expect(page.locator("#alias")).to_have_value("")
    expect(page.locator("#print")).to_be_disabled()
    page.check("#plan")
    expect(page.locator("#note0")).to_have_value("Compare lengths")
    page.close()


def file_check(browser, before, after, home):
    page = open_page(browser, "recovery-files.html")
    page.set_viewport_size(dict(width=320, height=680))
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    originals = [before / name for name in
                 ("Alex.lamp", "Sam.lamp", "span.png", "Alex.lamp-family", "original-week.txt",
                  "Thursday.lamp-plan", "Review.lamp-state", *OFFICE_FILES)]
    page.select_option("#mode", "record")
    page.set_input_files("#files", originals)
    page.press("#run", "Enter")
    expect(page.locator("#download")).to_be_visible()
    names = page.locator("#list li").all_text_contents()
    assert sorted(names) == sorted(p.name for p in originals)
    receipt = home / "receipt.txt"
    with page.expect_download() as event:
        page.press("#download", "Enter")
    event.value.save_as(receipt)
    lines = receipt.read_text().splitlines()
    assert lines[:2] == ["Flask and Lamp offline files v1", str(len(originals))]
    assert lines[2:] == [hashlib.sha256(name.encode() + b"\0" + (before / name).read_bytes()).hexdigest()
                         for name in names]
    page.emulate_media(media="print")
    expect(page.locator("#list")).to_be_hidden()
    page.emulate_media(media="screen")
    page.press("#clear", "Enter")
    expect(page.locator("#download")).to_be_hidden()
    expect(page.locator("#files")).to_have_value("")
    expect(page.locator("#list li")).to_have_count(0)
    expect(page.locator("#mode")).to_be_focused()
    assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
    page.close()

    # A fresh tab has only the separately kept receipt and selected replacement files.
    page = open_page(browser, "recovery-files.html")
    page.set_viewport_size(dict(width=320, height=680))
    page.set_input_files("#receipt", receipt)
    status = page.locator("#status")

    def check(files, message="Check incomplete"):
        page.set_input_files("#files", files)
        expect(status).to_have_text("")
        page.press("#run", "Enter")
        expect(status).to_contain_text(message)
        expect(status).to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    copied = [after / name for name in reversed(names)]
    (after / "span.png").write_bytes((before / "span.png").read_bytes())
    for missing in ("span.png", "Thursday.lamp-plan", "Review.lamp-state", "Alex.lamp-family", *OFFICE_FILES):
        check([path for path in copied if path.name != missing])
        expect(status).to_contain_text("rows · " + str(names.index(missing) + 1) + ".")
    # An old copy renamed to the expected later filename must also fail.
    first, later = OFFICE_FILES
    (after / later).write_bytes((after / first).read_bytes())
    check(copied)
    expect(status).to_contain_text("rows · " + str(names.index(later) + 1) + ".")
    expect(status).to_contain_text("Unmatched files · 1")
    (after / later).write_bytes((before / later).read_bytes())
    check(copied, "All selected files match")
    # An unrelated item, an earlier copy and swapped names all fail.
    extra = after / "other.txt"
    extra.write_bytes(b"separate sample")
    check([*copied, extra])
    expect(status).to_contain_text("Unmatched files · 1")
    alex, sam = after / "Alex.lamp", after / "Sam.lamp"
    alex.write_bytes(b"stale")
    check(copied)
    alex.write_bytes((before / "Sam.lamp").read_bytes())
    sam.write_bytes((before / "Alex.lamp").read_bytes())
    check(copied)
    expect(status).to_contain_text("Unmatched files · 2")
    for path in [alex, sam]:
        path.write_bytes((before / path.name).read_bytes())
    check(copied, "All selected files match")
    page.set_input_files("#receipt", dict(name="truncated.txt", mimeType="text/plain",
                                         buffer="\n".join(lines[:-1]).encode()))
    check(copied)
    page.select_option("#mode", "record")
    empty = after / "empty"
    empty.touch()
    check([empty])
    expect(page.locator("#download")).to_be_hidden()
    check([after / "Alex.lamp", before / "Alex.lamp"])
    expect(status).to_contain_text("share a name")
    assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
    page.close()


def rehearse(browser, home):
    before = home / "before"
    after = home / "after"
    before.mkdir()
    after.mkdir()
    portfolio(browser, before / "Alex.lamp-family", after / "Alex.lamp-family")
    save_samples(open_page(browser, "evidence-review.html"), before)
    save_worksheets(browser, before)
    fixture(home / "planner", office_files=before)
    (before / "original-week.txt").write_bytes((home / "planner/original-week.txt").read_bytes())
    frozen = {p.name: p.read_bytes() for p in before.iterdir()}
    for name in ("Alex.lamp", "Sam.lamp", "original-week.txt", "Thursday.lamp-plan", "Review.lamp-state", *OFFICE_FILES):
        (after / name).write_bytes(frozen[name])
    compare_samples(open_page(browser, "evidence-review.html"), after)
    compare_worksheets(browser, after)
    drawing = after / "span.png"
    file_check(browser, before, after, home)
    compare_planner(home / "planner/plan.json", after / "original-week.txt", office_files=after)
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
    print("Two learner copies, portfolio, plan, worksheets, originals, both Office attempts and file receipt checked offline")
