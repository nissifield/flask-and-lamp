"""Optional offline check of published editions at HEAD. Requires Poppler and Ghostscript."""
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from print_margins import inspect
from review_inventory import git, inventory

# Sample prompts and key phrases from the family-roadmap rights_register check.
SAMPLES = {
    "willow-bend": (3, "Test a fold", "at least six"),
    "harbour-lights": (1, "Count in groups of ten", "43 gulls"),
    "clockwork-fair": (1, "Count the missing tickets", "Together they make 34"),
    "mountain-mail": (1, "Read a map scale", "6 × 2 = 12 km"),
}


def pages(path):
    count = inspect(path)  # Ghostscript checks each page for blanks and 14 pt clearance.
    info = subprocess.check_output(["pdfinfo", "-f", "1", "-l", str(count), path], text=True)
    sizes = re.findall(r"Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", info)
    expected = (612, 792) if path.stem.endswith("-letter") else (595.28, 841.89)
    for number, size in enumerate(sizes, 1):
        assert all(abs(float(x) - y) < 1.1 for x, y in zip(size, expected)), (path, number, size)

    fonts = subprocess.check_output(["pdffonts", path], text=True).splitlines()[2:]
    assert fonts, path
    for row in fonts:
        fields = row.split()
        name = re.sub("^[A-Z]{6}[+]", "", fields[0])
        assert fields[-5:-3] == ["yes", "yes"], (path, "check embedded font subset", name)
        assert name.startswith(("NotoSans", "LiberationSans", "LiberationSerif")), (path, "review font", name)

    text = subprocess.check_output(["pdftotext", "-layout", path, "-"], text=True)
    result = [" ".join(p.replace("-\n", "-").split()) for p in text.removesuffix("\f").split("\f")]
    assert len(result) == count and all(result), (path, "missing searchable text")
    return result


def compare(a4, letter, name):
    for number, (first, second) in enumerate(zip(a4, letter, strict=True), 1):
        # The two-column year map wraps differently. Compare its words page by page.
        if name.endswith("teaching-year-a4.pdf"):
            first, second = sorted(first.split()), sorted(second.split())
        if first != second:
            raise ValueError(f"Check {name} against the Letter copy on page {number}")


def check_term(copies, project, size):
    prefix = "materials/terms/" + project
    learner = copies[f"{prefix}-learner-{size}.pdf"]
    guide = copies[f"{prefix}-teaching-guide-{size}.pdf"]
    assert (len(learner), len(guide)) == (21, 11), prefix
    for week in range(1, 11):
        # docs/teaching-links.html opens these pages from the offline catalogue.
        assert learner[2 * week - 1].startswith(f"WEEK {week:02} / 10"), (prefix, week)
        assert f"NOTES · WEEK {week:02}" in learner[2 * week], (prefix, week)
        assert guide[week].startswith(f"Teaching notes and answers · Week {week}"), (prefix, week)
    week, title, key = SAMPLES[project]
    assert title in learner[2 * week - 1] and key in guide[week], (prefix, "check sample")
    assert all(key not in sheet and "Teaching notes and answers" not in sheet for sheet in learner), prefix
    if project == "willow-bend":
        assert "Wednesday · Show where your steps took you." in learner[2], (prefix, "answer leak")


def main():
    report = inventory()
    revision = report["revision"]
    copies = {}
    with TemporaryDirectory() as folder:
        for name in report["pdf_sha256"]:
            path = Path(folder, name)
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(git("cat-file", "blob", revision + ":" + name))
            copies[name] = pages(path)
    pairs = 0
    for name, sheets in copies.items():
        if name.endswith("-a4.pdf"):
            compare(sheets, copies[name.removesuffix("-a4.pdf") + "-letter.pdf"], name)
            pairs += 1
    for size in ("a4", "letter"):
        for project in SAMPLES:
            check_term(copies, project, size)
        participant = copies[f"materials/pilot/participant-{size}.pdf"]
        facilitator = copies[f"materials/pilot/facilitator-{size}.pdf"]
        assert len(participant) == 1 and "PARTICIPANT · 1 OF 1" in participant[0]
        assert len(facilitator) == 4 and "FACILITATOR" not in participant[0]
        for number, sheet in enumerate(facilitator, 1):
            assert f"FACILITATOR · {number} OF 4" in sheet
    print(revision, len(copies), "PDFs,", sum(map(len, copies.values())), "pages,", pairs, "edition pairs")
    print("Physical printing, assistive reading order, independent review and permissions remain pending.")


if __name__ == "__main__":
    main()
