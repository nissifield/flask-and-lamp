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
    expect(page.locator('input, form, script, iframe, link')).to_have_count(0)
    for width in (320, 390, 1280):
        page.set_viewport_size({'width': width, 'height': 800})
        for zoom in ('100%', '200%'):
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


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        check(browser.new_page(offline=True))
        browser.close()
    print('Offline starter page, keyboard, zoom and private print checks passed')
