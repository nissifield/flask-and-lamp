"""Exercise Mountain Mail packs and match all four terms’ offline reprints."""
import os
import re
import shutil
import subprocess

from playwright.sync_api import expect, sync_playwright

from paper_size import check_paper_size


def check_pairs(page, edition):
    # Read each actual lesson before making copies through its Print activity button.
    # Compare text rather than relying only on edition labels or counts.
    pairs = page.evaluate("""() => {
        const results = [];
        const pack = document.getElementById('pack');
        for (const section of document.querySelectorAll('main section')) {
            const prompts = section.querySelectorAll('.sheet p');
            const answers = section.querySelectorAll('.guidebody li');
            section.querySelectorAll('.day').forEach((lesson, index) => {
                lesson.querySelector('button').click();
                const copy = document.querySelector('#handouts .task');
                const learner = copy.textContent;
                const firstChoice = pack.value;
                pack.value = 'parent';
                pack.dispatchEvent(new Event('change', {bubbles:true}));
                const guide = document.querySelector('#handouts .teaching');
                results.push({
                    demonstration: lesson.querySelector('.practice').textContent,
                    goal: section.querySelector('.topline span').textContent,
                    title: lesson.querySelector('h3').textContent,
                    label: copy.querySelector('h2').textContent,
                    adultLabel: guide.querySelector('h2').textContent,
                    firstChoice, learner,
                    adult: guide.textContent,
                    task: [...lesson.querySelectorAll('p')].map(p => p.textContent),
                    equipment: section.querySelector('.lesson > p').textContent,
                    prompt: prompts[index].textContent,
                    answer: answers[index].textContent
                });
            });
        }
        return results;
    }""")
    assert len(pairs) == 50
    # The same Wednesday has a different technique in each term.
    preview = {"WB": "One east and one north", "HL": "18 + 5 makes 23",
               "CF1": "From 47 to 60", "MM1": "3 × 4 = 12 km"}
    assert preview[edition] in pairs[2]["demonstration"]
    for index, pair in enumerate(pairs):
        week, day = divmod(index, 5)
        code = f"{edition}-{week + 1}-{day + 1} · Week {week + 1}"
        assert pair["firstChoice"] == "learner", code
        assert pair["label"] == pair["adultLabel"] and pair["title"] in pair["label"], code
        learner, adult = pair["learner"], pair["adult"]
        assert code in learner and code in adult, code
        assert len(pair["task"]) == (2 if day < 2 else 1), code
        assert pair["demonstration"].startswith("Practice example · "), code
        assert len(pair["demonstration"].split(" · ")[1]) > 10, code
        assert pair["demonstration"] in adult and pair["goal"] in adult, code
        assert learner.index(pair["demonstration"]) < learner.index("Your turn · ") < learner.index("Finish here"), code
        if code.startswith("WB-1-3 "):
            assert "six steps" not in learner
        for part in [*pair["task"], pair["prompt"], pair["equipment"], pair["goal"], "20–35 min",
                     "My response is ready", "Question for my teacher"]:
            assert part in learner, (code, part)
        for part in [pair["answer"], "Practice answers", "Model together", "Worked example",
                     "Extra support", "Stretch", "Weekly review"]:
            assert part in adult and part not in learner, (code, part)


def check_take_home(page, base, engine):
    # The bridge fallback has to travel with Thursday, even without Friday's sheet.
    page.goto(base + "/term.html")
    page.context.set_offline(True)
    page.locator("#week-3 .day button").nth(3).press("Enter")
    page.check("#low-ink")
    learner = page.locator("#handouts")
    expected = ("No supplies?", "Flat paper held 1, 2 and 1 pencils.", "Folded paper held 4, 3 and 4.",
                "Try the task yourself", "Write, draw, sign or explain aloud", "Question for my teacher")
    excluded = ("at least six", "Worked example", "Flat trials total", "All three favour", "Weekly review")
    for text in expected:
        expect(learner).to_contain_text(text)
    # Firefox on Android outlines bold system text, preventing search and copy.
    if engine == "firefox":
        page.emulate_media(media="print")
        for selector in (".task > strong", ".take-home b", ".task > h3"):
            family = learner.locator(selector).evaluate("el => getComputedStyle(el).fontFamily")
            assert family.split(",")[-1].strip() == "serif", family
        page.emulate_media(media="screen")
    expect(learner.locator(".take-home li")).to_have_count(2)
    expect(learner.locator(".lines")).to_have_count(1)
    page.select_option("#scope", "custom")
    page.press("#add-day", "Enter")
    page.select_option("#week-choice", "10")
    page.select_option("#day-choice", "10-2")
    page.press("#add-day", "Enter")
    expect(learner.locator(".take-home li")).to_have_count(4)
    def check_references():
        headers = learner.locator("article > strong")
        expect(headers.first).to_contain_text("WB-3-4 · Week 3")
        expect(headers.first).to_contain_text("1/2")
        expect(headers.last).to_contain_text("WB-10-2 · Week 10")
        expect(headers.last).to_contain_text("2/2")

    check_references()
    expect(learner.locator(".task").last).not_to_contain_text("No supplies?")
    for text in excluded:
        expect(learner).not_to_contain_text(text)
    if engine != "chromium":
        for size in ("letter", "a4"):
            page.select_option("#paper", size)
            check_paper_size(page, engine, size)
    else:
        for size in ("letter", "a4"):
            page.select_option("#paper", size)
            for compact, large, pages in ((False, False, 2), (True, False, 1), (False, True, 2)):
                page.set_checked("#compact", compact)
                page.set_checked("#large", large)
                pdf = page.pdf(prefer_css_page_size=True, print_background=False)
                check_paper_size(page, engine, size, pdf)
                assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == pages, (size, compact, large)
                if shutil.which("pdftotext"):
                    body = " ".join(subprocess.check_output(["pdftotext", "-", "-"], input=pdf).decode().split())
                    assert all(text in body for text in expected), body
                    assert "WB-3-4" in body and "WB-10-2" in body, body
                    assert all(text not in body for text in excluded)
                    assert body.count("Practice example") == 2
                    assert body.count("Your turn") == 2
                    assert body.count("Finish in your notebook" if compact else "Finish here") == 2
                    assert body.count("Return your work") == 2
                    assert body.count("Question for my teacher") == 2
    page.select_option("#pack", "parent")
    check_references()
    expect(learner.locator(".take-home")).to_have_count(0)
    expect(learner).to_contain_text("at least six")
    page.context.set_offline(False)


def check(page, engine):
    base = f"http://{os.getenv('PORTAL_IP', '127.0.0.1')}:8080"
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith(base + "/") else None)
    for suffix, edition in (("", "WB"), ("-two", "HL"), ("-three", "CF1")):
        page.goto(base + "/term" + suffix + ".html")
        page.context.set_offline(True)
        check_pairs(page, edition)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.context.set_offline(False)
    check_take_home(page, base, engine)
    page.goto(base + "/term-four.html?week=5#print-options")
    page.context.set_offline(True)
    expect(page.locator("h1")).to_have_text("Mountain Mail")
    expect(page.locator("#pack")).to_have_value("learner")
    expect(page.locator("#scope")).to_have_value("week")
    expect(page.locator("#week-choice")).to_have_value("5")
    page.press("#week-5 summary", "Enter")
    expect(page.locator("#week-5 .guidebody")).to_contain_text("Midpoint review")
    expect(page.locator("#week-10 .guidebody")).to_contain_text("Year review")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.emulate_media(media="print")
    expect(page.locator("section:visible")).to_have_count(1)
    expect(page.locator("#week-5 .sheet")).to_be_visible()
    expect(page.locator(".guidebody:visible")).to_have_count(0)
    page.emulate_media(media="screen")
    check_pairs(page, "MM1")

    # Reprint a single lost task, then combine and reorder two distant weeks.
    button = page.locator("#week-9 .day button").nth(1)
    button.press("Enter")
    expect(page.locator("#pack")).to_be_focused()
    expect(page.locator("#handouts")).to_contain_text("MM1-9-2")
    original = page.locator("#handouts").text_content()
    page.select_option("#pack", "parent")
    button.press("Enter")
    assert page.locator("#handouts").text_content() == original
    page.select_option("#scope", "custom")
    page.press("#add-day", "Enter")
    page.select_option("#week-choice", "3")
    page.select_option("#day-choice", "3-3")
    page.press("#add-day", "Enter")
    page.locator("#selection li").last.get_by_role("button", name="Earlier").press("Enter")
    expect(page.locator("#handouts h2")).to_have_text(
        ["Wednesday · Count across zero", "Tuesday · Fit the message on a slip"])
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.check("#compact")
    expect(page.locator("#print-status")).to_contain_text("about 1 page")
    page.check("#low-ink")
    page.check("#large")
    page.select_option("#paper", "letter")
    expect(page.locator("#print-status")).to_contain_text("about 2 pages")
    page.emulate_media(media="print")
    expect(page.locator("main")).to_be_hidden()
    expect(page.locator("#handouts article:visible")).to_have_count(2)
    expect(page.locator("#handouts .lines")).to_have_count(0)
    expect(page.locator("#handouts")).not_to_contain_text("Worked example")
    page.emulate_media(media="screen")
    page.uncheck("#compact")
    page.uncheck("#large")
    page.select_option("#scope", "all")
    for paper in ("a4", "letter"):
        page.select_option("#paper", paper)
        for pack, lessons, guides, count in (("learner", 10, 0, 21), ("parent", 0, 10, 11)):
            page.select_option("#pack", pack)
            page.emulate_media(media="print")
            page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
            expect(page.locator(".lesson:visible")).to_have_count(lessons)
            expect(page.locator(".sheet:visible")).to_have_count(lessons)
            expect(page.locator(".guidebody:visible")).to_have_count(guides)
            page.evaluate("window.dispatchEvent(new Event('afterprint'))")
            if engine == "chromium":
                pdf = page.pdf(prefer_css_page_size=True, print_background=False)
                assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == count, (paper, pack)
            page.emulate_media(media="screen")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        engine = os.getenv("LAMP_BROWSER", "chromium")
        browser = pw[engine].launch()
        check(browser.new_page(viewport={"width": 320, "height": 760}), engine)
        browser.close()
    print("Mountain Mail offline packs and 200 matched reprints passed")
