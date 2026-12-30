"""Rehearse the seven worksheets locally with invented records and no network."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


SOURCE = Path(__file__).resolve().parents[1] / "docs/state-review.html"
# Text markers distinguish the two tasks and catch a worksheet wired to the wrong authority.
LOCATIONS = {
    "nsw": ("New South Wales", "Program for registration", "Authorised Person", "nsw.gov.au"),
    "qld": ("Queensland", "Ongoing registration", "Annual progress", "qld.gov.au"),
    "wa": ("Western Australia", "Regional registration", "Moderator meeting", "wa.edu.au"),
    "sa": ("South Australia", "Attendance exemption", "Exemption renewal", "sa.gov.au"),
    "tas": ("Tasmania", "Home Education Program", "Registration visit", "tas.gov.au"),
    "act": ("Australian Capital Territory", "Statement of Intent", "Home Education Report", "act.gov.au"),
    "nt": ("Northern Territory", "Teaching and learning", "annual reapplication", "nt.gov.au"),
}


def print_check(page, engine, present, absent, pages=1):
    page.emulate_media(media="print")
    text = page.locator("body").inner_text()
    if engine == "chromium":
        pdf = page.pdf(prefer_css_page_size=True, tagged=True)
        count = len(re.findall(rb"/Type\s*/Page\b", pdf))
        assert count == pages, (count, text[:160])
        size = re.search(rb"/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]", pdf)
        assert size and abs(float(size[1])-595) < 2 and abs(float(size[2])-842) < 2
        if shutil.which("pdftotext"):
            text = subprocess.check_output(["pdftotext", "-", "-"], input=pdf).decode()
    else:
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    text = " ".join(text.split())
    for marker in present:
        assert marker in text, (marker, text[:400])
    for marker in absent:
        assert marker not in text, marker
    page.emulate_media(media="screen")
    expect(page.locator("#print")).to_be_disabled()


def check_region(page, engine, key, next_key):
    place, planning, review, suffix = LOCATIONS[key]
    expect(page.locator("#place")).to_contain_text(place)
    expect(page.locator("#editor")).to_contain_text(planning)
    expect(page.locator("#fields textarea")).to_have_count(4)
    expect(page.locator("#print")).to_be_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    links = page.locator("#sources a")
    assert links.count()
    for link in links.all():
        url = urlsplit(link.get_attribute("href"))
        assert url.scheme == "https" and url.hostname.endswith(suffix)
        assert link.get_attribute("rel") == "noopener noreferrer"
    page.fill("#alias", "Private Wren")
    page.fill("#todo", "Secret call notes")
    page.fill("#date", "2029-02-21")
    page.fill("#note0", "Draw a scale map of the garden.")
    page.fill("#note1", "Skip this section")
    page.fill("#note3", "Paper grid and local map.")
    choices = page.locator("#fields input")
    choices.first.press("Space")
    choices.last.press("Space")
    expect(page.locator("#preview article")).to_have_count(2)
    page.press("#ack", "Space")
    expect(page.locator("#print")).to_be_enabled()
    private = ["Private Wren", "Secret call notes", "2029", "Skip this section"]
    plan = ["scale map", "Paper grid"]
    print_check(page, engine, plan, private + [review])
    page.check("#progress")
    expect(page.locator("#preview article")).to_have_count(0)
    expect(page.locator("#editor")).to_contain_text(review)
    expect(page.locator("#note0")).to_have_value("")
    page.fill("#note0", "April: counted squares. May: labelled distances.")
    page.fill("#note3", "Workbook p3 and audio file B.")
    page.press("#all", "Enter")
    expect(page.locator("#preview article")).to_have_count(2)
    expect(page.locator("#count")).to_contain_text("Skipped 2")
    page.check("#ack")
    page.fill("#note0", "Counted squares before marking distances.")
    expect(page.locator("#print")).to_be_disabled()
    progress = ["Counted squares", "Workbook p3", "audio file B"]
    page.check("#ack")
    print_check(page, engine, [review] + progress, private + plan)
    page.check("#blank")
    expect(page.locator("#preview article")).to_have_count(4)
    page.check("#ack")
    print_check(page, engine, ["Where to find the work", "Notebook page 4"], private + plan + progress)
    page.press("#none", "Enter")
    expect(page.locator("#ack")).to_be_disabled()
    page.check("#plan")
    expect(page.locator("#note0")).to_have_value("Draw a scale map of the garden.")
    expect(choices.first).not_to_be_checked()
    expect(page.locator("#blank")).not_to_be_checked()
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.select_option("#region", next_key)
    expect(page.locator("#region")).to_have_value(key)
    page.check("#progress")
    expect(page.locator("#note3")).to_have_value("Workbook p3 and audio file B.")
    page.once("dialog", lambda dialog: dialog.accept())
    page.select_option("#region", next_key)
    expect(page.locator("#region")).to_have_value(next_key)
    for selector in ["#note0", "#note3", "#alias", "#date", "#todo"]:
        expect(page.locator(selector)).to_have_value("")
    page.check("#progress")
    expect(page.locator("#note3")).to_have_value("")
    page.check("#plan")


def saved_move(page, engine):
    """A move must never silently relabel the earlier household’s answers."""
    page.select_option('#region', 'qld')
    page.fill('#note0', 'Old plan · concise writing')
    page.check('#progress')
    page.fill('#note2', 'Earlier work sample')
    page.fill('#alias', 'Never in a backup')
    page.fill('#todo', 'Private follow-up')
    page.press('#draft summary', 'Enter')
    secret = 'fictional private phrases'
    page.fill('#secret', secret)
    page.fill('#repeat', secret)
    with page.expect_download() as result:
        page.press('#save-draft', 'Enter')
    assert result.value.suggested_filename == 'private-worksheets.lamp-state'
    saved = result.value.path().read_bytes()
    assert not any(text in saved for text in [b'Never in a backup', b'Earlier work sample', b'Old plan'])
    expect(page.locator('#secret')).to_have_value('')
    expect(page.locator('#repeat')).to_have_value('')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.once('dialog', lambda dialog: dialog.accept())
    page.select_option('#region', 'tas')
    page.fill('#alias', 'Second learner')
    page.fill('#note2', 'New plan')
    expect(page.locator('#origin')).to_contain_text('Tasmania')

    def select(data, password=secret):
        page.fill('#secret', password)
        page.set_input_files('#draft-file', dict(name='move.lamp-state',
                              mimeType='application/octet-stream', buffer=data))

    damaged = saved[:-1] + bytes([saved[-1] ^ 1])
    for data, password in [(saved, 'a different private phrase'), (damaged, secret), (b'X' * 131073, secret)]:
        select(data, password)
        page.press('#open-draft', 'Enter')
        expect(page.locator('#draft-status')).to_contain_text('Could not open')
        expect(page.locator('#secret')).to_have_value('')
        expect(page.locator('#draft-file')).to_have_value('')
        expect(page.locator('#note2')).to_have_value('New plan')
    prompts = []

    def decide(dialog, accept):
        prompts.append(dialog.message)
        dialog.accept() if accept else dialog.dismiss()

    for accept in (False, True):
        select(saved)
        page.once('dialog', lambda dialog: decide(dialog, accept))
        page.press('#open-draft', 'Enter')
        expect(page.locator('#draft-status')).to_contain_text('Opened' if accept else 'Cancelled')
        assert all(word in prompts[-1] for word in ['Tasmania', 'Queensland', 'edition 1'])
        if not accept:
            expect(page.locator('#alias')).to_have_value('Second learner')
            expect(page.locator('#region')).to_have_value('tas')
    expect(page.locator('#region')).to_have_value('qld')
    expect(page.locator('#origin')).to_contain_text('Queensland')
    expect(page.locator('#progress')).to_be_checked()
    expect(page.locator('#note2')).to_have_value('Earlier work sample')
    for field in ('#alias', '#date', '#todo', '#draft-file', '#secret'):
        expect(page.locator(field)).to_have_value('')
    expect(page.locator('#print')).to_be_disabled()
    expect(page.locator('#preview article')).to_have_count(0)
    page.check('#plan')
    expect(page.locator('#note0')).to_have_value('Old plan · concise writing')
    page.press('#all', 'Enter')
    page.check('#ack')
    print_check(page, engine, ['QUEENSLAND', 'Old plan'], ['New plan', 'Second learner', 'Earlier work sample'])
    select(saved)
    page.evaluate("""async () => {
      const read = document.getElementById('open-draft').onclick();
      window.dispatchEvent(new Event('pagehide'));
      await read;
    }""")
    expect(page.locator('#draft-file')).to_have_value('')
    expect(page.locator('#note0')).to_have_value('')
    expect(page.locator('#print')).to_be_disabled()


def check(page, path, engine):
    errors = []
    page.on("request", lambda request: errors.append(request.url) if not request.url.startswith("file:") else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    page.goto(path.as_uri() + "#act")
    expect(page.locator("#region")).to_have_value("act")
    expect(page.locator("#region option")).to_have_count(7)
    page.select_option("#region", "nsw")
    keys = list(LOCATIONS)
    for i, key in enumerate(keys):
        check_region(page, engine, key, keys[(i+1) % len(keys)])
    page.fill("#note0", '<img onerror="window.hacked=true" src="https://example.invalid">')
    page.press("#all", "Enter")
    expect(page.locator("#preview")).to_contain_text("<img")
    expect(page.locator("#preview img")).to_have_count(0)
    print_check(page, engine, ["confirm the privacy check"], ["example.invalid"])
    page.check("#ack")
    page.fill("#alias", "Keep this private")
    expect(page.locator("#ack")).not_to_be_checked()
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.press("#clear", "Enter")
    expect(page.locator("#preview")).to_contain_text("<img")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#clear", "Enter")
    expect(page.locator("#alias")).to_have_value("")
    expect(page.locator("#note0")).to_have_value("")
    expect(page.locator("#preview article")).to_have_count(0)
    saved_move(page, engine)
    assert page.evaluate("!window.hacked && !localStorage.length && !sessionStorage.length")
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        copy = Path(directory) / SOURCE.name
        shutil.copyfile(SOURCE, copy)
        engine = os.getenv("LAMP_BROWSER", "chromium")
        browser = pw[engine].launch()
        check(browser.new_page(offline=True, viewport={"width": 320, "height": 760}), copy, engine)
        browser.close()
    print("Seven offline jurisdictions, separate drafts, selected answers, blank sheets and reset passed")
