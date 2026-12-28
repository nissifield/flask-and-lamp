"""Exercise a standalone copy offline and check the separate BR1 paper editions."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/mixed-age.html"
MATERIALS = ROOT / "materials/mixed-age"
ADULT_ONLY = ("Two plain marks pair", "means of 1⅓", "2 + 10 + 2", "Adult guide", "lower bound")
TASKS = {"A": "Count and compare", "B": "Measure and test", "C": "Check the claim"}


def check_pdf(content, selection, paper):
    n = {"all": 3, "adult": 2}.get(selection, 1)
    assert len(re.findall(rb"/Type\s*/Page\b", content)) == n, (selection, paper)
    width, height = (595, 842) if paper == "a4" else (612, 792)
    sizes = re.findall(rb"/MediaBox\s*\[0 0 ([.\d]+) ([.\d]+)\]", content)
    assert sizes and all(abs(float(w) - width) < 2 and abs(float(h) - height) < 2 for w, h in sizes)
    if not shutil.which("pdftotext"):
        return
    text = subprocess.check_output(["pdftotext", "-", "-"], input=content).decode()
    pages = [" ".join(p.split()) for p in text.split("\f") if p.strip()]
    assert len(pages) == n
    assert "Adult answers" not in text
    if selection == "adult":
        assert all(term in " ".join(pages) for term in ADULT_ONLY)
        assert "Adult guide 1 of 2" in pages[0] and "Adult guide 2 of 2" in pages[1]
        assert all(f"BR1-{key}" in pages[1] for key in TASKS)
    else:
        assert all(term not in " ".join(pages) for term in ADULT_ONLY)
        for key, page in zip(TASKS if selection == "all" else selection, pages, strict=True):
            assert f"BR1-{key} · Learner" in page and TASKS[key] in page and "Return" in page
            assert all(f"BR1-{other}" not in page for other in TASKS if other != key)
            assert all(day in page for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"))


def check(page, path, engine, refresh):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    page.goto(path.as_uri())
    expect(page.locator("#pack")).to_have_value("all")
    page.evaluate("window.print = () => { window.printed = document.querySelector('#pack').value }")
    outputs = {}
    for paper in ("a4", "letter"):
        page.select_option("#paper", paper)
        for key in ("adult", "all", "C", "A", "B"):
            page.select_option("#pack", key)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.press("#print", "Enter")
            assert page.evaluate("window.printed") == key
            page.emulate_media(media="print")
            expect(page.locator("header")).to_be_hidden()
            expect(page.locator("section:visible")).to_have_count({"all": 3, "adult": 2}.get(key, 1))
            text = page.locator("body").inner_text()
            assert all((phrase in text) == (key == "adult") for phrase in ADULT_ONLY)
            if key in TASKS:
                assert f"BR1-{key}" in text
                assert all(f"BR1-{other}" not in text for other in TASKS if key != other)
            if key == "C":
                assert "read every line" in text and "difference between the means" in text
                assert "Kit’s notebook" in text and "Mara’s card" in text
            if engine == "chromium":
                content = page.pdf(prefer_css_page_size=True, print_background=False, tagged=True)
                check_pdf(content, key, paper)
                if key in ("adult", "all"):
                    group = "adults" if key == "adult" else "learners"
                    target = MATERIALS / f"bridge-{group}-{paper}.pdf"
                    if not refresh:
                        check_pdf(target.read_bytes(), key, paper)
                    outputs[target] = content
            page.emulate_media(media="screen")
    page.select_option("#pack", "adult")
    page.press("#reset", "Enter")
    expect(page.locator("#pack")).to_be_focused()
    expect(page.locator("#pack")).to_have_value("all")
    expect(page.locator("#paper")).to_have_value("a4")
    expect(page.locator(".adult:visible")).to_have_count(0)
    assert not errors, errors
    if refresh:
        MATERIALS.mkdir(exist_ok=True)
        for target, content in outputs.items():
            target.write_bytes(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Regenerate the four compact PDFs with Chromium")
    args = parser.parse_args()
    browser_name = os.getenv("LAMP_BROWSER", "chromium")
    if args.refresh and browser_name != "chromium":
        parser.error("Select Chromium to regenerate the PDFs")
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        copy = Path(directory) / SOURCE.name
        shutil.copyfile(SOURCE, copy)
        browser = pw[browser_name].launch()
        check(browser.new_page(offline=True, viewport={"width": 320, "height": 760}),
              copy, browser_name, args.refresh)
        browser.close()
    print("Mixed-age offline editions, keyboard selection and print checks passed")
