"""Offline A4 learner sheets and separate teaching guide for Wattle Creek."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright


SOURCE = Path(__file__).resolve().parents[1] / "docs/creek-study.html"
ANSWERS = ("Adult answers", "Four and six leave two unmatched", "Total 12", "18 ÷ 9",
           "Predict 20", "Feedback rubric", "Record privately")


def check_text(text, selected):
    words = " ".join(text.split())
    for term in ANSWERS:
        assert (term in words) == (selected == "adult"), (term, selected)
    if selected != "adult":
        for code in "ABC":
            assert (f"WC1-{code}" in words) == (selected in (code, "all"))
        assert "Bring back" in words
    assert "Print selection" not in words


def run(page, path, engine):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    page.goto(path.as_uri())
    page.keyboard.press("Tab")
    expect(page.locator("#pack")).to_be_focused()
    expect(page.locator("#A .marks").first.locator("i")).to_have_count(4)
    expect(page.locator("#A .marks").last.locator("i")).to_have_count(6)
    page.evaluate("window.print = () => { window.chosen = document.getElementById('pack').value }")
    for selection in ("all", "adult", "C", "A", "B"):
        page.select_option("#pack", selection)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.press("#print", "Enter")
        assert page.evaluate("window.chosen") == selection
        page.emulate_media(media="print")
        expect(page.locator("header")).to_be_hidden()
        count = 3 if selection == "all" else 1
        expect(page.locator("article:visible")).to_have_count(count)
        check_text(page.locator("body").inner_text(), selection)
        if engine == "chromium":
            pdf = page.pdf(prefer_css_page_size=True, tagged=True)
            assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == count
            sizes = re.findall(rb"/MediaBox\s*\[0 0 ([.\d]+) ([.\d]+)\]", pdf)
            assert sizes and all(abs(float(w)-595) < 2 and abs(float(h)-842) < 2 for w, h in sizes)
            if shutil.which("pdftotext"):
                printed = subprocess.check_output(["pdftotext", "-", "-"], input=pdf).decode()
                pages = [p for p in printed.split("\f") if p.strip()]
                assert len(pages) == count
                for i, text in enumerate(pages):
                    check_text(text, "ABC"[i] if selection == "all" else selection)
        page.emulate_media(media="screen")
    page.select_option("#pack", "adult")
    page.press("#reset", "Enter")
    expect(page.locator("#pack")).to_be_focused()
    expect(page.locator("#adult")).to_be_hidden()
    page.select_option("#pack", "adult")
    page.reload()
    expect(page.locator("#pack")).to_have_value("all")
    expect(page.locator("#adult")).to_be_hidden()
    assert not errors, errors


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        path = Path(home) / SOURCE.name
        shutil.copyfile(SOURCE, path)
        browser = pw[engine].launch()
        run(browser.new_page(viewport={"width": 320, "height": 720}, offline=True), path, engine)
        browser.close()
    print("Creek pilot, offline keyboard and A4 edition checks passed")
