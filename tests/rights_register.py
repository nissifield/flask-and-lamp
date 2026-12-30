"""Offline attribution and teaching sample checks. No permission inference."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

from review_inventory import git, inventory


# A changed or truncated licence in the reviewed revision also needs attention.
LICENCES = {
    "android/NOTICE": "1630408faf3151c85e609a2c45349c2943efa7180f2db858f78c8b00d65d2503",
    "LICENSE": "0d96a4ff68ad6d4b6f1f30f713b18d5184912ba8dd389f86aa7710db079abcb0",
    "LICENSES/CC-BY-SA-4.0.txt": "28a9529c7d0bb4dc51f4bf5c116a3d16ef247a052f7591466768ddf563fd1cf5",
}
DECODER_URL = "https://repo.maven.apache.org/maven2/com/google/zxing/core/3.5.3/core-3.5.3.jar"
DECODER_SHA256 = "8d8064c1636fdaef7189dd9055c7d59950a8940a12f2293956446ec3c109fd82"

KEYS = set("software lessons channel art film liberation noto decoder classroom feeds zenande zanele seed hardware".split())
BOOKS = {
    "zenande": "c0f6535c46a752a58ac7224d4d6a6fd5",
    "zanele": "d1e3f4a5b8375358bf45b945de9e6030",
    "seed": "910d41b30d9b5891bcdf483c30c84272",
}
SAMPLES = {
    "willow-bend": ("term", 3, "Test a fold", "at least six"),
    "harbour-lights": ("term-two", 1, "Count in groups of ten", "43 gulls"),
    "clockwork-fair": ("term-three", 1, "Count the missing tickets", "Together they make 34"),
    "mountain-mail": ("term-four", 1, "Read a map scale", "6 × 2 = 12 km"),
}


def check_licences(files):
    for name, expected in LICENCES.items():
        if files.get(name) != expected:
            raise ValueError("Review changed licence text in " + name)


def check_decoder(build, route):
    pins = re.findall(r'([0-9a-f]{64})  \$zxing"', build)
    if (pins != [DECODER_SHA256] or DECODER_URL not in build.split()
            or not route.startswith("ZXing Core 3.5.3 ")):
        raise ValueError("Review changed QR decoder version, source or checksum")


def entries(text):
    rows = {}
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith(("| Key ", "| ---")):
            continue
        key, route, credit, terms, question = [s.strip() for s in line.strip("|").split("|")]
        if key in rows or not all((route, credit, terms, question)):
            raise ValueError("Check scope, attribution, terms and missing evidence for " + key)
        # The review is still pending even for components with a licence lead.
        rows[key] = dict(route=route, credit=credit, terms=terms, pending=question)
    if rows.keys() != KEYS:
        raise ValueError("Check the register for missing or changed review items")
    return rows


def fonts(payload):
    lines = subprocess.check_output(["pdffonts", "-"], input=payload).decode().splitlines()[2:]
    found = {}
    for line in lines:
        fields = line.split()
        name = re.sub("^[A-Z]{6}[+]", "", fields[0])
        if fields[-5:-3] != ["yes", "yes"]:
            raise ValueError("Review font embedding and subsetting for " + name)
        family = re.fullmatch("(NotoSans(?:Mono)?|Liberation(?:Sans|Serif))(?:-Regular|-Bold|-Italic|-SemiBold)?", name)
        if not family:
            raise ValueError("Add font evidence for " + name)
        found[name] = "noto" if name.startswith("Noto") else "liberation"
    if not found:
        raise ValueError("Review PDF without detectable fonts")
    return found


def locate(text, phrase):
    pages = [i for i, page in enumerate(text.split("\f"), 1) if phrase in " ".join(page.split())]
    if len(pages) != 1:
        raise ValueError("Check the teaching sample and any changed editions for " + phrase)
    return pages[0]


def trace():
    result = inventory()
    revision = result["revision"]

    def read(name):
        return git("cat-file", "blob", revision + ":" + name)

    register_bytes = read("docs/rights-register.md")
    result["register_sha256"] = sha256(register_bytes).hexdigest()
    register = register_bytes.decode("utf-8")
    result["review"] = entries(register)
    # Never mistake a successful cross-check for a permission decision.
    for bad in (register.replace("| ZXing authors and [bundled notice](../android/NOTICE) |", "|  |"),
                register.replace("| seed |", "| missing |")):
        try:
            entries(bad)
        except ValueError:
            continue
        raise AssertionError("Accepted missing credit or an unregistered book")
    tracked = git("ls-tree", "-r", "--name-only", revision).decode().splitlines()
    media = {}
    for path in tracked:
        suffix = Path(path).suffix.lower()
        if suffix in (".woff", ".woff2", ".ttf", ".otf"):
            raise ValueError("Review separately distributed font " + path)
        if suffix in (".svg", ".webp", ".jpg", ".jpeg", ".png", ".gif", ".ico", ".mp4", ".vtt", ".webm",
                      ".mp3", ".wav", ".ogg") or path.endswith("/drawable/lamp.xml"):
            media[path] = dict(key="film" if path.startswith("docs/demo/") else "art",
                               sha256=sha256(read(path)).hexdigest())
    build = read("android/build.sh").decode()
    if "portal/lamp.svg" not in media or "../portal/lamp.svg bridge.js NOTICE" not in build:
        raise ValueError("Check parent branding")
    result["media"] = media
    result["licence_sha256"] = {name: sha256(read(name)).hexdigest() for name in LICENCES}
    check_licences(result["licence_sha256"])
    check_decoder(build, result["review"]["decoder"]["route"])
    result["decoder"] = dict(source=DECODER_URL, jar_sha256=DECODER_SHA256,
                             notice_sha256=result["licence_sha256"]["android/NOTICE"])
    installer = read("classroom/install.py").decode()
    assessment = read("portal/assessment.js").decode()
    result["book_channel"] = re.search('BOOKS = "([0-9a-f]{32})"', installer)[1]
    result["books"] = {}
    for name, identifier in BOOKS.items():
        credit = re.search(r"\['" + identifier + r"', '([^']+)'\]", assessment)
        if identifier not in installer or not credit or not credit[1].strip():
            raise ValueError("Check installed book reference and attribution for " + name)
        result["books"][name] = dict(node=identifier, credited=credit[1], edition="unverified")
    if set(re.findall("[0-9a-f]{32}", installer)) != set(BOOKS.values()) | {result["book_channel"]}:
        raise ValueError("Review changes to fetched resources")
    result["pdf_fonts"] = {name: fonts(read(name)) for name in result["pdf_sha256"]}
    samples = {}
    for slug, (source, week, prompt, key) in SAMPLES.items():
        path = "portal/" + source + ".html"
        html = read(path).decode().split(f'<section id="week-{week}"')[1].split("</section>")[0]
        if prompt not in html or key not in html:
            raise ValueError("Check teaching source for " + slug)
        copies = {}
        for role, phrase in [("learner", prompt), ("teaching-guide", key)]:
            files = [f"materials/terms/{slug}-{role}-{size}.pdf" for size in ("a4", "letter")]
            if slug == "willow-bend":
                files.append(f"materials/practice/bridges-week-{role}.pdf")
            for name in files:
                text = subprocess.check_output(["pdftotext", "-layout", "-", "-"], input=read(name)).decode()
                copies[name] = locate(text, phrase)
                # Simulate a missing correction in a reprinted answer guide.
                if role == "teaching-guide":
                    try:
                        locate(" ".join(text.split()).replace(phrase, "fictional error"), phrase)
                    except ValueError:
                        continue
                    raise AssertionError("Accepted a changed key without review")
        samples[slug] = dict(source=path, week=week, title=prompt, page_numbers=copies)
    result["teaching_samples"] = samples
    return result


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--json"]):
        raise SystemExit("Use --json or no arguments")
    report = trace()
    if sys.argv[1:]:
        print(json.dumps(report, sort_keys=True, indent=2))
    else:
        print(len(report["pdf_fonts"]), "PDF font inventories,", len(report["media"]), "media assets,",
              len(report["books"]), "book references, decoder notice and four teaching samples checked.")
        print("Package permissions and independent educational review remain pending.")
