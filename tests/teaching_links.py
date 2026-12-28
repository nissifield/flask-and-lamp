"""Match every offline teaching card to the original lesson and check selected printing."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright
from australia import kit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
from week_templates import TERMS, extract


def check_cards(page, folder):
    books = {}
    weeks = [item for file in TERMS for item in extract(ROOT / "portal" / file)]
    rows = page.locator("article").evaluate_all("""cards => cards.map(card => [
        ...['.kicker', 'h2', '.objective', '.lesson', '.area'].map(s => card.querySelector(s).textContent),
        card.dataset.areas, card.textContent])""")
    labels = dict(zip("EMSHALPT", page.locator("dt").all_text_contents(), strict=True))
    assert len(rows) == len(weeks) == 40
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    for i, (row, data) in enumerate(zip(rows, weeks)):
        heading, title, goal, lesson, areas, keys, text = row
        _, name, _, days, project, objective = data
        assert heading == f"Term {i // 10 + 1} · {project} · Week {i % 10 + 1}"
        assert (title, goal) == (name, objective)
        assert lesson in [f"{day} · {focus}" for day, focus in zip(weekdays, days)]
        assert areas == " · ".join(labels[k] for k in keys)
        assert "Keep · " in text and "Teach next · " in text
        number = i % 10 + 1
        paths = page.locator("article").nth(i).locator(".books a").evaluate_all(
            "links=>links.map(a=>a.getAttribute('href'))")
        book = project.lower().removeprefix("the ").replace(" ", "-")
        assert paths == [f"../materials/terms/{book}-learner-a4.pdf#page={2 * number}",
                         f"../materials/terms/{book}-teaching-guide-a4.pdf#page={number + 1}"]
        for href in paths:
            filename, index = href.split("#page=")
            pdf = folder / filename
            assert pdf.is_file()
            if shutil.which("pdftotext"):
                if pdf not in books:
                    books[pdf] = subprocess.check_output(["pdftotext", "-layout", pdf, "-"]).decode().split("\f")
                assert title in " ".join(books[pdf][int(index) - 1].split()), (title, href)
    links = page.locator(".extra a").evaluate_all("items=>items.map(a=>[a.href,a.textContent])")
    assert len(links) == 16
    for url, text in links:
        assert re.fullmatch(r"AC9[MSE][34][A-Z]+[0-9]{2} \(QCAA PDF\)", text)
        assert url.startswith("https://www.qcaa.qld.edu.au/downloads/aciqv9/")
        assert f"_yr{text[4]}_as_cd_alignment.pdf" in url


def check_print(page, engine, wanted, excluded):
    page.press("#print", "Enter")
    assert page.evaluate("window.printed")
    page.emulate_media(media="print")
    expect(page.locator("form")).to_be_hidden()
    text = page.locator("body").inner_text()
    if engine == "chromium":
        data = page.pdf(prefer_css_page_size=True, tagged=True)
        assert len(re.findall(rb"/Type\s*/Page\b", data)) == 1
        assert re.search(rb"/MediaBox\s*\[0 0 59[45].*? 84[12]", data)
        if shutil.which("pdftotext"):
            text = " ".join(subprocess.check_output(["pdftotext", "-", "-"], input=data).decode().split())
    assert wanted in text and excluded not in text, text
    page.emulate_media(media="screen")
    page.evaluate("window.printed = false")


def check(page, path, engine):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    page.goto(path.as_uri())
    page.evaluate("window.print = () => { window.printed = true }")
    check_cards(page, path.parent)
    page.locator("summary").first.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#needs")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.select_option("#approach", "general")
    cards = page.locator("article:visible")
    expect(cards).to_have_count(4)
    expect(page.locator(".faith:visible")).to_have_count(0)
    expect(page.locator("#status")).to_contain_text("4 of 4")
    for i in range(4):
        expect(cards.nth(i)).to_contain_text("Mixed ages")
    page.select_option("#supplies", "voice")
    page.select_option("#area", "H")
    page.select_option("#readiness", "talk")
    page.select_option("#minutes", "10")
    expect(cards).to_have_count(1)
    check_print(page, engine, "Guide a partner", "Genesis")
    page.select_option("#approach", "faith")
    check_print(page, engine, "Genesis", "Proverbs")
    page.select_option("#week", "2")
    expect(cards).to_have_count(0)
    expect(page.locator("#status")).to_contain_text("No matching quick activities")
    page.press("button[type=reset]", "Enter")
    expect(cards).to_have_count(40)
    page.select_option("#codes", "yes")
    cards = page.locator("article:visible")
    expect(cards).to_have_count(14)
    for term in "1234":
        page.select_option("#project", term)
        assert cards.count() >= 3
    page.select_option("#project", "1")
    page.select_option("#week", "3")
    page.select_option("#area", "S")
    page.fill("#query", "ac9s3i02 paper")
    expect(cards).to_have_count(1)
    check_print(page, engine, "AC9E3LY06", "The willow nursery")
    page.press("button[type=reset]", "Enter")
    expect(page.locator("#project")).to_be_focused()
    expect(cards).to_have_count(40)
    page.select_option("#area", "L")
    expect(cards).to_have_count(0)
    check_print(page, engine, "No dedicated sequence", "Willow Bend")
    page.select_option("#area", "")
    page.fill("#query", "no-matching-weeks")
    expect(page.locator("#print")).to_be_disabled()
    page.fill("#query", "AC9M4SP03")
    expect(cards).to_have_count(1)
    check_print(page, engine, "The folded butterfly", "AC9S3I02")
    page.select_option("#codes", "no")
    expect(cards).to_have_count(0)
    page.fill("#query", "")
    expect(cards).to_have_count(26)
    assert not errors, errors


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        kit(Path(home))
        path = Path(home) / "docs/teaching-links.html"
        browser = pw[engine].launch()
        check(browser.new_page(viewport={"width": 320, "height": 720}, offline=True), path, engine)
        browser.close()
    print("40 teaching cards, offline filters and selected print checks passed")
