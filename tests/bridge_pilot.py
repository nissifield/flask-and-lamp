"""Check the offline rehearsal and the boundary between print editions."""
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def check(page):
    path = Path(__file__).resolve().parents[1] / 'docs/bridge-pilot.html'
    requests = []
    page.on('request', lambda r: requests.append(r.url))
    page.goto(path.as_uri())
    page.context.set_offline(True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('td').count() == 24
    assert all(not cell for cell in page.locator('td').all_text_contents())
    expect(page.locator('#events ~ .card')).to_have_count(5)
    page.evaluate('window.print = () => {}')
    for copy in ['host', 'participant', 'host']:
        page.press(f'button[data-print="{copy}"]', 'Enter')
        page.emulate_media(media='print')
        body = page.locator('body').inner_text()
        if copy == 'participant':
            expect(page.locator('section:visible')).to_have_count(1)
            for hidden in ('Flat 1', 'A second attempt', 'The tutor writes', 'Admin', 'Delete by', 'The cupboard'):
                assert hidden not in body
            assert 'Sam · count' in body and 'Robin · compare' in body
        else:
            expect(page.locator('section:visible')).to_have_count(4)
            assert 'Delete by' in body and 'A second attempt' in body
            assert 'Sam · count' not in body
        page.evaluate("dispatchEvent(new Event('afterprint'))")
        page.emulate_media(media='screen')
        expect(page.locator('section:visible')).to_have_count(5)
    assert all(url.startswith('file:') for url in requests)


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page(viewport=dict(width=320, height=740)))
        browser.close()
    print('Offline adult rehearsal and print separation checks passed')
