"""Match the family map to the printable lessons, then open it without a network."""
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "docs/year-map.html"
TERMS = [("WB", "term"), ("HL", "term-two"), ("CF1", "term-three"), ("MM1", "term-four")]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def check_sources():
    text = MAP.read_text(encoding="utf-8")
    ids = re.findall(r' id="([^"]+)"', text)
    assert len(ids) == len(set(ids))
    for link in re.findall(r'href="([^"]+)"', text):
        assert link.startswith("#") and link[1:] in ids, link
    assert "<script" not in text and " src=" not in text
    assert text.count("<section ") == 12
    assert text.count("<article ") == 40
    assert text.count("<li ") == 200
    for code, name in TERMS:
        page = (ROOT / "portal" / (name + ".html")).read_text(encoding="utf-8")
        assert f'data-edition="{code}"' in page, name
        for w in range(1, 11):
            key = f"{code}-week-{w}"
            card = text.split(f'<article id="{key}">', 1)[1].split("</article>", 1)[0]
            assert all(f"<b>{label}</b> · " in card for label in ("Before", "Prepare", "Access")), key
            week = page.split(f'<section id="week-{w}"', 1)[1].split("</section>", 1)[0]
            title = week.split(f'<h2 id="title-{w}">', 1)[1].split("</h2>", 1)[0]
            materials = week.split("<b>Gather</b> · ", 1)[1].split("</p>", 1)[0]
            assert f"<h3>{w} · {title}</h3>" in card, key
            assert f"<b>Prepare</b> · {materials}</p>" in card, key
            assert re.findall(r'<div class="day"><strong>([^<]+)</strong>', week) == DAYS
            for number, day in enumerate(DAYS, 1):
                ref = f"{code}-{w}-{number}"
                stage = 'R' if number == 5 else '[NPR]'
                assert re.search(
                    rf'<li id="{ref}"><span>{day[:3]}</span><b>{stage}</b> [^<]+</li>', card
                ), ref


def check_browser(engine):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as pw:
        browser = pw[engine].launch()
        page = browser.new_page(viewport={"width": 320, "height": 750}, offline=True)
        external = []
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith("file:") else None)
        page.goto(MAP.as_uri())
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('a[href="#paths"]').press("Enter")
        expect(page.locator("#paths")).to_be_in_viewport()
        page.emulate_media(media="print")
        expect(page.locator("article:visible")).to_have_count(40)
        expect(page.locator("li:visible")).to_have_count(200)
        if engine == "chromium":
            for paper in ("A4", "Letter"):
                pdf = page.pdf(format=paper, print_background=False)
                assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 12, paper
        assert not external, external
        browser.close()


if __name__ == "__main__":
    check_sources()
    if engine := os.getenv("LAMP_BROWSER"):
        check_browser(engine)
    print("Family year map checks passed")
