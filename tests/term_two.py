"""Teach and print Harbour Lights offline after loading it from the local classroom."""
import os
from playwright.sync_api import expect, sync_playwright


def check(page):
    base = f"http://{os.getenv('PORTAL_IP', '127.0.0.1')}:8080"
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith(base + "/") else None)
    page.goto(base + "/term-two.html?week=4#print-options")
    page.context.set_offline(True)
    expect(page.locator("h1")).to_have_text("Harbour Lights")
    expect(page.locator("#scope")).to_have_value("week")
    expect(page.locator("#week-choice")).to_have_value("4")
    expect(page.locator(".weeks a")).to_have_count(10)
    expect(page.locator(".day")).to_have_count(50)
    for number in range(1, 11):
        section = page.locator(f"#week-{number}")
        expect(section.locator(".day strong")).to_have_text(
            ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        expect(section.locator(".day .story")).to_have_count(2)
        expect(section.locator(".sheet .lines")).to_have_count(5)
        expect(section.locator(".guidebody li")).to_have_count(5)
        for label in ["Extra support", "Stretch", "Worked example", "Review and record"]:
            expect(section.locator("details")).to_contain_text(label)
    page.press("#week-4 summary", "Enter")
    expect(page.locator("#week-4 .guidebody")).to_contain_text("Four boxes take 24")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.emulate_media(media="print")
    expect(page.locator("section:visible")).to_have_count(1)
    expect(page.locator("#week-4 .lesson")).to_be_visible()
    expect(page.locator(".guidebody:visible")).to_have_count(0)
    assert "Harbour Lights" in page.eval_on_selector(
        "#week-4 .lesson", "e => getComputedStyle(e, '::before').content")
    page.emulate_media(media="screen")

    page.select_option("#scope", "all")
    for pack, lessons, guides in [("parent", 0, 10), ("family", 10, 10), ("learner", 10, 0)]:
        page.select_option("#pack", pack)
        page.emulate_media(media="print")
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        expect(page.locator(".lesson:visible")).to_have_count(lessons)
        expect(page.locator(".sheet:visible")).to_have_count(lessons)
        expect(page.locator(".guidebody:visible")).to_have_count(guides)
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        page.emulate_media(media="screen")
        expect(page.locator("details[open]")).to_have_count(1)

    page.locator("#week-4 .day button").nth(3).press("Enter")
    expect(page.locator("#scope")).to_have_value("day")
    expect(page.locator("#handouts")).to_contain_text("A narrow boat held 3, 5, 4")
    expect(page.locator("#handouts")).not_to_contain_text("plant A")
    page.select_option("#scope", "custom")
    page.press("#add-day", "Enter")
    page.select_option("#week-choice", "10")
    page.select_option("#day-choice", "10-5")
    page.press("#add-day", "Enter")
    page.locator("#selection li").last.get_by_role("button", name="Earlier").press("Enter")
    expect(page.locator("#handouts article h2")).to_have_text(
        ["Friday · Present the special edition", "Thursday · Test a paper hull"])
    def check_order():
        headers = page.locator("#handouts article > strong")
        expect(headers.first).to_contain_text("HL-10-5 · Week 10")
        expect(headers.first).to_contain_text("1/2")
        expect(headers.last).to_contain_text("HL-4-4 · Week 4")
        expect(headers.last).to_contain_text("2/2")

    check_order()
    expect(page.locator("#handouts")).not_to_contain_text("Worked example")
    expect(page.locator("#handouts")).not_to_contain_text("Willow Bend")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.select_option("#pack", "parent")
    check_order()
    expect(page.locator("#handouts .teaching")).to_have_count(2)
    expect(page.locator("#handouts article").first).to_contain_text("19 papers sold")
    expect(page.locator("#handouts article").last).to_contain_text("The lowest results")
    page.select_option("#pack", "feedback")
    expect(page.locator("#handouts .slip")).to_have_count(2)
    expect(page.locator("#handouts")).to_contain_text("Harbour Lights")
    expect(page.locator("#handouts")).not_to_contain_text("19 papers sold")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page(viewport={"width": 320, "height": 720}))
        browser.close()
    print("Harbour Lights practice and printing checks passed")
