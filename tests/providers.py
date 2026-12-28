"""Exercise a fictional provider pack in an isolated, private planner."""
import json
import os
import tempfile

from playwright.sync_api import sync_playwright, expect

from parent import ROOT, start
from plans import validate
from provider_library import preview

sample = ROOT / 'portal/sample-provider.json'
pack = json.loads(sample.read_text())


def rejected(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("Accepted invalid library input")


def checks():
    plan = dict(people=[], lists=[], providers=[pack])
    validate(plan)
    for value in ([pack, pack], {}, [dict(pack, html='code')], [dict(pack, title='<b>')]):
        rejected(lambda: validate(dict(plan, providers=value)))
    large = [dict(pack, id='book-' + str(i), lessons=[
        dict(pack['lessons'][0], id='page-' + str(j), instructions='z' * 4000)
        for j in range(22)]) for i in range(3)]
    validate(dict(plan, providers=large[:2]))
    rejected(lambda: validate(dict(plan, providers=large)))
    for proposal in (pack, dict(pack, version='0.9.0'), dict(pack, version='2.0.0', publisher='Another')):
        rejected(lambda: preview(dict(text=json.dumps(proposal)), plan))


def exercise(page):
    server, link = start()
    try:
        page.goto(link)
        page.fill('#person', 'Private profile')
        page.press('#person', 'Enter')
        expect(page.locator('#teach-week')).to_be_visible()
        page.click('#provider-library > summary')
        review = page.locator('#provider-review')
        saved = page.locator('#provider-saved')
        page.set_input_files('#provider-file', str(sample))
        expect(page.locator('#provider-text')).to_have_value(sample.read_text())
        page.click('#provider-check')
        expect(review).to_be_visible()
        expect(review).to_contain_text('Which bridge holds more?')
        expect(saved).to_contain_text('No packs')
        expect(page.locator('#provider-accept')).to_be_disabled()
        page.fill('#provider-text', '{"id":"bad","id":"repeat"}')
        expect(review).to_be_hidden()
        page.click('#provider-check')
        expect(page.locator('#provider-status')).to_contain_text('Repeated field')

        def save(version):
            page.fill('#provider-text', json.dumps(dict(pack, version=version)))
            page.click('#provider-check')
            expect(review).to_be_visible()
            if version != '1.0.0':
                expect(page.locator('#provider-status')).to_contain_text('Replaces v1.0.0')
            page.check('#provider-agree')
            page.click('#provider-accept')
            expect(saved).to_contain_text(version)
            expect(review).to_be_hidden()

        save('1.0.0')
        save('1.10.0')
        page.click('#provider-undo')
        expect(saved).to_contain_text('1.0.0')
        saved.locator(':scope > details > summary').click()
        saved.get_by_text('Optional tutoring for adults to review').click()
        saved.get_by_text('Prepare a tutor enquiry').click()
        expect(saved).to_contain_text('Ask an educator about tutoring')
        saved.locator('summary', has_text='Which bridge').click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        with page.expect_download() as export:
            saved.get_by_text('Save learner sheet').first.click()
        text = export.value.path().read_text()
        assert export.value.suggested_filename == 'family-lesson.txt'
        assert 'Which test held more pencils?' in text and 'compare-two-shapes' in text
        for excluded in ('Private profile', 'Optional small-group', 'Explain a result'):
            assert excluded not in text
        page.evaluate("""() => { window.print = () => {
            window.sheet = Array.from(document.body.children)
                .filter(child => getComputedStyle(child).display !== 'none')
                .map(child => [child.id, child.textContent.trim()]);
        }; }""")
        saved.get_by_text('Print learner sheet').first.click()
        printed = page.evaluate('window.sheet')
        assert [item[0] for item in printed] == ['lesson-print'], [item[0] for item in printed]
        assert printed[0][1] == text.strip()
        saved.get_by_text('Plan this lesson').first.click()
        expect(page.locator('#teach-note')).to_contain_text('Save a week first')
        page.click('#week-settings button[type=submit], #week-settings button:not([type])')
        page.click('#teach-apply')
        expect(page.locator('#teach-name')).to_have_value('Which bridge holds more?')
        expect(page.locator('#teach-material')).to_have_value('paper-bridges v1.0.0 / compare-two-shapes')
        assert page.evaluate('plan.week.tasks.length') == 0
        saved.locator(':scope > details > summary').click()
        page.once('dialog', lambda dialog: dialog.accept())
        saved.get_by_text('Remove pack').click()
        expect(saved).to_contain_text('No packs')
        page.click('#provider-undo')
        expect(saved).to_contain_text('1.0.0')
        page.click('#logout')
        expect(page.locator('#locked')).to_be_visible()
        assert 'paper-bridges' not in page.content()
    finally:
        server.terminate()
        server.wait()
    server, link = start()
    try:
        page.goto(link)
        expect(page.locator('#provider-saved')).to_contain_text('1.0.0')
    finally:
        server.terminate()
        server.wait()


if __name__ == '__main__':
    checks()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        os.environ['HOME'] = home
        page = browser.new_page(viewport={"width": 360, "height": 800})
        page.set_default_timeout(4000)
        errors, external = [], []
        page.on('pageerror', lambda error: errors.append(error))
        page.on('request', lambda req: external.append(req.url) if not req.url.startswith(('http://127.0.0.1:', 'blob:')) else None)
        exercise(page)
        assert not errors, errors
        assert not external, external
        browser.close()
    print('Private provider library checks passed')
