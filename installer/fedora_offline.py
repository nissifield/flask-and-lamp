"""Build a private Fedora 45 USB candidate from a full classroom and signed RPMs."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
import zipfile

import fedora
import offline
import ubuntu
from offline_build import image_inventory

FEDORA_KEY = Path("/usr/share/distribution-gpg-keys/fedora/RPM-GPG-KEY-fedora-45-primary")
FEDORA_FINGERPRINT = "4F50A6114CD5C6976A7F1179655A4B02F577861E"
PACKAGE = fedora.PACKAGE
BASE = str(offline.ROOT)


def sign(signer, path, key):
    subprocess.run(["rpmsign", "--define", f"_openpgp_sign_id {signer}", "--addsign", path], check=True)
    offline.verify_rpms(key, [path])


def inventory(repo):
    paths = sorted(repo.glob("*.rpm"))
    query = ["rpm", "-qp", "--qf", r"%{NAME}\t%{EVR}\t%{ARCH}\n", *paths]
    rows = subprocess.check_output(query, text=True).splitlines()
    lines = ["Package\tVersion\tArchitecture\tFilename\tSHA256"]
    names = set()
    for path, row in zip(paths, rows, strict=True):
        name, version, arch = row.split("\t")
        if (arch not in ("x86_64", "noarch") or name in names or name.startswith("flask-and-lamp")
                or name in {"openh264", "mozilla-openh264", "gstreamer1-plugin-openh264"}):
            raise ValueError("Unexpected Fedora package or architecture.")
        names.add(name)
        lines.append(f"{row}\t{path.name}\t{offline.digest(path)}")
    expected = {dep.split()[0] for dep in fedora.DEPENDENCIES if not dep.startswith(("/", "(", "system-release"))}
    expected.update(["python-unversioned-command", "curl", "gnupg2-verify", "pinentry-gnome3"])
    if expected - names:
        raise ValueError("Missing required Fedora runtime packages.")
    return "\n".join(lines) + "\n"


def repository(runtime, root):
    repo = root / "repo"
    repo.mkdir(parents=True)
    key = root / "fedora.asc"
    ubuntu.write(key, FEDORA_KEY.read_bytes())
    fields = subprocess.check_output(["gpg", "--batch", "--with-colons", "--show-keys", key], text=True)
    fingerprints = [line.split(":")[9] for line in fields.splitlines() if line.startswith("fpr:")]
    if fingerprints != [FEDORA_FINGERPRINT]:
        raise ValueError("Unexpected Fedora 45 key.")
    for source in runtime.iterdir():
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+~^-]*\.rpm", source.name)
                or source.is_symlink() or not source.is_file()):
            raise ValueError("Use a directory of Fedora RPMs only.")
        shutil.copyfile(source, repo / source.name)
    packages = sorted(repo.glob("*.rpm"))
    if not packages:
        raise ValueError("Missing Fedora packages.")
    offline.verify_rpms(key, packages)
    ubuntu.write(root / "PACKAGES.txt", inventory(repo))
    subprocess.run(["createrepo_c", "--quiet", "--workers", "2", repo], check=True)


def check_kit(kit):
    config = ubuntu.metadata(kit, None)
    with TemporaryDirectory() as temp:
        source = ubuntu.bootstrap.extract(kit, Path(temp), config)
        for name in ("offline.py", "fedora_offline.py", "fedora.py"):
            if (source / "installer" / name).read_bytes() != Path(__file__).with_name(name).read_bytes():
                raise ValueError("Build the classroom and USB package at the same revision.")
        manifest = json.loads((source / "portable.json").read_text())
        for service, image in manifest["images"].items():
            with (source / ubuntu.portable.archive_name(service)).open("rb") as stream:
                image_inventory(stream, image["id"], manifest["architecture"])
    return config["revision"]


def spec(revision):
    return f"""Name: {PACKAGE}-offline
Version: {fedora.VERSION}
Release: 1.g{revision[:12]}.fc45
Summary: Flask and Lamp RC10.1 local installation kit for Fedora 45
License: AGPL-3.0-only AND CC-BY-SA-4.0
URL: https://github.com/nissifield/flask-and-lamp/tree/{revision}
ExclusiveArch: x86_64
AutoReqProv: no
Requires: system-release(45), /usr/bin/dnf5, /usr/bin/python3, /usr/bin/rpmkeys
Requires(pre): /usr/bin/rpm
%global __os_install_post %{{nil}}
%global debug_package %{{nil}}

%description
Private offline test kit. Use the offline setup icon on a Fedora 45 desktop
with Python GTK 3 bindings and pkexec. Bundled RPMs retain their own licences.

%install
mkdir -p "%{{buildroot}}"
cp -a "%{{_topdir}}/payload/usr" "%{{buildroot}}/"

%pre
set -eu
if [ -e /run/ostree-booted ]; then
    echo 'Use a traditional Fedora 45 Workstation test computer.' >&2
    exit 1
fi
if /usr/bin/rpm -q --quiet openh264 && ! /usr/bin/rpm -q --quiet firefox && ! /usr/bin/rpm -q --quiet mozilla-openh264; then
    echo '{offline.FIREFOX_REQUIRED}' >&2
    exit 1
fi
for path in {BASE} /usr/lib/{PACKAGE}; do
    if [ -e "$path" ] || [ -L "$path" ]; then
        echo 'Keep the existing installation. Use a clean Fedora 45 test computer.' >&2
        exit 1
    fi
done

%files
%defattr(-,root,root,-)
{BASE}
/usr/share/applications/{PACKAGE}-offline.desktop
/usr/share/doc/{PACKAGE}-offline
"""


def build(kit, compose_wheel, runtime, signer, output):
    if output.suffix != ".rpm" or os.path.lexists(output):
        raise ValueError("Choose a new .rpm destination.")
    if not re.fullmatch("[A-F0-9]{40}", signer):
        raise ValueError("Provide the approved full signing fingerprint.")
    revision = check_kit(kit)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        payload = work / "payload"
        root = payload / offline.ROOT.relative_to("/")
        repository(runtime, root)
        key = root / "application.asc"
        ubuntu.write(key, subprocess.check_output(["gpg", "--batch", "--armor", "--export", signer]))
        app = root / "application.rpm"
        fedora.build(kit, app, compose_wheel, offline=True)
        sign(signer, app, key)
        # Bind the launcher's readiness check to the exact files in the signed RPM.
        query = ["rpm", "-qp", "--qf", r"[%{FILENAMES}\t%{FILEDIGESTS}\n]", app]
        rows = subprocess.check_output(query, text=True).splitlines()
        prefix = str(offline.APP.parent) + "/"
        files = {name[len(prefix):]: digest for row in rows for name, digest in [row.split("\t")]
                 if name.startswith(prefix) and digest}
        if files.get("classroom.zip") != offline.digest(kit):
            raise ValueError("Incorrect embedded classroom.")
        ubuntu.write(root / offline.INVENTORY, json.dumps(files, sort_keys=True) + "\n")
        ubuntu.write(root / "offline.py", Path(offline.__file__).read_bytes(), 0o755)
        ubuntu.write(payload / f"usr/share/applications/{PACKAGE}-offline.desktop", f"""[Desktop Entry]
Type=Application
Name=Set up Flask and Lamp RC10.1 offline
Comment=Install the classroom from the local kit
Exec={BASE}/offline.py
Icon=applications-education
Terminal=false
Categories=Education;
""")
        for name in ("LICENSE", "LICENSES/CC-BY-SA-4.0.txt"):
            ubuntu.write(payload / f"usr/share/doc/{PACKAGE}-offline" / Path(name).name,
                         (ubuntu.ROOT / name).read_bytes())
        for path in payload.rglob("*"):
            path.chmod(0o755 if path.is_dir() or path.name == "offline.py" else 0o644)
        recipe = work / "offline.spec"
        recipe.write_text(spec(revision))
        subprocess.run(["rpmbuild", "-bb", "--define", f"_topdir {work}", "--define",
                        "_binary_payload w1.zstdio", recipe], check=True)
        package, = (work / "RPMS/x86_64").glob("*.rpm")
        sign(signer, package, key)
        with NamedTemporaryFile(dir=output.parent) as pending, package.open("rb") as stream:
            shutil.copyfileobj(stream, pending)
            pending.flush()
            os.link(pending.name, output)
    print(offline.digest(output), output.name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for option in ("kit", "compose-wheel", "runtime", "output"):
        cli.add_argument("--" + option, required=True, type=Path)
    cli.add_argument("--signer", required=True)
    try:
        build(**vars(cli.parse_args()))
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"USB build stopped. {exc}")
