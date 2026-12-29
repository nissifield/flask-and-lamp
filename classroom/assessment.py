"""Save a self-contained starter review and a matching private guide for reprints."""
import argparse
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re

from resources import questions

PORTAL = Path(__file__).resolve().parents[1] / "portal"
PAGE = PORTAL / "assessment.html"
# Screen-only assets do not change the answer key or the archived paper edition.
THEME = '<link rel="stylesheet" href="/theme.css">\n<script src="/theme.js"></script>\n'
ARCHIVE = Path.home() / ".local/share/flask-and-lamp/assessments"


def paste(page, section, content):
    start = f"<!-- generated {section} -->"
    end = f"<!-- end {section} -->"
    if page.count(start) != 1 or page.count(end) != 1:
        raise ValueError(f"Check the {section} markers in the learner page.")
    return page[:page.index(start)] + start + "\n" + content + "\n" + page[page.index(end):]


def learner_page():
    page = PAGE.read_text(encoding="utf-8")
    lessons = (PORTAL / "lessons.html").read_text(encoding="utf-8")
    readings = []
    for title, heading, stop in (("The Good Samaritan", "Luke 10:25–37, retold", "Pause and wonder"),
                                 ("The empty seat", "Read aloud", "Find the clues")):
        start = lessons.index(f"<h3>{heading}</h3>")
        readings.append(f"<h3>{title}</h3>\n" + lessons[start:lessons.index(f"<h3>{stop}</h3>", start)].strip())
    page = paste(page, "readings", "\n".join(readings))
    items = []
    for prompt, answers, correct in questions:
        if not 0 <= correct < len(answers) <= 26:
            raise ValueError("Invalid starter choices.")
        options = "".join(f"<li>{escape(answer)}</li>" for answer in answers)
        items.append(f'<li>{escape(prompt)}<ol type="A">{options}</ol></li>')
    page = paste(page, "questions", '<ol class="questions">\n' + "\n".join(items) + "\n</ol>")
    page = paste(page, "blanks", '<ol class="blanks">' + '<li>______</li>' * len(items) + '</ol>')
    page = re.sub(r'<span class="edition">[^<]*</span>', '<span class="edition"></span>', page)
    # The order and marking scheme are part of the edition. No answer flags in the learner HTML.
    version = hashlib.sha256((page.replace(THEME, "") + json.dumps(questions)).encode()).hexdigest()[:12].upper()
    code = "NEIGHBOR-" + version
    return code, page.replace('<span class="edition"></span>', f'<span class="edition">{code}</span>')


def guide(code):
    rows = []
    for prompt, answers, correct in questions:
        answer = f"{chr(65 + correct)} · {escape(answers[correct])}"
        rows.append(f"<li>{escape(prompt)}<br><b>{answer}</b></li>")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Teaching guide · {code}</title>
<style>
body {{ width:min(92%,45rem); margin:auto; overflow-wrap:anywhere; font:1rem/1.5 system-ui,sans-serif; color:#173b30 }}
input,button {{ box-sizing:border-box; max-width:100%; padding:.5rem; font:inherit }}
li {{ break-inside:avoid; margin:.5rem 0 }}
@media print {{
 body {{ width:auto; font-size:11pt; line-height:1.3; color:black }}
 .controls {{ display:none }}
 body.mismatch main {{ display:none }}
}}
</style>
<h1>Who is my neighbor?</h1>
<p><b>Adult marking guide · {code}</b></p>
<div class="controls">
<label for="code">Check the learner’s edition before marking</label><br>
<input id="code" autocomplete="off" placeholder="NEIGHBOR-…" maxlength="30">
<button disabled>Print guide</button>
</div>
<p id="match" role="status">Check that the code on every sheet matches this guide.</p>
<main>
<h2>Starter review · {len(rows)} marks</h2>
<p>Keep this guide separate. Allow the learner to refer to the stories and use counters. Read aloud or
scribe when helpful. Let the learner choose each response. Record support privately.</p>
<ol>{"".join(rows)}</ol>
<p>Give one mark for each matching response. Note skipped questions separately. Leave missing work
unmarked. Review this practice in a private record. It creates no Kolibri attempt.</p>
<h2>Follow up together</h2>
<p><b>Story and reading</b> · Ask which detail shows that someone helped. Revisit the innkeeper’s role
or ask the learner to act out Mina’s welcome without words.</p>
<p><b>Maths</b> · Share twelve counters among three plates. Check 3 × 4 = 12.
For five groups of three, count 15 − 12 = 3 more. Try eight counters and four plates next.</p>
<p><b>Optional alternatives</b> · Look for a need paired with an action. Twelve spoons make four groups of three.
The first plant interval gained 3 cm, the second 2 cm. Give feedback separately from the six marks.</p>
<p>Feedback ________________________________________________________________</p>
<p>Next practice _____________________________________________________________</p>
</main>
<script>
const field = document.querySelector('input'), printGuide = document.querySelector('button');
field.oninput = () => {{
  const match = field.value.trim().toUpperCase() === '{code}';
  printGuide.disabled = !match;
  document.body.classList.toggle('mismatch', !match);
  document.getElementById('match').textContent = match ? 'Edition matches.' :
    'Edition mismatch. Stop and find the guide saved with the original review.';
}};
printGuide.onclick = () => window.print();
</script></html>
"""


def archive(directory, code, page):
    if (PORTAL.resolve() in directory.resolve().parents or directory.resolve() == PORTAL.resolve()):
        raise ValueError("Keep the guide out of the public portal.")
    parent = directory / code
    parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if parent.is_symlink() or parent.stat().st_uid != os.getuid() or parent.stat().st_mode & 0o077:
        raise ValueError("Choose a private folder owned by this user.")
    # Inline local assets so an old pair of files still works after a portal update.
    page = page.replace(THEME, "")
    for name in ("home.css", "assessment.css"):
        css = (PORTAL / name).read_text(encoding="utf-8")
        page = page.replace(f'<link rel="stylesheet" href="/{name}">', f"<style>{css}</style>")
    script = (PORTAL / "assessment.js").read_text(encoding="utf-8")
    page = page.replace('<script src="/assessment.js" defer></script>', "")
    page = page.replace("</body>", f"<script>{script}</script>\n</body>")
    page = re.sub(r'<header class="online">.*?</header>', "", page)
    for name, content in (("learner.html", page), ("guide.html", guide(code))):
        path = parent / name
        if path.is_symlink():
            raise ValueError("Refusing a linked archive file.")
        if not path.exists():
            with path.open("x", encoding="utf-8") as out:
                out.write(content)
    return parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--refresh", action="store_true", help="Rebuild the public learner page from starter content")
    mode.add_argument("--check", action="store_true", help="Check that the public copy matches the starter")
    args = parser.parse_args()
    code, page = learner_page()
    if args.refresh:
        PAGE.write_text(page, encoding="utf-8")
    elif PAGE.read_text(encoding="utf-8") != page:
        parser.error("The public practice sheet is out of date. Check the source and run with --refresh.")
    elif not args.check:
        os.umask(0o077)
        print("Saved edition folder", archive(ARCHIVE, code, page))
    print("Starter paper review", code)


if __name__ == "__main__":
    main()
