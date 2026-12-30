"""Open the downloaded page directly. No classroom, web server or network needed."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


PAGE = Path(__file__).resolve().parents[1] / 'docs/start-here.html'


def check(page):
    requests = []
    page.on('request', lambda request: requests.append(request.url))
    page.goto(PAGE.as_uri())
    expect(page.locator('.dots span')).to_have_count(12)
    # A returning USB-kit user must not leave bytecode behind in the verified folder.
    expect(page.locator('#return code')).to_have_text('python3 -B classroom/start.py')
    expect(page.locator('input, form, script, iframe, link')).to_have_count(0)
    for width in (320, 390, 1280):
        page.set_viewport_size({'width': width, 'height': 800})
        for zoom in ('100%', '200%', '400%'):
            page.evaluate('z => document.documentElement.style.zoom = z', zoom)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, zoom)
    page.evaluate("document.documentElement.style.zoom = '100%'")
    page.set_viewport_size({'width': 320, 'height': 760})
    page.keyboard.press('Tab')
    expect(page.locator('nav a').first).to_be_focused()
    page.keyboard.press('Enter')
    expect(page.locator('#activity')).to_be_in_viewport()
    page.locator('article a').press('Enter')
    expect(page.locator('#top')).to_be_in_viewport()
    page.locator('summary').press('Enter')
    expect(page.locator('details p').first).to_be_visible()
    page.emulate_media(media='print')
    expect(page.locator('#activity')).to_be_visible()
    expect(page.locator('aside, section, header, footer, a').filter(visible=True)).to_have_count(0)
    text = page.locator('body').inner_text()
    assert 'A picnic for everyone' in text and 'four slices each' not in text and 'password' not in text
    assert not any(not url.startswith(PAGE.as_uri()) for url in requests), requests
    for link in page.locator('a').evaluate_all('items => items.map(a => a.getAttribute("href"))'):
        if link.startswith('#'):
            expect(page.locator(link)).to_have_count(1)
        else:
            assert (PAGE.parent / link).is_file()


def picnic(browser):
    page = browser.new_page(offline=True, viewport={"width": 320, "height": 740})
    page.set_default_timeout(5000)
    page.goto(PAGE.as_uri())
    page.locator('a[href="#record"]').press("Enter")
    with page.expect_popup() as opened:
        page.locator('#record a[target]').press("Enter")
    entry = opened.value
    entry.set_default_timeout(5000)
    entry.fill("#nickname", "Picnic practice")
    entry.fill("#date", "2027-03-19")
    entry.fill("#title", "Sharing a picnic")
    entry.get_by_label("Mathematics", exact=True).check()
    entry.fill("#activity", "Shared twelve counters between three plates.")
    entry.fill("#observation", "Counted four on each plate and checked the total.")
    entry.press("#add", "Enter")
    entry.locator("#cards article input").first.check()
    entry.locator("#cards .observation-choice input").check()
    expect(entry.locator("#preview")).to_contain_text("Counted four")
    expect(entry.locator("#preview")).not_to_contain_text("Picnic practice")
    entry.press("#backup summary", "Enter")
    phrase = "fictional picnic check only"
    entry.fill("#secret", phrase)
    entry.fill("#repeatSecret", phrase)
    with entry.expect_download() as event:
        entry.press("#protect", "Enter")
    restored = browser.new_page(offline=True)
    restored.goto((PAGE.parent / "evidence-review.html").as_uri())
    restored.press("#backup summary", "Enter")
    restored.set_input_files("#protectedFile", event.value.path())
    restored.fill("#secret", phrase)
    restored.press("#recover", "Enter")
    expect(restored.locator("#cards")).to_contain_text("Counted four")
    expect(restored.locator("#preview")).not_to_contain_text("Counted four")
    expect(restored.locator("#print")).to_be_disabled()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        check(browser.new_page(offline=True))
        picnic(browser)
        browser.close()
    print('Offline starter page, keyboard, zoom and private print checks passed')
