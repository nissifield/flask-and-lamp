"""Compare one signed APK with an installed copy. No installation or app changes."""
import argparse
from pathlib import Path
import os
import re
import stat
import subprocess
import sys
import tempfile

PACKAGES = {"parent": "org.flaskandlamp.parent", "child": "org.flaskandlamp.child"}
MAX_APK = 128 * 1024 * 1024


class Stop(Exception):
    """Only fixed, non-identifying messages are shown to the operator."""


class Commands(argparse.ArgumentParser):
    def error(self, message):
        # argparse's normal error includes the value of an unrecognised argument.
        self.exit(2, "STOP. Choose parent or child, one candidate and one installed source. See --help.\n")


def run(*command):
    result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=45, check=True)
    return result.stdout.decode("utf-8")


def snapshot(source, destination=None):
    """Bound each input and freeze local files before running both SDK readers."""
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_APK:
            raise Stop("Choose a regular APK of at most 128 MiB.")
        if destination is None:
            return
        with destination.open("xb") as output:
            remaining = info.st_size
            while remaining:
                block = stream.read(min(remaining, 1024 * 1024))
                if not block:
                    raise Stop("The APK changed during inspection.")
                output.write(block)
                remaining -= len(block)
            if stream.read(1) or os.fstat(fd).st_mtime_ns != info.st_mtime_ns:
                raise Stop("The APK changed during inspection.")


def read_device(sdk, serial, package, destination):
    if any(os.environ.get(key) for key in ("ADB_SERVER_SOCKET", "ANDROID_ADB_SERVER_ADDRESS")):
        raise Stop("Choose the default local ADB server. Remote server overrides are unsupported.")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", serial):
        raise Stop("Choose one local USB or emulator serial.")
    adb = (sdk / "platform-tools/adb", "-s", serial)

    def locate():
        user = run(*adb, "shell", "am", "get-current-user").strip()
        if not re.fullmatch(r"[0-9]{1,9}", user):
            raise Stop("Could not confirm the current Android user.")
        lines = run(*adb, "shell", "pm", "path", "--user", user, package).splitlines()
        # Only the named app's single installed APK is in scope. Reject splits,
        # unexpected paths, multiple results and any other package.
        pattern = (r"package:(/data/app/(?:~~[A-Za-z0-9_+=-]+/)?" +
                   re.escape(package) + r"-[A-Za-z0-9_+=-]+/base\.apk)")
        match = re.fullmatch(pattern, lines[0]) if len(lines) == 1 else None
        if not match:
            raise Stop("Expected one installed base APK for this app and Android user.")
        return user, match[1]

    before = locate()
    run(*adb, "pull", before[1], destination)
    if locate() != before:
        raise Stop("The Android user or installed package changed. Repeat the check.")
    snapshot(destination)


def inspect(tools, apk, package):
    # Verify the entire APK before interpreting the compiled manifest.
    try:
        certs = run(tools / "apksigner", "verify", "--verbose", "--print-certs", "-Werr", "--in", apk)
    except subprocess.CalledProcessError:
        raise Stop("APK signature verification failed. Check the signed release with the original signer.") from None
    digests = re.findall(r"^Signer #1 certificate SHA-256 digest: ([0-9A-Fa-f]{64})$", certs, re.M)
    if (len(digests) != 1 or re.findall(r"^Number of signers: (.*)$", certs, re.M) != ["1"]
            or re.search(r"^Verified using v3\.1 scheme .*: true$", certs, re.M)):
        raise Stop("Expected one unambiguous signing certificate. Review multiple or rotated signers separately.")
    tree = run(tools / "aapt2", "dump", "xmltree", "--file", "AndroidManifest.xml", apk)
    packages = re.findall(r'^ +A: package="([^"]+)"(?: \(Raw: "\1"\))?$', tree, re.M)
    if packages != [package]:
        raise Stop("The APK package does not match the selected app.")
    codes = re.findall(r"^ +A: http://schemas.android.com/apk/res/android:versionCode\(0x0101021b\)=([1-9][0-9]{0,9})$", tree, re.M)
    if len(codes) != 1 or int(codes[0]) > 2147483647 or ":versionCodeMajor(" in tree:
        raise Stop("Unsupported or ambiguous APK version code.")
    if (re.search(r"^ +(?:A: split=|E: uses-split )", tree, re.M) or
            re.search(r":(?:testOnly|debuggable|isSplitRequired)\([^)]*\)=(?!false$)", tree, re.M)):
        raise Stop("Use a single release APK. Test, debug and split packages are unsupported.")
    return int(codes[0]), digests[0].lower()


def check(args):
    home = os.environ.get("ANDROID_HOME", "")
    if not os.path.isabs(home):
        raise Stop("Set ANDROID_HOME to the trusted SDK directory.")
    sdk = Path(home)
    tools = sdk / "build-tools/35.0.0"
    package = PACKAGES[args.app]
    # An explicitly chosen encrypted workspace must never silently fall back
    # to system temporary storage if unavailable.
    with tempfile.TemporaryDirectory(prefix="lamp-check-", dir=os.environ.get("TMPDIR")) as temp:
        candidate = Path(temp) / "candidate.apk"
        installed = Path(temp) / "installed.apk"
        snapshot(args.candidate, candidate)
        new, signer = inspect(tools, candidate, package)
        if args.device is not None:
            read_device(sdk, args.device, package, installed)
        else:
            snapshot(args.installed, installed)
        old, current = inspect(tools, installed, package)
        if current != signer:
            raise Stop("Signing certificates differ. Keep the installed app and recover the original signing host.")
        if new <= old:
            raise Stop(f"Version code must increase. Installed {old}, candidate {new}.")
    source = "device" if args.device is not None else "supplied copy"
    print(f"PASS. {args.app} package and signing certificate match the {source}. Version code {old} to {new}.")
    print("No installation attempted. Check the approved release, backup and device compatibility separately.")


def main():
    parser = Commands(description=__doc__, allow_abbrev=False)
    parser.add_argument("app", choices=PACKAGES)
    parser.add_argument("candidate", help="signed candidate APK")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--installed", action="append", metavar="APK", help="offline copy of this app's installed APK")
    source.add_argument("--device", action="append", metavar="SERIAL", help="read this app's base APK from one authorised local device")
    args = parser.parse_args()
    if len(args.device or args.installed) != 1:
        parser.error("Duplicate source")
    args.device = args.device[0] if args.device else None
    args.installed = args.installed[0] if args.installed else None
    try:
        check(args)
    except Stop as error:
        print("STOP.", error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("STOP. Interrupted. Nothing installed.", file=sys.stderr)
        return 130
    except (OSError, subprocess.SubprocessError, ValueError):
        print("STOP. Check APK files, SDK 35 tools, Java and any selected device connection. Nothing installed.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    sys.exit(main())
