"""Prepare or verify one offline review copy against a trusted Git checkout."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
from stat import S_ISREG
from subprocess import CalledProcessError
from zipfile import BadZipFile, ZipFile, ZipInfo
from zlib import error as ZlibError

from review_inventory import git, inventory


def source_zip(revision):
    # Take paths, modes and bytes from Git objects. Ignore checkout filters,
    # ignored builds, local credentials and changes made since this commit.
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        for entry in git("ls-tree", "-rz", revision).split(b"\0"):
            if not entry:
                continue
            header, raw = entry.split(b"\t", 1)
            mode, kind, oid = header.decode().split()
            path = raw.decode()
            if (mode not in ("100644", "100755") or kind != "blob" or
                    path.startswith("/") or ".." in PurePosixPath(path).parts or
                    "\\" in path or ":" in path):
                raise ValueError("Review unsupported files or paths before packaging")
            # Stored bytes and a fixed timestamp keep repeated builds identical.
            info = ZipInfo("flask-and-lamp/" + path)
            info.create_system = 3
            info.external_attr = int(mode, 8) << 16
            archive.writestr(info, git("cat-file", "blob", oid))
    return data.getvalue()


def snapshot(revision):
    if not re.fullmatch("[0-9a-f]{40}", revision) or git("rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("Use a trusted checkout at the full reviewed commit")
    record = inventory()
    if record["revision"] != revision:
        raise ValueError("The checkout changed during review")
    files = {
        "source.zip": source_zip(revision),
        "inventory.json": (json.dumps(record, indent=2, sort_keys=True) + "\n").encode(),
        "REVIEW.txt": f"""Flask and Lamp | Internal engineering review only
Commit {revision}

Use fictional records. Get the full commit separately from the reviewer.
Verify this folder from a trusted checkout before extracting source.zip.
See docs/rc4-review.md in that checkout. Checksums alone cannot establish trust.

Extract into an empty folder. Open flask-and-lamp/docs/start-here.html
in a browser. Try the paper activity offline. The classroom and private
planner must be started separately. This ZIP has no Git history, installed
services, classroom data or signed apps. Keep a Git checkout for recovery.

This review copy has no release approval. Independent privacy, rights,
recovery, accessibility and physical printing checks remain separate.
""".encode(),
    }
    files["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {path}\n"
                                    for path, data in files.items()).encode()
    return files


def write(folder, files):
    folder.mkdir(mode=0o700)
    for name, data in files.items():
        with (folder / name).open("xb") as output:
            output.write(data)


def check(folder, files, extra=()):
    if folder.is_symlink() or {path.name for path in folder.iterdir()} != set(files).union(extra):
        raise ValueError("Check the file list. Use a separate folder for each review.")
    for name, expected in files.items():
        path = folder / name
        status = path.lstat()
        # Compare the complete ZIP, including its directory and metadata. Never
        # extract or execute a candidate to determine whether it can be trusted.
        if (not S_ISREG(status.st_mode) or status.st_size != len(expected) or
                path.read_bytes() != expected):
            raise ValueError(f"{name} differs from the reviewed commit")


def check_release(folder, files, revision):
    """Compare GitHub's source ZIP and its separate release assets without extracting."""
    record = files["inventory.json"]
    check(folder, {"inventory.json": record,
                   "SHA256SUMS": f"{sha256(record).hexdigest()}  inventory.json\n".encode()},
          extra=("source.zip",))
    path = folder / "source.zip"
    if not S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a regular source.zip file")
    with ZipFile(path) as public, ZipFile(BytesIO(files["source.zip"])) as trusted:
        if public.comment != revision.encode():
            raise ValueError("Source ZIP commit differs from the reviewed revision")
        # GitHub adds a versioned enclosing folder and directory entries.
        # Check each path against a fixed list before reading its contents.
        prefix = public.infolist()[0].filename if public.infolist() else ""
        if not re.fullmatch(r"flask-and-lamp-[A-Za-z0-9._-]+/", prefix):
            raise ValueError("Expected a GitHub source ZIP with one project folder")
        expected = {prefix + info.filename.removeprefix("flask-and-lamp/"): info
                    for info in trusted.infolist()}
        directories = {str(parent) + "/" for name in expected
                       for parent in PurePosixPath(name).parents if parent != PurePosixPath(".")}
        for item in public.infolist():
            name = item.filename
            mode = item.external_attr >> 16
            if name != item.orig_filename:
                raise ValueError("Unexpected ZIP path")
            if name in directories:
                if item.file_size or mode not in (0, 0o40755):
                    raise ValueError("Invalid folder entry")
                directories.remove(name)
                continue
            source = expected.pop(name, None)
            if source is None:
                raise ValueError("Unexpected or repeated source path")
            # Git archives can omit Unix metadata on ordinary files.
            if ((mode or 0o100644) != source.external_attr >> 16 or
                    item.file_size != source.file_size or public.read(item) != trusted.read(source)):
                raise ValueError(f"{source.filename} differs in contents or permissions")
        if expected:
            raise ValueError("Missing source files")
        return len(trusted.infolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make", "check", "check-release"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--revision", required=True, help="full trusted commit ID at HEAD")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        expected = snapshot(args.revision)
        if args.action == "check-release":
            count = check_release(args.folder, expected, args.revision)
            print(f"{count} files, executable flags, inventory and checksum match {args.revision}.")
        else:
            if args.action == "make":
                write(args.folder, expected)
            check(args.folder, expected)
            print(f"Review copy matches {args.revision}. Use fictional data only.")
    except FileExistsError:
        raise SystemExit("Choose a new folder. Existing reviews are never overwritten.")
    except (CalledProcessError, ValueError, OSError, BadZipFile, RuntimeError, EOFError, ZlibError) as exc:
        raise SystemExit(f"Stop review. {exc}")
