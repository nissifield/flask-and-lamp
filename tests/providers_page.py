"""Public, fictional provider walkthrough against the disposable portal."""
import json
import os
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

base = f"http://{os.environ.get('PORTAL_IP', '127.0.0.1')}:8080"


def check(page):
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: requests.append((req.method, urlsplit(req.url))))
    page.goto(base + "/providers.html")
    expect(page.get_by_role("heading", level=1)).to_contain_text("curriculum")
    expect(page.locator("form, input, textarea, iframe")).to_have_count(0)
    expect(page.locator("script")).to_have_count(1)
    expect(page.locator("script")).to_have_attribute("src", "/theme.js")
    for width in (320, 390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    page.set_viewport_size({"width": 320, "height": 720})
    page.get_by_role("link", name="print a tutoring enquiry").press("Enter")
    expect(page.locator("#paper-name")).to_have_text("Tutoring enquiry")
    page.goto(base + "/providers.html")
    page.get_by_role("link", name="Try the paper bridge").press("Enter")
    expect(page.locator("#sample")).to_be_in_viewport()
    with page.expect_download() as event:
        page.get_by_role("link", name="Download sample JSON").press("Enter")
    sample = json.loads(event.value.path().read_text())
    editions = []
    for heading in ("Download original collection", "Download correction"):
        with page.expect_download() as event:
            page.get_by_role("link", name=heading).press("Enter")
        editions.append(json.loads(event.value.path().read_text())["units"])
    old, new = editions
    assert old[0] == new[0] and old[1]["version"] == "1.0.0" and new[1]["version"] == "1.0.1"
    assert old[1]["lessons"][0]["assessment"] != new[1]["lessons"][0]["assessment"]
    assert old[1]["lessons"][1] == new[1]["lessons"][1]
    activity = page.locator("article")
    for field in ("publisher", "title", "version"):
        expect(activity).to_contain_text(sample[field])
    for lesson in sample["lessons"]:
        expect(activity).to_contain_text(lesson["title"])
    page.press("summary", "Enter")
    expect(page.locator("details p").first).to_be_visible()
    page.context.set_offline(True)
    page.emulate_media(media="print")
    expect(activity).to_be_visible()
    expect(activity).to_contain_text("sample data")
    expect(page.locator(".rule:visible")).to_have_count(2)
    expect(page.locator(".next, .pitch, .workflow, .print-tip, header, footer").filter(visible=True)).to_have_count(0)
    assert "three more pencils" not in page.locator("body").inner_text()
    assert requests and all(method == "GET" and url.netloc == urlsplit(base).netloc for method, url in requests)
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page())
        browser.close()
    print("Provider walkthrough, sample download and offline worksheet passed")
