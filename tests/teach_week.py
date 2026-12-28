"""Run the paper-first week with a fictional family and an isolated planner."""
import os
import tempfile

from playwright.sync_api import sync_playwright, expect

from parent import start
from learning import validate_week


def public(page, base):
    page.goto(base + '/')
    routes = page.locator('.family-week a')
    expect(routes).to_have_count(4)
    for url in routes.evaluate_all('links => links.map(link => link.href)'):
        assert url.startswith(base + '/')
        response = page.goto(url)
        assert page.url == url and (response is None or response.ok)
        if '#' in url:
            expect(page.locator('#' + url.split('#')[1])).to_have_count(1)
    page.goto(base + '/planning.html')
    requests = []
    page.on('request', lambda request: requests.append(request.url))
    page.fill('#sheet-name', '<Week three>')
    expect(page.locator('#paper-name')).to_have_text('<Week three>')
    choices = page.locator('#model option').evaluate_all('items => items.map(item => item.value)')
    assert len(choices) == 11
    for choice in choices:
        page.select_option('#model', choice)
        expect(page.locator('#blanks p')).to_have_count(6)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), choice
    page.emulate_media(media='print')
    expect(page.locator('#paper')).to_be_visible()
    expect(page.locator('.online')).to_be_hidden()
    assert not requests, requests


def private(page):
    server, link = start()
    try:
        page.goto(link)
        ids = page.locator('[id]').evaluate_all('nodes => nodes.map(n => n.id)')
        assert len(ids) == len(set(ids))
        for name in ('Sam', 'Robin'):
            page.fill('#person', name)
            page.press('#person', 'Enter')
            expect(page.locator('#heading')).to_contain_text(name)
        page.locator('#week-panel > summary').press('Enter')
        page.fill('#teach-start', '2028-02-28')
        page.locator('#teach-days input').nth(4).uncheck()
        page.select_option('#teach-template', '2')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('5 activities')
        expect(page.locator('#teach-live')).to_be_hidden()
        page.click('#teach-apply')
        output = page.locator('#teach-output')
        expect(output.locator('article')).to_have_count(5)
        expect(output.locator('h4')).to_have_count(4)
        expect(output).to_contain_text('2028-02-29')
        page.click('#teach-add > summary')

        def add(who, title, mode, optional=False):
            page.select_option('#teach-who', who)
            page.fill('#teach-name', title)
            page.fill('#teach-material', title + ' kit')
            page.select_option('#teach-mode', mode)
            page.locator('#teach-optional').set_checked(optional)
            page.click('#teach-task button')
            expect(output).to_contain_text(title)

        add('Robin', 'Botany', 'Adult help')
        add('Sam', 'Choir', 'Fixed')
        add('Sam', 'Clay', 'Adult help', True)
        expect(page.locator('#teach-conflict')).to_contain_text('2028-02-28')
        expect(output).not_to_contain_text('Botany')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        choir = output.locator('article').filter(has_text='Choir')
        expect(choir.locator('select')).to_have_count(0)
        page.check('#teach-short')
        expect(output).not_to_contain_text('Clay')
        with page.expect_download() as result:
            page.click('#teach-save')
        assert result.value.suggested_filename == 'family-week.txt'
        report = result.value.path().read_text()
        assert 'Choir kit' in report and 'Willow Bend 3' in report
        assert all(word not in report for word in ('Robin', 'Botany', 'Clay'))
        page.evaluate('window.print = () => { window.printed = document.body.innerText; }')
        page.press('#teach-print', 'Enter')
        printed = page.evaluate('window.printed')
        assert 'Choir' in printed and 'Willow Bend 3' in printed, printed
        assert all(word not in printed for word in ('Robin', 'Botany', 'Clay', 'Sign out', 'Finish')), printed
        page.uncheck('#teach-short')
        clay = output.locator('article').filter(has_text='Clay')
        clay.locator('select').select_option('1')
        clay.get_by_text('Move', exact=True).click()
        expect(page.locator('#teach-conflict')).to_be_empty()
        page.select_option('#teach-view', '1')
        expect(clay).to_be_visible()
        expect(choir).to_have_count(0)
        clay.get_by_text('Finish').click()
        expect(clay).to_contain_text('Done')
        page.click('#teach-undo')
        expect(clay).not_to_contain_text('Done')
        page.click('#teach-setup > summary')
        page.fill('#teach-start', '2028-03-06')
        page.select_option('#teach-template', 'carry')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('Fixed event will leave')
        page.once('dialog', lambda dialog: dialog.accept())
        page.click('#teach-apply')
        expect(output).to_contain_text('2028-03-06')
        page.select_option('#teach-person', 'Sam')
        expect(choir).to_have_count(0)
        expect(clay).to_be_visible()
        page.click('#logout')
        expect(page.locator('#locked')).to_be_visible()
        assert 'Choir' not in page.content() and 'Botany' not in page.content()
    finally:
        server.terminate()
        server.wait()


if __name__ == '__main__':
    for day in (True, 7, -1, 2.5):
        try:
            validate_week(dict(start='2028-01-01', days=[day], review=day, tasks=[]), [])
        except ValueError:
            continue
        raise AssertionError(day)
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home:
        base = 'http://' + os.getenv('PORTAL_IP', '127.0.0.1') + ':8080'
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        os.environ['HOME'] = home
        errors, external = [], []
        for run in (lambda page: public(page, base), private):
            page = browser.new_page(viewport={'width': 320, 'height': 760})
            page.set_default_timeout(5000)
            page.on('pageerror', lambda error: errors.append(error))
            page.on('request', lambda r: external.append(r.url) if not r.url.startswith(
                (base + '/', 'http://127.0.0.1:', 'blob:')) else None)
            run(page)
            page.close()
        assert not errors, errors
        assert not external, external
        browser.close()
    print('Planning sheets and private week checks passed')
