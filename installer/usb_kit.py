"""Assemble a private, signed, two-platform USB folder from matching offline builds."""
import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from offline import digest, INVENTORY
from offline_build import BASE, sign

UBUNTU = "Ubuntu-24.04-amd64.deb"
FEDORA = "Fedora-45-x86_64.rpm"


def read_metadata(package, folder):
    """Read only fixed metadata paths. Never run either package on the build host."""
    names = [f".{BASE}/{name}" for name in (INVENTORY, "PACKAGES.txt")]
    if package.name == UBUNTU:
        unpack = ["ar", "p", str(package), "data.tar.gz"]
        extract = ["tar", "-xzf", "-", *names]
    else:
        unpack = ["rpm2cpio", str(package)]
        extract = ["cpio", "--quiet", "-idm", "--no-absolute-filenames", *names]
    with subprocess.Popen(unpack, stdout=subprocess.PIPE) as source:
        subprocess.run(extract, stdin=source.stdout, cwd=folder, check=True)
        # Some cpio versions finish before the padding at end of archive.
        while source.stdout.read(1024 * 1024):
            pass
        if source.wait():
            raise ValueError("Could not read the offline package.")
    root = folder / BASE.lstrip("/")
    data = json.loads((root / INVENTORY).read_text())
    packages = (root / "PACKAGES.txt").read_text()
    if not packages.strip() or not re.fullmatch("[0-9a-f]{64}", data["classroom.zip"]):
        raise ValueError("Missing the classroom digest or package inventory.")
    return data["classroom.zip"], packages


def guide(folder, fingerprint, classroom):
    html = Path(__file__).with_name("usb_start.html").read_text()
    for name, prefix in [(UBUNTU, "UBUNTU"), (FEDORA, "FEDORA")]:
        path = folder / name
        for suffix, value in [("FILE", name), ("SIZE", str(path.stat().st_size)),
                              ("HASH", digest(path))]:
            html = html.replace(f"@{prefix}_{suffix}@", escape(value))
    return html.replace("@KEY@", escape(fingerprint)).replace("@CLASSROOM@", escape(classroom))


def build(deb, rpm, output, signer):
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Choose a new kit folder on local storage.")
    if not re.fullmatch("[0-9A-F]{40}", signer):
        raise ValueError("Supply the full approved test key fingerprint.")
    inputs = [(deb, UBUNTU, "Ubuntu"), (rpm, FEDORA, "Fedora")]
    for package, name, _ in inputs:
        if (package.is_symlink() or not package.is_file() or package.suffix != Path(name).suffix
                or not 0 < package.stat().st_size < 2**32):
            raise ValueError("Choose regular offline packages that fit on a FAT32 drive.")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp).resolve()
        kit = stage / "Installers"
        kit.mkdir()
        classroom = None
        for package, name, label in inputs:
            dest = kit / name
            shutil.copyfile(package, dest)
            meta = stage / label
            meta.mkdir()
            identity, packages = read_metadata(dest, meta)
            if classroom is not None and identity != classroom:
                raise ValueError("Ubuntu and Fedora need the same classroom archive.")
            classroom = identity
            (kit / f"{label}-packages.txt").write_text(packages)
        for filename, options in [("review.gpg", []), ("review.asc", ["--armor"])]:
            key = subprocess.check_output(["gpg", "--batch", *options, "--export", signer])
            (kit / filename).write_bytes(key)
        (kit / "START-HERE.html").write_text(guide(kit, signer, classroom))
        checks = kit / "SHA256SUMS"
        checks.write_text("".join(f"{digest(f)}  {f.name}\n" for f in sorted(kit.iterdir())))
        sign(signer, checks)
        subprocess.run(["gpgv", "--keyring", "./review.gpg", "SHA256SUMS.gpg", "SHA256SUMS"],
                       cwd=kit, check=True)
        subprocess.run(["sha256sum", "--strict", "--check", "SHA256SUMS"], cwd=kit, check=True)
        kit.rename(output)
    print("Give the reviewer this manifest SHA-256 separately:", digest(output / "SHA256SUMS"))
    print("Installer files in bytes:", sum(p.stat().st_size for p in output.iterdir()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("deb", "rpm", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--signer", required=True)
    try:
        build(**vars(parser.parse_args()))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"USB preparation stopped. {exc}")
