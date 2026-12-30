"""Follow the offline family guide with a clean planner and two fictional documents."""
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from parent import ROOT, start


def guide(browser, folder, engine):
    # No other project files, server or network should be necessary to read this page.
    copy = folder / "office-start.html"
    shutil.copyfile(ROOT / "docs" / copy.name, copy)
    page = browser.new_page(offline=True, java_script_enabled=False)
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    page.goto(copy.as_uri())
    expect(page.locator("h1")).to_have_text("Try Office files offline")
    expect(page.locator("script, form, input, iframe, img, object, link, meta[http-equiv=refresh]")).to_have_count(0)
    expect(page.locator("code")).to_have_text("python3 -B parent/dashboard.py")
    text = page.locator("main").inner_text()
    for phrase in ("separate Linux test account", "RC4 and earlier", "Never share the link",
                   "Record another attempt", "matches the saved version",
                   "Back up the plan and files separately", "return to setup without refreshing"):
        assert phrase in text, phrase
    for width, height, scale in [(1280, 780, 1), (1280, 780, 2), (1280, 780, 4),
                                 (640, 320, 1), (320, 640, 1)]:
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate("z => document.documentElement.style.zoom = z", scale)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, scale)
    links = page.locator("a")
    expect(links).to_have_count(3)
    page.keyboard.press("Tab")
    expect(links.first).to_be_focused()
    for index, fragment in enumerate(("#planner", "#record", "#return")):
        item = links.nth(index)
        expect(item).to_have_attribute("href", fragment)
        item.focus()
        expect(item).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator(fragment)).to_be_in_viewport()
    page.emulate_media(media="print")
    expect(page.locator("nav")).to_be_hidden()
    if engine == "chromium":
        for paper in ("A4", "Letter"):
            pdf = page.pdf(format=paper, tagged=True)
            assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1, paper
    # Firefox does not emit request events for a local file.
    assert page.url == copy.as_uri() + "#return"
    assert all(url.partition("#")[0] == copy.as_uri() for url in requests)
    page.close()


def edit(blank, revision):
    # Stand in for an offline editor. Keep the downloaded package and home directory disposable.
    output = BytesIO()
    with ZipFile(BytesIO(blank)) as source, ZipFile(output, "w") as target:
        for name in source.namelist():
            data = source.read(name)
            if name == "word/document.xml":
                assert b"<w:p/>" in data
                data = data.replace(b"<w:p/>", b"<w:p><w:r><w:t>" + revision + b"</w:t></w:r></w:p>")
            target.writestr(name, data)
    return output.getvalue()


def walkthrough(browser, home):
    page = browser.new_page(viewport={"width": 320, "height": 740})
    page.set_default_timeout(6000)
    server, link = start()
    origin = link.split("/#")[0] + "/"
    blocked, sent = [], []

    def local_only(route):
        if not route.request.url.startswith(origin):
            blocked.append(route.request.resource_type)
            route.abort()
            return
        if route.request.method == "POST":
            sent.append(route.request.post_data or "")
        route.continue_()

    def failed(request):
        # Browsers can cancel a navigation when a download takes its place.
        if not request.url.endswith("/office/blank.docx"):
            blocked.append(request.resource_type)

    def jump(label):
        page.select_option("#jump-to", label=label)
        page.press("#planner-jump button", "Enter")

    def select(data):
        expect(page.locator("#office-file")).to_be_visible()
        page.set_input_files("#office-file", {"name": "private-name.docx", "buffer": data,
                                              "mimeType": "application/octet-stream"})

    try:
        page.route("**/*", local_only)
        page.on("requestfailed", failed)
        page.on("response", lambda response: blocked.append(response.status) if response.status >= 400 else None)
        page.goto(link)
        page.get_by_label("New profile", exact=True).fill("Robin")
        page.get_by_role("button", name="Add profile", exact=True).press("Enter")
        expect(page.locator("#jump-context")).to_contain_text("Jump to")
        jump("Add a milestone")
        page.get_by_label("What will you practise?", exact=True).fill("Fictional goal")
        page.fill("#target", date.today().isoformat())
        page.get_by_role("button", name="Add milestone", exact=True).press("Enter")
        jump("Record work")
        expect(page.locator("#work-ref")).to_be_focused()
        page.get_by_text("Work with a document, spreadsheet or presentation", exact=True).press("Enter")
        with page.expect_download() as download:
            page.get_by_role("link", name="Document (.docx)", exact=True).press("Enter")
        blank = download.value.path().read_bytes()
        attempts = [edit(blank, b"private draft"), edit(blank, b"private revision")]
        state = page.locator("#office-state")
        for i, data in enumerate(attempts, 1):
            if i == 2:
                jump("Review saved work")
                page.get_by_role("button", name="Record another attempt", exact=True).press("Enter")
            select(data)
            expect(state).to_contain_text("DOCX selected")
            expect(page.locator("#work-kind")).to_have_value("Office file")
            page.get_by_label("Task and edition or attempt", exact=True).fill(f"Try {i}")
            page.select_option("#work-status", label="Attempted")
            page.get_by_role("button", name="Save record", exact=True).press("Enter")
            expect(page.locator("#work-message")).to_have_text(f"Saved Try {i}")
        page.locator("#work-row-0-1").get_by_text("Edit record", exact=True).press("Enter")
        select(attempts[0])
        expect(state).to_contain_text("Different version")
        select(attempts[1])
        expect(state).to_have_text("This copy matches the saved version.")
        page.get_by_role("button", name="Sign out", exact=True).press("Enter")
        expect(page.locator("#workspace")).to_have_count(0)
        plan = (home / ".local/share/flask-and-lamp/parent/plan.json").read_text()
        rows = json.loads(plan)["people"][0]["goals"][0]["records"]
        assert [r["ref"] for r in rows] == ["Try 1", "Try 2"]
        assert [r["office"] for r in rows] == [{"format": "docx", "sha256": sha256(d).hexdigest()}
                                                for d in attempts]
        assert not blocked and sent, blocked
        assert all(item not in plan + "".join(sent) for item in ("private-name", "private draft", "private revision"))
    finally:
        page.close()
        server.terminate()
        server.wait()


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        browser = pw[engine].launch()
        guide(browser, Path(temp), engine)
        with patch.dict(os.environ, HOME=temp):
            walkthrough(browser, Path(temp))
        browser.close()
    print("Offline Office guide, keyboard, two attempts, private comparison and sign-out passed")
