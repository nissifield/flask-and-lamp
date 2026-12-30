"""A shared browser must forget local draft fields when their panel closes."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(page, name, panel):
    page.goto((Path(__file__).resolve().parents[1] / 'docs' / (name + '.html')).as_uri())
    if name == 'educator-demo':
        page.locator('nav [data-step=family]').press('Enter')
    section = page.locator('#' + panel)
    toggle = section.locator('summary').first
    fields = section.locator('input[type=password]')
    expect(fields).to_have_count(2)
    toggle.press('Enter')
    for index in range(2):
        # Keyboard typing creates browser undo history. Filling a value may skip it.
        field = fields.nth(index)
        field.press_sequentially('Fictional')
        expect(field).to_have_value('Fictional')
        toggle.press('Enter')
        expect(field).to_have_value('')
        toggle.press('Enter')
        for key in ('Control+z', 'Control+y', 'Control+Shift+z'):
            field.press(key)
            expect(field).to_have_value('', timeout=500)

    if panel == 'draft':
        save = section.locator('#draft-save, #save-draft')
        status = page.locator('#draft-status')
        save.press('Enter')
        expect(fields.first).to_be_focused()
        expect(status).to_contain_text('at least 14 characters')
        fields.first.fill('a fictional phrase')
        expect(status).to_be_empty()
        save.press('Enter')
        expect(fields.last).to_be_focused()
        expect(fields.last).to_have_attribute('aria-invalid', 'true')
        expect(fields.last).to_have_accessible_name(
            fields.last.evaluate("field => field.labels[0].textContent") +
            '. Both passphrases must match. Repeat the first passphrase.')
        toggle.press('Enter')
        expect(status).to_be_empty()
        toggle.press('Enter')
        expect(fields.last).not_to_have_attribute('aria-invalid', 'true')
        assert fields.last.get_attribute('aria-label') is None
        expect(fields.first).to_have_value('')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        for name, panel in [('educator-demo', 'vault'), ('evidence-review', 'backup'),
                            ('state-review', 'draft'), ('victoria-plan', 'draft')]:
            page = browser.new_page(offline=True, viewport={'width': 360, 'height': 740})
            check(page, name, panel)
            page.close()
        browser.close()
    print('Both passphrase fields stayed clear in all four offline tools.')
