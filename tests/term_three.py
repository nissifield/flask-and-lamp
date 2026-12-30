"""Check offline activity and answer matching for The Clockwork Fair."""
import os
from playwright.sync_api import expect, sync_playwright


def check_activity_pairs(page):
    # Compare every reprint to the lesson on screen, including both text passages.
    # Keep the 50 selection changes in one browser call for the mobile-sized test.
    results = page.evaluate("""() => {
        function choose(id, value) {
            const control = document.getElementById(id);
            control.value = value;
            control.dispatchEvent(new Event('change', {bubbles:true}));
        }
        choose('scope', 'day');
        const result = [];
        document.querySelectorAll('main section').forEach((week, i) => {
            choose('week-choice', String(i + 1));
            const answers = week.querySelectorAll('.guidebody li');
            const prompts = week.querySelectorAll('.sheet p');
            week.querySelectorAll('.day').forEach((day, j) => {
                const key = (i + 1) + '-' + (j + 1);
                choose('day-choice', key);
                choose('pack', 'learner');
                const learner = document.querySelector('#handouts article.task');
                const parts = Array.from(day.querySelectorAll('p'), p => p.textContent);
                const heading = learner.querySelector('h2').textContent;
                const task = learner.textContent;
                choose('pack', 'parent');
                const guide = document.querySelector('#handouts article.teaching');
                result.push({
                    key,
                    matches: [task, guide.textContent].every(t => t.includes('CF1-' + key + ' · Week'))
                        && guide.querySelector('h2').textContent === heading
                        && heading.includes(day.querySelector('h3').textContent)
                        && guide.textContent.includes(answers[j].textContent)
                        && guide.textContent.includes('Extra support')
                        && guide.textContent.includes('Worked example')
                        && parts.every(part => task.includes(part))
                        && task.includes(prompts[j].textContent)
                        && !task.includes(answers[j].textContent)
                        && !task.includes('Worked example')
                        && !task.includes('Willow Bend')
                        && !task.includes('Harbour Lights')
                });
            });
        });
        return result;
    }""")
    assert [entry["key"] for entry in results] == [
        f"{week}-{day}" for week in range(1, 11) for day in range(1, 6)]
    assert all(entry["matches"] for entry in results), [r for r in results if not r["matches"]]


def check(page):
    base = f"http://{os.getenv('PORTAL_IP', '127.0.0.1')}:8080"
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith(base + "/") else None)
    page.goto(base + "/term-three.html?week=5#print-options")
    page.context.set_offline(True)
    expect(page.locator("h1")).to_have_text("The Clockwork Fair")
    expect(page.locator("#scope")).to_have_value("week")
    expect(page.locator("#week-choice")).to_have_value("5")
    expect(page.locator("#pack")).to_have_value("learner")
    expect(page.locator(".weeks a")).to_have_count(10)
    expect(page.locator(".day .story")).to_have_count(20)
    expect(page.locator(".sheet .lines")).to_have_count(50)
    expect(page.locator(".guidebody li")).to_have_count(50)
    page.press("#week-5 summary", "Enter")
    expect(page.locator("#week-5 .guidebody")).to_contain_text("Midpoint review")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.emulate_media(media="print")
    expect(page.locator("section:visible")).to_have_count(1)
    expect(page.locator("#week-5 .sheet")).to_be_visible()
    expect(page.locator(".guidebody:visible")).to_have_count(0)
    page.emulate_media(media="screen")
    check_activity_pairs(page)

    # A fresh selection from a teaching copy must return to learner mode.
    page.locator("#week-10 .day button").last.press("Enter")
    expect(page.locator("#pack")).to_have_value("learner")
    expect(page.locator("#day-choice")).to_have_value("10-5")
    page.select_option("#scope", "custom")
    expect(page.locator("#print-pack")).to_be_disabled()
    page.press("#add-day", "Enter")
    page.select_option("#week-choice", "1")
    page.select_option("#day-choice", "1-2")
    page.press("#add-day", "Enter")
    page.locator("#selection li").last.get_by_role("button", name="Earlier").press("Enter")
    expect(page.locator("#handouts article h2")).to_have_text(
        ["Tuesday · Read a maker’s note", "Friday · Raise the curtain"])
    expect(page.locator("#handouts")).not_to_contain_text("The fourth needs 12")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.select_option("#paper", "letter")
    page.check("#compact")
    page.check("#low-ink")
    expect(page.locator("#print-status")).to_contain_text("about 1 page")
    page.check("#large")
    expect(page.locator("#print-status")).to_contain_text("about 2 pages")
    page.select_option("#pack", "family")
    page.emulate_media(media="print")
    expect(page.locator("main")).to_be_hidden()
    expect(page.locator("#handouts article")).to_have_count(4)
    expect(page.locator("#handouts article").last).to_contain_text("The fourth needs 12")
    page.emulate_media(media="screen")
    page.select_option("#pack", "feedback")
    expect(page.locator("#handouts .slip")).to_have_count(2)
    expect(page.locator("#handouts")).to_contain_text("The Clockwork Fair · CF1")
    expect(page.locator("#handouts")).not_to_contain_text("The fourth needs 12")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page(viewport={"width": 320, "height": 720}))
        browser.close()
    print("Clockwork Fair offline printing and 50 paired activity checks passed")
