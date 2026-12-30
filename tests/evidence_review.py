"""Use only invented evidence, a disposable file and an offline browser."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "docs/evidence-review.html"


def backup_focus(browser):
    # Check the exact offline page a parent gets when extracting the kit.
    with ZipFile(SOURCE.parents[1] / "materials/pilot/australia.zip") as kit:
        content = kit.read("docs/evidence-review.html")
    assert content == SOURCE.read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / SOURCE.name
        copy.write_bytes(content)
        for width, height, zoom in [(320, 740, 1), (740, 320, 1), (1280, 780, 2), (1280, 780, 4), (320, 195, 1)]:
            page = browser.new_page(offline=True, viewport={"width": width, "height": height})
            page.goto(copy.as_uri())
            page.evaluate("zoom => document.documentElement.style.zoom = zoom", zoom)
            page.press("#example", "Enter")
            page.press("#backup summary", "Enter")
            page.press("#protect", "Enter")
            expect(page.locator("#status")).to_contain_text("14 characters")
            for selector in ("#secret", "#backup summary", "#clear", "#example", "#new", "#nickname", "#who"):
                field = page.locator(selector)
                expect(field).to_be_focused()
                # A control can be in the viewport yet completely behind the message.
                assert field.evaluate("""el => {
                    const rect = el.getBoundingClientRect();
                    const banner = document.querySelector('#status').getBoundingClientRect();
                    return banner.top >= 0 && rect.top > banner.bottom && rect.bottom <= innerHeight &&
                        el.contains(document.elementFromPoint(rect.x + rect.width/2, rect.y + rect.height/2));
                }"""), (selector, width, height, zoom)
                page.keyboard.press("Shift+Tab")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if height == 195:
                expect(page.locator("#status")).to_be_focused()
            page.fill("#secret", "fictional example only")
            expect(page.locator("#secret")).not_to_have_attribute("aria-invalid", "true")
            page.press("#protect", "Enter")
            repeat = page.locator("#repeatSecret")
            expect(repeat).to_be_focused()
            expect(repeat).to_have_attribute("aria-invalid", "true")
            expect(repeat).to_have_accessible_name("Repeat for a new backup. Both passphrases must match. Repeat the first passphrase.")
            expect(page.locator("#secret")).to_have_accessible_name("Passphrase · 14 or more characters")
            # Check the next paint too. Native focus scrolling can run after focusin.
            assert repeat.evaluate("""el => new Promise(resolve => requestAnimationFrame(() => {
                const box = el.getBoundingClientRect();
                const message = document.querySelector('#status').getBoundingClientRect();
                resolve(box.top > message.bottom && box.bottom <= innerHeight &&
                        el.contains(document.elementFromPoint(box.x + box.width/2, box.y + box.height/2)));
            }))"""), (width, height, zoom)
            repeat.fill("different example")
            expect(repeat).to_have_accessible_name("Repeat for a new backup")
            page.press("#protect", "Enter")
            page.press("#backup summary", "Enter")
            expect(repeat).not_to_have_attribute("aria-invalid", "true")
            expect(repeat).to_have_value("")
            expect(page.locator("#status")).to_be_empty()
            page.press("#backup summary", "Enter")
            page.fill("#secret", "corrected example only")
            repeat.fill("corrected example only")
            expect(page.locator("#status")).to_be_empty()
            # The working-file control disappears when a copy opens.
            record = download(page)
            page.focus("#load")
            upload(page, record)
            expect(page.locator("#status")).to_contain_text("Opened as a separate learner")
            expect(page.locator("#status")).to_be_focused()
            page.keyboard.press("Tab")
            expect(page.locator("#who")).to_be_focused()
            assert page.locator("#who").evaluate("""el => {
                const box = el.getBoundingClientRect();
                return box.top > document.querySelector('#status').getBoundingClientRect().bottom &&
                       box.bottom <= innerHeight;
            }"""), (width, height, zoom)
            page.close()


def print_copy(page, engine, include, exclude):
    page.emulate_media(media="print")
    visible = page.locator("body").inner_text()
    assert all(value in visible for value in include), visible
    assert all(value not in visible for value in exclude), visible
    if engine == "chromium":
        content = page.pdf(prefer_css_page_size=True, print_background=False, tagged=True)
        assert re.search(rb"/MediaBox\s*\[\s*0\s+0\s+59[45](?:\.\d+)?\s+84[12](?:\.\d+)?\s*\]", content)
        assert len(re.findall(rb"/Type\s*/Page\b", content)) == 1
        if shutil.which("pdftotext"):
            text = subprocess.check_output(["pdftotext", "-", "-"], input=content).decode()
            text = " ".join(text.split())
            assert all(value in text for value in include), text
            assert all(value not in text for value in exclude), text
    else:
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    page.emulate_media(media="screen")
    expect(page.locator("#print")).to_be_disabled()


def upload(page, record):
    page.set_input_files("#load", {"name": "record.json", "mimeType": "application/json",
                                  "buffer": json.dumps(record).encode()})


def download(page):
    if not page.locator("#files").evaluate("(el) => el.open"):
        page.press("#files summary", "Enter")
    with page.expect_download() as event:
        page.press("#save", "Enter")
    return json.loads(event.value.path().read_text())


def copy_reminders(browser, path):
    """A download request never clears a change, even if the browser silently cancels."""
    page = browser.new_page(offline=True, viewport={"width": 320, "height": 740})
    page.goto(path.as_uri())
    page.set_default_timeout(5000)
    guarded = "() => !dispatchEvent(new Event('beforeunload', {cancelable:true}))"
    assert not page.evaluate(guarded)
    page.fill("#observation", "One private observation")
    page.press("#observation", "Tab")
    expect(page.locator("#copyAdvice")).to_contain_text("unfinished")
    assert page.evaluate(guarded)
    page.once("dialog", lambda d: d.dismiss())
    with page.expect_event("dialog") as warning:
        page.evaluate("setTimeout(() => location.reload(), 0)")
    assert warning.value.type == "beforeunload"
    expect(page.locator("#observation")).to_have_value("One private observation")
    page.fill("#date", "2028-04-21")
    page.press("#draft", "Enter")
    expect(page.locator("#copyAdvice")).to_contain_text("this tab only")
    page.press("#privateCopy", "Enter")
    expect(page.locator("#secret")).to_be_focused()
    phrase = "fictional private reminder"

    def request_backup():
        page.fill("#secret", phrase)
        page.fill("#repeatSecret", phrase)
        page.press("#protect", "Enter")

    page.evaluate("() => { window.originalDownload = downloadFile; downloadFile = () => {throw Error()}; }")
    request_backup()
    expect(page.locator("#status")).to_contain_text("Could not start")
    expect(page.locator("#checkedCopy")).to_be_hidden()
    assert page.evaluate(guarded)
    page.evaluate("() => { downloadFile = () => {}; }")
    request_backup()
    expect(page.locator("#status")).to_contain_text("Download requested")
    assert page.evaluate(guarded)
    page.evaluate("() => { downloadFile = window.originalDownload; }")
    with page.expect_download() as event:
        request_backup()
    assert page.evaluate(guarded)
    restored = browser.new_page(offline=True)
    restored.goto(path.as_uri())
    restored.press("#backup summary", "Enter")
    restored.set_input_files("#protectedFile", event.value.path())
    restored.fill("#secret", phrase)
    restored.press("#recover", "Enter")
    expect(restored.locator("#cards")).to_contain_text("One private observation")
    assert not restored.evaluate(guarded)
    restored.close()
    page.press("#checkedCopy", "Enter")
    expect(page.locator("#who")).to_be_focused()
    assert not page.evaluate(guarded)

    # Only the edited learner needs a new copy. Print settings alone are temporary.
    page.fill("#from", "2027-01-01")
    assert not page.evaluate(guarded)
    page.press("#new", "Enter")
    page.fill("#nickname", "Fictional sibling")
    page.press("#nickname", "Tab")
    assert page.evaluate(guarded)
    page.select_option("#who", "0")
    expect(page.locator("#copyAdvice")).to_contain_text("other learners")
    expect(page.locator("#checkedCopy")).to_be_hidden()
    expect(page.locator("#who option").nth(1)).to_contain_text("check copy")
    page.get_by_text("Optional introduction for the review copy").press("Enter")
    page.fill("#context", "Changed introduction")
    download(page)
    page.fill("#note", "Unfinished edit")
    expect(page.locator("#checkedCopy")).to_be_hidden()
    page.once("dialog", lambda d: d.dismiss())
    with page.expect_event("dialog") as prompt:
        page.press("#clear", "Enter")
    assert "unfinished sample" in prompt.value.message and "2 learners have unchecked changes" in prompt.value.message
    expect(page.locator("#note")).to_have_value("Unfinished edit")
    page.once("dialog", lambda d: d.accept())
    page.press("#cancel", "Enter")
    page.press("#checkedCopy", "Enter")
    assert page.evaluate(guarded)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("dispatchEvent(new Event('pagehide'))")
    assert not page.evaluate(guarded)
    expect(page.locator("#who option")).to_have_count(1)
    expect(page.locator("#cards article")).to_have_count(0)
    expect(page.locator("#context")).to_have_value("")
    assert "Fictional sibling" not in page.content()

    # Sharing a sample changes the original's link and adds a private draft for a sibling.
    page.press("#example", "Enter")
    group = page.locator(".share-activity").first
    group.locator("summary").press("Enter")
    group.locator("input").check()
    page.once("dialog", lambda d: d.accept())
    group.locator("button").press("Enter")
    expect(page.locator("#who option")).to_have_text(["Learner 1 · check copy", "Example · Finch · check copy"])
    page.select_option("#who", "0")
    expect(page.locator("#privateCopy")).to_be_visible()
    sample = download(page)["samples"][0]
    assert sample["draft"] and not sample["reference"] and not sample["observation"]
    page.press("#checkedCopy", "Enter")
    page.select_option("#who", "1")
    expect(page.locator("#checkedCopy")).to_be_hidden()
    expect(page.locator("#privateCopy")).to_be_visible()
    assert page.evaluate(guarded)
    page.close()


def office_transfer(page, path, engine):
    """Keep the adult's selected observation apart from the original file and other learners."""
    page.goto(path.as_uri())
    page.set_default_timeout(5000)
    page.fill("#date", "2028-02-08")
    page.fill("#observation", "Earlier private draft")
    page.press("#draft", "Enter")
    record = dict(id="OfficeSample001", activityId="OfficeTask001", type="actual", title="Group notes",
                  goal="Private goal", plannedDate="2028-02-09", date="2028-02-10", areas=["English"],
                  resources="", activity="Revised one paragraph", observation="Individual observation",
                  source="Office file", checkedDate="")
    transfer = dict(schema="lamp-adult-evidence-v1", learnerId="PersonOffice01", learner="Fictional author")

    def choose(item, owner=transfer):
        data = json.dumps(dict(owner, records=[item]), separators=(",", ":")).encode()
        page.set_input_files("#adultFile", {"name": "office.json", "mimeType": "application/json", "buffer": data})

    page.press("#adult summary", "Enter")
    for unsafe in [dict(record, filename="private.docx"), dict(record, digest="extra"),
                   dict(record, checkedDate="2028-02-11")]:
        choose(unsafe)
        expect(page.locator("#adultMessage")).to_contain_text("original adult transfer")
    choose(record)
    page.select_option("#adultRecord", "0")
    expect(page.locator("#adultPreview")).to_contain_text("Fictional author")
    page.once("dialog", lambda d: d.accept())
    page.press("#adultUse", "Enter")
    expect(page.locator("#kind")).to_have_value("App extract")
    expect(page.locator("#origin")).to_have_text("Office file")
    expect(page.locator("#reference")).to_have_value("")
    page.press("#support summary", "Enter")
    page.fill("#reference", "Blue folder · revision 2")
    page.press("#add", "Enter")
    expect(page.locator("#adultUse")).to_be_disabled()
    expect(page.locator("#adultMessage")).to_contain_text("Already linked")
    expect(page.locator(".share-activity")).to_have_count(0)
    page.locator("#cards article > label:first-child input").check()
    page.check("#ack")
    print_copy(page, engine, ["Group notes", "Revised one paragraph", "10 February 2028"],
               ["Individual observation", "Earlier private draft", "Fictional author", "Private goal",
                "Office file", "OfficeTask001", "revision 2", "9 February"])
    saved = download(page)
    first, second = saved["samples"]
    assert first["draft"] and first["observation"] == "Earlier private draft"
    assert second["link"]["source"] == "Office file" and second["reference"] == "Blue folder · revision 2"
    upload(page, saved)
    expect(page.locator("#status")).to_contain_text("Opened as a separate learner")
    assert download(page)["samples"] == saved["samples"]
    page.press("#adult summary", "Enter")
    choose(record, dict(transfer, learnerId="OtherSibling01"))
    expect(page.locator("#adultMessage")).to_contain_text("different planner learner")
    expect(page.locator("#adultRecord option")).to_have_count(0)
    expect(page.locator("#adultUse")).to_be_disabled()
    # Removing the last linked sample must not resurrect a rejected Office transfer.
    page.once("dialog", lambda d: d.accept())
    page.locator("#cards article").last.get_by_role("button", name="Remove").click()
    expect(page.locator("#adultPick")).to_be_hidden()
    expect(page.locator("#adultPreview")).to_be_empty()
    expect(page.locator("#adultUse")).to_be_disabled()
    page.close()


def fresh_fields(page, path):
    page.goto(path.as_uri())
    page.press("#example", "Enter")
    record = download(page)

    before = page.locator("#note").element_handle()
    page.locator("#note").press_sequentially("Fictional reminder")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#clear", "Enter")
    assert before.evaluate("field => !field.isConnected")
    expect(page.locator("#note")).to_have_value("")
    expect(page.locator("#nickname")).to_be_focused()

    intro = page.get_by_text("Optional introduction for the review copy")
    intro.press("Enter")
    before = page.locator("#context").element_handle()
    page.locator("#context").press_sequentially("First routine")
    page.press("#new", "Enter")
    assert before.evaluate("field => !field.isConnected")
    expect(page.locator("#context")).to_have_value("")
    page.fill("#nickname", "Ari")
    intro.press("Enter")
    page.fill("#context", "Second routine")
    saved = download(page)
    assert saved["label"] == "Ari" and saved["context"] == "Second routine"

    before = page.locator("#title").element_handle()
    page.locator("#title").press_sequentially("Unfinished activity")
    page.once("dialog", lambda dialog: dialog.accept())
    upload(page, record)
    expect(page.locator("#status")).to_contain_text("Opened as a separate learner")
    assert before.evaluate("field => !field.isConnected")
    expect(page.locator("#title")).to_have_value("")
    expect(page.locator("#context")).to_have_value(record["context"])
    expect(page.locator("#print")).to_be_disabled()
    assert download(page)["samples"] == record["samples"]
    page.close()


def check_copies(page, record):
    # Strict shape checks must fail without registering a learner or replacing the current one.
    sample = record["samples"][0]
    row = sample["criteria"][0]
    invalid_rows = [
        None, [dict(row, judgement="100")], [dict(row, criterion=" ")],
        [dict(row, feedback="a" * 301)], [dict(row, private=True)],
        [row, dict(row, criterion=row["criterion"].upper())],
        [dict(row, criterion=str(i)) for i in range(9)],
    ]
    legacy = {k: v for k, v in sample.items() if k != "criteria"}
    invalid = [dict(record, samples=[dict(sample, criteria=rows)]) for rows in invalid_rows]
    invalid.extend([
        dict(record, samples=[legacy]), dict(record, schema="flask-lamp-evidence-1"),
        dict(record, samples=[dict(sample, includeCriteria=True)]),
    ])
    before = page.locator("#who option").count()
    for rejected in invalid:
        page.eval_on_selector("#status", "(el) => el.textContent = ''")
        upload(page, rejected)
        expect(page.locator("#status")).to_contain_text("No records changed")
        expect(page.locator("#who option")).to_have_count(before)
    assert download(page) == record
    upload(page, dict(record, label="Older file", schema="flask-lamp-evidence-1", samples=[legacy]))
    expect(page.locator("#who option")).to_have_count(before + 1)
    assert download(page) == dict(record, label="Older file", samples=[dict(legacy, criteria=[])])
    record = dict(record, label="Reopened")
    upload(page, record)
    expect(page.locator("#who option")).to_have_count(before + 2)
    expect(page.locator("#preview article")).to_have_count(0)
    assert download(page) == record


def picture_limits(page, secret):
    # Exercise the format boundary without changing the selected learner or print choices.
    assert page.evaluate("""async secret => {
      const saved = child.samples;
      try {
        const sample = saved.find(s => s.picture);
        child.samples = Array.from({length:12}, () => ({...sample}));
        const file = await protect(secret, packRecords(true));
        const copy = await recover(secret, file, operation);
        if (copy.samples.length !== 12 || copy.samples.some(s => !s.picture || s.caption !== sample.caption))
          return false;
        child.samples.push({...sample});
        try { packRecords(true); return false; } catch {}
        const plain = JSON.parse(new TextDecoder().decode(packRecords(false)));
        if (plain.records.samples.length !== 13 || plain.pictures.length) return false;
        let read = false;
        const oversized = {size:16*1024*1024+1, arrayBuffer() {read = true;}};
        try { await recover(secret, oversized, operation); return false; } catch { return !read; }
      } finally {
        child.samples = saved;
      }
    }""", secret)


def protected_copies(page, engine, record):
    secret = "fictional blue paper lantern"
    page.press("#backup summary", "Enter")
    expect(page.locator("#backupControls")).to_be_enabled()
    expect(page.locator("#backupScope")).to_contain_text("1 picture attached")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.fill("#secret", secret)
    page.fill("#repeatSecret", "another fictional phrase")
    page.press("#protect", "Enter")
    expect(page.locator("#status")).to_contain_text("must match")

    def save(pictures):
        page.fill("#secret", secret)
        page.fill("#repeatSecret", secret)
        page.set_checked("#withPictures", pictures)
        with page.expect_download() as event:
            page.press("#protect", "Enter")
        expect(page.locator("#secret")).to_have_value("")
        expect(page.locator("#repeatSecret")).to_have_value("")
        assert event.value.suggested_filename == "private-learning-backup.lamp"
        data = event.value.path().read_bytes()
        assert data.startswith(b"FLAMP-EVIDENCE-1\n")
        assert all(text not in data for text in [b"Finch", b"Hidden drawer", b"Private alias",
                                                 b"Illustration", b"data:image", secret.encode()])
        return data

    def restore(data, phrase=secret):
        page.set_input_files("#protectedFile", {"name": "private.lamp", "buffer": data,
                                               "mimeType": "application/octet-stream"})
        page.fill("#secret", phrase)
        page.press("#recover", "Enter")
        expect(page.locator("#secret")).to_have_value("")
        expect(page.locator("#protectedFile")).to_have_value("")

    picture_limits(page, secret)
    text = save(False)
    expect(page.locator("#status")).to_contain_text("Pictures are missing")
    expect(page.locator("#checkedCopy")).to_be_hidden()
    photo = save(True)
    expect(page.locator("#checkedCopy")).to_be_visible()
    assert len(photo) > len(text) and text != save(False)
    page.fill("#secret", secret)
    page.press("#backup summary", "Enter")
    expect(page.locator("#secret")).to_have_value("")
    page.press("#backup summary", "Enter")
    count = page.locator("#who option").count()
    for data, phrase in [(photo, "wrong fictional phrase"), (photo[:-1], secret),
                         (photo[:-1] + bytes([photo[-1] ^ 1]), secret), (b"{}", secret)]:
        restore(data, phrase)
        expect(page.locator("#status")).to_contain_text("No records changed")
        expect(page.locator("#status")).to_be_focused()
        expect(page.locator("#who option")).to_have_count(count)
        expect(page.locator("#cards img")).to_have_count(1)
    # Leave the original open while restoring. No sibling, print settings or old approval may follow.
    page.check("#ack")
    # A live region can announce a false cancellation even when its final text is correct.
    page.evaluate("""() => {
        window.messages = [];
        window.watch = new MutationObserver(records => {
            for (const record of records)
                for (const node of record.addedNodes) messages.push(node.textContent);
        });
        watch.observe(document.querySelector('#status'), {childList:true});
    }""")
    restore(text)
    expect(page.locator("#status")).to_contain_text("No print choices were restored")
    messages = page.evaluate("() => { watch.disconnect(); return messages; }")
    assert any("Backup opened as a separate learner" in s for s in messages), messages
    assert not any("cancelled" in s for s in messages), messages
    expect(page.locator("#status")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#who")).to_be_focused()
    expect(page.locator("#who")).to_have_value(str(count))
    expect(page.locator("#cards img")).to_have_count(0)
    expect(page.locator("#preview article")).to_have_count(0)
    expect(page.locator("#print")).to_be_disabled()
    expect(page.locator("#who option")).to_have_count(count + 1)
    assert download(page)["samples"] == record["samples"]
    page.press("#backup summary", "Enter")
    restore(photo)
    expect(page.locator("#status")).to_contain_text("Backup opened")
    expect(page.locator("#status")).to_be_focused()
    expect(page.locator("#who option")).to_have_count(count + 2)
    expect(page.locator("#cards img")).to_have_attribute("alt", "Illustration for a sample")
    expect(page.locator("#cards")).not_to_contain_text("Paper bridge")
    assert download(page)["samples"] == record["samples"]
    page.locator("#cards article > label:first-child input").check()
    expect(page.locator("#preview img")).to_have_count(0)
    page.check("#cards .photo input")
    page.check("#ack")
    print_copy(page, engine, ["Illustration for a sample"], [secret, "Hidden drawer", "Finch", "Private alias"])
    page.press("#cards button:first-child", "Enter")
    page.fill("#caption", "Fictional\tcaption")
    page.press("#add", "Enter")
    page.press("#backup summary", "Enter")
    with_tab = save(True)
    restore(with_tab)
    expect(page.locator("#status")).to_contain_text("Backup opened")
    expect(page.locator("#cards img")).to_have_attribute("alt", "Fictional\tcaption")
    page.press("#cards button:first-child", "Enter")
    page.press("#detach", "Enter")
    page.press("#add", "Enter")
    expect(page.locator("#cards img")).to_have_count(0)
    page.press("#backup summary", "Enter")
    removed = save(True)
    restore(removed)
    expect(page.locator("#status")).to_contain_text("Backup opened")
    expect(page.locator("#cards img")).to_have_count(0)
    # Simulate late completion of a restore after switching to a sibling.
    page.press("#backup summary", "Enter")
    page.evaluate("""() => {
      const read = File.prototype.arrayBuffer;
      File.prototype.arrayBuffer = function () {
        return new Promise(resolve => { window.resumeRead = () => resolve(read.call(this)); });
      };
      const start = backupAction;
      backupAction = (...args) => window.job = start(...args);
      window.restoreReader = () => {File.prototype.arrayBuffer = read; backupAction = start};
    }""")
    restore(photo)
    page.select_option("#who", "1")
    page.evaluate("resumeRead(); restoreReader(); window.job")
    expect(page.locator("#who option")).to_have_count(count + 4)
    expect(page.locator("#cards img")).to_have_count(0)
    expect(page.locator("#cards")).not_to_contain_text("Rain gauge")
    # A draft created during an async open must survive and cancel the open.
    page.press("#backup summary", "Enter")
    page.evaluate("""() => {
      const read = recover;
      recover = async (...args) => {
        await new Promise(resolve => { window.finishOpen = resolve });
        return read(...args);
      };
      window.restoreFunction = () => { recover = read };
      const start = backupAction;
      backupAction = (...args) => window.job = start(...args);
    }""")
    restore(photo)
    page.press("#rubric > summary", "Enter")
    page.press("#criterionAdd", "Enter")
    page.evaluate("finishOpen(); window.job")
    expect(page.locator("#criteria fieldset")).to_have_count(1)
    expect(page.locator("#status")).to_contain_text("Backup cancelled")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#cancel", "Enter")
    restore(photo)
    page.press("#backup summary", "Enter")
    page.evaluate("finishOpen(); window.job")
    expect(page.locator("#status")).to_contain_text("Backup cancelled")
    page.evaluate("restoreFunction()")
    expect(page.locator("#who option")).to_have_count(count + 4)

    # Remove a sample before the delayed writer can finish. No stale download.
    page.select_option("#who", str(count + 3))
    page.press("#backup summary", "Enter")
    page.fill("#secret", secret)
    page.fill("#repeatSecret", secret)
    page.evaluate("""() => {
      const write = protect, download = downloadFile;
      protect = () => new Promise(resolve => { window.finishSave = resolve });
      downloadFile = () => { window.downloaded = true };
      window.restoreFunctions = () => { protect = write; downloadFile = download; };
    }""")
    page.press("#protect", "Enter")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name=re.compile("^Remove · ")).press("Enter")
    page.evaluate("finishSave(); window.job")
    assert page.evaluate("!window.downloaded")
    page.evaluate("restoreFunctions()")
    expect(page.locator("#cards article")).to_have_count(0)
    page.select_option("#who", str(count - 1))
    expect(page.locator("#cards img")).to_have_count(1)
    page.locator("#cards article > label:first-child input").check()


def check(page, path, engine):
    errors = []
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith(("file:", "blob:", "data:")) else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(path.as_uri())
    page.set_default_timeout(5000)
    expect(page.locator("#areas input")).to_have_count(8)
    expect(page.locator("#print")).to_be_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.press("#example", "Enter")
    expect(page.locator("#cards article")).to_have_count(2)
    choices = page.locator("#cards article > label:first-child input")
    choices.nth(1).check()
    choices.nth(0).check()
    expect(page.locator("#preview h3")).to_have_text(["Paper bridge · first trial", "Paper bridge · repeat"])
    page.fill("#from", "2028-03-06")
    page.fill("#through", "2028-03-09")
    expect(page.locator("#preview article")).to_have_count(2)
    page.fill("#from", "2028-03-09")
    expect(page.locator("#preview article")).to_have_count(1)
    expect(page.locator("#preview")).to_contain_text("From 9 March 2028")
    page.fill("#through", "2028-03-08")
    expect(page.locator("#rangeError")).to_be_visible()
    expect(page.locator("#ack")).to_be_disabled()
    page.fill("#through", "2028-03-09")
    expect(choices.first).not_to_be_checked()
    choices.first.check()
    expect(page.locator("#preview")).not_to_contain_text("10 cm")
    page.check("#cards .observation-choice input")
    page.check("#intro")
    print_copy(page, engine, ["confirm the privacy check"], ["Paper bridge", "Finch", "Envelope 3"])
    page.check("#ack")
    print_copy(page, engine, ["Paper bridge", "9 March 2028", "twice a week", "10 cm"],
               ["Finch", "first trial", "Fictional reminder", "Envelope 3", "Try a different span", "Private note"])

    page.press("#new", "Enter")
    expect(page.locator("#intro")).not_to_be_checked()
    expect(page.locator("#from")).to_have_value("")
    expect(page.locator("#through")).to_have_value("")
    expect(page.locator("#cards article")).to_have_count(0)
    page.fill("#nickname", "Private alias")
    page.press("#nickname", "Tab")
    page.fill("#date", "2028-04-21")
    page.fill("#title", "Rain gauge")
    page.fill("#activity", "Compare readings after rain.")
    page.fill("#resources", "Two trials using a jar")
    page.fill("#observation", "Read 18 mm without prompting.")
    page.press("#add", "Enter")
    expect(page.locator("#error")).to_contain_text("learning area")
    page.get_by_label("Sciences", exact=True).check()
    page.press("#support > summary", "Enter")
    page.fill("#reference", "Folder seven")
    page.set_input_files("#photo", {"name": "active.png", "mimeType": "image/png",
                                    "buffer": b'<svg onload="window.unwanted=true"></svg>'})
    expect(page.locator("#error")).to_contain_text("valid JPEG or PNG")
    expect(page.locator("#imagebox")).to_be_hidden()
    # Use an existing decorative graphic as a fictional local picture.
    png = page.locator("header .kicker").screenshot()
    page.set_input_files("#photo", {"name": "never-share-name.png", "mimeType": "image/png", "buffer": png})
    expect(page.locator("#imagebox")).to_be_visible()
    assert page.locator("#thumb").get_attribute("src").startswith("data:image/jpeg;")
    # Insert a synthetic EXIF ImageDescription into the browser's own JPEG.
    jpeg = base64.b64decode(page.locator("#thumb").get_attribute("src").split(",", 1)[1])
    exif = (b"Exif\0\0II*\x00\x08\x00\x00\x00\x01\x00\x0e\x01\x02\x00\x10\x00\x00\x00"
            b"\x1a\x00\x00\x00\x00\x00\x00\x00fictional-place\x00")
    tagged = jpeg[:2] + b"\xff\xe1" + (len(exif) + 2).to_bytes(2, "big") + exif + jpeg[2:]
    page.press("#detach", "Enter")
    expect(page.locator("#imagebox")).to_be_hidden()
    page.set_input_files("#photo", {"name": "fictional.jpg", "mimeType": "image/jpeg", "buffer": tagged})
    expect(page.locator("#imagebox")).to_be_visible()
    resized = base64.b64decode(page.locator("#thumb").get_attribute("src").split(",", 1)[1])
    assert b"fictional-place" not in resized and resized.startswith(b"\xff\xd8")
    # Rejecting a replacement must keep the existing picture and its description together.
    page.fill("#caption", "Original description")
    original = page.locator("#thumb").get_attribute("src")
    page.set_input_files("#photo", {"name": "broken.png", "mimeType": "image/png",
                                    "buffer": b"invalid"})
    expect(page.locator("#error")).to_contain_text("valid JPEG or PNG")
    expect(page.locator("#imagebox")).to_be_visible()
    assert page.locator("#thumb").get_attribute("src") == original
    expect(page.locator("#caption")).to_have_value("Original description")
    # A successful replacement needs a fresh description, even for a similar file.
    page.set_input_files("#photo", {"name": "new.png", "mimeType": "image/png", "buffer": png})
    expect(page.locator("#caption")).to_have_value("")
    expect(page.locator("#caption")).to_be_focused()
    page.fill("#caption", "Illustration for a sample")
    page.press("#rubric > summary", "Enter")
    page.select_option("#judgement", index=2)
    names = page.locator("#criteria input")
    ratings = page.locator("#criteria select")
    feedback = page.locator("#criteria textarea")
    page.press("#criterionAdd", "Enter")
    names.first.fill("Read the scale")
    ratings.first.select_option(index=1)
    feedback.first.fill("Start at the bottom mark.")
    page.press("#criterionAdd", "Enter")
    names.last.fill("Read the scale")
    page.press("#add", "Enter")
    expect(page.locator("#error")).to_contain_text("different description")
    names.last.fill("Use the same interval")
    for _ in range(6):
        page.press("#criterionAdd", "Enter")
    expect(page.locator("#criterionAdd")).to_be_disabled()
    for _ in range(6):
        page.locator("#criteria button").last.press("Enter")
    expect(page.locator("#criterionAdd")).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.fill("#next", "Repeat in winter")
    page.fill("#note", "Hidden drawer")
    page.press("#add", "Enter")
    choices.first.check()
    expect(page.locator("#preview img")).to_have_count(0)
    expect(page.locator("#preview")).not_to_contain_text("18 mm")
    page.check("#cards .observation-choice input")
    page.check("#ack")
    print_copy(page, engine, ["Rain gauge", "18 mm"], ["Hidden drawer", "Folder seven", "Finch",
               "Private alias", "Repeat in winter", "Independent", "Illustration", "never-share-name"])
    page.check("#ack")
    page.check("#refs")
    expect(page.locator("#print")).to_be_disabled()
    page.check("#steps")
    page.check("#levels")
    private = ["Read the scale", "With guidance", "Start at the bottom mark.", "Use the same interval"]
    page.check("#ack")
    print_copy(page, engine, ["Rain gauge", "Independent"], private)
    include = page.locator("#cards .rubric-choice input")
    page.check("#ack")
    include.check()
    expect(page.locator("#print")).to_be_disabled()
    page.uncheck("#levels")
    page.check("#ack")
    print_copy(page, engine, private, ["Independent", "Hidden drawer"])
    choices.first.uncheck()
    choices.first.check()
    expect(include).not_to_be_checked()
    include.check()
    page.fill("#from", "2028-04-22")
    page.press("#allDates", "Enter")
    expect(choices.first).not_to_be_checked()
    choices.first.check()
    expect(include).not_to_be_checked()
    page.check("#levels")
    page.check("#cards .photo input")
    expect(page.locator("#preview img")).to_have_attribute("alt", "Illustration for a sample")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.check("#ack")
    print_copy(page, engine, ["21 April 2028", "Illustration for a sample", "Folder seven", "Independent",
               "Repeat in winter"], ["Hidden drawer", "Paper bridge", "Private alias", "never-share-name"])

    page.press("#files summary", "Enter")
    with page.expect_download() as event:
        page.press("#save", "Enter")
    data = event.value.path().read_text()
    record = json.loads(data)
    assert record["label"] == "Private alias" and len(record["samples"]) == 1
    assert "Hidden drawer" in data and "Finch" not in data
    assert not any(word in data for word in ("caption", "picked", "picture", "data:image", "never-share-name"))
    assert record["schema"] == "flask-lamp-evidence-2" and "includeCriteria" not in data
    assert record["samples"][0]["criteria"][0]["feedback"] == private[2]
    protected_copies(page, engine, record)
    include.check()
    page.check("#ack")
    page.select_option("#who", "1")
    expect(page.locator("#ack")).not_to_be_checked()
    expect(page.locator("#cards article")).to_have_count(2)
    expect(page.locator("#preview")).not_to_contain_text("Rain gauge")
    expect(page.locator("#refs")).not_to_be_checked()
    page.press("#files summary", "Enter")
    upload(page, dict(record, samples=[{"date": "bad", "picture": "https://example.invalid/sample"}]))
    expect(page.locator("#status")).to_contain_text("No records changed")
    expect(page.locator("#status")).to_be_focused()
    expect(page.locator("#cards article")).to_have_count(2)
    record["samples"][0]["title"] = '<img src="https://example.invalid" onerror="window.unwanted=true">'
    upload(page, record)
    expect(page.locator("#status")).to_contain_text("Opened as a separate learner")
    expect(page.locator("#cards article")).to_have_count(1)
    expect(page.locator("#cards img")).to_have_count(0)
    expect(page.locator("#cards")).to_contain_text("<img")
    choices.first.check()
    expect(page.locator("#preview img")).to_have_count(0)
    assert page.evaluate("!window.unwanted")
    page.press("#cards button:first-child", "Enter")
    expect(page.locator("#note")).to_have_value("Hidden drawer")
    expect(names.first).to_have_value(private[0])
    expect(feedback.first).to_have_value(private[2])
    names.last.fill("Use equal intervals")
    page.fill("#title", "Corrected title")
    page.press("#add", "Enter")
    expect(page.locator("#cards")).to_contain_text("Corrected title")
    expect(choices.first).not_to_be_checked()
    choices.first.check()
    expect(include).not_to_be_checked()
    include.check()
    page.locator("#cards button", has_text="Another attempt").press("Enter")
    expect(page.locator("#preview article")).to_have_count(0)
    expect(page.locator("#title")).to_have_value("Corrected title")
    expect(page.get_by_label("Sciences", exact=True)).to_be_checked()
    for key in ["date", "activity", "observation", "note", "reference", "judgement", "next"]:
        expect(page.locator("#" + key)).to_have_value("")
    for i, name in enumerate(["Read the scale", "Use equal intervals"]):
        expect(names.nth(i)).to_have_value(name)
        expect(feedback.nth(i)).to_have_value("")
        expect(ratings.nth(i)).to_have_value("")
    page.fill("#date", "2028-04-28")
    page.fill("#activity", "Compare two jars")
    page.fill("#observation", "Checked units.")
    page.press("#add", "Enter")
    attempts = download(page)
    first, second = attempts["samples"]
    assert first["criteria"][0]["feedback"] == private[2]
    assert second["criteria"] == [dict(row, judgement="", feedback="") for row in first["criteria"]]
    check_copies(page, attempts)
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.press("#clear", "Enter")
    expect(page.locator("#cards article")).to_have_count(2)
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#clear", "Enter")
    expect(page.locator("#cards article")).to_have_count(0)
    expect(page.locator("#who option")).to_have_count(1)
    expect(page.locator("#print")).to_be_disabled()
    assert not page.locator("#thumb").get_attribute("src")
    assert "Corrected title" not in page.content() and "Hidden drawer" not in page.content()
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        copy = Path(directory) / SOURCE.name
        shutil.copyfile(SOURCE, copy)
        engine = os.getenv("LAMP_BROWSER", "chromium")
        browser = pw[engine].launch()
        copy_reminders(browser, copy)
        office_transfer(browser.new_page(offline=True), copy, engine)
        backup_focus(browser)
        fresh_fields(browser.new_page(offline=True, viewport={"width": 320, "height": 760}), copy)
        check(browser.new_page(offline=True, viewport={"width": 320, "height": 760}), copy, engine)
        browser.close()
    print("Offline evidence, rubrics, repeated attempts, private files, printing and reset passed")
