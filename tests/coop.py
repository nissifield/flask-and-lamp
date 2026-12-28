"""Fictional three-household walk-through, local-only portal and separate paper copies."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright
from australia import kit


def check(page, folder, engine):
    base = "http://" + os.getenv("PORTAL_IP", "127.0.0.1") + ":8080"
    external = []
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith(base + "/") else None)
    page.goto(base + "/guide.html")
    page.locator('a[href="/coop.html"]').first.press("Enter")
    page.wait_for_url(base + "/coop.html")
    page.wait_for_load_state("networkidle")
    page.context.set_offline(True)
    conversation = page.get_by_role("link", name="Download the blank adult worksheet", exact=False)
    expect(conversation).to_have_attribute("href", "https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/materials/families/parent-conversation.pdf")
    expect(conversation).to_have_attribute("rel", "noopener noreferrer")
    expect(page.locator(".weeks li")).to_have_count(4)
    example = page.locator("article").nth(1)
    for phrase in ["Oak has no device", "Fern gives teaching time", "Elm can lend books",
                   "20 units", "0 units", "quiet table", "return loans"]:
        expect(example).to_contain_text(phrase)
    page.locator('nav a[href="#plan"]').press("Enter")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for selector, size in [("#offers", 14), ("#plan", 24)]:
        cells = page.locator(selector + " td")
        expect(cells).to_have_count(size)
        assert not any(cells.all_text_contents())
    page.emulate_media(media="print")
    expect(page.locator("#plan")).to_be_visible()
    expect(page.locator("nav")).to_be_hidden()
    assert not external, external
    if engine == "chromium":
        kit(folder)
        original = (folder / "materials/families/learning-coop.pdf").read_bytes()
        for data in [original, page.pdf(prefer_css_page_size=True)]:
            if shutil.which("pdftotext"):
                pages = subprocess.check_output(["pdftotext", "-", "-"], input=data).decode().split("\f")
                pages = [" ".join(p.split()).lower() for p in pages if p.strip()]
                assert len(pages) == 4
                assert "can offer" in pages[2] and "our first month" in pages[3]
                for phrase in ["can offer", "oak", "fern", "elm", "20 units", "no device"]:
                    assert phrase not in pages[3]
            else:
                assert len(re.findall(rb"/Type\s*/Page\b", data)) == 4


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        browser = pw[engine].launch()
        check(browser.new_page(viewport={"width": 320, "height": 720}), Path(folder), engine)
        browser.close()
    print("Co-op guide, private offers and separate group rota passed")
