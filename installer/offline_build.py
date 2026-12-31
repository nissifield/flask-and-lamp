"""Prepare a private Ubuntu amd64 USB candidate and its signed, local-only APT repository."""
import argparse
from email.utils import formatdate
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from offline import APP, INVENTORY, PACKAGE, ROOT, application_files, digest
import ubuntu

sys.path.insert(0, str(ubuntu.ROOT / "tests"))
from portable_rights import image_inventory

BASE = str(ROOT)
APT = "deb [signed-by=" + BASE + "/archive.gpg] file:" + BASE + "/repo ./\n"
IMAGE = "docker.io/library/ubuntu:24.04"


def write(path, data, mode=0o644):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(data.encode() if isinstance(data, str) else data)
    path.chmod(mode)


def sign(fingerprint, path):
    if not re.fullmatch("[A-F0-9]{40}", fingerprint):
        raise ValueError("Supply the full fingerprint of the approved signing key.")
    subprocess.run(["gpg", "--batch", "--armor", "--local-user", fingerprint, "--digest-algo", "SHA256",
                    "--detach-sign", "--output", str(path) + ".gpg", str(path)], check=True)


def dpkg(work, script):
    cmd = ["sh", "-ec", script]
    if not shutil.which("dpkg-deb"):
        cmd = ["podman", "--remote=false", "run", "--rm", "--network=none", "--pull=never",
               "-v", f"{work}:/build:Z", "-w", "/build", IMAGE, *cmd]
    return subprocess.check_output(cmd, cwd=work).decode()


def check_application(folder, version):
    """Use the trusted checkout to check the embedded ZIP and both OCI images."""
    if folder.is_symlink() or (folder / "release.json").is_symlink():
        raise ValueError("Unexpected application link.")
    release = json.loads((folder / "release.json").read_text(), object_pairs_hook=ubuntu.portable.unique_keys)
    if release.get("upstream") is not False or release.get("url") is not None:
        raise ValueError("Build the offline application without --url or --upstream.")
    kit = folder / "classroom.zip"
    files = application_files(folder)
    if release != ubuntu.metadata(kit, None, version):
        raise ValueError("Application and classroom kit do not match.")
    with TemporaryDirectory() as temp:
        source = ubuntu.bootstrap.extract(kit, Path(temp), release)
        manifest = json.loads((source / "portable.json").read_text())
        for service, image in manifest["images"].items():
            with (source / ubuntu.portable.archive_name(service)).open("rb") as stream:
                image_inventory(stream, image["id"], manifest["architecture"])
    return files


def repository(work, deb, runtime, fingerprint):
    app = work / "app" / BASE[1:]
    repo = app / "repo"
    repo.mkdir(parents=True)
    package = f"app{BASE}/repo/{PACKAGE}.deb"
    shutil.copyfile(deb, repo / f"{PACKAGE}.deb")
    version = dpkg(work, f"""test "$(dpkg-deb -f {package} Package)" = "{PACKAGE}"
test "$(dpkg-deb -f {package} Architecture)" = amd64
dpkg-deb -x {package} candidate
dpkg-deb -f {package} Version""").strip()
    files = check_application(work / "candidate" / APP.parent.relative_to("/"), version)
    write(app / INVENTORY, json.dumps(files, sort_keys=True) + "\n")
    for path in sorted(runtime.glob("*.deb")):
        pkg = path.name.split("_")[0]
        dest = repo / (pkg + ".deb")
        if (not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", pkg) or pkg.startswith("flask-and-lamp")
                or dest.exists() or path.is_symlink() or not path.is_file()):
            raise ValueError("Unexpected or duplicate dependency.")
        shutil.copyfile(path, dest)
    if any(not (repo / (dep.split()[0] + ".deb")).is_file() for dep in ubuntu.DEPENDENCIES):
        raise ValueError("Missing required offline runtime packages.")
    control = dpkg(work, f"""cd app{BASE}/repo
for f in *.deb; do
    test "$(dpkg-deb -f "$f" Package).deb" = "$f"
    case "$(dpkg-deb -f "$f" Architecture)" in amd64|all) ;; *) exit 1;; esac
    dpkg-deb -f "$f"
    echo "Filename: ./$f"
    echo "Size: $(stat -c %s "$f")"
    echo "SHA256: $(sha256sum "$f" | cut -d' ' -f1)"
    echo
done""")
    packages = repo / "Packages"
    write(packages, control)
    write(repo / "Release", f"""Origin: Flask and Lamp
Label: Flask and Lamp RC10.1 offline
Date: {formatdate(usegmt=True)}
Architectures: amd64 all
SHA256:
 {digest(packages)} {packages.stat().st_size} Packages
""")
    sign(fingerprint, repo / "Release")
    write(app / "archive.gpg", subprocess.check_output(["gpg", "--batch", "--export", fingerprint]))
    subprocess.run(["gpgv", "--keyring", str(app / "archive.gpg"), str(repo / "Release.gpg"),
                    str(repo / "Release")], check=True)
    inventory = []
    for section in control.strip().split("\n\n"):
        fields = dict(re.findall(r"^([A-Za-z0-9-]+): (.+)$", section, re.M))
        inventory.append("\t".join(fields[key] for key in ("Package", "Version", "Architecture", "SHA256")))
    write(app / "PACKAGES.txt", "Package\tVersion\tArchitecture\tSHA256\n" + "\n".join(inventory) + "\n")
    write(app / "offline.list", APT)
    write(app / "offline.py", Path(__file__).with_name("offline.py").read_bytes(), 0o755)
    return version


def preinstall(files, index_hash):
    # Guard the payload as well as the wrapper. Do not replace an unrelated
    # offline repository even when a family has not finished the second step.
    return ubuntu.platform_guard() + f"""
root={BASE}
if [ -e "$root" ] || [ -L "$root" ]; then
    if [ -L "$root" ] || [ -L "$root/repo" ] || [ -L "$root/repo/Packages" ] ||
       ! printf '%s  %s\\n' '{index_hash}' "$root/repo/Packages" | /usr/bin/sha256sum --check --status -
    then
        echo 'Keep the earlier offline setup. Try this build on a clean computer.' >&2
        exit 1
    fi
fi
app=/usr/lib/{PACKAGE}
if [ ! -e "$app" ] && [ ! -L "$app" ]; then exit 0; fi
""" + ubuntu.replacement_guard(files["release.json"])


def build(application, runtime, output, signer):
    if os.path.lexists(output) or output.suffix != ".deb":
        raise ValueError("Choose a new .deb destination.")
    with TemporaryDirectory() as stage:
        work = Path(stage)
        version = repository(work, application, runtime, signer)
        tree = work / "app"
        payload = tree / BASE[1:]
        files = json.loads((payload / INVENTORY).read_text())
        write(tree / "DEBIAN/preinst", preinstall(files, digest(payload / "repo/Packages")), 0o755)
        write(tree / f"usr/share/applications/{PACKAGE}-offline.desktop", f"""[Desktop Entry]
Type=Application
Name=Set up Flask and Lamp RC10.1 offline
Comment=Install the classroom from the local kit
Exec={BASE}/offline.py
Icon=applications-education
Terminal=false
Categories=Education;
""")
        for name in ("LICENSE", "LICENSES/CC-BY-SA-4.0.txt"):
            write(tree / f"usr/share/doc/{PACKAGE}-offline" / Path(name).name,
                  (Path(__file__).resolve().parents[1] / name).read_bytes())
        size = sum((f.stat().st_size + 1023) // 1024 for f in tree.rglob("*") if f.is_file())
        write(tree / "DEBIAN/control", f"""Package: {PACKAGE}-offline
Version: {version}
Architecture: amd64
Section: education
Priority: optional
Maintainer: Flask and Lamp <noreply@github.com>
Installed-Size: {size}
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-3.0, pkexec, gpgv
Description: Local offline software collection for Flask and Lamp RC10.1
 Open Set up Flask and Lamp RC10.1 offline in Applications to install the classroom
 without downloading the software again. Requires Ubuntu Desktop 24.04 with Firefox.
""")
        for f in (tree, *tree.rglob("*")):
            f.chmod(0o755 if f.is_dir() or f.name in ("offline.py", "preinst") else 0o644)
        dpkg(work, "dpkg-deb --root-owner-group -Zgzip -z1 --build app offline.deb")
        with output.open("xb") as dest, (work / "offline.deb").open("rb") as src:
            shutil.copyfileobj(src, dest)
    print(digest(output), output.name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ["application", "runtime", "output"]:
        cli.add_argument("--" + name, type=Path, required=True)
    cli.add_argument("--signer", required=True)
    build(**vars(cli.parse_args()))
