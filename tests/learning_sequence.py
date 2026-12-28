"""Offline book rescue edition, teaching content and paper separation checks."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "docs/learning-sequence.html"
KEYS = ("Practice answer", "What counts", "Record privately", "Two each and one left",
        "10 covers and 5 labels", "Both means are 2", "3n = 12")


def check_copy(text, mode):
    text = " ".join(text.split())
    assert "Print or save" not in text
    assert ("Practice answer" in text) == (mode == "guide")
    if mode != "guide":
        assert not any(key in text for key in KEYS)
    assert ("A fresh try" in text) == (mode == "check")
    assert ("Your turn" in text) == (mode == "practice")


def check_selection(page, engine, mode, count, codes):
    page.select_option("#edition", mode)
    expect(page.locator("article")).to_have_count(count)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.press("#print", "Enter")
    assert page.evaluate("window.printMode") == mode
    page.emulate_media(media="print")
    expect(page.locator("header")).to_be_hidden()
    text = page.locator("main").inner_text()
    if engine == "chromium":
        pdf = page.pdf(prefer_css_page_size=True, tagged=True)
        assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == count
        sizes = re.findall(rb"/MediaBox\s*\[0 0 ([.\d]+) ([.\d]+)\]", pdf)
        assert sizes and all(abs(float(w)-595) < 2 and abs(float(h)-842) < 2 for w, h in sizes)
        if shutil.which("pdftotext"):
            text = subprocess.check_output(["pdftotext", "-", "-"], input=pdf).decode()
            pages = [s for s in text.split("\f") if s.strip()]
            assert len(pages) == count
            for sheet in pages:
                check_copy(sheet, mode)
    check_copy(text, mode)
    assert re.findall(r"BR-([ABC][1-5])", text) == codes
    page.emulate_media(media="screen")


def run(page, path, engine):
    errors = []
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(path.as_uri())
    page.evaluate("window.print = () => {window.printMode = document.querySelector('#edition').value}")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.locator("details").first).to_have_attribute("open", "")
    expect(page.locator("article")).to_have_count(5)
    page.select_option("#band", "all")
    codes = [f"{b}{d}" for b in "ABC" for d in range(1, 6)]
    for mode in ("guide", "practice", "check"):
        check_selection(page, engine, mode, 3 if mode == "check" else 15, codes)
        if mode == "guide":
            for key in KEYS:
                assert key in page.locator("main").inner_text()
        if mode == "practice":
            expect(page.locator("article", has_text="Optional reading")).to_have_count(3)
    items = page.evaluate("lessons.flat()")
    for field in ("title", "goal", "read", "task", "stretch", "model", "support", "answer",
                  "check", "key", "next"):
        assert len({row[field] for row in items if row[field].strip()}) == 15
    for d in range(5):
        page.select_option("#day", str(d))
        check_selection(page, engine, "practice", 3, [f"{b}{d+1}" for b in "ABC"])
    page.select_option("#band", "2")
    page.select_option("#day", "2")
    for mode in ("guide", "check", "practice"):
        check_selection(page, engine, mode, 1, ["C3"])
    page.select_option("#edition", "guide")
    page.press("#reset", "Enter")
    expect(page.locator("#band")).to_be_focused()
    expect(page.locator(".practice")).to_have_count(5)
    page.select_option("#edition", "guide")
    page.reload()
    expect(page.locator("#edition")).to_have_value("practice")
    assert not errors, errors


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        path = Path(folder) / SOURCE.name
        shutil.copyfile(SOURCE, path)
        browser = pw[engine].launch()
        run(browser.new_page(viewport={"width": 320, "height": 720}, offline=True), path, engine)
        browser.close()
    print("15 book rescue lessons, separate checks, guides and offline printing passed")
