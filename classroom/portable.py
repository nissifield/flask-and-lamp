"""Prepare or check a private, offline Podman installation kit."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "Flask-and-Lamp/"
FORMAT = "flask-and-lamp/portable/1"
REGISTRY_FORMAT = "flask-and-lamp/registry/1"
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


def stream_hash(source):
    digest = hashlib.sha256()
    for part in iter(lambda: source.read(1024 * 1024), b""):
        digest.update(part)
    return digest.hexdigest()


def checksum(path):
    with path.open("rb") as source:
        return stream_hash(source)


def present(root):
    if any(os.path.lexists(root / name) for name in ("portable.json", "portable-images")):
        return True
    # A copy missing both kit markers still uses local image IDs. Never treat
    # that as the ordinary registry-backed installer.
    compose = root / "compose.yaml"
    try:
        return (compose.is_file() and not compose.is_symlink()
                and b"    pull_policy: never" in compose.read_bytes())
    except OSError:
        return True  # Pause at verification rather than assuming a clean source tree.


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


def size_label(size):
    return f"{size / 2**20:.1f} MiB ({size:,} bytes)"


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
    with zipfile.ZipFile(output) as bundle:
        extracted = sum(member.file_size for member in bundle.infolist())
    print(f"ZIP download · {size_label(output.stat().st_size)}. Extracted files · {size_label(extracted)}.")
    print("Allow extra space for imported images, lessons and separate backups.")
    print(f"{FORMAT} · Linux {arch} · {rev}\n{checksum(output)}  {output.name}")


def unique_keys(pairs):
    values = dict(pairs)
    require(len(values) == len(pairs), "Duplicate entry in the kit manifest.")
    return values


def check_archive(kit, raw, files):
    # The trusted checksum covers the ZIP as a whole, including portable.json.
    # Read the same open file after hashing. Never extract or execute its contents.
    path, expected = kit
    archive = Path(path)
    require(re.fullmatch("[0-9a-fA-F]{64}", expected), "Supply the full trusted ZIP SHA-256.")
    require(archive.is_file() and not archive.is_symlink(), "Use the original kit ZIP file.")
    with archive.open("rb") as source:
        require(stream_hash(source) == expected.lower(), "The ZIP does not match the trusted SHA-256.")
        with zipfile.ZipFile(source) as bundle:
            expected_names = {PREFIX + name for name in files} | {PREFIX + "portable.json"}
            require(len(bundle.infolist()) == len(expected_names) and set(bundle.namelist()) == expected_names,
                    "The ZIP and installed file lists differ.")
            entry = bundle.getinfo(PREFIX + "portable.json")
            require(not stat.S_ISLNK(entry.external_attr >> 16)
                    and entry.file_size == len(raw) and bundle.read(entry) == raw,
                    "The installed manifest differs from the trusted ZIP.")
            for name, expected_hash in files.items():
                member = bundle.getinfo(PREFIX + name)
                require(not stat.S_ISLNK(member.external_attr >> 16), "Unexpected link in the ZIP.")
                with bundle.open(member) as part:
                    require(stream_hash(part) == expected_hash, "A ZIP file differs from the manifest.")


def kit_files(folder):
    # rglob can silently skip unreadable subdirectories on recent Python.
    for item in folder.iterdir():
        require(not item.is_symlink(), "Unexpected link. Extract a fresh kit.")
        if item.is_dir():
            yield from kit_files(item)
        else:
            require(item.is_file(), "Unexpected file type.")
            yield item


def verify(*, quiet=False, root=None, kit=None):
    root = ROOT if root is None else root
    path = root / "portable.json"
    require(not root.is_symlink(), "Use the extracted folder directly.")
    require(not os.path.lexists(root / ".git"), "Keep the kit separate from a Git checkout.")
    require(path.is_file() and not path.is_symlink(), "Run from a fresh copy of the installation kit.")
    raw = path.read_bytes()
    manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
    require(isinstance(manifest, dict)
            and set(manifest) == {"format", "revision", "architecture", "images", "files"}
            and manifest["format"] in (FORMAT, REGISTRY_FORMAT) and isinstance(manifest["revision"], str)
            and re.fullmatch("[0-9a-f]{40}", manifest["revision"]),
            "Unsupported kit version.")
    require(manifest["architecture"] == architecture(), "Choose the kit for this processor.")
    files = manifest["files"]
    images = manifest["images"]
    require(isinstance(files, dict) and isinstance(images, dict)
            and set(images) == set(REPOS) and REQUIRED <= files.keys(), "Incomplete kit.")
    archives = {archive_name(service) for service in REPOS}
    require({name for name in files if name.startswith("portable-images/")} ==
            (archives if manifest["format"] == FORMAT else set()), "Unexpected image archives.")
    if kit:
        try:
            check_archive(kit, raw, files)
        except (zipfile.BadZipFile, RuntimeError, EOFError, zlib.error) as exc:
            raise ValueError("Cannot read the trusted kit ZIP.") from exc
    seen = set()
    extracted = len(raw)
    for item in kit_files(root):
        if item == path:
            continue
        if not kit and item.parent.name == "__pycache__" and item.suffix == ".pyc":
            continue
        name = item.relative_to(root).as_posix()
        require(name in files and checksum(item) == files[name],
                "Unexpected or damaged file. Extract a fresh kit into an empty folder.")
        seen.add(name)
        extracted += item.stat().st_size
    require(seen == files.keys(), "Some kit files are missing.")
    compose = (root / "compose.yaml").read_text(encoding="utf-8")
    require(len(re.findall(r"(?m)^\s*image:", compose)) == len(REPOS), "Unexpected Compose images.")
    for service in REPOS:
        image = images[service]
        require(isinstance(image, dict) and set(image) == {"id", "pin"}
                and isinstance(image["id"], str) and isinstance(image["pin"], str)
                and re.fullmatch("[0-9a-f]{64}", image["id"])
                and re.fullmatch(pin_pattern(service), image["pin"])
                and re.search(rf'(?m)^  {service}:\n(?:    #[^\n]*\n)*'
                              rf'    image: "{image["id"]}"\n    pull_policy: never$', compose),
                f"Invalid {service} image details.")
    if not quiet:
        if kit:
            print("Original ZIP checksum, manifest and all files match.")
        print(f"Checked {len(seen)} files for revision {manifest['revision']}.")
        message = ("Both images are included for offline setup." if manifest["format"] == FORMAT
                   else "Online setup will download missing classroom images.")
        print(f"Extracted files · {size_label(extracted)}. {message}")
        print("Allow extra space for imported images, lessons and separate backups.")
    return manifest


def registry_kit(kit, dest):
    """Keep the reviewed source, pinned registry references and exact platform IDs."""
    with zipfile.ZipFile(kit) as original:
        raw = original.read(PREFIX + "portable.json")
        manifest = json.loads(raw, object_pairs_hook=unique_keys)
        require(manifest["format"] == FORMAT, "Select a complete offline kit.")
        check_archive((kit, checksum(kit)), raw, manifest["files"])
        for service in REPOS:
            del manifest["files"][archive_name(service)]
        manifest["format"] = REGISTRY_FORMAT
        with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED) as target:
            for name in manifest["files"]:
                info = original.getinfo(PREFIX + name)
                target.writestr(info, original.read(info))
            target.writestr(PREFIX + "portable.json", json.dumps(manifest, indent=2, sort_keys=True))


def pull_image(pin, cancelled):
    command = ["podman", "--remote=false", "pull", "--quiet", "--tls-verify=true", pin]
    if cancelled is None:
        subprocess.run(command, check=True, capture_output=True, timeout=1800)
        return

    message = "Setup cancelled. Open Flask and Lamp to resume."
    require(not cancelled.is_set(), message)
    deadline = time.monotonic() + 1800
    with subprocess.Popen(command, start_new_session=True, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
        while process.poll() is None:
            if cancelled.wait(0.2) or time.monotonic() >= deadline:
                # Signal only this pull and its helpers. Keep the leader unreaped
                # until both signals are sent so its group ID cannot be reused.
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                    time.sleep(0.5)
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                require(not cancelled.is_set(), message)
                raise subprocess.TimeoutExpired(command, 1800)
        require(not cancelled.is_set(), message)
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)


def fetch_images(root, notify=print, *, cancelled=None):
    manifest = verify(root=root, quiet=True)
    if manifest["format"] != REGISTRY_FORMAT:
        return
    local_store()
    for service, image in manifest["images"].items():
        identity = image["id"]
        result = subprocess.run(["podman", "--remote=false", "image", "exists", identity],
                                capture_output=True, timeout=30)
        if result.returncode == 1:
            notify("Downloading the classroom…" if service == "kolibri" else "Downloading the local web server…")
            try:
                pull_image(image["pin"], cancelled)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                raise ValueError("Could not download the classroom. Check your connection and free space, then reopen.") from None
            require(image_id(image["pin"], manifest["architecture"]) == identity,
                    "Downloaded image does not match the installer. Stop and verify the package.")
        else:
            require(result.returncode == 0, "Cannot read local classroom storage. Check Podman and reopen.")
        require(image_id(identity, manifest["architecture"]) == identity, "Wrong classroom image.")


def load(*, kit=None):
    manifest = verify(kit=kit)
    if manifest["format"] == REGISTRY_FORMAT:
        return fetch_images(ROOT)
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
    check = actions.add_parser("verify")
    check.add_argument("--folder", type=Path, help="Check a separate extracted kit without running its code")
    for action in (check, actions.add_parser("load")):
        action.add_argument("--kit", nargs=2, metavar=("ZIP", "SHA256"),
                            help="Compare with an independently checked original ZIP and trusted checksum")
    args = parser.parse_args()
    try:
        if args.action == "build":
            build(args.output)
        elif args.action == "verify":
            verify(root=args.folder, kit=args.kit)
        else:
            load(kit=args.kit)
    except (ValueError, OSError, TypeError, KeyError, AttributeError, zipfile.BadZipFile, RecursionError) as exc:
        print(f"Kit check failed. {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError:
        print("Check the clean source revision, Podman installation, local images and free space.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
