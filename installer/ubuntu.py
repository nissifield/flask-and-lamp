"""Build the Ubuntu desktop application from an approved, versioned kit and Compose wheel."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import portable
import bootstrap

# This trial must not replace the launcher used by a previous household.
PACKAGE = "flask-and-lamp-rc101"
VERSION = "0.10.1~rc1-1"

# The wheel contains unmodified Python source. Do not run pip on a family computer.
COMPOSE_WHEEL = "98e48af25d44c10ecef948163bfcca002e32aa8bbb7e66593fbd4faff7270c30"
DEPENDENCIES = ("python3 (>= 3.10)", "python3-gi", "gir1.2-gtk-3.0", "python3-tk",
                "python3-yaml", "python3-dotenv", "podman (>= 4.9)", "uidmap",
                "aardvark-dns", "slirp4netns", "gnupg", "pinentry-gnome3",
                "curl", "openssl", "ca-certificates", "dbus-user-session", "libnss3-tools")
DESKTOP = f"""[Desktop Entry]
Type=Application
Name={bootstrap.TITLE}
Comment=Open the family classroom or try a fictional lesson
Exec=/usr/bin/python3 -I -B /usr/lib/{PACKAGE}/bootstrap.py
Icon={PACKAGE}
Terminal=false
Categories=Education;
Keywords=School;Learning;Kolibri;Classroom;
"""
COMPOSE = f"""#!/bin/sh
exec /usr/bin/python3 -I -B /usr/lib/{PACKAGE}/podman_compose.py "$@"
"""


def write(path, data, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode())
    path.chmod(mode)


def metadata(kit, url, version=None, image_bytes=0):
    if url:
        parsed = urlsplit(url)
        portable.require(parsed.scheme == "https" and parsed.hostname and not parsed.username
                         and not parsed.password and not parsed.query and not parsed.fragment
                         and parsed.path.endswith(".zip") and not any(c.isspace() for c in url),
                         "Use a permanent public HTTPS link to the approved kit ZIP.")
    with zipfile.ZipFile(kit) as source:
        raw = source.read(portable.PREFIX + "portable.json")
        manifest = json.loads(raw, object_pairs_hook=portable.unique_keys)
        portable.require(re.fullmatch("[0-9a-f]{40}", manifest["revision"]), "Invalid source revision.")
        # A fresh trial build must not be mistaken for an exact reinstall.
        if version is None:
            version = VERSION + "+g" + manifest["revision"][:12]
        portable.require(re.fullmatch(r"[0-9][0-9a-z.+~-]{0,60}", version), "Invalid release version.")
        portable.require(manifest["architecture"] == "amd64", "Select a Linux amd64 kit.")
        portable.require("classroom/desktop.py" in manifest["files"], "Missing desktop launcher.")
        if image_bytes:
            portable.require(manifest["format"] == portable.REGISTRY_FORMAT
                             and not any("portable-images/" in name for name in source.namelist()),
                             "The online installer must exclude classroom images.")
        else:
            portable.require(manifest["format"] == portable.FORMAT, "A full classroom kit is required.")
        size = sum(item.file_size for item in source.infolist())
    return dict(revision=manifest["revision"], version=version, url=url, size=kit.stat().st_size,
                upstream=bool(image_bytes), image_bytes=image_bytes,
                extracted=size, sha256=portable.checksum(kit), manifest=bootstrap.hash_bytes(raw))


def platform_guard():
    # Both DEBs must refuse unsupported systems before unpacking files.
    return """#!/bin/sh
set -eu
case "$1" in install|upgrade) ;; *) exit 0 ;; esac
. /etc/os-release
if [ "$ID" != ubuntu ] || [ "$VERSION_ID" != 24.04 ] || [ "$(uname -m)" != x86_64 ]; then
    echo 'Choose Ubuntu Desktop 24.04 for 64-bit Intel or AMD. Keep the existing installation.' >&2
    exit 1
fi
"""


def preinstall(release_hash):
    # Debian runs this before unpacking. Only read the system metadata, never
    # inspect user homes or run code from an earlier installation as root.
    return platform_guard() + rf"""app=/usr/lib/{PACKAGE}
case "$1" in
    install) if [ ! -e "$app" ] && [ ! -L "$app" ]; then exit 0; fi ;;
    upgrade) ;;
    *) exit 0 ;;
esac
""" + replacement_guard(release_hash)


def replacement_guard(release_hash):
    """Shared check for exact repairs. The caller sets app to the system directory."""
    return rf"""if [ ! -L "$app" ] && [ ! -L "$app/release.json" ] && [ -f "$app/release.json" ] &&
    printf '%s  %s\n' '{release_hash}' "$app/release.json" | /usr/bin/sha256sum --check --status -
then
    exit 0
fi
echo 'Flask and Lamp RC10.1 cannot replace a different or unconfirmed build.' >&2
echo 'Keep the installed launcher and records. Use the exact original installer for repairs.' >&2
echo 'Try a different RC10.1 build on a separate computer.' >&2
exit 1
"""


def stage_payload(folder, kit, wheel, config):
    app = folder / "usr/lib" / PACKAGE
    docs = folder / "usr/share/doc" / PACKAGE
    portable.require(portable.checksum(wheel) == COMPOSE_WHEEL,
                     "Use the approved podman-compose 1.6.0 wheel.")
    with zipfile.ZipFile(wheel) as archive:
        write(app / "podman_compose.py", archive.read("podman_compose.py"))
        for source, target in (("licenses/LICENSE", "COPYING.podman-compose"),
                               ("METADATA", "podman-compose.metadata")):
            write(docs / target, archive.read("podman_compose-1.6.0.dist-info/" + source))
    write(app / "bin/podman-compose", COMPOSE, 0o755)
    # Use the same archive, manifest and file checks as the installed launcher.
    with tempfile.TemporaryDirectory() as temp:
        source = bootstrap.extract(kit, Path(temp), config)
        for name in ("installer/bootstrap.py", "installer/ubuntu.py", "classroom/portable.py"):
            data = (source / name).read_bytes()
            portable.require(data == (ROOT / name).read_bytes(), "Build the kit and installer at the same revision.")
            if name != "installer/ubuntu.py":
                write(app / Path(name).name, data)
        for name in ("LICENSE", "LICENSES/CC-BY-SA-4.0.txt", "CREDITS.html"):
            write(docs / Path(name).name, (source / name).read_bytes())
        write(folder / f"usr/share/icons/hicolor/scalable/apps/{PACKAGE}.svg",
              (source / "portal/lamp.svg").read_bytes())
    write(folder / f"usr/share/applications/{PACKAGE}.desktop", DESKTOP)
    write(docs / "copyright", f"""Flask and Lamp
Source: https://github.com/nissifield/flask-and-lamp/tree/{config['revision']}
See LICENSE, CC-BY-SA-4.0.txt and CREDITS.html. Bundled material retains its own terms.

Podman Compose 1.6.0, included as unmodified Python source.
Source: https://github.com/containers/podman-compose
Wheel SHA-256: {COMPOSE_WHEEL}
See COPYING.podman-compose and podman-compose.metadata.
""")
    write(app / "release.json", json.dumps(config, indent=2, sort_keys=True) + "\n")
    if not config["url"]:
        shutil.copyfile(kit, app / "classroom.zip")
        (app / "classroom.zip").chmod(0o644)
        portable.require(portable.checksum(app / "classroom.zip") == config["sha256"],
                         "The embedded kit changed while packaging.")
    # Never bake the builder's private umask into system directory permissions.
    for path in (folder, *folder.rglob("*")):
        if path.is_dir():
            path.chmod(0o755)


def stage(folder, kit, wheel, config):
    stage_payload(folder, kit, wheel, config)
    app = folder / "usr/lib" / PACKAGE
    write(folder / "DEBIAN/preinst", preinstall(portable.checksum(app / "release.json")), 0o755)
    (folder / "DEBIAN").chmod(0o755)
    size = sum((item.stat().st_size + 1023) // 1024 for item in folder.rglob("*") if item.is_file())
    delivery = ("Downloads classroom images on first use." if config["upstream"] else
                "Downloads the classroom kit on first use." if config["url"] else "Includes the classroom kit.")
    write(folder / "DEBIAN/control", f"""Package: {PACKAGE}
Version: {config['version']}
Architecture: amd64
Section: education
Priority: optional
Maintainer: Flask and Lamp <noreply@github.com>
Homepage: https://github.com/nissifield/flask-and-lamp
Installed-Size: {size}
Depends: {', '.join(DEPENDENCIES)}
Description: {bootstrap.TITLE} for Ubuntu Desktop 24.04 with Firefox
 {delivery} Open {bootstrap.TITLE} from Applications.
 Use a clean desktop account. This trial cannot upgrade an existing classroom.
 Removing the application keeps personal records.
""")


def package(work):
    args = ["dpkg-deb", "--root-owner-group", "-Zgzip", "-z1", "--build", "app", "package.deb"]
    if not shutil.which("dpkg-deb"):
        args = ["podman", "--remote=false", "run", "--rm", "--pull=never", "--network=none",
                "-v", f"{work}:/build:Z", "-w", "/build", "docker.io/library/ubuntu:24.04", *args]
    subprocess.run(args, cwd=work, check=True)


def prepare_online(kit, source_kit):
    with zipfile.ZipFile(kit) as archive:
        image_bytes = sum(archive.getinfo(portable.PREFIX + portable.archive_name(service)).file_size
                          for service in portable.REPOS)
    portable.require(image_bytes > 0, "Missing classroom images.")
    portable.registry_kit(kit, source_kit)
    return image_bytes


def build(kit, output, compose_wheel, url=None, version=None, upstream=False):
    portable.require(not os.path.lexists(output) and output.suffix == ".deb", "Choose a new .deb file.")
    portable.require(not (upstream and url), "Choose one installation route.")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        image_bytes = 0
        if upstream:
            source_kit = work / "source-only.zip"
            image_bytes = prepare_online(kit, source_kit)
            kit = source_kit
        config = metadata(kit, url, version, image_bytes)
        stage(work / "app", kit, compose_wheel, config)
        package(work)
        with tempfile.NamedTemporaryFile(dir=output.parent) as pending:
            with (work / "package.deb").open("rb") as source:
                shutil.copyfileobj(source, pending)
            pending.flush()
            os.link(pending.name, output)
    print(f"Ubuntu Desktop 24.04 amd64 · {config['revision']}")
    print(f"{portable.checksum(output)}  {output.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    make = parser.add_subparsers(dest="action", required=True).add_parser("build")
    make.add_argument("--kit", type=Path, required=True)
    make.add_argument("--output", type=Path, required=True)
    make.add_argument("--compose-wheel", type=Path, required=True)
    route = make.add_mutually_exclusive_group()
    route.add_argument("--upstream", action="store_true", help="Fetch pinned images from the publishers on first use.")
    route.add_argument("--url", help="Use this public HTTPS kit URL instead of embedding the kit.")
    make.add_argument("--version", help="Override the default build-specific Debian version.")
    options = vars(parser.parse_args())
    options.pop("action")
    try:
        build(**options)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Desktop package stopped. {exc}")
