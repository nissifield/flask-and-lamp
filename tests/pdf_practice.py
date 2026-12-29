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
        assert not errors, errors
        browser.close()
        print(engine, "offline practice form edits, validation, downloads and clearing passed")


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        exercise(Path(work))
