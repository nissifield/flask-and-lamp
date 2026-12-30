"""Facilitator-only comparison, using synthetic intervals and a downloaded folder."""
import os
from pathlib import Path
import re
import tempfile
import zipfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(page, folder):
    requests, errors = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto((folder / "docs/bridge-pilot.html").as_uri())
    page.get_by_role("link", name="Time and compare two rounds offline").press("Enter")
    expect(page.locator("h1")).to_have_text("Compare two teaching weeks")
    expect(page.locator("#metrics input")).to_have_count(24)
    for zoom in ("100%", "200%"):
        page.evaluate("z => document.documentElement.style.zoom = z", zoom)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("""() => {
      document.documentElement.style.zoom = '100%';
      window.ticks = 0;
      performance.now = () => ticks;
      window.print = () => window.printed = document.querySelector('#sheet').textContent;
    }""")
    page.press("#print", "Enter")
    expect(page.locator("#role")).to_be_focused()
    page.select_option("#role", index=1)
    page.select_option("#order", index=2)
    for stage, duration in [(0, 12), (6, 80), (0, 4)]:
        page.select_option("#stage", str(stage))
        page.press("#start", "Enter")
        expect(page.locator("#stop")).to_be_focused()
        expect(page.locator("#print")).to_be_disabled()
        expect(page.locator("#method")).to_be_disabled()
        page.evaluate("s => ticks += s * 1000", duration)
        page.press("#stop", "Enter")
    expect(page.locator("#measure-0-0")).to_have_value("16")
    expect(page.locator("#measure-6-0")).to_have_value("80")
    for index in range(1,6):
        page.fill(f"#measure-{index}-0", str(index))
    expect(page.locator("#usual")).to_have_text("31")
    expect(page.locator("#lamp")).to_have_text("Incomplete")
    page.fill("#measure-7-1", "0")
    page.select_option("#barriers select >> nth=0", label="Access")
    page.press("#print", "Enter")
    result = page.evaluate("window.printed")
    assert "31" in result and "Incomplete" in result and "Barrier · Access" in result
    assert result.count("—") == 16 and "count—0" in result
    expect(page.locator("#sheet")).to_be_empty()
    page.fill("#measure-0-1", "-3")
    page.press("#print", "Enter")
    expect(page.locator("#measure-0-1")).to_be_focused()
    page.fill("#measure-0-1", "45")
    if os.getenv("LAMP_BROWSER", "chromium") == "chromium":
        page.evaluate("window.print = () => window.copy = document.querySelector('#sheet').cloneNode(true)")
        page.press("#print", "Enter")
        page.evaluate("""() => {document.querySelector('#sheet').replaceWith(copy);
                                document.body.classList.add('ready')}""")
        for paper in ("A4", "Letter"):
            assert len(re.findall(rb"/Type\s*/Page\b", page.pdf(format=paper))) == 1
        page.evaluate("clearSheet()")
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.press("#clear", "Enter")
    expect(page.locator("#measure-0-0")).to_have_value("16")
    page.once("dialog", lambda dialog: dialog.accept())
    page.press("#clear", "Enter")
    assert page.locator("input").evaluate_all("fields => fields.every(f => !f.value)")
    expect(page.locator("#role")).to_have_value("")
    expect(page.locator("#barriers select").first).to_have_value("Unobserved")
    page.fill("#measure-1-1", "28")
    page.get_by_role("link", name="paper bridge week").click()
    page.go_back()
    expect(page.locator("#measure-1-1")).to_have_value("")
    assert not errors and all(url.startswith("file:") for url in requests), errors


def family_results(page):
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    page.goto((ROOT / "docs/family-trial-results.html").as_uri())
    page.set_default_timeout(4000)
    build = page.locator("#build")
    start = page.locator("#tasks select").first
    setup = page.locator("#tasks select").nth(1)
    rows = page.locator("tbody tr")
    expect(rows).to_have_count(8)
    build.fill("incorrect")
    expect(start).to_be_disabled()
    build.fill("a" * 40)
    expect(page.locator("#print")).to_be_disabled()
    for index, code in enumerate("UUUUHX"):
        if index:
            page.press("#add", "Enter")
        start.select_option(code)
        setup.select_option("UUUBXX"[index])
    expect(build).to_have_attribute("readonly", "")
    expect(page.locator("#add")).to_be_disabled()
    expect(rows.first).to_contain_text("4/5")
    expect(rows.first).not_to_contain_text("Needs work")
    expect(rows.first.locator("td").last).to_have_text("1")
    expect(rows.nth(1)).to_contain_text("3/4 · Needs work")
    expect(page.locator("#notice")).to_have_text("Below target · 1. Tasks with no attempts · 6.")
    for width in (320, 390, 1280):
        page.set_viewport_size(dict(width=width, height=720))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.emulate_media(media="print")
    expect(page.locator("#entry")).to_be_hidden()
    expect(page.locator("#report")).to_be_visible()
    page.emulate_media(media="screen")
    page.check("#stop")
    expect(page.locator("#print")).to_be_disabled()
    expect(start).to_be_disabled()
    page.emulate_media(media="print")
    expect(page.locator("#report")).to_be_hidden()
    page.emulate_media(media="screen")
    which = page.locator("#which")
    numbers = which.locator("option")
    removed = page.locator("#removed")
    which.select_option(label="5")
    page.once("dialog", lambda d: d.dismiss())
    page.press("#remove", "Enter")
    expect(rows.first).to_contain_text("4/5")
    expect(which).to_have_value("5")
    expect(removed).to_be_empty()
    page.once("dialog", lambda d: d.accept())
    page.press("#remove", "Enter")
    expect(rows.first).to_contain_text("4/4")
    expect(page.locator("#stop")).to_be_checked()
    expect(removed).to_be_focused()
    expect(removed).to_contain_text("Worksheet 5 removed")
    expect(numbers).to_have_text(["1", "2", "3", "4", "6"])
    page.keyboard.press("Tab")
    expect(which).to_be_focused()
    expect(which).to_have_value("6")
    expect(page.get_by_role("group", name="Worksheet 6")).to_be_visible()
    page.press("#stop", "Space")
    page.press("#add", "Enter")
    expect(start).to_be_focused()
    expect(which).to_have_value("7")
    expect(removed).to_be_empty()
    start.select_option("B")
    # The paper number, not the position in the list, selects the withdrawal.
    which.select_option(label="6")
    prompt = []

    def withdraw(dialog):
        prompt.append(dialog.message)
        dialog.accept()

    page.once("dialog", withdraw)
    page.press("#remove", "Enter")
    assert prompt == ["Discard worksheet 6 from this tab?"]
    expect(numbers).to_have_text(["1", "2", "3", "4", "7"])
    expect(removed).to_be_focused()
    expect(removed).to_contain_text("Worksheet 6 removed")
    expect(which).to_have_value("7")
    expect(start).to_have_value("B")
    page.emulate_media(media="print")
    expect(removed).to_be_hidden()
    expect(page.locator("#version")).to_contain_text("Worksheets 5")
    expect(rows.first).to_contain_text("4/5")
    expect(rows.first.locator("td").last).to_have_text("0")
    page.emulate_media(media="screen")
    page.once("dialog", lambda d: d.dismiss())
    page.press("#clear", "Enter")
    expect(which).to_have_value("7")
    expect(start).to_have_value("B")
    page.once("dialog", lambda d: d.accept())
    page.press("#clear", "Enter")
    expect(page.locator("#cleared")).to_be_focused()
    expect(page.locator("#cleared")).to_contain_text("Group cleared")
    expect(removed).to_be_empty()
    page.keyboard.press("Tab")
    expect(build).to_be_focused()
    expect(build).to_have_value("")
    expect(numbers).to_have_text(["1"])
    expect(rows.first).to_contain_text("Untested")
    expect(page.locator("#print")).to_be_disabled()
    build.fill("b" * 40)
    expect(page.locator("#cleared")).to_be_empty()
    expect(page.locator("#version")).to_contain_text("b" * 40)
    mode = page.locator("#copy")
    pack = page.locator("#tasks select").nth(5)
    expect(pack).to_be_disabled()
    mode.select_option(label="Physical A4 print")
    pack.select_option("B")
    expect(mode).to_be_disabled()
    page.press("#add", "Enter")
    expect(mode).to_be_disabled()
    pack.select_option("U")
    page.emulate_media(media="print")
    expect(rows.nth(5)).to_contain_text("Physical A4 print")
    expect(rows.nth(5)).to_contain_text("1/2 · Needs work")
    page.emulate_media(media="screen")
    page.once("dialog", lambda d: d.accept())
    page.press("#clear", "Enter")
    expect(mode).to_have_value("")
    build.fill("c" * 40)
    expect(pack).to_be_disabled()
    mode.select_option(label="A4 preview on screen")
    pack.select_option("U")
    expect(rows.nth(5)).to_contain_text("A4 preview on screen")
    expect(rows.nth(5)).not_to_contain_text("Physical A4 print")
    start.select_option("H")
    page.once("dialog", lambda d: d.accept())
    page.press("#remove", "Enter")
    expect(numbers).to_have_text(["2"])
    expect(build).to_have_attribute("readonly", "")
    expect(start).to_have_value("X")
    expect(page.locator("#print")).to_be_disabled()
    assert all(url.startswith("file:") for url in requests)


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        with zipfile.ZipFile(ROOT / "materials/pilot/bridge-kit.zip") as kit:
            for entry in kit.namelist():
                if entry != "START.txt":
                    assert kit.read(entry) == (ROOT / entry).read_bytes()
                if entry in ("docs/pilot-scorecard.html", "docs/bridge-pilot.html"):
                    kit.extract(entry, folder)
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page(viewport={"width":320,"height":750}, offline=True), folder)
        family_results(browser.new_page(viewport={"width":320,"height":750}, offline=True))
        browser.close()
    print("Offline comparison, timer, incomplete totals, reset and print checks passed")
