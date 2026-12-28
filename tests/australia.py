"""Check the exact offline kit, jurisdiction boundaries and separate A4 sheets."""
import os
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from playwright.sync_api import expect, sync_playwright
from review_inventory import FILES


ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "materials/pilot/australia.zip"


def kit(folder):
    if sys.argv[1:] == ["--refresh"]:
        with ZipFile(KIT, "w") as archive:
            for name in FILES:
                archive.writestr(ZipInfo(name), (ROOT / name).read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(KIT) as archive:
        assert archive.namelist() == FILES
        for name in FILES:
            assert archive.read(name) == (ROOT / name).read_bytes()
            archive.extract(name, folder)


def check(page, folder, engine):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    page.goto((folder / FILES[0]).as_uri())
    page.set_default_timeout(4000)
    page.evaluate("""window.print = () => {
      window.output = document.getElementById('paper').textContent;
      window.sheet = document.getElementById('paper').cloneNode(true);
    }""")

    def sheet(kind, include, exclude):
        page.locator(f'button[data-print="{kind}"]').press("Enter")
        text = page.evaluate("window.output")
        assert include in text and exclude not in text, (include, exclude)
        expect(page.locator("#paper")).to_be_empty()

    assert page.locator("nav a").count() == 6
    for link in page.locator("a[href]").all():
        href = link.get_attribute("href")
        if not href.startswith(("#", "https://")):
            assert (folder / "docs" / href.split("#")[0]).is_file()
    expect(page.locator("#region option")).to_have_count(8)
    urls = set()
    for i in range(8):
        page.select_option("#region", str(i))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#application")).to_have_value("")
        expect(page.locator("#report")).to_have_value("")
        link = page.locator("#worksheet").get_attribute("href")
        assert link == ["victoria-plan.html", "state-review.html#nsw", "state-review.html#qld",
                        "state-review.html#wa", "state-review.html#sa", "state-review.html#tas",
                        "state-review.html#act", "state-review.html#nt"][i]
        urls.add(page.locator("#official").get_attribute("href"))
        page.fill("#application", "New learner")
        page.fill("#report", "Two attempts")
        sheet("application", "New learner", "Two attempts")
        sheet("report", "Two attempts", "New learner")
    assert len(urls) == 8 and all("gov.au/" in u or u.startswith("https://www.education.wa.edu.au/") for u in urls)
    expect(page.locator("#coverage article")).to_have_count(8)
    language = page.get_by_role("combobox", name="Languages status", exact=True)
    language.select_option(index=4)
    expect(page.locator("#gaps")).to_contain_text("Languages")
    language.select_option(index=5)
    expect(page.locator("#gaps")).not_to_contain_text("Languages")
    language.select_option(index=3)
    expect(page.locator("#gaps")).to_contain_text("Languages")
    page.locator("#coverage input").nth(5).fill("Greetings · first recording")
    expect(page.locator("#gaps")).not_to_contain_text("Languages")
    sheet("map", "Greetings", "Two attempts")
    if engine == "chromium":
        page.evaluate("""document.getElementById('paper').replaceWith(window.sheet);
                       document.body.classList.add('printing')""")
        page.emulate_media(media="print")
        expect(page.locator("main")).to_be_hidden()
        expect(page.locator("#paper")).to_be_visible()
        pdf = page.pdf(prefer_css_page_size=True, print_background=False, tagged=True)
        assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
        page.emulate_media(media="screen")
        page.evaluate("""window.sheet.replaceWith(paper); document.body.classList.remove('printing')""")
    page.locator("#resources input").first.fill("Book one")
    page.click("#add")
    page.locator("#resources article").last.locator("input").first.fill("Edition two")
    sheet("resources", "Book one", "Greetings")
    page.fill("#topic", "Scale")
    page.fill("#question", "Which counters?")
    page.press("#tutor summary", "Enter")
    page.fill("#rights", "Private edition")
    page.fill("#advice", "Make columns")
    page.fill("#own", "Can explain independently")
    page.fill("#revisit", "Use another graph")
    page.check("#consent")
    page.fill("#question", "How do I use counters?")
    expect(page.locator("#enquire")).to_be_disabled()
    page.check("#consent")
    sheet("enquiry", "How do I use counters?", "Make columns")
    expect(page.locator("#enquire")).to_be_disabled()
    for private in ["Private edition", "Can explain independently", "Use another graph", "Book one", "Greetings"]:
        assert private not in page.evaluate("window.output")
    sheet("follow", "Make columns", "How do I use counters?")
    page.once("dialog", lambda d: d.accept())
    page.click("#clearTutor")
    expect(page.locator("#advice")).to_have_value("")
    expect(page.locator("#question")).to_have_value("")
    page.select_option("#choice", index=3)
    page.fill("#venue", "Sample venue")
    page.fill("#date", "2028-03-10")
    sheet("practice", "Sample venue", "Book one")
    page.fill("#date", "2028-03-17")
    sheet("practice", "2028-03-17", "2028-03-10")
    page.select_option("#choice", index=1)
    sheet("practice", "Practice only", "Sample venue")
    expect(page.locator("#date")).to_have_value("")
    page.select_option("#choice", index=0)
    expect(page.locator("#optional")).to_be_hidden()
    page.once("dialog", lambda d: d.accept())
    page.click("#reset")
    expect(page.locator("#region")).to_be_focused()
    expect(page.locator("#resources article")).to_have_count(1)
    expect(page.locator("#resources input").first).to_have_value("")
    expect(page.locator("#report")).to_have_value("")
    assert not errors, errors


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        kit(Path(temp))
        browser = pw[engine].launch()
        check(browser.new_page(viewport={"width": 320, "height": 760}, offline=True), Path(temp), engine)
        browser.close()
    print("Australian folder, offline worksheets and print selection passed")
