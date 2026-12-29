"""Rehearse a one-child Victorian planning draft in an offline browser."""
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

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


def word_copy(page, directory):
    """Use invented content. Only the temporary test page accepts this fixture."""
    namespace = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    document = ET.Element(f'{{{namespace}}}document')
    for rows in (3, 17, 8, 9, 40):
        table = ET.SubElement(document, f'{{{namespace}}}tbl')
        for index in range(rows):
            row = ET.SubElement(table, f'{{{namespace}}}tr')
            paragraph = ET.SubElement(ET.SubElement(row, f'{{{namespace}}}tc'), f'{{{namespace}}}p')
            ET.SubElement(paragraph, f'{{{namespace}}}t').text = f'Prompt {index} '
    blank = directory / 'blank.docx'
    with ZipFile(blank, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('first.txt', 'Original')
        archive.writestr('word/document.xml', ET.tostring(document))
        archive.writestr('last.txt', 'Unchanged')
    original = blank.read_bytes()
    digest = sha256(original).hexdigest()
    source = SOURCE.read_text()
    test_page = directory / 'fixture.html'
    test_page.write_text(re.sub("const blankDigest = '[0-9a-f]{64}'", f"const blankDigest = '{digest}'", source))
    page.goto(test_page.as_uri())
    page.set_viewport_size({'width': 320, 'height': 740})
    page.fill('#where', 'Library & <park>\nMāori')
    page.fill('#when', 'Every week')
    page.fill('#record', 'A notebook')
    page.fill('#support', 'Larger print')
    page.check('#identify')
    page.fill('#child', 'Private name')
    page.fill('#birth', '2015-03-05')
    page.fill('#period', 'Private dates')
    for index in range(8):
        page.locator('#areas summary').nth(index).press('Enter')
        page.fill(f'#detail-{index}', f'Topic {index}')
        page.fill(f'#resource-{index}', f'Book {index}')
    page.select_option('#mode-0', 'request')
    page.select_option('#mode-1', 'granted')
    page.select_option('#mode-2', 'school')
    page.fill('#school-2', 'Private arrangements')
    page.locator('#word summary').press('Enter')
    picker = page.locator('#word-file')
    save = page.locator('#word-save')
    picker.set_input_files(blank)
    expect(save).to_be_enabled()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    downloads = []
    page.on('download', downloads.append)
    page.once('dialog', lambda dialog: dialog.dismiss())
    save.press('Enter')
    for attempt in (1, 2):
        page.fill('#detail-7', f'Edited {attempt}')
        page.once('dialog', lambda dialog: dialog.accept())
        with page.expect_download() as result:
            save.press('Enter')
        assert result.value.suggested_filename == 'private-subject-plan.docx'
        with ZipFile(result.value.path()) as archive:
            assert archive.testzip() is None
            assert archive.read('first.txt') == b'Original'
            assert archive.read('last.txt') == b'Unchanged'
            doc = ET.fromstring(archive.read('word/document.xml'))
        tables = doc.findall('{*}tbl')
        assert 'Private' not in ''.join(doc.itertext()) and '2015' not in ''.join(doc.itertext())
        def cell(table, row):
            return ''.join(tables[table].findall('{*}tr')[row].itertext())
        assert 'Library & <park>Māori' in cell(1, 3) and doc.find('.//{*}br') is not None
        assert 'Every week' in cell(1, 6) and 'A notebook' in cell(1, 9)
        assert 'Larger print' in cell(3, 2)
        for index in range(8):
            topic = f'Edited {attempt}' if index == 7 else f'Topic {index}'
            for row, value in [(5 * index + 3, topic), (5 * index + 4, f'Book {index}')]:
                assert cell(4, row) == f'Prompt {row} ' + (value if index >= 2 else '')
        assert blank.read_bytes() == original and len(downloads) == attempt
    # A resumed plan keeps its own edition and requires a fresh blank for Word.
    page.press('#draft summary', 'Enter')
    secret = 'fictional private subject plan'
    page.fill('#draft-secret', secret)
    page.fill('#draft-repeat', secret)
    with page.expect_download() as result:
        page.press('#draft-save', 'Enter')
    page.fill('#where', 'Different learner')
    page.fill('#draft-secret', secret)
    page.set_input_files('#draft-file', result.value.path())
    prompts = []

    def confirm(dialog):
        prompts.append(dialog.message)
        dialog.accept()

    page.once('dialog', confirm)
    page.press('#draft-open', 'Enter')
    expect(page.locator('#draft-status')).to_contain_text('Draft opened')
    assert 'Victoria' in prompts[-1] and 'edition 1' in prompts[-1]
    expect(picker).to_have_value('')
    expect(save).to_be_disabled()
    page.press('#word summary', 'Enter')
    picker.set_input_files(blank)
    expect(save).to_be_enabled()
    page.once('dialog', confirm)
    with page.expect_download() as resumed:
        save.press('Enter')
    assert 'Victoria' in prompts[-1] and 'unencrypted' in prompts[-1]
    with ZipFile(resumed.value.path()) as archive:
        text = ''.join(ET.fromstring(archive.read('word/document.xml')).itertext())
        assert 'Library & <park>Māori' in text and 'Edited 2' in text
        assert all(phrase not in text for phrase in ['Different learner', 'Private', 'Topic 0', 'Topic 1'])
    assert blank.read_bytes() == original
    picker.set_input_files({'name': 'changed.docx', 'mimeType': 'application/octet-stream',
                            'buffer': original[:-1] + b'X'})
    expect(page.locator('#word-status')).to_contain_text('original blank')
    expect(save).to_be_disabled()
    picker.set_input_files(blank)
    expect(save).to_be_enabled()
    page.press('#reset', 'Enter')
    page.press('#replace', 'Enter')
    expect(save).to_be_disabled()
    expect(picker).to_have_value('')
    expect(page.locator('#word-status')).to_be_empty()


def private_draft(page, path, engine):
    """Return to one plan without reopening a sibling’s answers or hidden notes."""
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if not r.url.startswith('file:') else None)
    page.goto(path.as_uri())
    page.set_viewport_size({'width': 320, 'height': 740})
    secret = 'invented practice example'
    status = page.locator('#draft-status')
    picker = page.locator('#draft-file')
    page.press('#sample', 'Enter')
    page.press('#replace', 'Enter')
    page.check('#identify')
    page.fill('#child', 'Fictional Robin')
    page.fill('#birth', '2016-01-05')
    page.fill('#where', 'Library & <park>\nMāori')
    page.fill('#support', 'Private support detail')
    for index in (0, 1, 2):
        page.locator('#areas summary').nth(index).press('Enter')
        page.select_option(f'#mode-{index}', 'school')
        page.fill(f'#school-{index}', f'Local arrangement {index}')
    page.select_option('#mode-0', 'request')
    page.select_option('#mode-1', 'plan')
    page.press('#draft summary', 'Enter')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.fill('#draft-secret', secret)
    page.fill('#draft-repeat', 'different passphrase')
    page.press('#draft-save', 'Enter')
    expect(status).to_contain_text('Both passphrases must match')
    page.fill('#draft-repeat', secret)
    with page.expect_download() as result:
        page.press('#draft-save', 'Enter')
    expect(status).to_contain_text('Check Downloads')
    assert result.value.suggested_filename == 'private-subject.lamp-plan'
    saved = result.value.path().read_bytes()
    assert all(item not in saved for item in (b'Private support', b'invented practice', b'Robin'))
    area_id = page.get_attribute('#content-1 button', 'data-id')
    assert area_id
    for field in ('#draft-secret', '#draft-repeat'):
        expect(page.locator(field)).to_have_value('')
    page.fill('#where', 'Changed after saving')
    expect(status).to_contain_text('Changes in this tab')
    page.reload()
    expect(page.locator('#where')).to_have_value('')
    page.check('#identify')
    page.fill('#child', 'Second learner')
    page.fill('#where', 'Sibling location')
    page.press('#draft summary', 'Enter')

    def select(data, password=secret):
        page.fill('#draft-secret', password)
        picker.set_input_files({'name': 'copy.lamp-plan', 'mimeType': 'application/octet-stream', 'buffer': data})

    corrupted = saved[:-1] + bytes([saved[-1] ^ 1])
    for data, password in ((saved, 'a different phrase'), (corrupted, secret),
                           (b'bad file', secret), (b'x' * 524289, secret)):
        select(data, password)
        page.press('#draft-open', 'Enter')
        expect(status).to_contain_text('Could not open')
        expect(page.locator('#draft-secret')).to_have_value('')
        expect(picker).to_have_value('')
        expect(page.locator('#copy')).to_contain_text('Sibling location')
    select(saved)
    page.once('dialog', lambda dialog: dialog.dismiss())
    page.press('#draft-open', 'Enter')
    expect(status).to_contain_text('Cancelled')
    expect(page.locator('#child')).to_have_value('Second learner')
    select(saved)
    page.once('dialog', lambda dialog: dialog.accept())
    page.press('#draft-open', 'Enter')
    expect(status).to_contain_text('Draft opened')
    expect(page.locator('#overview')).to_be_focused()
    expect(page.locator('#where')).to_have_value('Library & <park>\nMāori')
    expect(page.locator('#support')).to_have_value('Private support detail')
    expect(page.locator('#mode-0')).to_have_value('request')
    expect(page.locator('#school-2')).to_have_value('Local arrangement 2')
    for field in ('#child', '#birth', '#detail-0', '#resource-0', '#school-0', '#school-1',
                  '#draft-file', '#draft-secret'):
        expect(page.locator(field)).to_have_value('')
    assert page.get_attribute('#content-1 button', 'data-id') == area_id
    check_print(page, engine, 'garden bird example', 'Local arrangement 2',
                absent=['Second learner', 'Robin', 'Sibling location', secret,
                        'Local arrangement 0', 'Local arrangement 1', 'Open draft'])
    # A pending read must not restore a draft after a reset or navigation.
    page.press('#draft summary', 'Enter')
    select(saved)
    page.evaluate("""async () => {
        const pending = document.querySelector('#draft-open').onclick();
        window.dispatchEvent(new Event('pagehide'));
        await pending;
    }""")
    for field in ('#where', '#draft-file', '#draft-secret', '#support', '#school-2'):
        expect(page.locator(field)).to_have_value('')
    assert page.get_attribute('#content-1 button', 'data-id') is None

    # The standalone worksheet must remain usable without Web Crypto.
    fallback = page.context.new_page()
    fallback.add_init_script("Object.defineProperty(window.crypto, 'subtle', {value: undefined})")
    fallback.goto(path.as_uri())
    expect(fallback.locator('#draft-status')).to_contain_text('unavailable')
    expect(fallback.locator('#draft-save')).to_be_disabled()
    expect(fallback.locator('#draft-open')).to_be_disabled()
    fallback.fill('#where', 'Print a private copy')
    expect(fallback.locator('#copy')).to_contain_text('Print a private copy')
    fallback.close()
    assert not errors, errors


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
        page = browser.new_context(offline=True).new_page()
        exercise(page, copy, engine)
        private_draft(page, copy, engine)
        word_copy(page, Path(directory))
        browser.close()
    print('Victorian planning example, encrypted drafts, offline privacy, Word copy, prompts and A4 print checks passed')
