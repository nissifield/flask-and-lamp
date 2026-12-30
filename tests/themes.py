"""Check each served page, including the no-storage case. No household data."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PORTAL = Path(__file__).resolve().parents[1] / "portal"
BASE = "http://" + os.environ.get("PORTAL_IP", "127.0.0.1") + ":8080"
COLOURS = {"olive": "rgb(223, 238, 227)", "white": "rgb(247, 249, 245)", "dark": "rgb(16, 25, 22)"}


def check(browser):
    context = browser.new_context()
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(BASE + "/")
    picker = page.get_by_role("combobox", name="Theme", exact=True)
    expect(picker).to_have_value("olive")
    assert page.evaluate("localStorage.length") == 0
    other = context.new_page()
    other.goto(BASE + "/family/")
    picker.select_option("dark")
    expect(other.locator(".lamp-theme select")).to_have_value("dark")
    other.close()
    page.reload()
    expect(picker).to_have_value("dark")
    assert page.evaluate("Object.keys(localStorage)") == ["flask-and-lamp.theme.v1"]

    for path in sorted(PORTAL.rglob("*.html")):
        url = path.relative_to(PORTAL).as_posix().removesuffix("index.html")
        response = page.goto(BASE + "/" + url)
        assert response.ok, url
        expect(picker).to_have_value("dark")
        for name, colour in COLOURS.items():
            picker.select_option(name)
            expect(page.locator("body")).to_have_css("background-color", colour)
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 800})
            expect(picker).to_be_visible()
            if width == 390 and url == "":
                brand = page.locator("header .brand").bounding_box()
                switch = picker.bounding_box()
                assert abs((brand["y"] + brand["height"]/2) - (switch["y"] + switch["height"]/2)) < 2
                assert all(link.bounding_box()["height"] >= 44 for link in page.locator("header nav a").all())
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (url, width)
        page.emulate_media(media="print")
        expect(page.locator(".lamp-theme")).to_be_hidden()
        assert not page.evaluate("getComputedStyle(document.body).getPropertyValue('--page')")
        page.emulate_media(media="screen")
    page.goto(BASE + "/preview/")
    picker.focus()
    before = page.locator("h1").inner_text()
    page.keyboard.press("ArrowRight")
    expect(page.locator("h1")).to_have_text(before)
    page.evaluate("localStorage.setItem('flask-and-lamp.theme.v1', 'unknown')")
    page.reload()
    expect(picker).to_have_value("olive")
    page.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error('Blocked')}})")
    page.goto(BASE + "/")
    picker.select_option("dark")
    expect(page.locator("body")).to_have_css("background-color", COLOURS["dark"])
    assert not errors, errors
    context.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        instance = pw[os.environ.get("LAMP_BROWSER", "chromium")].launch()
        check(instance)
        instance.close()
        print("Theme selection, storage, navigation, print and narrow screens passed")
