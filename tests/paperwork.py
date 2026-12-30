"""Private resource preferences on isolated planners with fictional families."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from parent import ROOT, start, validate
from plans import PAPERWORK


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


def check_sources(page, picker):
    note = page.locator('#paperwork-source-note')
    panel = page.locator('#paperwork-sources')
    links = panel.locator('a')
    kit = (ROOT / 'docs/australia.html').read_text()
    refreshed = {
        'au-vic': ('VRQA forms checked', 4),
        'sg-primary': ('MOE application steps unverified', 2),
        'ph-school': ('Ask your school', 2),
    }
    seen = set()
    page.evaluate('window.savedNow = Date.now; Date.now = () => Date.UTC(2027,5,28)')
    for code in PAPERWORK:
        picker.select_option(code)
        status, count = refreshed.get(code, ('Offline kit', 2))
        date = '30 December 2026' if code in refreshed else '28 December 2026'
        expect(note).to_contain_text(date)
        expect(note).to_contain_text(status)
        expect(note).to_contain_text('Local review pending')
        assert ('Recheck this dated example' in note.inner_text()) == (code not in refreshed)
        expect(links).to_have_count(0)
        expect(panel.locator('summary')).to_contain_text('internet required')
        panel.locator('summary').press('Enter')
        expect(links).to_have_count(count)
        if code.startswith('au-'):
            expect(note).to_contain_text('Optional NAPLAN')
            expect(links.last).to_contain_text('Optional')
            assert links.last.get_attribute('href') in kit
        else:
            expect(note).not_to_contain_text('NAPLAN')
        source = (ROOT / ('portal/planning.js' if code in refreshed else 'docs/state-review.html')).read_text()
        targets = [link.get_attribute('href') for link in links.all()]
        if code.startswith('au-'):
            targets.pop()  # Optional NAPLAN is separate.
        for target in targets:
            assert target in source and target not in seen
            seen.add(target)
        for link in links.all():
            expect(link).to_have_attribute('rel', 'noopener noreferrer')
            expect(link).to_have_attribute('target', '_blank')
            assert urlsplit(link.get_attribute('href')).scheme == 'https'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.evaluate('Date.now = () => Date.UTC(2027,5,30)')
    picker.select_option('sg-primary')
    expect(note).to_contain_text('Recheck this dated example')
    page.evaluate('Date.now = window.savedNow; delete window.savedNow')
    picker.select_option('')
    expect(panel).to_be_hidden()
    expect(note).to_be_empty()
    expect(links).to_have_count(0)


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
        check_sources(page, family)
        expect(save).to_be_disabled()
        assert json.loads(file.read_bytes()) == original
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
        page.press('#paperwork-sources summary', 'Enter')
        expect(page.locator('#paperwork-links a').first).to_contain_text('Philippines')
        expect(page.locator('.paperwork-current').first).to_contain_text('Philippines')
        with page.expect_download() as transfer:
            page.press('#progress-export', 'Enter')
        text = transfer.value.path().read_text()
        assert 'Ari' in text and 'Measure rain' in text
        assert not any(word in text for word in ('ph-school', 'Australia', 'Philippines', 'au-vic'))
        # Changing paperwork preferences kept Ari's draft. Cancelling the
        # profile switch must preserve both that draft and the saved override.
        before = file.read_bytes()
        page.once('dialog', lambda dialog: dialog.dismiss())
        page.locator('#people button').last.press('Enter')
        expect(active).to_contain_text('Ari · Philippines')
        expect(page.locator('#task')).to_have_value('A private draft')
        assert file.read_bytes() == before
        page.once('dialog', lambda dialog: dialog.accept())
        page.locator('#people button').last.press('Enter')
        expect(active).to_contain_text('Lou · Australia · Victoria')
        expect(page.locator('#task')).to_have_value('')
        assert file.read_bytes() == before
        expect(page.locator('#paperwork-links a')).to_have_count(0)
        expect(page.locator('#paperwork-source-note')).to_contain_text('Offline kit')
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
        page.press('#paperwork-sources summary', 'Enter')
        expect(page.locator('#paperwork-links a').first).to_contain_text('Singapore')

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
    # A reduced catalogue must not silently clear a recorded setting when the
    # parent saves the other selector. Never infer the missing guide.
    stored = json.loads(file.read_bytes())
    stored['paperwork'] = 'au-vic'
    stored['people'][0]['paperwork'] = 'ph-school'
    file.write_text(json.dumps(stored))

    def partial(route):
        response = route.fetch()
        data = response.json()
        data['paperwork'] = {'au-qld': PAPERWORK['au-qld']}
        route.fulfill(response=response, json=data)

    page.route('**/open', partial)
    with session(page, home):
        page.press('#paperwork > summary', 'Enter')
        expect(save).to_be_disabled()
        expect(active).to_contain_text('Saved choice unavailable')
        expect(family).to_have_value('au-vic')
        expect(individual).to_have_value('ph-school')
        expect(page.locator('#paperwork-sources')).to_be_hidden()
        expect(page.locator('#worksheet-actions button')).to_have_text(['Family week · all examples'])
        family.select_option('au-qld')
        confirm()
        assert json.loads(file.read_bytes())['people'][0]['paperwork'] == 'ph-school'
        individual.select_option('')
        confirm()
        expect(active).to_contain_text('Queensland')
        assert 'paperwork' not in json.loads(file.read_bytes())['people'][0]
    # The same protection applies in the opposite direction.
    stored = json.loads(file.read_bytes())
    stored['paperwork'] = 'au-vic'
    file.write_text(json.dumps(stored))
    with session(page, home):
        page.press('#paperwork > summary', 'Enter')
        expect(active).to_contain_text('Saved choice unavailable')
        individual.select_option('au-qld')
        confirm()
        expect(active).to_contain_text('Queensland')
        assert json.loads(file.read_bytes())['paperwork'] == 'au-vic'
    page.unroute('**/open', partial)

    def older(route):
        response = route.fetch()
        data = response.json()
        data.pop('paperwork')
        route.fulfill(response=response, json=data)

    page.route('**/open', older)
    previous = file.read_bytes()
    with session(page, home):
        expect(page.locator('#paperwork')).to_be_hidden()
        expect(page.locator('#paperwork-links a')).to_have_count(0)
        expect(page.locator('#week-panel > summary')).to_be_visible()
    assert file.read_bytes() == previous
    assert not errors, errors


if __name__ == '__main__':
    with sync_playwright() as pw, TemporaryDirectory() as folder:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        page = browser.new_page(viewport={'width': 320, 'height': 760})
        check(page, Path(folder))
        browser.close()
    print('Paperwork choices, offline source notes, older planners and private exports passed')
