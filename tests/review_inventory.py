"""Check the committed review inputs. Use --json to write a local inventory to stdout."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = ["docs/australia.html", "docs/victoria-plan.html", "docs/creek-study.html",
         "docs/evidence-review.html", "docs/teaching-links.html", "docs/state-review.html",
         "docs/learning-sequence.html", "materials/planning/teaching-year-a4.pdf",
         "materials/families/learning-coop.pdf"]

FILES += [f"materials/terms/{project}-{book}-a4.pdf"
          for project in ("willow-bend", "harbour-lights", "clockwork-fair", "mountain-mail")
          for book in ("learner", "teaching-guide")]
FILES.append("CREDITS.html")


KITS = {
    "materials/pilot/australia.zip": FILES,
    "materials/pilot/bridge-kit.zip": [
        "START.txt", "docs/bridge-pilot.html", "materials/planning/family-week.pdf",
        "materials/practice/bridges-week-learner.pdf",
        "materials/practice/bridges-week-teaching-guide.pdf",
        "materials/pilot/bridge-replacement.pdf", "materials/pilot/facilitator-a4.pdf",
        "materials/pilot/facilitator-letter.pdf", "materials/pilot/participant-a4.pdf",
        "materials/pilot/participant-letter.pdf", "docs/pilot-scorecard.html", "CREDITS.html",
    ],
}

# The bridge introduction exists only inside the published archive.
INTRO = "67d495bafff3cb8207ee9117e966fd747a69163384cb13fe8baaa1a4a540fd46"


def contents(payload, names, read):
    with ZipFile(BytesIO(payload)) as archive:
        if archive.namelist() != names:
            raise ValueError("Unexpected archive members or order")
        result = {}
        for entry in archive.infolist():
            name = entry.filename
            if entry.file_size > 16 * 1024 * 1024:
                raise ValueError("Unexpected file size")
            expected = INTRO if name == "START.txt" else sha256(read(name)).hexdigest()
            if sha256(archive.read(entry)).hexdigest() != expected:
                raise ValueError(f"Refresh the archived copy of {name}")
            result[name] = expected
        return result


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def inventory():
    revision = git("rev-parse", "HEAD").decode().strip()
    # Read only the recorded revision, even when the developer has local drafts.
    def read(name):
        return git("cat-file", "blob", revision + ":" + name)

    paths = git("ls-tree", "-r", "--name-only", revision, "--", "materials").decode().splitlines()
    if {p for p in paths if p.endswith(".zip")} != set(KITS):
        raise ValueError("Check which offline kits belong in the review")
    pdfs = {p: sha256(read(p)).hexdigest() for p in paths if p.endswith(".pdf")}
    if not pdfs:
        raise ValueError("No published PDFs found")
    archives = {}
    for name, files in KITS.items():
        payload = read(name)
        archives[name] = dict(sha256=sha256(payload).hexdigest(), members=contents(payload, files, read))
    images = re.findall(r"^ +image: (\S+)$", read("compose.yaml").decode(), re.M)
    if len(images) != 2 or any(not re.fullmatch(r"[^@ ]+@sha256:[0-9a-f]{64}", s) for s in images):
        raise ValueError("Verify the classroom image pins")
    apps = {}
    for folder, role in [("android", "parent"), ("child", "child")]:
        manifest = ElementTree.fromstring(read(folder + "/AndroidManifest.xml"))
        prefix = "{http://schemas.android.com/apk/res/android}"
        if manifest.attrib["package"] != "org.flaskandlamp." + role:
            raise ValueError(f"Unexpected {role} package")
        apps[role] = dict(package=manifest.attrib["package"], version=manifest.attrib[prefix+"versionName"],
                          code=int(manifest.attrib[prefix+"versionCode"]))
    return dict(revision=revision, images=images, apps=apps, pdf_sha256=pdfs, archives=archives)


def test_archives():
    for entries in [[], [("sheet", b"stale")], [("sheet", b"correct"), ("private", b"excluded")]]:
        fixture = BytesIO()
        with ZipFile(fixture, "w") as archive:
            for name, value in entries:
                archive.writestr(name, value)
        try:
            contents(fixture.getvalue(), ["sheet"], lambda _: b"correct")
        except ValueError:
            continue
        raise AssertionError("Accepted an invalid fictional archive")


if __name__ == "__main__":
    test_archives()
    result = inventory()
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(result, sort_keys=True, indent=2))
    elif sys.argv[1:]:
        raise SystemExit("Use --json or no arguments")
    else:
        print(result["revision"], len(result["pdf_sha256"]), "PDFs, two kits, both apps and image pins checked")
