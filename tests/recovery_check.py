"""Compare the offline rehearsal with the read-only terminal prompts."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from shutil import copyfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(page, file, engine):
    requests, errors = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(file.as_uri())
    fields = page.get_by_role("combobox")
    expect(fields).to_have_count(16)
    expect(page.locator("input,textarea,[contenteditable]")).to_have_count(0)
    status = page.get_by_role("status")
    expect(status).to_contain_text("16 of 16 unresolved")
    prompts = subprocess.check_output([sys.executable, "-B", ROOT / "classroom/family_restore.py", "compare"],
                                      input="y\n" * 16, text=True)
    assert prompts.count("matched?") == 16
    for index, field in enumerate(fields.all()):
        name = page.locator("label span:first-child").nth(index).text_content()
        expect(field).to_have_accessible_name(name)
        suffix = ", or confirmed unused" if index >= 13 else ""
        assert name + suffix + " · matched?" in prompts
        choices = ["Unchecked", "Matched", "Missing", "Different"]
        if index >= 13:
            choices.append("Confirmed unused")
        assert field.locator("option").all_text_contents() == choices
    for zoom in ("200%", "100%"):
        page.evaluate("z => document.documentElement.style.zoom = z", zoom)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    fields.first.focus()
    page.keyboard.press("Tab")
    expect(fields.nth(1)).to_be_focused()
    for field in fields.all():
        field.select_option("Matched")
    expect(status).to_contain_text("reported all 16")
    expect(page.locator("#print")).to_have_accessible_description(
        re.compile(r"reported all 16.*unencrypted"))
    expect(page.locator("#next")).to_be_hidden()

    # A planner entry or an embedded thumbnail cannot stand in for a missing file.
    for answer in ("Unchecked", "Different", "Missing"):
        fields.last.select_option(answer)
        expect(status).to_contain_text("Stop. Recovery is incomplete. 1 of 16 unresolved. Check row 16")
        expect(page.locator("#next")).to_have_accessible_description(status.inner_text())
        expect(page.locator("#print")).to_have_accessible_description(
            re.compile(r"Stop.*Check row 16 first.*unencrypted"))
    fields.nth(9).select_option("Different")
    page.press("#next", "Enter")
    expect(fields.nth(9)).to_be_focused()
    page.evaluate("window.print = () => window.printed = true")
    page.press("#print", "Enter")
    assert page.evaluate("window.printed")
    page.emulate_media(media="print")
    expect(fields.first).to_be_hidden()
    expect(page.locator("#clear")).to_be_hidden()
    expect(page.locator(".result:visible")).to_have_count(16)
    expect(page.locator(".result").nth(9)).to_have_text("Different")
    expect(page.locator(".result").last).to_have_text("Missing")
    expect(status).to_contain_text("Stop.")
    expect(page.get_by_text("Turn off browser headers")).to_be_hidden()
    page.emulate_media(media="screen")
    fields.nth(9).select_option("Matched")
    for index in (13, 14, 15):
        fields.nth(index).select_option("Confirmed unused")
    expect(status).to_contain_text("reported all 16")
    if engine == "chromium":
        page.emulate_media(media="print")
        for paper in ("A4", "Letter"):
            assert len(re.findall(rb"/Type\s*/Page\b", page.pdf(format=paper))) == 1
        page.emulate_media(media="screen")

    page.once("dialog", lambda dialog: dialog.dismiss())
    page.press("#clear", "Enter")
    expect(fields.last).to_have_value("Confirmed unused")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#clear", "Enter")
    expect(fields.first).to_be_focused()
    expect(status).to_contain_text("16 of 16 unresolved")
    fields.first.select_option("Missing")
    page.reload()
    expect(fields.first).to_have_value("Unchecked")
    fields.last.select_option("Matched")
    page.goto("about:blank")
    page.go_back()
    expect(fields.last).to_have_value("Unchecked")
    assert not errors and all(url.startswith("file:") for url in requests), (errors, requests)


if __name__ == "__main__":
    engine = os.environ.get("LAMP_BROWSER", "chromium")
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as driver:
        browser = getattr(driver, engine).launch()
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 740})
        page.set_default_timeout(4000)
        file = Path(folder) / "recovery-check.html"
        copyfile(ROOT / "docs" / file.name, file)
        check(page, file, engine)
        browser.close()
    print("All 16 offline recovery prompts, incomplete results, print and reset checked")
