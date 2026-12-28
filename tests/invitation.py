"""Review a fictional invitation offline without contacting a form provider."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

file = Path(__file__).resolve().parents[1] / "docs/parent-invitation.html"
with sync_playwright() as pw:
    browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
    page = browser.new_page(viewport={"width": 320, "height": 820})
    errors, requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: requests.append(r.url))
    page.goto(file.as_uri())
    page.context.set_offline(True)
    preview = page.locator('#preview')
    expect(preview).not_to_contain_text('sexuality')
    page.fill('#occasion', 'Fictional gathering')
    page.select_option('#version', index=1)
    expect(preview).to_contain_text('sexuality')
    page.locator('#choices input').nth(5).uncheck()
    for channel in ('Google Forms', 'Microsoft Forms', 'Email', 'Paper or conversation'):
        page.select_option('#channel', channel)
        if channel.endswith('Forms'):
            expect(preview).to_contain_text(channel)
        expect(preview).not_to_contain_text('sexuality')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.select_option('#version', index=2)
    page.fill('#extra', 'Can we use <paper> instead?')
    page.press('#select', 'Enter')
    chosen = page.evaluate('window.getSelection().toString()')
    assert 'Fictional gathering' in chosen and '<paper>' in chosen and 'pickup' not in chosen
    page.emulate_media(media='print')
    expect(page.locator('#draft')).to_be_hidden()
    expect(preview).to_be_visible()
    page.emulate_media(media='screen')
    page.click('#reset')
    expect(preview).not_to_contain_text('Fictional gathering')
    assert page.url == file.as_uri()
    assert all(url == file.as_uri() for url in requests), requests
    assert not errors, errors
    browser.close()
print('Offline consent and invitation checks passed')
