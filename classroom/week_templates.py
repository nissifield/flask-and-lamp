"""Refresh the private weekly planner's offline index from the printable term pages."""
import argparse
from html import unescape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PLANNER = ROOT / "parent/learning.js"
TERMS = ("term.html", "term-two.html", "term-three.html", "term-four.html")


def single(pattern, source):
    value, = re.findall(pattern, source)
    return unescape(value.strip())


def extract(page):
    """Read the constrained, versioned markup used by the local terms."""
    source = page.read_text(encoding="utf-8")
    title = single(r"<h1>([^<]+)</h1>", source)
    weeks = re.findall(r'<section id="week-([0-9]+)"[^>]*>(.*?)</section>', source, re.S)
    if [number for number, _ in weeks] != [str(n) for n in range(1, 11)]:
        raise ValueError("Expected ten numbered weeks in " + page.name)
    rows = []
    for number, section in weeks:
        name = single(r'<h2 id="title-' + number + r'">([^<]+)</h2>', section)
        materials = single(r'<p><b>Gather</b> · ([^<]+)</p>', section)
        days = [unescape(v) for v in re.findall(r'<div class="day">.*?<h3>([^<]+)</h3>', section, re.S)]
        objective = single(r'<div class="topline"><strong>[^<]+</strong><span>([^<]+)</span>', section)
        label = f"{title} {number}"
        if (len(f"{title} · Week {number} · {objective}") > 120 or
                len(days) != 5 or len(materials) > 160 or
                any(len(f"{label} · {day}") > 120 for day in days)):
            raise ValueError("Check the number or lengths of weekly activities in " + label)
        rows.append([label, name, materials, days, title, objective])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Rewrite the generated planner index")
    args = parser.parse_args()
    rows = [item for file in TERMS for item in extract(ROOT / "portal" / file)]
    text = PLANNER.read_text(encoding="utf-8")
    start = text.index("  const templates = ")
    end = text.index("  let preview,", start)
    records = ",\n".join("    " + json.dumps(item, ensure_ascii=False) for item in rows)
    updated = text[:start] + "  const templates = [\n" + records + "\n  ];\n" + text[end:]
    if args.refresh:
        PLANNER.write_text(updated, encoding="utf-8")
    elif text != updated:
        raise SystemExit("Planner index differs. Run python3 classroom/week_templates.py --refresh")
    print(f"{len(rows)} planning weeks match the printable lessons")


if __name__ == "__main__":
    main()
