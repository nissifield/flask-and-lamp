"""Open local blank sheets without putting private planner records in the browser frame."""
from pathlib import Path
import json
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import urlopen, Request

from playwright.sync_api import expect, sync_playwright
from parent import start


def boundary(base):
    for route in ('subject', 'review', 'areas', 'week', 'family-pack'):
        with urlopen(base + '/worksheets/' + route, timeout=5) as response:
            body = response.read().decode()
            assert 'Test Learner' not in body and 'Private activity' not in body
            assert response.headers['Cache-Control'] == 'no-store'
            assert response.headers['Referrer-Policy'] == 'no-referrer'
            policy = response.headers['Content-Security-Policy']
            assert "default-src 'none'" in policy and "connect-src 'none'" in policy
            assert "script-src 'sha256-" in policy and "form-action 'none'" in policy
            assert "frame-ancestors 'self'" in policy
            assert 'sandbox allow-scripts' in policy and 'allow-same-origin' not in policy
    for suffix in ('', 'week?child=1', 'plan.json', '../parent/plan.json',
                   '%2E%2E/plan.json', 'week/../../open', 'week/'):
        try:
            urlopen(base + '/worksheets/' + suffix, timeout=5)
        except HTTPError as error:
            assert error.code == 404
        else:
            raise AssertionError(suffix)
    try:
        urlopen(Request(base + '/worksheets/week', headers={'Host': 'invalid.test'}), timeout=5)
    except HTTPError as error:
        assert error.code == 404
    else:
        raise AssertionError('wrong host')


def zoomed_portfolio(page, frame):
    """A long saved choice plus the unsaved one must leave a usable worksheet."""
    dialog = page.locator('#worksheet')
    context = page.locator('#worksheet-context')
    expect(context).to_contain_text('Victoria')
    expect(context).to_contain_text('Unsaved preview · Philippines')
    for width, height, zoom in ((320, 568, 100), (740, 320, 100), (640, 480, 200),
                                (320, 180, 100), (1280, 720, 400), (1280, 720, 100)):
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate('z => document.documentElement.style.zoom = z + "%"', zoom)
        assert dialog.evaluate('d => d.scrollWidth <= d.clientWidth + 1')
        assert frame.locator('body').evaluate('() => innerHeight >= 140'), (width, height, zoom)
        page.press('#worksheet-close', 'Tab')
        expect(frame.locator('#files summary')).to_be_focused()
        page.keyboard.press('Shift+Tab')
        expect(page.locator('#worksheet-close')).to_be_focused()
        expect(page.locator('#worksheet-close')).to_be_in_viewport()
        expect(frame.locator('#sheet-name')).to_have_value('Private local heading')
        if zoom == 400:
            frame.locator('#ph-copy').select_option('index')
            frame.locator('#custom > summary').press('Enter')
            answer = frame.get_by_label('Entry 1', exact=True)
            answer.press_sequentially('Fictional sample')
            expect(frame.locator('#paper')).to_contain_text('Fictional sample')
            frame.get_by_label('Include prompt 1', exact=True).press('Space')
            expect(frame.locator('#blanks p').first).to_be_hidden()
            expect(frame.locator('#paper')).not_to_contain_text('Fictional sample')
            page.once('dialog', lambda dialog: dialog.dismiss())
            page.press('#worksheet-close', 'Escape')
            expect(answer).to_have_value('Fictional sample')
    page.set_viewport_size(dict(width=320, height=760))
    expect(page.locator('#paperwork-saved')).to_contain_text('Victoria')


def check(page, root):
    file = root / '.local/share/flask-and-lamp/parent/plan.json'
    file.parent.mkdir(mode=0o700, parents=True)
    original = json.dumps(dict(people=[dict(name='Test Learner', lists=[], pauses=[], devices=[],
        goals=[dict(task='Private activity', target='2028-12-03', stage='Planned')])],
        lists=[], paperwork='au-vic'))
    file.write_text(original)
    file.chmod(0o600)
    server, link = start()
    base = link.split('/#')[0]
    requests = []
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda req: requests.append(req))
    page.set_default_timeout(5500)
    frame = page.frame_locator('#worksheet-page iframe')
    actions = page.locator('#worksheet-actions')
    try:
        boundary(base)
        page.goto(link)
        page.press('#paperwork > summary', 'Enter')

        def open_sheet(label):
            opener = actions.get_by_role('button', name=label, exact=True)
            opener.press('Enter')
            expect(page.get_by_role('dialog', name=label)).to_be_visible()
            expect(page.locator('#worksheet-close')).to_be_focused()
            expect(frame.locator('body')).to_be_visible()
            assert frame.locator('body').evaluate('() => document.documentElement.scrollWidth <= innerWidth')
            assert frame.locator('body').evaluate("""() => {
                try { window.parent.document.body; return false; }
                catch (error) { return error.name === 'SecurityError'; }
            }""")
            assert 'Test Learner' not in frame.locator('body').inner_text()
            assert 'Private activity' not in frame.locator('body').inner_text()
            return opener

        def close_sheet(opener):
            page.once('dialog', lambda dialog: dialog.accept())
            page.press('#worksheet-close', 'Enter')
            expect(page.locator('#worksheet-page iframe')).to_have_count(0)
            expect(page.locator('#worksheet-context')).to_be_empty()
            expect(opener).to_be_focused()

        opener = open_sheet('Victorian subject plan')
        expect(frame.locator('#draft-save')).to_be_enabled()
        frame.locator('#where').fill('Fictional library')
        expect(frame.locator('#copy')).to_contain_text('Fictional library')
        frame.locator('#draft summary').press('Enter')
        frame.locator('#draft-secret').fill('fictional private file')
        frame.locator('#draft-repeat').fill('fictional private file')
        with page.expect_download() as result:
            frame.locator('#draft-save').press('Enter')
        assert result.value.suggested_filename == 'private-subject.lamp-plan'
        draft = result.value.path().read_bytes()
        assert b'Fictional library' not in draft
        page.once('dialog', lambda dialog: dialog.dismiss())
        page.press('#worksheet-close', 'Escape')
        expect(frame.locator('#where')).to_have_value('Fictional library')
        close_sheet(opener)
        opener = open_sheet('Victorian subject plan')
        expect(frame.locator('#where')).to_have_value('')
        frame.locator('#draft summary').press('Enter')
        frame.locator('#draft-secret').fill('fictional private file')
        frame.locator('#draft-file').set_input_files(dict(name='copy.lamp-plan', buffer=draft,
                                                         mimeType='application/octet-stream'))
        page.once('dialog', lambda dialog: dialog.accept())
        frame.locator('#draft-open').press('Enter')
        expect(frame.locator('#where')).to_have_value('Fictional library')
        close_sheet(opener)
        opener = open_sheet('Evidence and review')
        expect(frame.locator('#backupControls')).to_be_enabled()
        close_sheet(opener)

        for code in ('qld', 'act', 'nsw', 'nt', 'sa', 'tas', 'wa'):
            page.select_option('#paperwork-home', 'au-' + code)
            opener = open_sheet('State or territory worksheet')
            expect(frame.locator('#region')).to_have_value(code)
            if code == 'qld':
                context = page.locator('#worksheet-context')
                expect(context).to_contain_text('Victoria')
                expect(context).to_contain_text('Unsaved preview · Australia · Queensland')
                expect(frame.locator('#origin')).to_contain_text('Queensland')
                frame.locator('#note1').fill('Earlier private activity')
                frame.locator('#draft summary').press('Enter')
                frame.locator('#secret').fill('private worksheet test')
                frame.locator('#repeat').fill('private worksheet test')
                with page.expect_download() as result:
                    frame.locator('#save-draft').press('Enter')
                state_file = result.value.path().read_bytes()
            close_sheet(opener)
        for code, label, preset in [('sg-primary', 'Singapore primary example', 'sg'),
                                    ('ph-school', 'Philippine school portfolio', 'ph'),
                                    ('general', 'Family week · all examples', 'family')]:
            page.select_option('#paperwork-person', code)
            opener = open_sheet(label)
            expect(frame.locator('#model')).to_have_value(preset)
            expect(frame.locator('#editor')).to_be_visible()
            expect(frame.locator('#sheet-name')).to_have_value('')
            frame.locator('#sheet-name').fill('Private local heading')
            expect(frame.locator('#paper-name')).to_have_text('Private local heading')
            if preset == 'ph':
                zoomed_portfolio(page, frame)
            close_sheet(opener)

        for code, preset in [('ph-school', 'ph'), ('au-nsw', 'nsw')]:
            page.select_option('#paperwork-person', code)
            opener = open_sheet('Learning plan and portfolio')
            expect(frame.locator('#area')).to_have_value(preset)
            expect(frame.locator('#alias')).to_have_value('')
            expect(frame.locator('#family')).to_be_visible()
            if preset == 'ph':
                frame.locator('#alias').fill('Fictional student')
                frame.locator('#privateNote').fill('Earlier private reminder')
                frame.locator('#vault summary').press('Enter')
                frame.locator('#key').fill('fictional family file')
                frame.locator('#repeat').fill('fictional family file')
                with page.expect_download() as result:
                    frame.locator('#save').press('Enter')
                family_file = result.value.path().read_bytes()
                assert b'Earlier private reminder' not in family_file
            close_sheet(opener)
        page.select_option('#paperwork-person', 'general')

        # Open a previous region without changing the household or override.
        page.press('#earlier-worksheets summary', 'Enter')
        earlier = page.locator('#earlier-open')
        expect(earlier).to_be_disabled()
        expect(actions.get_by_role('button', name='Learning plan and portfolio')).to_have_count(0)
        page.select_option('#earlier-tool', label='Learning plan and portfolio (.lamp-family)')
        earlier.press('Enter')
        expect(frame.locator('#file')).to_be_visible()
        frame.locator('#key').fill('fictional family file')
        frame.locator('#file').set_input_files(dict(name='prior.lamp-family', buffer=family_file,
                                                   mimeType='application/octet-stream'))
        page.once('dialog', lambda dialog: dialog.accept())
        frame.locator('#open').press('Enter')
        expect(frame.locator('#saved')).to_contain_text('Opened the saved draft')
        expect(frame.locator('#area')).to_have_value('ph')
        expect(frame.locator('#alias')).to_have_value('Fictional student')
        expect(frame.locator('#privateNote')).to_have_value('Earlier private reminder')
        close_sheet(earlier)
        expect(page.locator('#paperwork-person')).to_have_value('general')
        expect(page.locator('#paperwork-saved')).to_contain_text('Victoria')

        page.select_option('#earlier-tool', label='Australia · Tasmania')
        earlier.press('Enter')
        expect(page.locator('#worksheet-context')).to_contain_text('General planning only')
        expect(frame.locator('#region')).to_have_value('tas')
        frame.locator('#draft summary').press('Enter')
        frame.locator('#secret').fill('private worksheet test')
        frame.locator('#draft-file').set_input_files(dict(name='prior.lamp-state', buffer=state_file,
                                                         mimeType='application/octet-stream'))
        page.once('dialog', lambda dialog: dialog.accept())
        frame.locator('#open-draft').press('Enter')
        expect(frame.locator('#region')).to_have_value('qld')
        expect(frame.locator('#note1')).to_have_value('Earlier private activity')
        close_sheet(earlier)
        expect(page.locator('#paperwork-person')).to_have_value('general')
        expect(page.locator('#paperwork-saved')).to_contain_text('Victoria')

        # A shared-device handoff must remove the open worksheet too.
        open_sheet('Family week · all examples')
        frame.locator('#sheet-name').fill('Lost when locked')
        page.evaluate("window.dispatchEvent(new Event('pagehide'))")
        expect(page.locator('#locked')).to_be_visible()
        expect(page.locator('iframe')).to_have_count(0)
        assert file.read_text() == original
        assert page.url == base + '/'
        blanks = [r for r in requests if '/worksheets/' in r.url]
        assert len(blanks) == 18
        for request in blanks:
            assert request.method == 'GET' and request.post_data is None
            assert not urlsplit(request.url).query
            assert not {'authorization', 'cookie', 'referer'} & request.all_headers().keys()
        assert all(r.url.startswith(base + '/') for r in requests)
        assert not errors, errors
    finally:
        server.terminate()
        server.wait()


def fallback(browser, native=False):
    # A partial installation can offer the generic form. The bundled Android
    # planner cannot embed a web frame at all and must retain the manual route.
    server, link = start()
    page = browser.new_page()
    try:
        if native:
            page.add_init_script("window.LampNative = {close: () => {}}")

        def partial(route):
            response = route.fetch()
            data = response.json()
            data['worksheets'] = ['week']
            route.fulfill(response=response, json=data)

        page.route('**/open', partial)
        page.goto(link)
        page.press('#paperwork > summary', 'Enter')
        expect(page.locator('#paperwork-guide')).to_contain_text('Australian offline kit')
        actions = page.locator('#worksheet-actions')
        if native:
            expect(page.locator('#worksheet-options')).to_be_hidden()
            expect(page.locator('#paperwork-sources')).to_be_hidden()
            expect(page.locator('#paperwork-source-note')).to_contain_text('Offline kit')
            expect(page.locator('#paperwork-links a')).to_have_count(0)
            expect(actions.locator('button')).to_have_count(0)
        else:
            expect(page.locator('#worksheet-help')).to_contain_text('unavailable')
            expect(actions.locator('button')).to_have_text(['Family week · all examples'])
            expect(page.locator('#earlier-tool option')).to_have_text([
                'Choose an earlier tool', 'Family week · all examples'])
    finally:
        page.close()
        server.terminate()
        server.wait()


if __name__ == '__main__':
    with sync_playwright() as pw, TemporaryDirectory() as folder:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        page = browser.new_page(viewport={'width': 320, 'height': 760})
        with patch.dict(os.environ, HOME=folder):
            check(page, Path(folder))
            fallback(browser)
            fallback(browser, native=True)
        browser.close()
    print('Blank local worksheet routes, sandbox isolation and keyboard handoffs passed')
