"""Prepare or check a private, offline Podman installation kit."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "Flask-and-Lamp/"
FORMAT = "flask-and-lamp/portable/1"
REPOS = {"kolibri": "ghcr.io/learningequality/kolibri", "portal": "docker.io/library/caddy"}
REQUIRED = {"Start Flask and Lamp.sh", "classroom/wizard.py", "classroom/wizard.html", "docs/parent-setup.md",
            "classroom/portable.py", "classroom/start.py", "classroom/portal.sh",
            "compose.yaml", "compose.https.yaml", "Caddyfile", "portal/index.html",
            "LICENSE", "LICENSES/CC-BY-SA-4.0.txt", "CREDITS.html", "docs/portable-kit.md", "tests/smoke.sh"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def architecture():
    arch = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine())
    require(platform.system() == "Linux" and arch, "Use a compatible Linux host.")
    return arch


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for part in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(part)
    return digest.hexdigest()


def podman(*args):
    return subprocess.check_output(["podman", "--remote=false", *args], text=True).strip()


def local_store():
    require(not any(os.getenv(k) for k in ("CONTAINER_HOST", "CONTAINER_CONNECTION")),
            "Remove remote Podman settings first.")
    require(podman("info", "--format", "{{.Host.Security.Rootless}}") == "true",
            "Run as a regular user with rootless Podman.")


def image_id(reference, arch):
    image, = json.loads(podman("image", "inspect", reference))
    require(image["Os"] == "linux" and image["Architecture"] == arch,
            "This image is for another platform.")
    if "@" in reference:
        require(reference in image["RepoDigests"], "Local image does not match the registry pin.")
    require(re.fullmatch("[0-9a-f]{64}", image["Id"]), "Invalid Podman image ID.")
    return image["Id"]


def archive_name(service):
    return f"portable-images/{service}.tar"


def pin_pattern(service):
    return re.escape(REPOS[service]) + "@sha256:[0-9a-f]{64}"


def prepare_images(compose, arch, folder):
    # An OCI archive holds one platform. Loading it need not restore the
    # registry's multi-platform digest. Keep that pin and use the exact ID locally.
    images = {}
    require(len(re.findall(r"(?m)^\s*image:", compose)) == len(REPOS),
            "Review the new Compose services before packaging.")
    for service in REPOS:
        match = re.search(r"(?m)^    image: (" + pin_pattern(service) + ")$", compose)
        require(match, f"Missing pinned {service} image.")
        pin = match.group(1)
        identity = image_id(pin, arch)
        images[service] = {"pin": pin, "id": identity}
        podman("save", "--quiet", "--format", "oci-archive", "--output",
               str(folder / archive_name(service)), identity)
        compose = compose.replace(match[0], f'    image: "{identity}"\n    pull_policy: never')
    return compose.encode(), images


def build(output):
    arch = architecture()
    require(not os.path.lexists(output), "Choose a new ZIP filename.")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=ROOT, check=True)
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    # Read only committed project files. Never walk the builder's working tree,
    # home, volumes or local configuration to discover files to ship.
    snapshot = subprocess.check_output(["git", "archive", "--format=zip", rev], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(snapshot)) as source, tempfile.TemporaryDirectory() as temp:
        members = [m for m in source.infolist() if not m.is_dir() and not m.filename.startswith(".")]
        require(REQUIRED <= {m.filename for m in members}, "Missing required files in this revision.")
        for m in members:
            require(not stat.S_ISLNK(m.external_attr >> 16) and
                    not any(p.startswith(".") for p in Path(m.filename).parts) and
                    not m.filename.startswith(("portable-images/", "portable.json")) and
                    Path(m.filename).name != "accounts.json" and
                    not m.filename.lower().endswith((".pem", ".key", ".crt", ".p12", ".db", ".sqlite",
                                                     ".sqlite3", ".pyc", ".env")),
                    "Review unexpected file types before packaging.")
        local_store()
        folder = Path(temp)
        (folder / "portable-images").mkdir()
        compose, images = prepare_images(source.read("compose.yaml").decode(), arch, folder)
        files = {}
        manifest = dict(format=FORMAT, revision=rev, architecture=arch, images=images, files=files)
        with output.open("xb") as stream:
            try:
                with zipfile.ZipFile(stream, "w") as bundle:
                    for member in members:
                        name = member.filename
                        data = compose if name == "compose.yaml" else source.read(member)
                        files[name] = hashlib.sha256(data).hexdigest()
                        entry = zipfile.ZipInfo(PREFIX + name, member.date_time)
                        entry.external_attr = member.external_attr
                        bundle.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
                    for service in images:
                        name = archive_name(service)
                        files[name] = checksum(folder / name)
                        bundle.write(folder / name, PREFIX + name)
                    bundle.writestr(PREFIX + "portable.json", json.dumps(manifest, indent=2, sort_keys=True))
                stream.flush()
            except BaseException:
                output.unlink()
                raise
    print(f"{FORMAT} · Linux {arch} · {rev}\n{checksum(output)}  {output.name}")


def verify(*, quiet=False):
    path = ROOT / "portable.json"
    require(path.is_file() and not path.is_symlink(), "Run from a fresh copy of the installation kit.")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    require(manifest["format"] == FORMAT and re.fullmatch("[0-9a-f]{40}", manifest["revision"]),
            "Unsupported kit version.")
    require(manifest["architecture"] == architecture(), "Choose the kit for this processor.")
    files = manifest["files"]
    images = manifest["images"]
    require(isinstance(files, dict) and isinstance(images, dict)
            and set(images) == set(REPOS) and REQUIRED <= files.keys(), "Incomplete kit.")
    seen = set()
    for item in ROOT.rglob("*"):
        require(not item.is_symlink(), "Unexpected link. Extract a fresh kit.")
        if item.is_dir() or item == path:
            continue
        require(item.is_file(), "Unexpected file type.")
        if item.parent.name == "__pycache__" and item.suffix == ".pyc":
            continue
        name = item.relative_to(ROOT).as_posix()
        require(name in files and checksum(item) == files[name],
                "Unexpected or damaged file. Extract a fresh kit into an empty folder.")
        seen.add(name)
    require(seen == files.keys(), "Some kit files are missing.")
    compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    for service in REPOS:
        identity = images[service]["id"]
        require(archive_name(service) in seen and re.fullmatch("[0-9a-f]{64}", identity)
                and re.fullmatch(pin_pattern(service), images[service]["pin"])
                and f'    image: "{identity}"\n    pull_policy: never\n' in compose,
                f"Invalid {service} image details.")
    if not quiet:
        print(f"Checked {len(seen)} files for revision {manifest['revision']}.")
    return manifest


def load():
    manifest = verify()
    local_store()
    for service in REPOS:
        identity = manifest["images"][service]["id"]
        podman("load", "--quiet", "--input", str(ROOT / archive_name(service)))
        require(image_id(identity, manifest["architecture"]) == identity, "Wrong image after import.")
    print("Classroom images loaded. No classroom has been started.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(required=True, dest="action")
    actions.add_parser("build").add_argument("output", type=Path)
    actions.add_parser("verify")
    actions.add_parser("load")
    args = parser.parse_args()
    try:
        if args.action == "build":
            build(args.output)
        elif args.action == "verify":
            verify()
        else:
            load()
    except (ValueError, OSError, TypeError, KeyError, AttributeError, zipfile.BadZipFile) as exc:
        print(f"Kit check failed. {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError:
        print("Check the clean source revision, Podman installation, local images and free space.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
