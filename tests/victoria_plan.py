"""Rehearse a one-child Victorian planning draft in an offline browser."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


SOURCE = Path(__file__).resolve().parents[1] / 'docs/victoria-plan.html'
TOPICS = ['English', 'Mathematics', 'Sciences', 'Humanities and social sciences', 'The arts',
          'Languages', 'Health and physical education',
          'Information and communication technology and design and technology']


def check_print(page, engine, *terms, absent=(), standard=False):
    page.emulate_media(media='print')
    expect(page.locator('#preview')).to_be_visible()
    expect(page.locator('header, footer, button, form, aside, dialog').filter(visible=True)).to_have_count(0)

    def check(text):
        text = ' '.join(text.split())
        for value in terms:
            assert value in text, value
        for value in (*absent, 'Print or save', 'Official guidance', 'Try the bird project'):
            assert value not in text, value

    check(page.locator('body').inner_text())
    if engine == 'chromium':
        pdf = page.pdf(prefer_css_page_size=True, tagged=True)
        sizes = re.findall(rb'/MediaBox\s*\[0 0 ([.\d]+) ([.\d]+)\]', pdf)
        assert sizes and all(abs(float(w) - 595) < 2 and abs(float(h) - 842) < 2 for w, h in sizes)
        count = len(re.findall(rb'/Type\s*/Page\b', pdf))
        if standard:
            assert count == 2
        if shutil.which('pdftotext'):
            text = subprocess.check_output(['pdftotext', '-', '-'], input=pdf).decode()
            check(text)
            assert len([p for p in text.split('\f') if p.strip()]) == count
    page.emulate_media(media='screen')


def exercise(page, path, engine):
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if not r.url.startswith('file:') else None)
    page.set_default_timeout(5000)
    page.goto(path.as_uri())
    page.evaluate("window.print = () => {window.printed = document.querySelector('#copy').innerText}")
    page.set_viewport_size({'width': 320, 'height': 760})
    copy = page.locator('#copy')
    progress = page.locator('#progress')
    expect(progress).to_contain_text('0 of 8')
    expect(page.locator('#areas details')).to_have_count(8)
    expect(page.locator('#copy h3')).to_have_text(TOPICS)
    check_print(page, engine, *TOPICS, 'Date of birth', 'Recording outcomes', standard=True)
    expect(page.locator('footer a[href$=".docx"]')).to_have_count(2)
    for link in page.locator('footer a[target]').evaluate_all('links => links.map(a => a.href)'):
        assert urlsplit(link).hostname == 'www2.vrqa.vic.gov.au'
    page.press('#next', 'Enter')
    expect(page.locator('#where')).to_be_focused()
    page.fill('#where', 'Original fictional location')
    page.press('#sample', 'Enter')
    expect(page.locator('#cancel')).to_be_focused()
    page.keyboard.press('Escape')
    expect(copy).to_contain_text('Original fictional location')
    page.press('#sample', 'Enter')
    page.press('#replace', 'Enter')
    expect(page.locator('#overview')).to_be_focused()
    expect(progress).to_contain_text('4 of 8')
    check_print(page, engine, 'garden bird example', 'Weekly count sheets', *TOPICS,
                absent=['Original fictional location'], standard=True)
    page.press('#identify', 'Space')
    page.fill('#child', 'Fictional Robin')
    page.fill('#birth', '2017-03-05')
    page.press('#next', 'Enter')
    expect(page.locator('#detail-3')).to_be_focused()
    page.fill('#detail-3', 'Compare maps of two parks')
    page.press('#next', 'Enter')
    expect(page.locator('#resource-3')).to_be_focused()
    page.fill('#resource-3', 'A dated park map')
    page.select_option('#mode-3', 'school')
    page.press('#next', 'Enter')
    expect(page.locator('#school-3')).to_be_focused()
    page.fill('#school-3', 'Regional study group on Fridays')
    expect(copy).to_contain_text('Partial school enrolment · Humanities and social sciences')
    page.locator('#areas summary').first.press('Enter')
    page.fill('#detail-0', 'Personal outline <img src="https://example.invalid">')
    assert not page.locator('#copy img').count()
    page.select_option('#mode-0', 'request')
    expect(progress).to_contain_text('Requests 1')
    expect(copy).not_to_contain_text('Personal outline')
    page.locator('#areas summary').nth(1).press('Enter')
    page.select_option('#mode-1', 'granted')
    expect(progress).to_contain_text('Reported grants 1')
    check_print(page, engine, 'Fictional Robin', '05/03/2017', 'Exemptions requested · English',
                'Exemptions reported as granted · Mathematics', 'Regional study group on Fridays',
                absent=['Personal outline', 'Weekly count sheets'])
    page.select_option('#mode-0', 'plan')
    expect(copy).to_contain_text('Personal outline')
    page.press('#identify', 'Space')
    expect(page.locator('#birth')).to_have_value('')
    expect(page.locator('#child')).to_have_value('')
    page.select_option('#mode-3', 'plan')
    expect(copy).not_to_contain_text('Regional study group')
    for index in (5, 6, 7):
        page.press('#next', 'Enter')
        expect(page.locator('#detail-' + str(index))).to_be_focused()
        page.fill('#detail-' + str(index), 'Practice task ' + str(index))
        page.fill('#resource-' + str(index), 'Resource ' + str(index))
    expect(page.locator('#next')).to_be_disabled()
    expect(progress).to_contain_text('7 of 8')
    page.fill('#detail-7', 'Design and improve a feeder. ' * 100 + 'Final design reflection')
    for width, zoom in [(320, '100%'), (640, '200%'), (1280, '100%')]:
        page.set_viewport_size({'width': width, 'height': 760})
        page.evaluate('z => document.documentElement.style.zoom = z', zoom)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.press('#review', 'Enter')
    expect(page.locator('#preview')).to_be_focused()
    page.press('#print-end', 'Enter')
    assert 'Final design reflection' in page.evaluate('window.printed')
    check_print(page, engine, 'Final design reflection', 'Personal outline',
                absent=['Fictional Robin', '05/03/2017', 'Regional study group'])
    for index in range(8):
        panel = page.locator('#areas details').nth(index)
        if not panel.evaluate('e => e.open'):
            panel.locator('summary').press('Enter')
        page.select_option('#mode-' + str(index), 'request')
    expect(progress).to_contain_text('At least one area')
    expect(copy).to_contain_text('Contact VRQA')
    page.press('#reset', 'Enter')
    page.press('#cancel', 'Enter')
    expect(copy).to_contain_text('Contact VRQA')
    page.press('#reset', 'Enter')
    page.press('#replace', 'Enter')
    expect(copy.locator('h3')).to_have_text(TOPICS)
    assert not page.locator('textarea, input[type=text]').evaluate_all('els => els.some(e => e.value)')
    page.fill('#where', 'Second fictional plan')
    check_print(page, engine, 'Second fictional plan', absent=['Fictional Robin', 'garden bird example',
                                                               'Personal outline', 'Final design reflection'])
    page.reload()
    expect(copy).not_to_contain_text('Second fictional plan')
    assert not errors, errors


if __name__ == '__main__':
    engine = os.environ.get('LAMP_BROWSER', 'chromium')
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        copy = Path(directory) / SOURCE.name
        shutil.copyfile(SOURCE, copy)
        browser = pw[engine].launch()
        exercise(browser.new_page(offline=True), copy, engine)
        browser.close()
    print('Victorian planning example, offline privacy, prompts and A4 print checks passed')
