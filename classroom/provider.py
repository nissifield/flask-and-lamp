"""Validate, package and inspect small, offline curriculum editions."""
import argparse
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import unicodedata

MAX_BYTES = 128 * 1024
BUNDLE = {"schema", "id", "version", "publisher", "title", "rights", "lessons", "tutoring"}
COLLECTION = {"schema", "id", "publisher", "title", "units"}
PUBLICATION = {"collection", "prerequisites", "changes", "print"}
LESSON = {"id", "title", "objective", "instructions", "materials", "assessment"}
ID = re.compile(r"[a-z][a-z0-9-]{0,63}")
VERSION = re.compile(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}")
# Reject obvious private data even when pasted into a public prose field.
# Editorial review is still needed to spot ordinary names and unlabelled records.
UNSAFE = re.compile(
    r"[<>@]|://|\b(?:mailto|javascript|data|file|tel|sms):|\bwww\."
    r"|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b"
    r"|\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b|(?:\d[ .()-]*){9}"
    r"|\b(?:bearer\s+|password|secret|token|api[ _-]?key|private[ _-]?key)\b"
    r"|\b(?:learner|student|child|name|address|phone|dob|grade|score|answer|correct|solution)"
    r"(?:[ _-]?(?:name|id|key))?\s*[:=]|\b(?:gh[pousr]_|github_pat_|sk-)[a-z0-9_-]{12,}",
    re.IGNORECASE,
)


def fields(obj, keys, label):
    if type(obj) is not dict or obj.keys() != keys:
        raise ValueError(f"Check the required and permitted fields in {label}.")


def text(value, limit, label, *, private=False):
    if (type(value) is not str or not value.strip() or len(value) > limit
            or not value.isprintable()):
        raise ValueError(f"Use one line of 1 to {limit} printable characters for {label}.")
    if not private and UNSAFE.search(unicodedata.normalize("NFKC", value)):
        raise ValueError(f"Use plain public text in {label}. Check links, contact details, keys and records.")


def items(values, count, size, label):
    if type(values) is not list or len(values) > count:
        raise ValueError(f"Expected a list of up to {count} items for {label}.")
    for value in values:
        text(value, size, label)


def encoded(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def version(value):
    if type(value) is not str or not VERSION.fullmatch(value):
        raise ValueError("Use a numbered version such as 1.0.0.")
    return tuple(map(int, value.split(".")))


def publication(pack):
    info = pack["publication"]
    fields(info, PUBLICATION, "the unit publication")
    if type(info["collection"]) is not str or not ID.fullmatch(info["collection"]):
        raise ValueError("Invalid collection ID.")
    if type(info["print"]) is not bool:
        raise ValueError("Specify whether printing is permitted.")
    items(info["prerequisites"], 12, 64, "prerequisites")
    required = info["prerequisites"]
    if (len(set(required)) != len(required) or pack["id"] in required
            or any(not ID.fullmatch(identifier) for identifier in required)):
        raise ValueError("Use unique prerequisite unit IDs.")
    changes = info["changes"]
    if type(changes) is not list or not 1 <= len(changes) <= 30:
        raise ValueError("Include 1 to 30 edition notes.")
    previous = ()
    for change in changes:
        fields(change, {"version", "note"}, "an edition note")
        current = version(change["version"])
        if previous >= current:
            raise ValueError("Use distinct editions in increasing order.")
        previous = current
        text(change["note"], 240, "the edition note")
    if changes[-1]["version"] != pack["version"]:
        raise ValueError("End the edition history with the supplied version.")


def validate(pack):
    """Return the validated dictionary without modifying it. Errors contain no supplied values."""
    extra = type(pack) is dict and "publication" in pack
    fields(pack, BUNDLE | {"publication"} if extra else BUNDLE, "the curriculum")
    if type(pack["schema"]) is not int or pack["schema"] != 1:
        raise ValueError("Choose curriculum schema 1.")
    if type(pack["id"]) is not str or not ID.fullmatch(pack["id"]):
        raise ValueError("Invalid curriculum ID.")
    version(pack["version"])
    if extra:
        publication(pack)
    for field, limit in (("publisher", 100), ("title", 160), ("rights", 500)):
        text(pack[field], limit, field)
    items(pack["tutoring"], 12, 400, "optional tutoring")
    if type(pack["lessons"]) is not list or not 1 <= len(pack["lessons"]) <= 100:
        raise ValueError("Supply 1 to 100 lessons.")
    seen = set()
    for lesson in pack["lessons"]:
        fields(lesson, LESSON, "a lesson")
        key = lesson["id"]
        if type(key) is not str or not ID.fullmatch(key) or key in seen:
            raise ValueError("Every lesson needs a valid, unique ID.")
        seen.add(key)
        for field, limit in (("title", 160), ("objective", 400), ("instructions", 4000)):
            text(lesson[field], limit, field)
        items(lesson["materials"], 30, 200, "materials")
        items(lesson["assessment"], 25, 600, "assessment prompts")
    if len(encoded(pack)) > MAX_BYTES:
        raise ValueError("Split the curriculum into files of at most 128 KiB.")
    return pack


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated field in the file.")
    return obj


def _decode(raw):
    try:
        if type(raw) is str:
            raw = raw.encode()
        if type(raw) is not bytes or len(raw) > MAX_BYTES:
            raise ValueError("Use a UTF-8 JSON file of at most 128 KiB.")
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("Expected a readable UTF-8 JSON document.") from error


def loads(raw):
    """Read a size-limited, data-only bundle from bytes or text."""
    return validate(_decode(raw))


def load_public(raw):
    """Keep schema 1 intact. A collection only groups independently versioned packs."""
    data = _decode(raw)
    if type(data) is not dict or data.get("schema") != "collection-1":
        return validate(data)
    fields(data, COLLECTION, "the collection")
    if type(data["id"]) is not str or not ID.fullmatch(data["id"]):
        raise ValueError("Invalid collection ID.")
    text(data["publisher"], 100, "publisher")
    text(data["title"], 160, "collection title")
    if type(data["units"]) is not list or not 1 <= len(data["units"]) <= 12:
        raise ValueError("Supply 1 to 12 units.")
    seen = set()
    for pack in data["units"]:
        validate(pack)
        info = pack.get("publication")
        if not info or info["collection"] != data["id"] or pack["publisher"] != data["publisher"]:
            raise ValueError("Each unit must match the collection ID and publisher.")
        if pack["id"] in seen:
            raise ValueError("Duplicate unit ID. Supply exactly one edition per unit.")
        if not set(info["prerequisites"]) <= seen:
            raise ValueError("List each prerequisite unit before the unit that uses it.")
        seen.add(pack["id"])
    if len(encoded(data)) > MAX_BYTES:
        raise ValueError("Split the collection into files of at most 128 KiB.")
    return data


def fingerprint(pack):
    return hashlib.sha256(encoded(pack)).hexdigest()


def check_print(pack):
    if not pack.get("publication", {}).get("print", True):
        raise ValueError("This edition is for on-screen review only. Do not print or export it.")


def worksheet(pack):
    """Reprint from the original unit, without replacing the installed edition."""
    check_print(pack)
    pages = []
    code = fingerprint(pack)
    for lesson in pack["lessons"]:
        materials = "".join(f'<li>{escape(item)}</li>' for item in lesson["materials"])
        prompts = "".join(f'<li>{escape(item)}<hr></li>' for item in lesson["assessment"])
        pages.append(f"""<section>
<p>{escape(pack["publisher"])} · {escape(pack["title"])} · {pack["id"]} v{pack["version"]} / {lesson["id"]}</p>
<h1>{escape(lesson["title"])}</h1><p>{escape(lesson["objective"])}</p>
<ul>{materials}</ul><p>{escape(lesson["instructions"])}</p><ol>{prompts}</ol>
<p>{escape(pack["rights"])}</p><small>Edition check · {code}</small></section>""")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Learner worksheets · {escape(pack["title"])}</title>
<style>body {{width:min(90%,44rem);margin:auto;font:1rem/1.5 system-ui;overflow-wrap:anywhere}}
section+section {{break-before:page}} li {{break-inside:avoid}} hr {{margin-top:3em}}</style>
{''.join(pages)}</html>
"""


def template(pack):
    # Tie private answers to this exact set of prompts, even after an accidental in-place edit.
    return {"edition": fingerprint(pack),
            "answers": {lesson["id"]: [""] * len(lesson["assessment"]) for lesson in pack["lessons"]}}


def guide(pack, private):
    check_print(pack)
    fields(private, {"edition", "answers"}, "the adult guide")
    expected = template(pack)
    if private["edition"] != expected["edition"]:
        raise ValueError("The guide belongs to a different edition. Check the original package.")
    fields(private["answers"], expected["answers"].keys(), "the adult answers")
    pages = []
    for lesson in pack["lessons"]:
        key = lesson["id"]
        responses = private["answers"][key]
        if type(responses) is not list or len(responses) != len(lesson["assessment"]):
            raise ValueError("Supply one answer or marking note for every prompt.")
        pages.append(f'<h2>{key} · {escape(lesson["title"])}</h2><p>{escape(lesson["objective"])}</p><ol>')
        for prompt, answer in zip(lesson["assessment"], responses):
            text(answer, 1200, "each marking note", private=True)
            pages.append(f"<li>{escape(prompt)}<p>{escape(answer)}</p></li>")
        pages.append("</ol>")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Adult guide · {escape(pack['title'])}</title>
<style>body {{ width:min(90%,44rem); margin:auto; font:1rem/1.5 system-ui; overflow-wrap:anywhere }}
li {{ break-inside:avoid }} h2 {{ break-after:avoid }}</style>
<p>Private adult guide · {escape(pack['publisher'])} · {pack['id']} · {pack['version']}</p>
<h1>{escape(pack['title'])}</h1>
<p>{escape(pack['rights'])}</p>
<small>Edition check · {expected["edition"]}</small>
{''.join(pages)}
</html>
"""


def read(path):
    with path.open("rb") as source:
        return source.read(MAX_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for action in ("inspect", "build", "template", "guide", "worksheet"):
        mode = modes.add_parser(action)
        mode.add_argument("source", type=Path)
        mode.add_argument("--unit", help="Select a unit by ID from a collection")
        if action == "guide":
            mode.add_argument("answers", type=Path)
        if action != "inspect":
            mode.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        pack = load_public(read(args.source))
        if args.unit:
            selected = [u for u in pack.get("units", []) if u["id"] == args.unit]
            if not selected:
                raise ValueError("Choose a unit ID listed in this collection.")
            pack = selected[0]
        if args.mode == "inspect":
            print(pack["publisher"], "·", pack["title"], "·", pack["id"])
            for unit in pack.get("units", [pack]):
                print(unit["title"], "·", unit["id"], unit["version"], "·", fingerprint(unit))
                print(unit["rights"])
                if "publication" in unit:
                    info = unit["publication"]
                    print("Printing allowed" if info["print"] else "Screen review only")
                    print("Prerequisites", ", ".join(info["prerequisites"]) or "none")
                    for change in info["changes"]:
                        print(change["version"], "·", change["note"])
                print(len(unit["lessons"]), "lessons ·", len(unit["tutoring"]), "optional tutoring choices")
                for lesson in unit["lessons"]:
                    print(lesson["id"], "·", lesson["title"], "·", len(lesson["assessment"]), "prompts")
            return
        if args.mode == "build":
            content = encoded(pack)
        elif "units" in pack:
            raise ValueError("Select one unit with --unit before preparing sheets or guides.")
        elif args.mode == "worksheet":
            content = worksheet(pack).encode()
        else:
            target = args.destination.resolve()
            if (Path(__file__).resolve().parents[1] in target.parents
                    or any((p / ".git").exists() for p in target.parents)):
                raise ValueError("Keep private guides and drafts outside the project and Git.")
            content = (encoded(template(pack)) if args.mode == "template"
                       else guide(pack, _decode(read(args.answers))).encode())
        os.umask(0o077)
        with args.destination.open("xb") as out:
            out.write(content)
        print("Saved", args.mode, "·", pack["id"], pack.get("version", "collection"))
    except FileExistsError:
        parser.exit(1, "Choose a new output path. Existing files are preserved.\n")
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    except OSError:
        parser.exit(1, "Check the input, output folder, permissions and available storage.\n")


if __name__ == "__main__":
    main()
