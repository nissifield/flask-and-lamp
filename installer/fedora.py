"""Build the Fedora 45 RPM from the same verified classroom payload as the Ubuntu installer."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

import ubuntu
from ubuntu import portable, PACKAGE

VERSION = "0.10.1~rc1"
DEPENDENCIES = (
    "system-release(45)", "python3", "python3-gobject", "gobject-introspection", "gtk3", "python3-tkinter",
    "python3-pyyaml", "python3-dotenv", "firefox", "nss-tools", "podman >= 5",
    "shadow-utils", "passt", "netavark", "aardvark-dns", "gnupg2", "gnupg2-gpg-agent",
    "gnupg2-gpgconf", "/usr/bin/gpgv", "(pinentry-qt or pinentry-gnome3)", "/usr/bin/curl",
    "openssl", "ca-certificates", "tar", "procps-ng", "util-linux-core",
)


def spec(revision, release_hash, offline=False):
    images = "Includes both classroom images." if offline else "First setup downloads pinned classroom images."
    guard = ubuntu.replacement_guard(release_hash).replace("%", "%%")
    return f"""Name: {PACKAGE}
Version: {VERSION}
Release: 1.g{revision[:12]}.fc45
Summary: Flask and Lamp RC10.1 desktop classroom for Fedora Linux 45
License: AGPL-3.0-only AND CC-BY-SA-4.0 AND GPL-2.0-only
URL: https://github.com/nissifield/flask-and-lamp/tree/{revision}
ExclusiveArch: x86_64
AutoReqProv: no
Requires: {', '.join(DEPENDENCIES)}
Requires(pre): /usr/bin/sha256sum
# Package the exact checked files. Do not rewrite scripts, ZIPs or Python sources.
%global __os_install_post %{{nil}}
%global debug_package %{{nil}}

%description
Try a fictional lesson or set up a private classroom in your desktop account.
{images} Removing the application keeps user records.

%install
mkdir -p "%{{buildroot}}"
cp -a "%{{_topdir}}/payload/usr" "%{{buildroot}}/"

%pre
set -eu
app=/usr/lib/{PACKAGE}
if [ "$1" = 1 ] && [ ! -e "$app" ] && [ ! -L "$app" ]; then exit 0; fi
{guard}
%files
%defattr(-,root,root,-)
/usr/lib/{PACKAGE}
/usr/share/applications/{PACKAGE}.desktop
/usr/share/icons/hicolor/scalable/apps/{PACKAGE}.svg
/usr/share/doc/{PACKAGE}
"""


def build(kit, output, compose_wheel, *, offline=False):
    portable.require(output.suffix == ".rpm" and not os.path.lexists(output), "Choose a new .rpm file.")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        source = kit if offline else work / "online.zip"
        size = 0 if offline else ubuntu.prepare_online(kit, source)
        config = ubuntu.metadata(source, None, image_bytes=size)
        revision = config["revision"]
        config.update(platform="fedora-45", version=f"{VERSION}-1.g{revision[:12]}.fc45")
        with zipfile.ZipFile(source) as archive:
            portable.require(archive.read(portable.PREFIX + "installer/fedora.py") == Path(__file__).read_bytes(),
                             "Build the kit and RPM at the same revision.")
        payload = work / "payload"
        ubuntu.stage_payload(payload, source, compose_wheel, config)
        release_hash = portable.checksum(payload / "usr/lib" / PACKAGE / "release.json")
        recipe = work / "desktop.spec"
        recipe.write_text(spec(revision, release_hash, offline))
        # The full kit already contains compressed images. Avoid re-compressing at high cost.
        payload_options = ["--define", "_binary_payload w1.zstdio"] if offline else []
        subprocess.run(["rpmbuild", "-bb", "--define", f"_topdir {work}", *payload_options, str(recipe)],
                       check=True)
        package, = (work / "RPMS/x86_64").glob("*.rpm")
        with tempfile.NamedTemporaryFile(dir=output.parent) as pending:
            with package.open("rb") as stream:
                shutil.copyfileobj(stream, pending)
            pending.flush()
            os.link(pending.name, output)
    if offline:
        return  # The private builder will sign the package before reporting its digest.
    print(f"Fedora Linux 45 x86-64 · {revision}")
    print(f"{portable.checksum(output)}  {output.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("kit", "output", "compose-wheel"):
        parser.add_argument("--" + arg, type=Path, required=True)
    try:
        build(**vars(parser.parse_args()))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Desktop package stopped. {exc}")
