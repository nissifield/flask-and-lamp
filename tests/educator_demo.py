"""Round-trip a fictional lesson and a separate private draft in an offline browser."""
import json
import os
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'classroom'))
import provider


def press(page, selector):
    page.locator(selector).press('Enter')


def downloaded(page, selector):
    with page.expect_download() as event:
        press(page, selector)
    return event.value.path().read_bytes()


def warns_before_leaving(page):
    # Inspect the warning request without relying on browser-specific prompt UI.
    return page.evaluate("!window.dispatchEvent(new Event('beforeunload', {cancelable:true}))")


def run(page):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda req: errors.append(req.url) if not req.url.startswith(('file:', 'blob:')) else None)
    page.set_default_timeout(6000)
    page.goto((ROOT / 'docs/educator-demo.html').as_uri())
    def accept(dialog):
        dialog.accept()
    page.on('dialog', accept)
    example = json.loads((ROOT / 'portal/sample-provider.json').read_text())
    press(page, '#sample')
    expect(page.locator('#lessonPreview h2')).to_be_focused()
    expect(page.locator('#lessonPreview h2')).to_be_in_viewport()
    page.keyboard.press('Tab')
    expect(page.locator('#export')).to_be_focused()
    pack = downloaded(page, '#export')
    lesson = provider.loads(pack)
    assert lesson['lessons'] == example['lessons'][:1]
    assert lesson['rights'] == example['rights']
    press(page, '#editor summary')
    title = page.locator('#title').input_value()
    for field, bad_value, error in (
        ('publisher', '', 'Enter the publisher'),
        ('unit', 'Family lesson', 'Start with a lowercase letter'),
        ('edition', '1.2', 'Use three numbers'),
        ('objective', 'https://example.invalid', 'plain text'),
        ('materials', 'pencil\n' + 'a' * 201, 'Check item 2'),
        ('assessment', '\n'.join(['question'] * 26), 'at most 25'),
        ('rights', '', 'permission to share'),
    ):
        control = page.locator('#' + field)
        original = control.input_value()
        control.fill(bad_value)
        press(page, '#editor summary')
        press(page, '#export')
        expect(control).to_be_focused()
        expect(control).to_be_in_viewport()
        expect(control).to_have_attribute('aria-invalid', 'true')
        expect(page.locator('#lessonProblem')).to_contain_text(error)
        expect(control).to_have_accessible_description(page.locator('#lessonProblem').inner_text())
        expect(page.locator('#title')).to_have_value(title)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        control.fill(original)
        expect(page.locator('#lessonProblem,[aria-invalid]')).to_have_count(0)
    page.fill('#objective', 'Compare the first attempt.\nCheck both attempts.')
    exported = provider.loads(downloaded(page, '#export'))
    assert exported['lessons'][0]['objective'] == 'Compare the first attempt. Check both attempts.'
    page.fill('#objective', lesson['lessons'][0]['objective'])
    page.fill('#title', 'Example revision')
    downloaded(page, '#export')
    assert warns_before_leaving(page)
    press(page, '#lessonChecked')
    assert not warns_before_leaving(page)
    page.fill('#title', 'Another revision')
    expect(page.locator('#lessonChecked')).to_be_hidden()
    assert warns_before_leaving(page)
    press(page, '#blank')
    page.set_input_files('#import', dict(name='public.json', mimeType='application/json', buffer=pack))
    expect(page.locator('#lessonPreview')).to_contain_text('Which bridge')
    expect(page.locator('#lessonPreview h2')).to_be_focused()
    bad = dict(lesson, privateNote='DO NOT SHARE')
    page.set_input_files('#import', dict(name='bad.json', mimeType='application/json',
                                         buffer=json.dumps(bad).encode()))
    expect(page.locator('#status')).to_contain_text('Could not open')
    expect(page.locator('#lessonPreview')).to_contain_text('Which bridge')
    press(page, '#use')
    expect(page.locator('#goal')).to_have_value(lesson['lessons'][0]['objective'])
    press(page, '#draftShortcut')
    expect(page.locator('#vault summary')).to_be_focused()
    expect(page.locator('#key')).to_be_visible()
    press(page, '#vault summary')
    for region in ('vic','nsw','qld','wa','sa','tas','act','nt','ph'):
        page.select_option('#area', region)
        expect(page.locator('#goal')).to_have_value(lesson['lessons'][0]['objective'])
        for href in page.locator('#local a').evaluate_all('xs=>xs.map(x=>x.getAttribute("href"))'):
            assert href.startswith('https://') or (ROOT / 'docs' / href.split('#')[0]).is_file()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        press(page, 'nav [data-step=review]')
        for kind in ('plan','progress','checklist'):
            page.select_option('#kind', kind)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if kind == 'plan':
                page.check('[value=goal]')
                press(page, 'nav [data-step=review]')
                expect(page.locator('[value=goal]')).to_be_checked()
                expect(page.locator('#print')).to_be_enabled()
                expect(page.locator('#check')).to_contain_text('1 answer included.')
                expect(page.locator('#paper')).to_contain_text(lesson['lessons'][0]['objective'])
            if kind == 'progress':
                expect(page.locator('#print')).to_be_disabled()
        press(page, 'nav [data-step=family]')
    press(page, '#example')
    page.fill('#privateNote', 'NEVER INCLUDE')
    page.fill('#later', 'CHOICE TWO')
    press(page, '#vault summary')
    phrase = 'fictional useful test phrase'
    press(page, '#open')
    expect(page.locator('#file')).to_be_focused()
    expect(page.locator('#file')).to_have_attribute('aria-invalid', 'true')
    page.fill('#key', '              ')
    press(page, '#save')
    expect(page.locator('#key')).to_be_focused()
    expect(page.locator('#key')).to_have_attribute('aria-invalid', 'true')
    page.fill('#key', phrase)
    page.fill('#repeat', 'incorrect entry')
    press(page, '#save')
    repeat = page.locator('#repeat')
    expect(repeat).to_be_focused()
    expect(repeat).to_be_in_viewport()
    expect(repeat).to_have_accessible_name('Repeat to save. Both passphrases must match. Repeat the first passphrase.')
    page.fill('#repeat', phrase)
    expect(repeat).to_have_accessible_name('Repeat to save')
    expect(repeat).not_to_have_attribute('aria-invalid', 'true')
    page.set_input_files('#file', dict(name='example.lamp-family', mimeType='application/octet-stream', buffer=b'test'))
    # Switch steps in the same turn as Save, before an asynchronous download can complete.
    page.evaluate("""() => {
      document.querySelector('#save').click();
      document.querySelector('nav [data-step=lesson]').click();
    }""")
    expect(page.locator('#saved')).to_contain_text('Cancelled')
    expect(page.locator('#save')).to_be_enabled()
    for field in ('#key', '#repeat', '#file'):
        expect(page.locator(field)).to_have_value('')
    press(page, 'nav [data-step=family]')
    expect(page.locator('#privateNote')).to_have_value('NEVER INCLUDE')
    page.fill('#key', phrase)
    page.fill('#repeat', phrase)
    draft = downloaded(page, '#save')
    assert b'NEVER INCLUDE' not in draft and b'Learner A' not in draft
    # A request, even one that leads to a download event, cannot prove the file was saved.
    assert warns_before_leaving(page)
    press(page, '#draftChecked')
    assert not warns_before_leaving(page)
    page.fill('#alias', 'New reference')
    expect(page.locator('#draftChecked')).to_be_hidden()
    assert warns_before_leaving(page)
    press(page, '#reset')
    page.set_viewport_size({'width': 320, 'height': 520})
    expect(page.locator('#privateNote')).to_have_value('')
    for data in (draft[:-1], draft):
        page.set_input_files('#file', dict(name='test.lamp-family',
                                           mimeType='application/octet-stream', buffer=data))
        page.fill('#key', phrase)
        press(page, '#open')
        if data != draft:
            expect(page.locator('#saved')).to_contain_text('Could not open')
            expect(page.locator('#saved')).to_be_focused()
            expect(page.locator('#saved')).to_be_in_viewport()
            expect(page.locator('#privateNote')).to_have_value('')
    expect(page.locator('#privateNote')).to_have_value('NEVER INCLUDE')
    expect(page.locator('#key')).to_have_value('')
    assert not warns_before_leaving(page)
    page.set_viewport_size({'width': 320, 'height': 780})
    press(page, 'nav [data-step=review]')
    for kind in ('agreement', 'form'):
        page.select_option('#kind', kind)
        page.check('[value=recipient]')
        expect(page.locator('#paper')).to_contain_text('Example School')
        expect(page.locator('#paper')).not_to_contain_text('NEVER INCLUDE')
    page.select_option('#kind', 'letter')
    page.check('[value=recipient]')
    letter = downloaded(page, '#text')
    assert b'Example School' in letter and b'Learner A' not in letter
    page.select_option('#kind','progress')
    expect(page.locator('#choices :checked')).to_have_count(0)
    page.check('[value=first]')
    paper = downloaded(page, '#text')
    assert b'Sketch A' in paper and b'NEVER INCLUDE' not in paper and b'CHOICE TWO' not in paper
    page.emulate_media(media='print')
    assert 'Sketch A' in page.locator('body').inner_text()
    assert 'NEVER INCLUDE' not in page.locator('body').inner_text()
    page.emulate_media(media='screen')
    press(page, 'nav [data-step=lesson]')
    assert downloaded(page, '#export') == pack
    press(page, 'nav [data-step=family]')
    page.select_option('#area','vic')
    expect(page.locator('#privateNote')).to_have_value('')
    expect(page.locator('#first')).to_have_value('')
    # A shared laptop changes hands. A cancelled handoff must keep the draft.
    press(page, 'nav [data-step=lesson]')
    press(page, '#editor summary')
    page.fill('#publisher', 'First publisher')
    press(page, 'nav [data-step=family]')
    page.select_option('#area', 'ph')
    page.fill('#alias', 'First learner')
    page.fill('#privateNote', 'First private reminder')
    press(page, 'nav [data-step=review]')
    page.check('[value=alias]')
    page.remove_listener('dialog', accept)
    page.once('dialog', lambda dialog: dialog.dismiss())
    press(page, '#finish')
    expect(page.locator('#paper')).to_contain_text('First learner')
    expect(page.locator('#privateNote')).to_have_value('First private reminder')
    assert warns_before_leaving(page)
    page.on('dialog', accept)
    expect(page.locator('#vault summary')).to_be_visible()
    page.fill('#key', phrase)
    page.set_input_files('#file', dict(name='private.lamp-family',
                         mimeType='application/octet-stream', buffer=draft))
    press(page, '#finish')
    expect(page.locator('#status')).to_be_focused()
    expect(page.locator('#status')).to_contain_text('Session ended')
    expect(page.locator('#lessonPreview')).not_to_contain_text('First publisher')
    for field in ('alias', 'privateNote', 'key', 'repeat', 'file'):
        expect(page.locator('#' + field)).to_have_value('')
    expect(page.locator('#paper')).to_be_empty()
    expect(page.locator('#choices')).to_be_empty()
    expect(page.locator('#print')).to_be_disabled()
    assert not warns_before_leaving(page)
    press(page, 'nav [data-step=family]')
    page.fill('#alias', 'Second learner')
    press(page, 'nav [data-step=review]')
    page.check('[value=alias]')
    second = downloaded(page, '#text')
    assert b'Second learner' in second and b'First' not in second
    with page.expect_popup() as opened:
        press(page, 'a[href="guides/feedback.html"]')
    feedback = opened.value
    expect(feedback.locator('main')).to_contain_text('GitHub posts are public')
    assert feedback.evaluate('window.opener === null')
    assert 'Second learner' not in feedback.content()
    feedback.close()
    expect(page.locator('#alias')).to_have_value('Second learner')
    assert not errors, errors


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw[os.getenv('LAMP_BROWSER', 'chromium')].launch()
        run(browser.new_page(viewport={'width': 320, 'height': 780}, offline=True))
        browser.close()
    print('Educator lesson, nine locations, selected outputs and draft recovery passed')
