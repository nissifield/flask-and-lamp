"""Exercise a fictional provider pack in an isolated, private planner."""
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright, expect

from parent import ROOT, start
from plans import validate
from provider_library import preview

sample = ROOT / 'portal/sample-provider.json'
pack = json.loads(sample.read_text())
original = json.loads((ROOT / 'portal/sample-collection.json').read_text())
correction = json.loads((ROOT / 'portal/sample-collection-correction.json').read_text())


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

    saved = dict(plan, providers=original["units"])
    for invalid in (dict(original["units"][0], title="Edited without an increment"),
                    dict(original["units"][0], publisher="Another"),
                    dict(original["units"][0], publication=None)):
        rejected(lambda: preview(dict(text=json.dumps(invalid)), saved))
    other = deepcopy(correction)
    other["units"][1]["publication"]["changes"][0]["note"] = "Rewritten history"
    rejected(lambda: preview(dict(text=json.dumps(other)), saved))
    rejected(lambda: preview(dict(text=json.dumps(original)), dict(saved, providers=correction["units"])))
    rejected(lambda: preview(dict(text=json.dumps(original)), saved))


def collection_exercise(page, home):
    """Rehearse one correction, then prepare a single tutor question and record a paper reply."""
    paper = dict(ref="Bridge v1", date="2028-03-09", kind="Paper", status="Reviewed", score=72,
                 feedback="Flat 2, folded 3 at 10 cm", note="Private drawer", role="Parent", next="", followup="")
    goal = dict(task="Compare bridge trials", stage="Practising", target="2028-03-09", records=[
        paper, dict(paper, ref="Withheld", feedback="Separate experiment")])
    sibling = dict(goal, records=[dict(paper, feedback="Sibling experiment")])
    group = [dict(name=name, devices=[], lists=[], pauses=[], goals=goals)
             for name, goals in [("Sam", [goal]), ("Robin", [sibling])]]
    week = dict(start="2028-03-06", days=[0, 3], review=3, tasks=[
        dict(name="Sam", task="Compare two trials", material="bridge-evidence v1.0.0 / compare-loads",
             day=3, mode="Independent", minutes=20, optional=False, done=True)])
    baseline = validate(dict(people=group, lists=[], week=week))
    path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
    path.parent.mkdir(parents=True, mode=0o700)
    path.write_text(json.dumps(baseline))
    path.chmod(0o600)
    def current():
        return json.loads(path.read_text())

    server, link = start()
    try:
        page.goto(link)
        page.press('#provider-library > summary', 'Enter')
        review = page.locator('#provider-review')
        contents = page.locator('#provider-candidate')
        first = contents.locator('input[value="bridge-trials"]')
        second = contents.locator('input[value="bridge-evidence"]')
        saved = page.locator('#provider-saved')
        agree = page.locator('#provider-agree')
        accept = page.locator('#provider-accept')

        def inspect(collection):
            page.fill('#provider-text', json.dumps(collection))
            page.press('#provider-check', 'Enter')

        def install(units):
            agree.check()
            accept.press('Enter')
            expect(review).to_be_hidden()
            assert current() == dict(baseline, providers=units)

        inspect(original)
        expect(contents).to_contain_text("Edition code")
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        first.press('Space')
        agree.check()
        second.press('Space')
        expect(accept).to_be_disabled()
        page.click('#provider-clear')
        expect(review).to_be_hidden()
        assert current() == baseline
        inspect(original)
        first.check()
        install(original['units'][:1])
        inspect(original)
        expect(first).to_be_disabled()
        second.check()
        install(original['units'])
        inspect(original)
        expect(page.locator('#provider-status')).to_contain_text('already saved')
        expect(review).to_be_hidden()
        inspect(correction)
        expect(first).to_be_disabled()
        expect(contents).to_contain_text('Replaces v1.0.0 with v1.0.1')
        expect(contents).to_contain_text('Compare two trials · changed assessment')
        expect(contents).to_contain_text('Question 1 before · How many more pencils')
        expect(contents).to_contain_text('After · In trial two, how many more')
        expect(contents).not_to_contain_text('Design a repeat · changed')
        second.check()
        install(correction['units'])
        page.click('#provider-undo')
        expect(page.locator('#provider-status')).to_contain_text('restored')
        assert current() == dict(baseline, providers=original['units'])
        restricted = deepcopy(correction)
        restricted['units'][1]['publication']['print'] = False
        inspect(restricted)
        second.check()
        install(restricted['units'])
        unit = saved.locator(':scope > details').nth(1)
        unit.locator(':scope > summary').click()
        expect(unit).to_contain_text('Screen review only')
        expect(unit.get_by_text('Print learner sheet')).to_have_count(0)
        expect(unit.get_by_text('Save learner sheet')).to_have_count(0)
        page.emulate_media(media='print')
        expect(saved).to_be_hidden()
        page.emulate_media(media='screen')
        page.click('#provider-undo')
        expect(page.locator('#provider-status')).to_contain_text('restored')
        inspect(correction)
        second.check()
        install(correction['units'])
        unit.locator(':scope > summary').click()
        unit.get_by_text('Compare two trials', exact=True).click()
        page.evaluate("""window.print = () => {window.sheet = document.body.innerText.trim()}""")
        unit.get_by_text('Print learner sheet').first.click()
        text = page.evaluate('window.sheet')
        assert 'In trial two, how many more' in text and 'v1.0.1' in text
        for excluded in ('Sam', 'Robin', 'Tutor', 'Ask for one suggestion', 'Design a repeat', 'Private drawer'):
            assert excluded not in text
        unit.get_by_text('Ask a tutor about this lesson').first.click()
        question = 'How can we check a repeat trial?'
        unit.get_by_label('One question about this lesson').first.fill(question)
        choose = unit.get_by_text('Choose evidence for this question').first
        choose.press('Enter')
        expect(page.locator('#handover-questions')).to_have_value(question)
        expect(page.locator('#work-export')).to_be_disabled()
        expect(page.locator('#work-message')).to_be_focused()
        page.check('#work-row-0-0 input')
        expect(page.locator('#work-preview')).not_to_contain_text(paper['feedback'])
        page.check('#share-0-0-feedback')
        # Starting another request must never silently replace a prepared copy.
        unit.get_by_label('One question about this lesson').first.fill('Another question')
        page.once('dialog', lambda dialog: dialog.dismiss())
        choose.press('Enter')
        expect(page.locator('#handover-questions')).to_have_value(question)
        copy = page.inner_text('#work-preview')
        for expected in ('Tutor', question, 'bridge-evidence v1.0.1 / compare-loads', paper['feedback']):
            assert expected in copy
        for excluded in ('Sam', 'Robin', 'Private drawer', 'experiment', '72', 'Bridge v1', 'Another question'):
            assert excluded not in copy
        page.click('#work-print')
        assert page.evaluate('window.sheet') == copy
        with page.expect_download() as export:
            page.click('#work-export')
        assert export.value.path().read_text().strip() == copy
        assert current() == dict(baseline, providers=correction['units'])
        page.fill('#work-ref', 'Tutor paper reply')
        page.fill('#work-date', '2028-03-10')
        page.select_option('#work-kind', 'Reviewer comment')
        expect(page.locator('#work-score')).to_be_disabled()
        page.select_option('#work-status', 'Needs revision')
        page.fill('#work-feedback', 'Keep the gap the same.')
        page.fill('#work-next', 'Repeat three times')
        page.fill('#work-followup', '2028-03-13')
        # Saving this response will clear the tutor handover. A parent can
        # cancel first to review the copy without losing either draft.
        page.once('dialog', lambda dialog: dialog.dismiss())
        page.press('#work-save', 'Enter')
        expect(page.locator('#handover-questions')).to_have_value(question)
        expect(page.locator('#work-feedback')).to_have_value('Keep the gap the same.')
        assert current() == dict(baseline, providers=correction['units'])
        page.once('dialog', lambda dialog: dialog.accept())
        page.press('#work-save', 'Enter')
        expect(page.locator('#handover-questions')).to_have_value('')
        expect(page.locator('#work-list article')).to_have_count(3)
        records = current()['people'][0]['goals'][0]['records']
        assert records[:2] == goal['records'] and records[2]['score'] is None
        assert records[2]['next'] == 'Repeat three times' and records[2]['feedback'] == 'Keep the gap the same.'
        assert question not in path.read_text()
        page.click('#logout')
        expect(page.locator('#locked')).to_be_visible()
        assert 'bridge-evidence' not in page.content() and question not in page.content()
    finally:
        server.terminate()
        server.wait()


def exercise(page):
    server, link = start()
    try:
        page.goto(link)
        page.fill('#person', 'Sibling')
        page.press('#person', 'Enter')
        expect(page.locator('#heading')).to_contain_text('Sibling')
        page.fill('#person', 'Private profile')
        page.press('#person', 'Enter')
        expect(page.locator('#heading')).to_contain_text('Private profile')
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

        # An unchanged library lesson can move between recipients, private edits cannot.
        title, ref = page.locator('#teach-name'), page.locator('#teach-material')
        page.select_option('#teach-who', 'Private profile')
        expect(title).to_have_value('Which bridge holds more?')
        page.select_option('#teach-support', 'Try alone')
        page.fill('#teach-alternative', 'Private support')
        page.select_option('#teach-who', 'Sibling')
        expect(ref).to_have_value('paper-bridges v1.0.0 / compare-two-shapes')
        expect(page.locator('#teach-support')).to_have_value('')
        expect(page.locator('#teach-alternative')).to_have_value('')
        ref.fill('Private notebook')
        page.select_option('#teach-who', '')
        expect(title).to_have_value('')
        expect(ref).to_have_value('')
        # Saving the week must leave the current lesson open for the next activity.
        expect(saved.locator(":scope > details")).to_have_js_property("open", True)
        plan_lesson = saved.get_by_text('Plan this lesson').first
        expect(plan_lesson).to_be_visible()
        plan_lesson.click()
        title.fill('A private change')
        page.select_option('#teach-who', 'Sibling')
        expect(title).to_have_value('')
        expect(ref).to_have_value('')
        plan_lesson.click()
        page.select_option('#teach-who', 'Private profile')
        assert page.evaluate('plan.week.tasks.length') == 0
        page.click('#teach-task button.primary')
        expect(page.locator('#teach-output')).to_contain_text('Which bridge holds more?')
        task, = page.evaluate('plan.week.tasks')
        assert task['name'] == 'Private profile' and task['material'] == 'paper-bridges v1.0.0 / compare-two-shapes'
        page.select_option('#teach-person', 'Sibling')
        expect(page.locator('#teach-output')).not_to_contain_text(task['task'])
        expect(saved.get_by_text('Remove pack')).to_be_visible()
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
        with tempfile.TemporaryDirectory() as other:
            os.environ['HOME'] = other
            collection_exercise(page, other)
        assert not errors, errors
        assert not external, external
        browser.close()
    print('Private provider library checks passed')
