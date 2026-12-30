"""Check the two known practice forms in an offline browser, without a PDF viewer."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

from pdf_forms import CHOICES, LEARNERS, SIZES, sample


def download(page, selector, path):
    with page.expect_download() as event:
        page.press(selector, "Enter")
    event.value.save_as(path)


def check_saved(page, folder, size):
    def saved(choice):
        return folder / f"saved-{size}-{choice}.pdf"

    def has_answers(learner, day, checked, choice):
        expect(page.locator("#learner")).to_have_value(learner)
        expect(page.locator("#day")).to_have_value(day)
        expect(page.locator("#reviewed")).to_be_checked(checked=checked)
        expect(page.locator("#activity")).to_have_value(CHOICES[choice])
        expect(page.locator("#size")).to_have_value(size)
        expect(page.locator("#source")).to_have_value("")

    # Reloading opens a clean editor that can reproduce each complete download exactly.
    page.reload()
    if not page.locator("details").evaluate("node => node.open"):
        page.click("summary")
    for learner, day, checked, choice in LEARNERS:
        original = saved(choice).read_bytes()
        page.set_input_files("#source", saved(choice))
        expect(page.locator("#sourceStatus")).to_contain_text("Opened one")
        expect(page.locator("#learner")).to_be_focused()
        has_answers(learner, day, checked, choice)
        page.press("#preview", "Enter")
        again = folder / f"reopened-{size}-{choice}.pdf"
        download(page, "#save", again)
        assert again.read_bytes() == saved(choice).read_bytes() == original
        page.press("#clear", "Enter")
        expect(page.locator("#status")).to_contain_text("Answers cleared")
        expect(page.locator("#sourceStatus")).to_have_text("")
        expect(page.locator("#result")).not_to_contain_text(learner)
        assert page.locator("#save").get_attribute("href") is None

    # Exercise the alias length limit, accents and the embedded punctuation together.
    alias = "Cañon-Ali O'Neill Jr XXé"
    assert len(alias) == 24
    page.select_option("#size", size)
    page.fill("#learner", alias)
    page.fill("#day", "2028-02-29")
    page.select_option("#activity", CHOICES[1])
    page.press("#preview", "Enter")
    full = folder / f"long-{size}.pdf"
    download(page, "#save", full)
    page.press("#clear", "Enter")
    page.set_input_files("#source", full)
    has_answers(alias, "2028-02-29", False, 1)
    page.press("#clear", "Enter")

    # Browser undo/redo must not bring back the previous learner after clearing.
    def check_history(field, expected):
        page.focus(field)
        for shortcut in ("Control+z", "Control+y", "Control+Shift+z"):
            page.keyboard.press(shortcut)
            expect(page.locator(field)).to_have_value(expected)

    for field, text in [("#learner", "Private"), ("#day", "2028-02-29")]:
        page.focus(field)
        page.keyboard.type(text)
        page.press("#clear", "Enter")
        check_history(field, "")

    # A rejected update cannot obscure or silently mix this learner's answers.
    page.set_input_files("#source", saved(1))
    has_answers(*LEARNERS[0])
    page.press("#preview", "Enter")
    data = saved(2).read_bytes()
    for changed in [data + b"extra", data[:-2], data.replace(b"4 7 Td", b"2 7 Td", 1)]:
        assert changed != data
        page.set_input_files("#source", dict(name="changed.pdf", mimeType="application/pdf", buffer=changed))
        expect(page.locator("#sourceStatus")).to_contain_text("Unsupported")
        has_answers(*LEARNERS[0])
        expect(page.locator("#preview")).to_be_disabled()
        assert page.locator("#save").get_attribute("href") is None
        page.press("#resume", "Enter")
        expect(page.locator("#preview")).to_be_enabled()
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.set_input_files("#source", saved(2))
    expect(page.locator("#sourceStatus")).to_contain_text("cancelled")
    has_answers(*LEARNERS[0])
    page.focus("#learner")
    page.keyboard.press("End")
    page.keyboard.type("Earlier")
    page.once("dialog", lambda dialog: dialog.accept())
    page.set_input_files("#source", saved(2))
    has_answers(*LEARNERS[1])
    check_history("#learner", LEARNERS[1][0])
    page.fill("#learner", "Edited")
    page.press("#preview", "Enter")
    revision = folder / f"edited-{size}.pdf"
    download(page, "#save", revision)
    assert revision.read_bytes() != saved(2).read_bytes() == data
    page.press("#clear", "Enter")
    page.set_input_files("#source", revision)
    has_answers("Edited", *LEARNERS[1][1:])
    page.press("#clear", "Enter")

    # Clearing the form while a file is opening must prevent stale answers reappearing.
    page.evaluate("""() => {
        const read = File.prototype.arrayBuffer;
        File.prototype.arrayBuffer = function() {
            File.prototype.arrayBuffer = read;
            let finish;
            const waiting = new Promise(resolve => { finish = resolve; });
            window.finishRead = async () => {
                finish(await read.call(this));
                await waiting;
            };
            return waiting;
        };
    }""")
    page.set_input_files("#source", saved(1))
    expect(page.locator("#preview")).to_be_disabled()
    page.press("#clear", "Enter")
    page.evaluate("() => window.finishRead()")
    expect(page.locator("#sourceStatus")).to_have_text("")
    expect(page.locator("#learner")).to_have_value("")
    expect(page.locator("#preview")).to_be_enabled()
    assert page.evaluate("!localStorage.length && !sessionStorage.length")


def exercise(folder):
    with sync_playwright() as driver:
        engine = os.environ.get("LAMP_BROWSER", "chromium")
        browser = driver[engine].launch()
        page = browser.new_page(offline=True, viewport=dict(width=320, height=670))
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
        page.goto((Path(__file__).resolve().parents[1] / "docs/pdf-practice.html").as_uri())
        page.click("summary")
        for size, dimensions in SIZES.items():
            source = folder / f"blank-{size}.pdf"
            page.select_option("#size", size)
            download(page, "#blank", source)
            blank = sample(*dimensions)
            assert source.read_bytes() == blank
            for data in (sample(*dimensions, flat=True), blank[:-1] + b"X", b"%PDF" + b"x"*4096):
                page.set_input_files("#source", dict(name="other.pdf", mimeType="application/pdf", buffer=data))
                expect(page.locator("#sourceStatus")).to_contain_text("Unsupported")
                expect(page.locator("#preview")).to_be_disabled()
            page.set_input_files("#source", source)
            expect(page.locator("#sourceStatus")).to_contain_text("matched")
            expect(page.locator("#size")).to_have_value(size)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for key, value in [("learner", "A"*25), ("learner", "未知"), ("day", "2027-02-29"),
                               ("day", "2028-02-291"), ("activity", "")]:
                if key == "day":
                    page.fill("#learner", "Test")
                if key == "activity":
                    page.fill("#day", "2028-02-29")
                else:
                    page.fill("#" + key, value)
                page.press("#preview", "Enter")
                field = page.locator("#" + key)
                expect(field).to_have_attribute("aria-invalid", "true")
                expect(field).to_be_focused()
                expect(page.locator("#save")).to_be_hidden()
            for learner, day, checked, choice in LEARNERS:
                page.select_option("#size", size)
                page.fill("#learner", learner)
                page.press("#learner", "Tab")
                expect(page.locator("#day")).to_be_focused()
                page.fill("#day", day)
                page.set_checked("#reviewed", checked)
                page.select_option("#activity", CHOICES[choice])
                page.press("#preview", "Enter")
                expect(page.locator("#title")).to_be_focused()
                expect(page.locator("#result")).to_contain_text(learner)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                output = folder / f"saved-{size}-{choice}.pdf"
                download(page, "#save", output)
                assert output.read_bytes().startswith(b"%PDF-")
                assert source.read_bytes() == blank
                page.fill("#learner", "Edited")
                assert page.locator("#save").get_attribute("href") is None
                page.press("#clear", "Enter")
                for key in ("learner", "day", "activity", "source"):
                    expect(page.locator("#" + key)).to_have_value("")
                expect(page.locator("#reviewed")).not_to_be_checked()
                expect(page.locator("#result")).not_to_contain_text(learner)
                assert page.evaluate("!localStorage.length && !sessionStorage.length")
            check_saved(page, folder, size)
        assert not errors, errors
        browser.close()
        print(engine, "offline practice PDF edits, reopening, validation and learner isolation passed")


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        exercise(Path(work))
