"""Use fictional records and test the downloaded organiser offline."""
import os
from pathlib import Path
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


SOURCE = Path(__file__).resolve().parents[1] / "docs/evidence-review.html"


def backup_focus(browser):
    # Check the exact offline page a parent gets when extracting the kit.
    with ZipFile(SOURCE.parents[1] / "materials/pilot/australia.zip") as kit:
        content = kit.read("docs/evidence-review.html")
    assert content == SOURCE.read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / SOURCE.name
        copy.write_bytes(content)
        for width, height, zoom in [(320, 740, 1), (740, 320, 1), (1280, 780, 2), (1280, 780, 4), (320, 195, 1)]:
            page = browser.new_page(offline=True, viewport={"width": width, "height": height})
            page.goto(copy.as_uri())
            page.evaluate("zoom => document.documentElement.style.zoom = zoom", zoom)
            page.press("#example", "Enter")
            page.press("#backup summary", "Enter")
            page.press("#protect", "Enter")
            expect(page.locator("#status")).to_contain_text("14 characters")
            for selector in ("#secret", "#backup summary", "#clear", "#example", "#new", "#nickname", "#who"):
                field = page.locator(selector)
                expect(field).to_be_focused()
                # A control can be in the viewport yet completely behind the message.
                assert field.evaluate("""el => {
                    const rect = el.getBoundingClientRect();
                    const banner = document.querySelector('#status').getBoundingClientRect();
                    return banner.top >= 0 && rect.top > banner.bottom && rect.bottom <= innerHeight &&
                        el.contains(document.elementFromPoint(rect.x + rect.width/2, rect.y + rect.height/2));
                }"""), (selector, width, height, zoom)
                page.keyboard.press("Shift+Tab")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if height == 195:
                expect(page.locator("#status")).to_be_focused()
            page.fill("#secret", "fictional example only")
            expect(page.locator("#secret")).not_to_have_attribute("aria-invalid", "true")
            page.press("#protect", "Enter")
            repeat = page.locator("#repeatSecret")
            expect(repeat).to_be_focused()
            expect(repeat).to_have_attribute("aria-invalid", "true")
            expect(repeat).to_have_accessible_name("Repeat for a new backup. Both passphrases must match. Repeat the first passphrase.")
            expect(page.locator("#secret")).to_have_accessible_name("Passphrase · 14 or more characters")
            # Check the next paint too. Native focus scrolling can run after focusin.
            assert repeat.evaluate("""el => new Promise(resolve => requestAnimationFrame(() => {
                const box = el.getBoundingClientRect();
                const message = document.querySelector('#status').getBoundingClientRect();
                resolve(box.top > message.bottom && box.bottom <= innerHeight &&
                        el.contains(document.elementFromPoint(box.x + box.width/2, box.y + box.height/2)));
            }))"""), (width, height, zoom)
            repeat.fill("different example")
            expect(repeat).to_have_accessible_name("Repeat for a new backup")
            page.press("#protect", "Enter")
            page.press("#backup summary", "Enter")
            expect(repeat).not_to_have_attribute("aria-invalid", "true")
            expect(repeat).to_have_value("")
            page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        backup_focus(browser)
        browser.close()
    print("Offline backup validation and keyboard focus checks passed")
