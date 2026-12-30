"""Run the paper-first week with a fictional family and an isolated planner."""
import os
import re
import tempfile

from playwright.sync_api import sync_playwright, expect

from parent import start
from learning import validate_week


def public(page, base):
    page.goto(base + '/')
    routes = page.locator('.family-week a')
    expect(routes).to_have_count(4)
    for index, url in enumerate(routes.evaluate_all('links => links.map(link => link.href)')):
        assert url.startswith(base + '/')
        routes.nth(index).press('Enter')
        expect(page).to_have_url(url)
        if '#' in url:
            expect(page.locator('#' + url.split('#')[1])).to_have_count(1)
        page.locator('header a[href="/"]').first.press('Enter')
        expect(page).to_have_url(base + '/')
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
    expect(page.locator('.online:visible')).to_have_count(0)
    assert not requests, requests


def equipment(page):
    # A single kit appears on two sheets with different casing and punctuation.
    warning = page.locator('#teach-conflict')
    output = page.locator('#teach-output')
    page.locator('#teach-setup').evaluate('panel => panel.open = true')
    page.select_option('#teach-template', 'blank')
    page.press('#week-settings button:not(#teach-apply)', 'Enter')
    page.once('dialog', lambda dialog: dialog.accept())
    page.click('#teach-apply')
    expect(output.locator('article')).to_have_count(0)
    page.locator('#teach-add').evaluate('panel => panel.open = true')

    def add(who, day, title, materials, optional=False):
        page.select_option('#teach-who', who)
        page.select_option('#teach-day', day)
        page.select_option('#teach-mode', 'Independent')
        page.fill('#teach-minutes', '15')
        page.fill('#teach-name', title)
        page.fill('#teach-material', materials)
        page.locator('#teach-optional').set_checked(optional)
        page.click('#teach-task button')
        expect(output).to_contain_text(title)

    add('Robin', '0', 'Private recording', 'Private notes, Study   laptop.')
    add('Sam', '1', 'Map drawing', 'study laptop, study laptop', True)
    add('Sam', '0', 'Fold a map', 'Paper')
    expect(warning).to_be_empty()
    page.select_option('#teach-view', '1')
    page.click('#teach-shift summary')
    page.select_option('#teach-target', '0')
    expect(page.locator('#teach-changes')).to_contain_text('Used on separate sheets · study laptop')
    expect(page.locator('#teach-changes')).not_to_contain_text('Private')
    page.click('#teach-swap summary')
    page.select_option('#teach-swap-first', '1')
    page.select_option('#teach-swap-second', '2')
    expect(page.locator('#teach-swap-preview')).to_contain_text('study laptop')
    expect(page.locator('#teach-swap-preview')).to_contain_text('Afternoon only')
    expect(page.locator('#teach-swap-preview')).not_to_contain_text('Private')
    expect(warning).to_be_empty()
    page.click('#teach-swap-apply')
    expect(page.locator('#teach-note')).to_contain_text('swapped')
    page.select_option('#teach-view', 'week')
    expect(warning).to_contain_text('Used on separate sheets · study laptop')
    expect(warning).not_to_contain_text('Robin')
    expect(warning).not_to_contain_text('Private')
    page.check('#teach-short')
    expect(warning).to_be_empty()
    page.uncheck('#teach-short')
    page.select_option('#teach-person', '')
    expect(warning).to_be_empty()
    page.select_option('#teach-person', 'Sam')
    page.select_option('#teach-view', 'week')
    page.press('#teach-conflict button', 'Enter')
    expect(page.locator('#teach-view')).to_have_value('0')
    expect(page.locator('#teach-prep summary')).to_be_focused()
    laptop = page.get_by_label('Sam · study laptop')
    laptop.select_option('later')
    expect(warning).to_contain_text('Still missing · study laptop')
    laptop.select_option('paper')
    expect(warning).to_be_empty()
    page.click('#teach-undo')
    expect(warning).to_contain_text('Still missing')
    laptop.select_option('ready')
    expect(warning).to_contain_text('Used on separate sheets')
    units = page.locator('#teach-units')
    demand = page.locator('#teach-demand')
    units.fill('1')
    expect(demand).to_contain_text('Add start times')
    units.fill('0')
    expect(demand).to_contain_text('Short by at least 1')
    units.fill('2')
    expect(demand).to_contain_text('Enough')
    units.fill('1.5')
    expect(demand).to_contain_text('whole number')

    def start_at(task, at):
        page.get_by_label('Start time for ' + task, exact=True).fill(at)
        page.get_by_role('button', name='Save time for ' + task, exact=True).press('Enter')
        # The clear button already exists on a second edit. Check the saved
        # text in the redrawn row before entering a new equipment count.
        row = output.locator('article').filter(has_text=task)
        expect(row).to_contain_text(at + ' · 15 min')
        expect(units).to_be_enabled()

    start_at('Map drawing', '10:00')
    expect(units).to_have_value('')
    page.select_option('#teach-person', 'Robin')
    start_at('Private recording', '09:46')
    page.select_option('#teach-person', 'Sam')
    units.fill('1')
    expect(demand).to_contain_text('Short by at least 1')
    for private in ('Private', 'Robin', '09:46'):
        expect(page.locator('#teach-capacity')).not_to_contain_text(private)
    start_at('Map drawing', '10:01')
    units.fill('1')
    expect(demand).to_contain_text('Enough')
    with page.expect_download() as download:
        page.click('#teach-save')
    page.press('#teach-print', 'Enter')
    for copy in (page.evaluate('window.printed'), download.value.path().read_text()):
        assert 'Map drawing' in copy
        assert all(term not in copy for term in ('Robin', 'Private', 'separate sheets', 'Check materials', 'Enough for one'))
    page.select_option('#teach-person', 'Robin')
    page.get_by_label('Robin · Study laptop.').select_option('share')
    expect(warning).to_be_empty()
    page.get_by_label('Robin · Study laptop.').select_option('gather')
    expect(warning).to_contain_text('Used on separate sheets')
    page.click('#teach-setup summary')
    page.fill('#teach-start', '2028-03-13')
    page.select_option('#teach-template', 'repeat')
    page.press('#week-settings button:not(#teach-apply)', 'Enter')
    expect(page.locator('#teach-preview')).to_contain_text('Used on separate sheets')
    expect(page.locator('#teach-preview')).to_contain_text('2028-03-13')
    output.get_by_role('button', name='Finish').click()
    expect(warning).to_be_empty()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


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
        expect(page.locator('#teach-window-4')).to_be_disabled()
        page.locator('#teach-window-1').select_option('Afternoon')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.select_option('#teach-template', '19')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('Harbour Lights 10')
        page.select_option('#teach-template', '29')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('The Clockwork Fair 10')
        page.select_option('#teach-template', '39')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('Mountain Mail 10')
        expect(page.locator('#teach-preview p')).to_have_count(6)
        page.select_option('#teach-template', '2')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('5 activities')
        expect(page.locator('#teach-preview')).to_contain_text('2028-02-29 · Afternoon only')
        page.select_option('#teach-window-0', 'Morning')
        expect(page.locator('#teach-apply')).to_be_hidden()
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('2028-02-28 · Morning only · 25 min')
        expect(page.locator('#teach-preview')).to_contain_text('2028-02-29 · Afternoon only · 25 min')
        expect(page.locator('#teach-preview')).to_contain_text('2028-03-01 · 50 min')
        expect(page.locator('#teach-live')).to_be_hidden()
        page.click('#teach-apply')
        output = page.locator('#teach-output')
        expect(output.locator('article')).to_have_count(5)
        expect(output.locator('h4')).to_have_count(4)
        expect(output).to_contain_text('2028-02-29')
        page.locator('#teach-prep > summary').press('Enter')
        supplies = page.locator('#teach-items select')
        stock = page.locator('#teach-stock')
        # Five shared activities use a single set of three materials.
        expect(supplies).to_have_count(3)
        expect(stock).to_contain_text('0 of 3 ready')
        paper = page.get_by_label('Shared · Two identical paper sheets')
        books = page.get_by_label('Shared · two books of equal height')
        paper.select_option('ready')
        expect(stock).to_contain_text('1 of 3 ready')
        expect(paper).to_be_focused()
        books.select_option('share')
        expect(stock).to_contain_text('1 missing')
        expect(output).to_contain_text('borrow or take turns')
        page.press('#teach-undo', 'Enter')
        expect(stock).to_contain_text('0 missing')
        expect(paper).to_have_value('ready')
        # Changing one day leaves the other days as originally planned.
        page.select_option('#teach-view', '1')
        books.select_option('sample')
        expect(output).to_contain_text('use a worked example')
        page.select_option('#teach-view', '0')
        expect(books).to_have_value('gather')
        page.select_option('#teach-view', 'week')
        expect(books).to_have_value('mixed')
        expect(output).to_contain_text('2028-02-29 · Willow Bend 3')
        books.select_option('share')
        expect(output).to_contain_text('borrow or take turns')
        expect(output).not_to_contain_text('use a worked example')
        page.click('#teach-add > summary')

        def add(who, title, mode, optional=False, support='', at='', materials=''):
            page.select_option('#teach-who', who)
            if at:
                page.fill('#teach-at', at)
            page.fill('#teach-name', title)
            page.fill('#teach-material', materials or title + ' kit')
            if support:
                page.select_option('#teach-support', support)
                page.fill('#teach-alternative', 'Private practice with counters')
            page.select_option('#teach-mode', mode)
            page.locator('#teach-optional').set_checked(optional)
            page.click('#teach-task button')
            expect(output).to_contain_text(title)

        page.select_option('#teach-who', 'Robin')
        page.fill('#teach-material', 'Private draft kit')
        page.fill('#teach-alternative', 'Private draft alternative')
        page.select_option('#teach-support', 'Try alone')
        page.select_option('#teach-who', '')
        expect(page.locator('#teach-material')).to_have_value('')
        expect(page.locator('#teach-adapt')).to_be_hidden()
        expect(page.locator('#teach-alternative')).to_have_value('')
        expect(page.locator('#teach-support')).to_have_value('')
        # A short Kolibri label and a paper supply share the same learner sheet.
        expect(page.locator('#teach-material')).to_have_accessible_description(re.compile('Kolibri'))
        reference = 'Kolibri quiz Q9'
        add('Robin', 'Botany', 'Adult help', at='09:00', materials='Paper copy, ' + reference)
        expect(output).to_contain_text('09:00')
        expect(page.locator('#teach-at')).to_have_value('')
        expect(page.get_by_label('Robin · ' + reference)).to_have_value('gather')
        with page.expect_download() as mixed:
            page.click('#teach-save')
        sheet = mixed.value.path().read_text()
        assert all(item in sheet for item in ('Robin', 'Willow Bend 3', 'Botany', 'Paper copy', reference))
        page.get_by_label('Robin · Paper copy').select_option('oral')
        expect(output).to_contain_text('explain aloud')
        page.select_option('#teach-person', '')
        expect(supplies).to_have_count(3)
        expect(output).not_to_contain_text('explain aloud')
        with page.expect_download() as group:
            page.click('#teach-save')
        shared = group.value.path().read_text()
        assert 'borrow or take turns' in shared
        assert all(word not in shared for word in ('Robin', 'Botany', 'Paper copy', reference, 'explain aloud'))
        page.select_option('#teach-person', 'Robin')
        expect(page.get_by_label('Robin · Paper copy')).to_have_value('oral')
        add('Sam', 'Choir', 'Fixed')
        add('Sam', 'Clay', 'Together', True, 'Try with prompts')
        expect(output).to_contain_text('Private practice with counters')
        expect(page.locator('#teach-alternative')).to_have_value('')
        expect(page.locator('#teach-support')).to_have_value('')
        page.get_by_label('Sam · Clay kit').select_option('paper')
        expect(output).to_contain_text('use paper instead')
        expect(page.locator('#teach-items')).not_to_contain_text('Botany')
        expect(supplies).to_have_count(5)
        expect(page.locator('#teach-conflict')).to_contain_text('2028-02-28')
        expect(output).not_to_contain_text('Botany')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        choir = output.locator('article').filter(has_text='Choir')
        expect(choir.locator('select')).to_have_count(0)
        warning = page.locator('#teach-conflict')

        def retime(title, when):
            page.get_by_label('Start time for ' + title, exact=True).fill(when)
            page.get_by_role('button', name='Save time for ' + title, exact=True).press('Enter')

        retime('Clay', '23:59')
        expect(page.locator('#teach-note')).to_contain_text('past midnight')
        retime('Clay', '09:24')
        expect(warning).to_contain_text('Adult help overlaps')
        for private in ('09:00', 'Robin', 'Botany'):
            expect(warning).not_to_contain_text(private)
        retime('Clay', '09:25')
        expect(warning).to_be_empty()
        retime('Choir', '09:40')
        expect(warning).to_contain_text('fixed event overlaps')
        retime('Clay', '11:50')
        expect(warning).to_contain_text('outside the teaching window')
        page.get_by_role('button', name='Clear time for Clay').press('Enter')
        expect(warning).to_contain_text('separate adult help')
        page.check('#teach-short')
        expect(output).not_to_contain_text('Clay')
        with page.expect_download() as result:
            page.click('#teach-save')
        assert result.value.suggested_filename == 'family-week.txt'
        report = result.value.path().read_text()
        assert 'Choir kit' in report and 'Willow Bend 3' in report
        assert 'borrow or take turns' in report and '[x] Shared' in report
        excluded = ('Robin', 'Botany', 'Paper copy', reference, 'Clay', 'use paper instead',
                    'explain aloud', 'use a worked example')
        assert all(word not in report for word in excluded)
        page.evaluate('window.print = () => { window.printed = document.body.innerText; }')
        page.press('#teach-print', 'Enter')
        printed = page.evaluate('window.printed')
        assert 'Choir' in printed and 'Willow Bend 3' in printed, printed
        assert 'borrow or take turns' in printed
        assert all(word not in printed for word in excluded + ('Sign out', 'Finish')), printed
        page.uncheck('#teach-short')
        clay = output.locator('article').filter(has_text='Clay')
        expect(clay.locator('select option').nth(1)).to_contain_text('Afternoon only')
        clay.locator('select').select_option('1')
        clay.get_by_text('Move', exact=True).click()
        expect(page.locator('#teach-conflict')).to_be_empty()
        page.select_option('#teach-view', '1')
        expect(clay).to_be_visible()
        expect(choir).to_have_count(0)
        expect(output).to_contain_text('Afternoon only')
        page.press('#teach-paper > summary', 'Enter')
        page.locator('#teach-paper-pick input').last.check()
        page.press('#teach-copy > summary', 'Enter')
        page.locator('#teach-pick input').last.check()
        expect(page.locator('#teach-copy-heading')).to_contain_text('Afternoon only')
        with page.expect_download() as individual:
            page.click('#teach-save')
        page.press('#teach-print', 'Enter')
        for copy in (page.evaluate('window.printed'), individual.value.path().read_text(),
                     page.locator('#teach-paper-preview').text_content()):
            assert 'Clay' in copy and 'Afternoon only' in copy
            assert 'Try with prompts' not in copy and 'Private practice' not in copy
        expect(page.locator('#teach-copy-preview')).to_contain_text('Clay')
        expect(page.locator('#teach-copy-preview')).not_to_contain_text('Private practice')
        page.select_option('#teach-person', 'Robin')
        expect(output).not_to_contain_text('Private practice')
        page.select_option('#teach-person', 'Sam')
        clay.get_by_text('Finish').click()
        expect(clay).to_contain_text('Done')
        page.click('#teach-undo')
        expect(clay).not_to_contain_text('Done')
        page.click('#teach-today')
        if page.evaluate("new Date().getFullYear() !== 2028"):
            expect(page.locator('#teach-note')).to_contain_text('outside')
        page.click('#teach-next')
        expect(output.locator('[data-next]')).to_be_focused()
        page.select_option('#teach-view', '1')
        page.click('#teach-shift > summary')
        page.check('#teach-short')
        page.select_option('#teach-target', '0')
        expect(page.locator('#teach-move-day')).to_be_disabled()
        page.uncheck('#teach-short')
        page.select_option('#teach-target', '0')
        preview = page.locator('#teach-changes')
        expect(preview).to_contain_text('Clay')
        expect(preview).to_contain_text('Afternoon only')
        expect(preview).to_contain_text('Morning only')
        expect(preview).to_contain_text('Private practice')
        expect(preview).to_contain_text('A fixed event')
        expect(preview).to_contain_text('separate adult help')
        expect(preview).not_to_contain_text('Botany')
        expect(clay).to_be_visible()
        page.click('#teach-move-day')
        expect(page.locator('#teach-view')).to_have_value('0')
        expect(choir).to_be_visible()
        expect(clay).to_be_visible()
        page.click('#teach-undo')
        expect(clay).to_have_count(0)
        expect(choir).to_be_visible()
        page.select_option('#teach-view', '1')
        expect(clay).to_be_visible()
        page.click('#teach-setup > summary')
        page.fill('#teach-start', '2028-03-06')
        page.select_option('#teach-template', 'carry')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('Fixed event will leave')
        expect(page.locator('#teach-preview')).to_contain_text('2028-03-07 · Afternoon only')
        expect(page.locator('#teach-preview')).to_contain_text('Try with prompts')
        page.once('dialog', lambda dialog: dialog.accept())
        page.click('#teach-apply')
        expect(output).to_contain_text('2028-03-06')
        page.select_option('#teach-person', 'Sam')
        expect(choir).to_have_count(0)
        expect(clay).to_be_visible()
        expect(stock).to_contain_text('0 of 4 ready · 0 missing')
        expect(output).not_to_contain_text('use paper instead')
        expect(output).not_to_contain_text('borrow or take turns')
        expect(clay).to_contain_text('Private practice')
        expect(clay).to_contain_text('Try with prompts')
        clay.get_by_text('Finish').click()
        expect(clay).to_contain_text('Done')
        page.click('#teach-setup > summary')
        page.fill('#teach-start', '2028-03-13')
        page.select_option('#teach-template', 'repeat')
        page.click('#week-settings button:not(#teach-apply)')
        expect(page.locator('#teach-preview')).to_contain_text('2028-03-14 · Afternoon only')
        page.once('dialog', lambda dialog: dialog.accept())
        page.click('#teach-apply')
        expect(output).to_contain_text('2028-03-14 · Afternoon only')
        page.select_option('#teach-person', 'Sam')
        expect(clay).to_contain_text('Try with prompts')
        expect(clay).not_to_contain_text('Done')
        equipment(page)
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
    # Existing weeks remain valid. Item positions cannot supply arbitrary notes or invalid states.
    task = dict(name='', task='Experiment', material='Paper, pencil', day=0, mode='Together',
                optional=False, done=False, minutes=10)
    week = dict(start='2028-01-01', days=[0], review=0, tasks=[task])
    validate_week(week, [])
    learner = dict(task, name='Sam', support='Model together', alternative='Use a diagram')
    validate_week(dict(week, windows={'0': 'Morning'}, tasks=[learner]), [{'name': 'Sam'}])
    for invalid in (None, [], {'1': 'Morning'}, {'0': 'all'}, {'0': True}, {'00': 'Afternoon'}):
        try:
            validate_week(dict(week, windows=invalid), [])
        except ValueError:
            continue
        raise AssertionError(invalid)
    for invalid in (dict(task, support='Try alone'), dict(task, alternative='A'),
                    dict(learner, support='Unknown'), dict(learner, alternative='x' * 121),
                    dict(learner, alternative='line\nbreak'), dict(learner, alternative=True)):
        try:
            validate_week(dict(week, tasks=[invalid]), [{'name': 'Sam'}])
        except ValueError:
            continue
        raise AssertionError(invalid)
    validate_week(dict(week, tasks=[dict(task, at='23:50')]), [])
    for invalid in ('24:00', '09:60', '1:20', '23:51', '00:10:00', True, None, 0, ''):
        try:
            validate_week(dict(week, tasks=[dict(task, at=invalid)]), [])
        except ValueError:
            continue
        raise AssertionError(invalid)
    task['supplies'] = ['ready', 'paper']
    validate_week(week, [])
    for invalid in (None, [], 'ready', ['ready'], ['ready', True], ['ready', 'private text']):
        task['supplies'] = invalid
        try:
            validate_week(week, [])
        except ValueError:
            continue
        raise AssertionError(invalid)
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
