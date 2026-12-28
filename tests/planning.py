"""Exercise public planning sheets with fictional examples only."""
import os
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


BASE = 'http://' + os.getenv('PORTAL_IP', '127.0.0.1') + ':8080'
URL = BASE + '/planning.html'
SOURCES = {
    'sg': ['www.moe.gov.sg', 'sso.agc.gov.sg'],
    'ph': ['www.deped.gov.ph'],
    'vic': ['www2.vrqa.vic.gov.au'] * 2,
    'ny': ['www.nysed.gov'],
    'tx': ['tea.texas.gov'],
    'eng': ['www.gov.uk'],
    'ab': ['www.alberta.ca'],
    'nz': ['www.education.govt.nz'],
    'za': ['www.education.gov.za'],
}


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
    page.fill('#calendar', 'Monday co-op')
    page.fill('#language', 'English and Filipino')
    page.click('#settings summary')
    page.click('#custom summary')
    for code, hosts in SOURCES.items():
        model.select_option(code)
        links = page.locator('#source-links a').evaluate_all('links => links.map(a => a.href)')
        assert [urlsplit(link).hostname for link in links] == hosts
        assert all(link.startswith('https://') for link in links)
        expect(page.locator('#source-date')).to_contain_text('Local review pending')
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

    model.select_option('tutor')
    expect(paper).to_contain_text('Tutoring enquiry')
    for token in ['Compare bridges', 'Quarterly', 'Revision', 'Folder A', 'Thursday']:
        expect(paper).not_to_contain_text(token)
    model.select_option('sg')
    page.check('#check-1')
    page.select_option('#size', 'letter')
    page.emulate_media(media='print')
    expect(editor).to_be_hidden()
    expect(paper).to_be_visible()
    expect(paper).to_contain_text('Folder A · sketch')
    expect(paper).to_contain_text('Prepare sample questions')
    expect(paper).to_contain_text('PSLE · 2028-05-12')
    assert 'Individual arrangements' not in paper.inner_text()
    page.emulate_media(media='screen')
    page.click('#reset-sheet')
    expect(paper).not_to_contain_text('Folder A')
    expect(paper).to_contain_text('Thursday co-op')
    expect(page.locator('#when-1')).to_have_value('')
    model.select_option('ph')
    expect(paper).to_contain_text('Revision · folder C')
    page.click('#clear-all')
    expect(model).to_have_value('family')
    expect(page.locator('#goal')).to_have_value('')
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
    assert page.evaluate('localStorage.length + sessionStorage.length') == 0
    assert not requests, requests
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
