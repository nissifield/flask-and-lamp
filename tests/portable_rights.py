"""Compare a private portable ZIP with the reviewed checkout. Never install it."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from zipfile import BadZipFile, ZipFile
import zlib

from review_inventory import check_links, git, NOTICES, Page
from rights_register import check_licences, trace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import portable
from portable import require


CREDITS = {*NOTICES, "android/NOTICE", "docs/permissions.md", "docs/rights-register.md"}
LIMIT = 2 * 1024 * 1024


def review_group(name, source):
    """Route files to reviewers without inferring ownership or terms."""
    if name == "installer/rc91-signing.asc":
        return "public release verification key"
    if name in CREDITS:
        return "notices"
    if name in source["archives"]:
        return "offline kits"
    if name in source["pdf_fonts"]:
        return "print and fonts"
    if name in source["media"]:
        return source["media"][name]["key"]
    suffix = Path(name).suffix
    if suffix in (".md", ".txt", ".vtt"):
        return "documentation"
    if suffix in (".html", ".json", ".js") or name in ("classroom/resources.py", "classroom/channel.py"):
        return "mixed content and code"
    if name == "Caddyfile" or suffix in (".caddy", ".css", ".java", ".php", ".py", ".service",
                                         ".sh", ".sha256", ".timer", ".xml", ".yaml"):
        return "software and configuration"
    raise ValueError("Review unclassified file " + name)


def image_inventory(stream, image_id, arch):
    """Read an OCI archive once. Keep only small JSON metadata, never unpack layers."""
    sizes, metadata = {}, {}
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for item in archive:
            name = item.name
            if item.isdir() and name in ("blobs", "blobs/sha256"):
                continue
            require(item.isreg() and name not in sizes and len(sizes) < 512,
                    "Review unexpected or duplicate image files.")
            sizes[name] = item.size
            part = archive.extractfile(item)
            if item.size <= LIMIT:
                raw = part.read()
                digest = sha256(raw).hexdigest()
                if raw.lstrip().startswith(b"{"):
                    require(len(metadata) < 8, "Review extra image metadata.")
                    metadata[name] = json.loads(raw, object_pairs_hook=portable.unique_keys)
            else:
                digest = portable.stream_hash(part)
            require(name in ("index.json", "oci-layout") or name == "blobs/sha256/" + digest,
                    "Review an unknown file or changed image blob.")

    def blob(descriptor):
        name = "blobs/" + descriptor["digest"].replace(":", "/")
        require(name.startswith("blobs/sha256/") and name in sizes and sizes[name] == descriptor["size"],
                "Missing or changed image descriptor target.")
        referenced.add(name)
        return name

    referenced = {"oci-layout", "index.json"}
    require(metadata["oci-layout"]["imageLayoutVersion"] == "1.0.0", "Review OCI layout.")
    descriptor, = metadata["index.json"]["manifests"]
    manifest = metadata[blob(descriptor)]
    config = metadata[blob(manifest["config"])]
    require(manifest["config"]["digest"] == "sha256:" + image_id
            and config["os"] == "linux" and config["architecture"] == arch,
            "Image identity or processor differs from the kit.")
    layers = manifest["layers"]
    for layer in layers:
        blob(layer)
    require(layers and referenced == sizes.keys(), "Review missing layers or unreferenced image files.")
    return dict(manifest=descriptor["digest"], config=manifest["config"]["digest"],
                layers=[dict(digest=row["digest"], size=row["size"]) for row in layers])


def review(path, expected, source):
    revision = source["revision"]
    require(path.is_file() and not path.is_symlink() and portable.checksum(path) == expected.lower(),
            "Check the original ZIP and its independently recorded SHA-256.")
    with ZipFile(path) as bundle:
        entry = bundle.getinfo(portable.PREFIX + "portable.json")
        require(entry.file_size <= LIMIT, "Review oversized kit manifest.")
        raw = bundle.read(entry)
        manifest = json.loads(raw, object_pairs_hook=portable.unique_keys)
        require(set(manifest) == {"format", "revision", "architecture", "images", "files"}
                and manifest["format"] == portable.FORMAT and manifest["revision"] == revision,
                "Kit version or revision differs from the reviewed checkout.")
        arch, images, files = manifest["architecture"], manifest["images"], manifest["files"]
        require(arch in ("amd64", "arm64") and isinstance(images, dict) and set(images) == set(portable.REPOS)
                and isinstance(files, dict), "Review the kit platform and images.")
        tracked = {p for p in git("ls-tree", "-r", "-z", "--name-only", revision).decode().split("\0")
                   if p and not p.startswith(".")}
        tar_names = {portable.archive_name(service) for service in images}
        require(CREDITS <= tracked and not tracked & tar_names, "Review source notices or reserved paths.")
        require(files.keys() == tracked | tar_names, "Review missing or added kit files.")
        portable.check_archive((path, expected), raw, files)

        groups = {"portable.json": "generated manifest"}
        compose = git("cat-file", "blob", revision + ":compose.yaml").decode()
        containers = {}
        for service, image in images.items():
            pin, identity = image["pin"], image["id"]
            line = "    image: " + pin
            require(set(image) == {"pin", "id"} and pin in source["images"]
                    and re.fullmatch(portable.pin_pattern(service), pin) and re.fullmatch("[a-f0-9]{64}", identity)
                    and compose.splitlines().count(line) == 1, "Check original image pins and IDs.")
            compose = compose.replace(line, f'    image: "{identity}"\n    pull_policy: never')
            name = portable.archive_name(service)
            groups[name] = "container"
            with bundle.open(portable.PREFIX + name) as stream:
                containers[name] = dict(pin=pin, **image_inventory(stream, identity, arch))
        pages = {}
        for name in sorted(tracked):
            data = compose.encode() if name == "compose.yaml" else git("cat-file", "blob", revision + ":" + name)
            require(files[name] == sha256(data).hexdigest(), "Packaged file differs from reviewed source: " + name)
            if name == "installer/rc91-signing.asc":
                require(files[name] == "66215809e7dfc3b6c63fae953306e75242aed453583e52cba8a9e344ec67fa33",
                        "Review the exact public release key before shipping.")
            groups[name] = review_group(name, source)
            if name.endswith(".md"):
                # These guides use inline links. Some fragments select a worksheet
                # in JavaScript, so check their file paths only.
                page = Page(b"")
                page.links = [link.partition("#")[0] for link in re.findall(r"\]\(([^)\n]+)\)", data.decode())]
                pages[name] = page
            elif name == "CREDITS.html" or (name.startswith("docs/") and name.endswith(".html")):
                # Portal and planner HTML use live server routes, unlike offline pages.
                pages[name] = Page(data)
        check_links(pages, set(files) | {str(Path(name).parent) for name in files})
        check_licences(files)
        members = {**files, "portable.json": sha256(raw).hexdigest()}
        return dict(status="distribution review pending", zip_sha256=expected.lower(), architecture=arch,
                    members={name: dict(sha256=digest, group=groups[name]) for name, digest in members.items()},
                    containers=containers, source_review=source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("sha256", help="whole ZIP checksum from a separate trusted record")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = review(args.zip, args.sha256, trace())
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, OSError, EOFError, RuntimeError,
            tarfile.TarError, BadZipFile, zlib.error, subprocess.CalledProcessError) as exc:
        sys.exit(f"Portable review failed: {exc!r}")
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        count = sum(len(image["layers"]) for image in report["containers"].values())
        print(report["source_review"]["revision"], report["architecture"], len(report["members"]),
              "ZIP files,", count, "image layers,", report["status"])
