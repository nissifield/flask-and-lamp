"""Private resource preferences on isolated planners with fictional families."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from parent import start, validate


@contextmanager
def session(page, home):
    with patch.dict(os.environ, HOME=str(home)):
        server, link = start()
        try:
            page.goto(link.split('#')[0])
            expect(page.locator('#workspace')).to_be_hidden()
            assert 'au-vic' not in page.content() and 'ph-school' not in page.content()
            page.goto('about:blank')
            page.goto(link)
            expect(page.locator('#workspace')).to_be_visible()
            yield
            page.press('#logout', 'Enter')
            expect(page.locator('#locked')).to_be_visible()
            expect(page.locator('#paperwork')).to_have_count(0)
            assert 'au-vic' not in page.content() and 'ph-school' not in page.content()
            assert page.evaluate('plan === null && !localStorage.length && !sessionStorage.length')
        finally:
            server.terminate()
            server.wait()


def check(page, root):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda req: errors.append(req.url) if urlsplit(req.url).hostname != '127.0.0.1' else None)
    page.set_default_timeout(5000)
    home = root / 'first'
    file = home / '.local/share/flask-and-lamp/parent/plan.json'
    file.parent.mkdir(mode=0o700, parents=True)
    original = validate(dict(people=[
        dict(name=name, goals=[dict(task='Measure rain', target='2028-12-11', stage='Practising')],
             devices=[], lists=[], pauses=[]) for name in ('Ari', 'Lou')], lists=[]))
    file.write_text(json.dumps(original))
    file.chmod(0o600)
    family = page.locator('#paperwork-home')
    individual = page.locator('#paperwork-person')
    active = page.locator('#paperwork-saved')
    save = page.locator('#paperwork-save')
    guide = page.locator('#paperwork-guide')

    def confirm():
        save.press('Enter')
        expect(page.locator('#paperwork-status')).to_contain_text('Preferences saved')
        expect(save).to_be_disabled()
        assert file.stat().st_mode & 0o777 == 0o600

    with session(page, home):
        page.select_option('#jump-to', 'paperwork')
        page.press('#planner-jump button', 'Enter')
        expect(page.locator('#paperwork > summary')).to_be_focused()
        expect(family).to_have_value('')
        expect(individual).to_have_value('')
        expect(save).to_be_disabled()
        expect(page.locator('#paperwork-suggest a')).to_have_attribute('rel', 'noopener noreferrer')
        expect(page.locator('#paperwork-suggest')).to_be_visible()
        family.select_option('au-qld')
        expect(page.locator('#paperwork-suggest')).to_be_hidden()
        page.press('#paperwork-skip', 'Enter')
        expect(page.locator('#paperwork > summary')).to_be_focused()
        expect(family).to_have_value('')
        assert json.loads(file.read_bytes()) == original
        page.press('#paperwork > summary', 'Enter')
        family.select_option('sg-primary')
        expect(guide).to_contain_text('Singapore')
        expect(page.locator('#paperwork-preview')).to_contain_text('Preview only')
        page.press('#paperwork-reset', 'Enter')
        expect(family).to_be_focused()
        assert json.loads(file.read_bytes()) == original
        # Preserve unrelated unsaved evidence while changing the household guide.
        page.press('#learning > summary', 'Enter')
        page.fill('#task', 'A private draft')
        family.select_option('au-vic')
        expect(guide).to_contain_text('Victorian plan')
        page.route('**/save', lambda route: route.fulfill(status=400, json={'error': 'Trial failure'}), times=1)
        save.press('Enter')
        expect(page.locator('#message')).to_contain_text('Trial failure')
        expect(save).to_be_enabled()
        expect(active).to_be_empty()
        assert json.loads(file.read_bytes()) == original
        confirm()
        expect(page.locator('#task')).to_have_value('A private draft')
        expect(active).to_contain_text('Ari · Australia · Victoria')
        individual.select_option('ph-school')
        expect(guide).to_contain_text('Check the format with your school')
        confirm()
        expect(active).to_contain_text('Ari · Philippines')
        expect(page.locator('.paperwork-current').first).to_contain_text('Philippines')
        with page.expect_download() as transfer:
            page.press('#progress-export', 'Enter')
        text = transfer.value.path().read_text()
        assert 'Ari' in text and 'Measure rain' in text
        assert not any(word in text for word in ('ph-school', 'Australia', 'Philippines', 'au-vic'))
        page.locator('#people button').last.press('Enter')
        expect(active).to_contain_text('Lou · Australia · Victoria')
        expect(individual).to_have_value('')
        family.select_option('au-qld')
        expect(guide).to_contain_text('Queensland')
        confirm()
        individual.select_option('general')
        confirm()
        expect(active).to_contain_text('General planning only')
        for zoom in ('100%', '200%'):
            page.evaluate('z => document.documentElement.style.zoom = z', zoom)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.evaluate("document.documentElement.style.zoom = '100%'")
        page.emulate_media(media='print')
        expect(page.locator('#paperwork')).to_be_hidden()
        page.emulate_media(media='screen')
        stored = json.loads(file.read_bytes())
        assert stored.pop('paperwork') == 'au-qld'
        assert stored['people'][0].pop('paperwork') == 'ph-school'
        assert stored['people'][1].pop('paperwork') == 'general'
        assert stored == original

    with session(page, root / 'second'):
        expect(active).to_be_empty()
        expect(family).to_have_value('')
        page.press('#paperwork > summary', 'Enter')
        expect(individual).to_be_hidden()
        family.select_option('sg-primary')
        confirm()
        expect(active).to_contain_text('Household · Singapore')

    with session(page, home):
        expect(active).to_contain_text('Ari · Philippines')
        expect(family).to_have_value('au-qld')
        page.press('#paperwork > summary', 'Enter')
        individual.select_option('')
        confirm()
        expect(active).to_contain_text('Ari · Australia · Queensland')
        family.select_option('')
        confirm()
        expect(active).to_be_empty()
        page.locator('#people button').last.press('Enter')
        expect(active).to_contain_text('General planning only')
        individual.select_option('')
        confirm()
        assert json.loads(file.read_bytes()) == original
    assert not errors, errors


if __name__ == '__main__':
    with sync_playwright() as pw, TemporaryDirectory() as folder:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        page = browser.new_page(viewport={'width': 320, 'height': 760})
        check(page, Path(folder))
        browser.close()
    print('Household and profile preferences, rollback, isolation and private exports passed')
