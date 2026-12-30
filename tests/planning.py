"""Exercise public planning sheets with fictional examples only."""
import copy
import json
import os
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from paper_size import check_paper_size


BASE = 'http://' + os.getenv('PORTAL_IP', '127.0.0.1') + ':8080'
URL = BASE + '/planning.html'
SOURCES = {
    'sg': ['www.moe.gov.sg', 'sso.agc.gov.sg'],
    'ph': ['www.deped.gov.ph', 'ozamiz.deped.gov.ph'],
    'vic': ['www2.vrqa.vic.gov.au'] * 3,
    'ny': ['www.nysed.gov'],
    'tx': ['tea.texas.gov'],
    'eng': ['www.gov.uk'],
    'ab': ['www.alberta.ca'],
    'nz': ['www.education.govt.nz'],
    'za': ['www.education.gov.za'],
}


def save(page):
    page.once('dialog', lambda d: d.accept())
    with page.expect_download() as event:
        page.press('#save-copy', 'Enter')
    return json.loads(event.value.path().read_text())


def open_copy(page, data, result, accept=None):
    if accept is not None:
        page.once('dialog', lambda d: d.accept() if accept else d.dismiss())
    page.eval_on_selector('#file-status', "(el) => el.textContent = ''")
    page.set_input_files('#load-copy', {
        'name': 'plan.json', 'mimeType': 'application/json',
        'buffer': json.dumps(data).encode()
    })
    expect(page.locator('#file-status')).to_contain_text(result)


def clear_drafts(page, *, accept):
    # An unchanged title alone cannot prove that the cancel path actually ran.
    # Require the intended prompt before proceeding to another file or learner.
    seen = []

    def choose(dialog):
        seen.append((dialog.type, dialog.message))
        if accept:
            dialog.accept()
        else:
            dialog.dismiss()

    page.once('dialog', choose)
    page.press('#clear-all', 'Enter')
    assert seen == [('confirm', 'Clear all drafts and reminders for this learner? Downloaded files will remain.')]
    if accept:
        expect(page.locator('#notice')).to_have_text('All drafts cleared.')


def check_copies(page):
    model, paper = page.locator('#model'), page.locator('#paper')
    page.fill('#local-note', 'Private index reminder')
    page.select_option('#ph-copy', 'tasks')
    expect(page.locator('#local-note')).to_have_value('')
    page.fill('#local-note', 'Checklist only')
    page.select_option('#ph-copy', 'index')
    page.press('#add-field', 'Enter')
    page.get_by_label('Prompt 7', exact=True).fill('Learner explanation')
    page.get_by_label('Entry 7', exact=True).fill('<img src=x> Folder D')
    expect(paper).to_contain_text('Folder D')
    expect(paper.locator('img')).to_have_count(0)
    expect(paper).not_to_contain_text('Private index reminder')
    page.press('#files summary', 'Enter')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    saved = save(page)
    assert saved['schema'] == 'flask-lamp-planning-2'
    assert all(draft['edition'] == 1 for draft in saved['formats'].values())
    assert saved['formats']['portfolio']['note'] == 'Private index reminder'
    assert 'https://' not in json.dumps(saved)
    page.fill('#sheet-name', 'Unsaved title')
    open_copy(page, saved, 'Cancelled', accept=False)
    expect(paper).to_contain_text('Unsaved title')
    clear_drafts(page, accept=False)
    expect(paper).to_contain_text('Unsaved title')
    for keys, bad in [
        (['formats', 'ph', 'edition'], 'old'), (['formats', 'portfolio', 'edition'], 2),
        (['current'], '__proto__'), (['schema'], 'unknown'), (['common', 'check-0'], 1),
        (['common', 'when-1'], '2028-02-31'), (['formats', 'sg', 'settings', 'period'], 'automatic'),
        (['formats', 'ph', 'sources'], []), (['formats', 'portfolio', 'note'], 'x' * 401),
        (['formats', 'portfolio', 'prompts', 0, 'enabled'], 'yes'),
        (['formats', 'portfolio', 'prompts'], []), (['common', 'goal'], 'x' * 131073)
    ]:
        invalid = copy.deepcopy(saved)
        item = invalid
        for key in keys[:-1]:
            item = item[key]
        item[keys[-1]] = bad
        open_copy(page, invalid, 'Invalid planning copy')
        expect(paper).to_contain_text('Unsaved title')
    clear_drafts(page, accept=True)
    expect(page.locator('#local-note')).to_have_value('')
    page.press('#files summary', 'Enter')
    open_copy(page, saved, 'Opened', accept=True)
    assert save(page) == saved
    # A previous version or an adult may have changed a heading. Keep it alongside
    # the current prompt without exposing any of the answers in the comparison.
    page.press('#custom summary', 'Enter')
    page.press('#compare-prompts summary', 'Enter')
    comparison = page.locator('#differences')
    for token in ['Original · folder B', 'Original written work · folder reference',
                  'Learner explanation', 'Added by family']:
        expect(comparison).to_contain_text(token)
    for token in ['Private index reminder', 'Folder D', 'Checklist only']:
        expect(comparison).not_to_contain_text(token)
    expect(paper).not_to_contain_text('Original written work · folder reference')
    assert save(page) == saved
    page.press('#custom summary', 'Enter')
    expect(paper).to_contain_text('Bridge outline B')
    expect(paper).to_contain_text('Folder D')
    expect(page.locator('#local-note')).to_have_value('Private index reminder')
    page.select_option('#ph-copy', 'tasks')
    expect(paper).not_to_contain_text('Folder D')
    expect(page.locator('#local-note')).to_have_value('Checklist only')
    page.select_option('#ph-copy', 'index')
    page.press('#custom summary', 'Enter')
    page.once('dialog', lambda d: d.accept())
    page.get_by_role('button', name='Remove field 7').press('Enter')
    expect(paper).not_to_contain_text('Folder D')
    model.select_option('family')
    expect(paper).to_contain_text('<Week 3>')
    expect(page.locator('#local-note')).to_have_value('')
    model.select_option('ph')


def check(page):
    errors, requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    page.on('request', lambda r: requests.append(r.url))
    page.context.set_offline(True)
    page.set_default_timeout(4000)
    paper = page.locator('#paper')
    editor = page.locator('#editor')
    model = page.locator('#model')
    expect(model).to_have_value('family')
    expect(page.locator('#sources')).to_be_hidden()
    page.fill('#sheet-name', '<Week 3>')
    page.locator('#common summary').press('Enter')
    page.fill('#goal', 'Compare bridges')
    page.fill('#materials', 'Paper and pencils')
    page.fill('#evidence', 'Bridge outline B')
    page.fill('#calendar', 'Monday co-op')
    page.fill('#language', 'English and Filipino')
    page.click('#settings summary')
    page.click('#custom summary')
    expect(page.locator('#compare-prompts')).to_be_hidden()
    page.evaluate('Date.now = () => Date.UTC(2027,5,28)')
    model.select_option('tx')
    expect(page.locator('#source-date')).to_contain_text('Recheck this dated example')
    model.select_option('vic')
    expect(page.locator('#source-date')).not_to_contain_text('Recheck this dated example')
    page.evaluate('Date.now = () => Date.UTC(2027,5,30)')
    for code, hosts in SOURCES.items():
        model.select_option(code)
        links = page.locator('#source-links a').evaluate_all('links => links.map(a => a.href)')
        assert [urlsplit(link).hostname for link in links] == hosts
        assert all(link.startswith('https://') for link in links)
        expect(page.locator('#source-date')).to_contain_text('Local review pending')
        expect(page.locator('#source-date')).to_contain_text('Recheck this dated example')
        if code in ('sg', 'ph', 'vic'):
            expect(page.locator('#source-date')).to_contain_text('30 December 2026')
        if code == 'sg':
            expect(page.locator('#source-date')).to_contain_text('MOE application steps unverified')
        if code == 'ph':
            expect(page.locator('#uncertainty')).to_contain_text('Ask your school which calendar')
        if code == 'vic':
            expect(page.locator('#source-date')).to_contain_text('planning templates are optional')
        if code == 'ny':
            expect(page.locator('#source-date')).to_contain_text('Only indexed text')
        expect(paper).to_contain_text('Compare bridges')
        expect(page.locator('#sheet-name')).to_have_value('')
        expect(page.locator('#review')).to_have_value('')
        expect(page.locator('#period')).to_have_value('')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), code
        if code == 'ny':
            page.select_option('#period', 'Quarterly')
        if code == 'tx':
            assert 'Quarterly' not in paper.inner_text()
        if code == 'ab':
            expect(page.locator('#blanks p:visible')).to_have_count(5)
            page.get_by_label('Include prompt 6').check()
            expect(page.locator('#blanks p:visible')).to_have_count(6)
    model.select_option('family')
    expect(page.locator('#paper-name')).to_have_text('<Week 3>')

    model.select_option('sg')
    expect(page.locator('#when-1')).to_be_disabled()
    page.check('#check-1')
    expect(page.locator('#when-1')).to_have_value('')
    page.fill('#when-1', '2028-05-12')
    page.fill('#prep-1', 'Prepare sample questions')
    page.fill('#calendar', 'Thursday co-op')
    expect(paper).to_contain_text('PSLE · 12/05/2028')
    page.select_option('#date-format', 'ymd')
    expect(paper).to_contain_text('PSLE · 2028-05-12')
    page.get_by_label('Prompt 4', exact=True).fill('Folder A · sketch')
    page.get_by_label('Include prompt 6').uncheck()
    assert 'Individual arrangements' not in paper.inner_text()
    page.uncheck('#check-1')
    assert 'PSLE' not in paper.inner_text() and 'Prepare sample questions' not in paper.inner_text()

    model.select_option('ph')
    expect(paper).not_to_contain_text('PSLE')
    page.select_option('#period', 'Weekly')
    page.fill('#competency', 'Compare two design results')
    page.fill('#reviewer', 'Adviser')
    page.fill('#school', 'School-arranged written review')
    page.get_by_label('Prompt 3', exact=True).fill('Gawain · paper sketch')
    page.get_by_label('Prompt 4', exact=True).fill('Demonstrate the folds')
    page.select_option('#ph-copy', 'index')
    page.select_option('#period', 'Quarterly')
    page.get_by_label('Prompt 2', exact=True).fill('Original · folder B')
    page.get_by_label('Prompt 6', exact=True).fill('Revision · folder C')
    for token in ['Original · folder B', 'Revision · folder C', 'Adviser', 'Quarterly',
                  'Compare two design results', 'School-arranged written review']:
        expect(paper).to_contain_text(token)
    page.select_option('#ph-copy', 'tasks')
    expect(paper).to_contain_text('Demonstrate the folds')
    expect(paper).to_contain_text('Gawain · paper sketch')
    page.select_option('#ph-copy', 'index')
    expect(paper).to_contain_text('Revision · folder C')

    check_copies(page)
    model.select_option('tutor')
    expect(paper).to_contain_text('Tutoring enquiry')
    for token in ['Compare bridges', 'Quarterly', 'Revision', 'Folder A', 'Thursday', 'Bridge outline B']:
        expect(paper).not_to_contain_text(token)
    model.select_option('sg')
    page.check('#check-1')
    for size in ('letter', 'a4', 'letter'):
        page.select_option('#size', size)
        check_paper_size(page, os.getenv('LAMP_BROWSER', 'chromium'), size)
    page.emulate_media(media='print')
    expect(editor).to_be_hidden()
    expect(page.locator('#compare-prompts')).to_be_hidden()
    expect(paper).to_be_visible()
    expect(paper).to_contain_text('Folder A · sketch')
    expect(paper).to_contain_text('Bridge outline B')
    expect(paper).to_contain_text('Prepare sample questions')
    expect(paper).to_contain_text('PSLE · 2028-05-12')
    assert 'Individual arrangements' not in paper.inner_text()
    page.emulate_media(media='screen')
    page.once('dialog', lambda d: d.accept())
    page.click('#reset-sheet')
    expect(paper).not_to_contain_text('Folder A')
    expect(paper).to_contain_text('Thursday co-op')
    expect(page.locator('#when-1')).to_have_value('')
    model.select_option('ph')
    expect(paper).to_contain_text('Revision · folder C')
    clear_drafts(page, accept=True)
    expect(model).to_have_value('family')
    expect(page.locator('#goal')).to_have_value('')
    expect(page.locator('#evidence')).to_have_value('')
    expect(page.locator('#competency')).to_have_value('')
    # A second learner starts with a clean sheet in every example.
    page.click('#common summary')
    page.fill('#goal', 'Describe a bridge')
    page.fill('#calendar', 'Thursday co-op')
    for code in SOURCES:
        model.select_option(code)
        expect(paper).to_contain_text('Describe a bridge')
        for token in ['Compare bridges', 'folder C', 'Folder A', '2028-05-12']:
            expect(paper).not_to_contain_text(token)
    # Reopen an earlier edition after a move. Current examples must never
    # silently give the earlier user's answers a new source edition.
    page.press('#files summary', 'Enter')
    model.select_option('sg')
    earlier = save(page)
    earlier['schema'] = 'flask-lamp-planning-1'
    for draft in earlier['formats'].values():
        del draft['edition']
    model.select_option('ph')
    prompts = []

    def accept(dialog):
        prompts.append(dialog.message)
        dialog.accept()

    page.once('dialog', accept)
    open_copy(page, earlier, 'Opened')
    assert all(word in prompts[-1] for word in ['Singapore', 'Philippines', 'edition unknown'])
    expect(page.locator('#worksheet-origin')).to_contain_text('edition unknown')
    migrated = save(page)
    assert all(draft['edition'] is None for draft in migrated['formats'].values())
    model.select_option('ph')
    page.once('dialog', lambda dialog: dialog.dismiss())
    page.press('#new-format', 'Enter')
    expect(page.locator('#calendar')).to_have_value('Thursday co-op')
    page.once('dialog', accept)
    page.press('#new-format', 'Enter')
    expect(model).to_be_focused()
    expect(model).to_have_value('ph')
    expect(page.locator('#calendar')).to_have_value('')
    expect(page.locator('#worksheet-origin')).to_contain_text('worksheet edition 1')
    page.press('#files summary', 'Enter')
    fresh = save(page)
    assert list(fresh['formats']) == ['ph'] and fresh['formats']['ph']['edition'] == 1
    open_copy(page, migrated, 'Opened', accept=True)
    expect(model).to_have_value('sg')
    expect(page.locator('#calendar')).to_have_value('Thursday co-op')
    assert save(page) == migrated
    assert page.evaluate('localStorage.length + sessionStorage.length') == 0
    assert all(url.startswith('blob:') for url in requests), requests
    assert not errors, errors


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        check(browser.new_page(viewport={'width': 320, 'height': 720}))
        paper = browser.new_page(java_script_enabled=False)
        paper.goto(URL)
        paper.emulate_media(media='print')
        expect(paper.locator('#blanks p:visible')).to_have_count(6)
        browser.close()
    print('Editable local planning drafts and paper fallback passed')
