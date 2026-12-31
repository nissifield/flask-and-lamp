"""Prepare and check optional, reviewed free-only repositories without a network."""
import argparse
from datetime import datetime, timezone, date
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

import provider

CATALOGUE = "catalogue.json"
SIGNATURE = "catalogue.sig"
RECEIPT = "receipt.json"
LICENCES = ("CC-BY-4.0", "CC-BY-SA-4.0", "CC0-1.0")
PERMISSIONS = "Free access and redistribution permitted"
MAX_ITEMS = 48
MAX_APPROVAL_DAYS = 90


def default_trust():
    return Path.home() / ".config/flask-and-lamp/free-sources"


def _need(ok, message):
    if not ok:
        raise ValueError(message)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _today():
    return datetime.now(timezone.utc).date()


def _folder(path):
    folder = Path(path).absolute()
    _need(folder.is_dir() and folder.resolve(strict=True) == folder,
          "Select the folder directly. Links and missing folders cannot be used.")
    return folder


def _separate(a, b):
    _need(not a.is_relative_to(b) and not b.is_relative_to(a),
          "Use separate folders for the repository, local approvals and output.")


def _read(path, limit=provider.MAX_BYTES):
    # Opening a named pipe must not hang the desktop. Do not follow a link
    # substituted between listing the folder and reading a verified file.
    def opener(name, flags):
        return os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK)

    with open(path, "rb", opener=opener) as f:
        info = os.fstat(f.fileno())
        _need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= limit,
              "Use only regular files of the permitted size. Links and empty files are blocked.")
        data = f.read(limit + 1)
        _need(len(data) == info.st_size, "A file changed while being read. Check the copy.")
        return data


def _names(folder):
    names = set()
    for path in folder.iterdir():
        _need(len(names) < MAX_ITEMS + 3 and stat.S_ISREG(path.lstat().st_mode),
              "Remove extra folders, links or files. Only complete flat repositories are supported.")
        names.add(path.name)
    return names


def _id(value):
    _need(isinstance(value, str) and provider.ID.fullmatch(value)
          and value not in {"catalogue", "receipt"}, "Check the repository or pack ID.")
    return value


def _fingerprint(value):
    _need(isinstance(value, str) and re.fullmatch("[A-F0-9]{40}", value),
          "Check the independently confirmed publisher key fingerprint.")
    return value


def _catalogue(raw):
    """Check all declarations, including unselected items, before any pack I/O."""
    cat = provider._decode(raw)
    provider.fields(cat, {"format", "repository", "publisher", "revision", "free_only", "items"},
                    "the complete catalogue")
    _need(cat["format"] == "free-repository-1" and cat["free_only"] is True,
          "Only dedicated free repositories qualify. Mixed or unclassified catalogues are blocked.")
    _id(cat["repository"])
    provider.version(cat["revision"])
    provider.text(cat["publisher"], 100, "publisher")
    _need(type(cat["items"]) is list and 1 <= len(cat["items"]) <= MAX_ITEMS,
          "Provide a complete catalogue of 1 to 48 packs or collections.")
    seen = set()
    for item in cat["items"]:
        provider.fields(item, {"id", "title", "version", "bytes", "sha256", "access", "redistribute",
                               "dependencies", "licence", "notice"}, "each catalogue entry")
        _need(item["access"] == "free" and item["redistribute"] is True
              and item["licence"] in LICENCES,
              "The whole repository is blocked. Every offer needs free access and redistribution rights.")
        _need(item["dependencies"] == [], "External dependencies are blocked, even for a free pack.")
        _need(_id(item["id"]) not in seen, "List each pack or collection only once.")
        seen.add(item["id"])
        provider.version(item["version"])
        provider.text(item["title"], 160, "title")
        provider.text(item["notice"], 360, "attribution and notices")
        _need(type(item["bytes"]) is int and 0 < item["bytes"] <= provider.MAX_BYTES
              and isinstance(item["sha256"], str) and re.fullmatch("[0-9a-f]{64}", item["sha256"]),
              "Check the catalogue file sizes and SHA-256 digests.")
    return cat


def _public_key(key):
    # A successful detached signature verifies one signer. It does not prove
    # that a reviewer's export contains only public key material.
    with tempfile.TemporaryDirectory() as home:
        try:
            result = subprocess.run(["/usr/bin/gpg", "--no-options", "--homedir", home, "--batch",
                                     "--no-tty", "--no-autostart", "--with-colons", "--import-options",
                                     "show-only", "--dry-run", "--import"], input=key,
                                    capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValueError("Install GnuPG to review the publisher key.") from exc
    records = [line.split(b":", 1)[0] for line in result.stdout.splitlines()]
    _need(result.returncode == 0 and records.count(b"pub") == 1
          and b"sec" not in records and b"ssb" not in records,
          "Export just one publisher public key. Never copy secret keys into an approval.")


def _signature(raw, signature, key, fingerprint):
    # Use an isolated, pinned public key only. Never use a key from the bundle
    # or the family's GnuPG home. Require a single binary detached signature.
    with tempfile.TemporaryDirectory() as home:
        folder = Path(home)
        (folder / "publisher.gpg").write_bytes(key)
        (folder / SIGNATURE).write_bytes(signature)
        check = "/usr/bin/gpgv" if Path("/usr/bin/gpgv").is_file() else "/usr/bin/gpgv2"
        try:
            result = subprocess.run([check, "--homedir", home, "--keyring", str(folder / "publisher.gpg"),
                                     "--status-fd", "1", str(folder / SIGNATURE), "-"],
                                    input=raw, capture_output=True, timeout=10, cwd=folder)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValueError("Cannot check the signature. Check that gpgv is installed.") from exc
    status = [line.split() for line in result.stdout.splitlines() if line.startswith(b"[GNUPG:] ")]
    good = [s for s in status if s[1:2] == [b"VALIDSIG"]]
    _need(result.returncode == 0 and len(good) == 1 and len(good[0]) == 12
          and good[0][-1] == fingerprint.encode() and good[0][-2] == b"00"
          and not any(s[1] in (b"EXPKEYSIG", b"EXPSIG", b"REVKEYSIG", b"KEYEXPIRED") for s in status),
          "The publisher signature is missing, expired or does not match the approved key.")


def _approval(cat, raw, signature, trust):
    try:
        entry = _folder(trust / cat["repository"])
        approval = provider._decode(_read(entry / "approval.json"))
        key = _read(entry / "publisher.gpg")
    except (OSError, ValueError) as exc:
        raise ValueError("No independent local approval for this repository. Ask the reviewer for an update.") from exc
    provider.fields(approval, {"format", "repository", "revision", "fingerprint", "key_sha256",
                               "catalogue_sha256", "signature_sha256", "from", "expires"},
                    "the independent review")
    _need(approval["format"] == "free-approval-1" and approval["repository"] == cat["repository"]
          and approval["revision"] == cat["revision"] and approval["key_sha256"] == _sha(key)
          and approval["catalogue_sha256"] == _sha(raw) and approval["signature_sha256"] == _sha(signature),
          "The catalogue, signature or key differs from the local review. Request a new approval.")
    try:
        start, end = (date.fromisoformat(approval[field]) for field in ("from", "expires"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Check the dates in the local approval.") from exc
    _need(start <= _today() < end and (end - start).days <= MAX_APPROVAL_DAYS,
          "The local approval has expired or is not yet valid. Check the date and refresh the approval.")
    _signature(raw, signature, key, _fingerprint(approval["fingerprint"]))
    return approval["expires"]


def rights(licence, notice):
    return f"{PERMISSIONS}. {licence}. {notice}"


def _validate_pack(pack, cat, item):
    _need(pack["publisher"] == cat["publisher"] and pack["id"] == item["id"]
          and pack["title"] == item["title"]
          and pack.get("version", cat["revision"]) == item["version"],
          "This pack does not match its catalogue entry.")
    for unit in pack.get("units", [pack]):
        _need(unit["rights"] == rights(item["licence"], item["notice"]),
              "Check the redistribution notice in every pack and unit.")
        _need(not unit.get("publication") or "units" in pack,
              "Keep a collection and its prerequisite units together.")


def _receipt(cat, digest, selected):
    receipt = dict(format="free-selection-1", repository=cat["repository"],
                   revision=cat["revision"], publisher=cat["publisher"], catalogue_sha256=digest,
                   included=[i for i in cat["items"] if i["id"] in selected],
                   excluded=[i["id"] for i in cat["items"] if i["id"] not in selected])
    return (json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def _inspect(path, trust, bundle=False):
    folder = _folder(path)
    trust = Path(trust or default_trust()).absolute()
    _separate(folder, trust)
    names = _names(folder)
    required = {CATALOGUE, SIGNATURE} | ({RECEIPT} if bundle else set())
    _need(required <= names, "Choose a complete signed bundle." if bundle else "Choose a complete signed source.")
    raw = _read(folder / CATALOGUE)
    cat = _catalogue(raw)
    signature = _read(folder / SIGNATURE, 8192)
    expiry = _approval(cat, raw, signature, trust)
    all_ids = {item["id"] for item in cat["items"]}
    selected = {i for i in all_ids if i + ".json" in names}
    _need(selected and (bundle or selected == all_ids)
          and names == required | {i + ".json" for i in selected},
          "Unexpected or missing files. Use the exact reviewed repository or bundle.")
    if bundle:
        _need(_read(folder / RECEIPT) == _receipt(cat, _sha(raw), selected),
              "The receipt does not match the approved selection. Make a fresh copy.")
    items = []
    for item in cat["items"]:
        if item["id"] in selected:
            data = _read(folder / (item["id"] + ".json"))
            _need(len(data) == item["bytes"] and _sha(data) == item["sha256"],
                  "A resource changed after review. Obtain a fresh copy.")
            _validate_pack(provider.load_public(data), cat, item)
            items.append(dict(item, publisher=cat["publisher"], permissions=PERMISSIONS, text=data.decode()))
    _need(_names(folder) == names, "The source changed during inspection. Try again.")
    preview = dict(repository=cat["repository"], publisher=cat["publisher"], revision=cat["revision"],
                   catalogue_sha256=_sha(raw), expires=expiry, items=items, excluded=sorted(all_ids - selected))
    return preview, raw, signature


def inspect_source(path, *, trust=None):
    return _inspect(path, trust)[0]


def inspect_bundle(path, *, trust=None):
    return _inspect(path, trust, bundle=True)[0]


def _save(path, data):
    stream = path.open("xb")
    try:
        with stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        path.unlink(missing_ok=True)
        raise


def build(source, selected_ids, destination, *, expected=None, trust=None):
    """Validate everything first, then publish only the selected verified bytes."""
    preview, raw, signature = _inspect(source, trust)
    _need(expected is None or preview == expected, "The review changed. Preview this repository again.")
    ids = list(selected_ids)
    selected = set(ids)
    _need(selected and len(ids) == len(selected) and selected <= {i["id"] for i in preview["items"]},
          "Choose one or more distinct editions from the reviewed source.")
    output = Path(destination).absolute()
    _folder(output.parent)
    _separate(output, _folder(source))
    _separate(output, Path(trust or default_trust()).absolute())
    _need(not os.path.lexists(output), "Choose a new folder. Existing kits will be kept.")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".resources-") as name:
        stage = Path(name)
        _save(stage / CATALOGUE, raw)
        _save(stage / SIGNATURE, signature)
        _save(stage / RECEIPT, _receipt(_catalogue(raw), _sha(raw), selected))
        for item in preview["items"]:
            if item["id"] in selected:
                _save(stage / (item["id"] + ".json"), item["text"].encode())
        result = inspect_bundle(stage, trust=trust)
        _need(not os.path.lexists(output), "The destination is already in use.")
        stage.rename(output)
    return result


def catalogue(folder, repository, revision, licence, notice):
    """Publisher prepares a single complete revision for external signing."""
    folder = _folder(folder)
    items = []
    publisher = None
    for name in sorted(_names(folder)):
        raw = _read(folder / name)
        pack = provider.load_public(raw)
        _need(name == pack["id"] + ".json", "Name every file after its pack or collection ID.")
        item = dict(id=pack["id"], title=pack["title"], version=pack.get("version", revision),
                    bytes=len(raw), sha256=_sha(raw), access="free", redistribute=True,
                    dependencies=[], licence=licence, notice=notice)
        _validate_pack(pack, dict(publisher=pack["publisher"], revision=revision), item)
        if items:
            _need(pack["publisher"] == publisher, "Use one publisher per repository.")
        publisher = pack["publisher"]
        items.append(item)
    _need(items, "Add one or more public files.")
    raw = provider.encoded(dict(format="free-repository-1", repository=repository, revision=revision,
                                publisher=publisher, free_only=True, items=items))
    _catalogue(raw)
    _save(folder / CATALOGUE, raw)
    return _sha(raw)


def approve(source, trust, key_path, fingerprint, digest, expires):
    """Record a reviewer's explicit decision in a new independent approval entry."""
    source = _folder(source)
    trust = _folder(trust)
    _separate(source, trust)
    raw = _read(source / CATALOGUE)
    _need(_sha(raw) == digest, "The catalogue differs from the reviewer's recorded digest.")
    cat = _catalogue(raw)
    repo = cat["repository"]
    signature = _read(source / SIGNATURE, 8192)
    key = _read(Path(key_path))
    _public_key(key)
    _signature(raw, signature, key, _fingerprint(fingerprint))
    approval = {"format": "free-approval-1", "repository": repo, "revision": cat["revision"],
                "fingerprint": fingerprint, "key_sha256": _sha(key), "catalogue_sha256": digest,
                "signature_sha256": _sha(signature), "from": _today().isoformat(), "expires": expires}
    output = trust / repo
    _need(not os.path.lexists(output), "Use a fresh review folder. The existing approval was kept.")
    with tempfile.TemporaryDirectory(dir=trust) as tmp:
        entry = Path(tmp) / repo
        entry.mkdir(mode=0o700)
        _save(entry / "publisher.gpg", key)
        _save(entry / "approval.json", provider.encoded(approval))
        inspect_source(source, trust=tmp)
        entry.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    publish = actions.add_parser("catalogue", help="Prepare a complete catalogue for publisher signing")
    publish.add_argument("source", type=Path)
    publish.add_argument("repository")
    publish.add_argument("revision")
    publish.add_argument("licence", choices=LICENCES)
    publish.add_argument("notice")
    publish.add_argument("--confirm-free-only", required=True, action="store_true")
    review = actions.add_parser("approve", help="Record a completed independent review outside the repository")
    review.add_argument("source", type=Path)
    review.add_argument("trust", type=Path)
    review.add_argument("publisher_key", type=Path)
    review.add_argument("fingerprint")
    review.add_argument("catalogue_sha256")
    review.add_argument("expires", help="First invalid UTC date in YYYY-MM-DD")
    review.add_argument("--reviewed-free-only", required=True, action="store_true")
    for verb in ("inspect", "build", "verify"):
        command = actions.add_parser(verb)
        command.add_argument("source", type=Path)
        if verb == "build":
            command.add_argument("destination", type=Path)
            command.add_argument("ids", nargs="+")
    args = parser.parse_args()
    try:
        if args.action == "catalogue":
            print(catalogue(args.source, args.repository, args.revision, args.licence, args.notice))
            return
        if args.action == "approve":
            approve(args.source, args.trust, args.publisher_key, args.fingerprint, args.catalogue_sha256,
                    args.expires)
            print("Saved an independent approval. Install it separately on each reviewing computer.")
            return
        if args.action == "build":
            result = build(args.source, args.ids, args.destination)
        elif args.action == "inspect":
            result = inspect_source(args.source)
        else:
            result = inspect_bundle(args.source)
        print(result["repository"], result["revision"], result["publisher"])
        print("Approval expires", result["expires"], "UTC")
        for item in result["items"]:
            print(item["id"], item["title"], item["version"], item["bytes"], "bytes",
                  item["licence"], item["notice"], item["permissions"], sep=" · ")
        print("Excluded packs", ", ".join(result["excluded"]) or "none")
    except ValueError as exc:
        parser.error(str(exc))
    except OSError:
        parser.error("Check folder access, available space and the drive connection. Use a new output folder.")


if __name__ == "__main__":
    main()
