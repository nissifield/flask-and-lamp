"""Check a default loopback Podman installation without changing it."""
import argparse
import ctypes
import errno
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys

import certificate


def check_file_watchers():
    """Podman's DNS service can fail silently when Linux has no inotify slots."""
    try:
        probe = ctypes.CDLL(None, use_errno=True).inotify_init1
    except (AttributeError, OSError):
        return  # No reliable probe on this system.
    fd = probe(os.O_CLOEXEC)
    if fd >= 0:
        os.close(fd)
    elif ctypes.get_errno() in (errno.EMFILE, errno.ENFILE):
        raise ValueError("Linux has no file watchers available for the classroom network. "
                         "Save your work, close unused apps and try again. "
                         "If this continues, ask a helper to check the Linux inotify limit.")


def free(port):
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def account_file():
    return Path.home() / ".local/share/flask-and-lamp/accounts.json"


def custom_config():
    folder = Path(__file__).resolve().parents[1]
    overrides = (".env", "compose.override.yaml", "compose.override.yml", "docker-compose.override.yml")
    return (any(os.path.lexists(folder / name) for name in overrides)
            or any(os.getenv(k) for k in ("COMPOSE_PROJECT_NAME", "COMPOSE_FILE", "PORTAL_IP",
                                          "PORTAL_SCHEME", "CLASSROOM_HOST", "CONTAINER_HOST", "CONTAINER_CONNECTION",
                                          "DOCKER_HOST", "PODMAN_CONNECTIONS_CONF"))
            or any(k.startswith("PODMAN_COMPOSE_") and k not in (
                "PODMAN_COMPOSE_WARNING_LOGS", "PODMAN_COMPOSE_PROVIDER") for k in os.environ)
            or os.getenv("FLASK_LAMP_ENGINE", "podman") != "podman")


def computer(limits, check):
    # Display these same observations in the wizard and the terminal. The optional
    # workspace has no tested thresholds and can never affect the core result.
    system, arch = platform.system(), platform.machine()
    supported = system == "Linux" and arch in ("x86_64", "aarch64", "arm64")
    check(supported, "This guide targets Linux on x86-64 or ARM64.")
    try:
        release = platform.freedesktop_os_release().get("PRETTY_NAME") if system == "Linux" else None
    except (AttributeError, OSError):
        release = None
    print("Operating system ·", " ".join((release or system or "Unknown").split()))
    processors = os.cpu_count()
    print("Processor ·", arch or "Unknown", "·", processors or "Unknown", "logical processors")
    memory = None
    if system == "Linux":
        try:
            pages, size = os.sysconf("SC_PHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and size > 0:
                memory = pages * size
        except (OSError, ValueError):
            pass
    print("Installed memory ·", f"{memory / 2**30:.1f} GiB" if memory else "Unknown")
    if limits.memory_mib:
        check(memory is not None and memory >= limits.memory_mib * 2**20,
              "Installed memory is below your selected target." if memory else
              "Cannot check memory against your selected target.")
    print("Optional collaboration stays off. Minimum and recommended specifications remain untested.")


def main(argv=None, *, returning=False, assisted=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory-mib", type=int, help="Installed memory needed for your workload")
    parser.add_argument("--storage-gib", type=int, help="Free volume storage needed, including planned growth")
    limits = parser.parse_args(argv)
    if any(i is not None and i < 1 for i in vars(limits).values()):
        parser.error("Capacity targets must be positive whole numbers.")
    problems = []

    def check(ok, message):
        if not ok:
            problems.append(message)

    computer(limits, check)
    if not returning:
        for port in (8080, 8081):
            check(free(port), f"Loopback port {port} unavailable. Check for an existing server before setup.")
        check(not os.path.lexists(account_file()),
              "Existing account file. Use option 3 with the original installation and owner.")
        check(not os.path.lexists(certificate.default_output()),
              "Existing classroom certificate. Keep it and check the original installation with option 3.")
    if custom_config():
        print("Custom configuration detected. Check the project, volume and network addresses manually.")
        return 1
    check(sys.version_info >= (3, 10), "Run the guide with Python 3.10 or later.")
    tools = {
        "curl": "Install curl to check the classroom connection.",
        "sh": "Ask a helper to check your Linux shell.",
        "podman": "Install Podman and use your regular Linux account.",
        "podman-compose": "Check podman-compose 1.6.0 is installed and on your PATH.",
    }
    missing = [tool for tool in tools if not shutil.which(tool)]
    for tool in missing:
        problems.append(f"Missing {tool}. {tools[tool]}")
    if missing or sys.version_info < (3, 10):
        problems.append("See docs/ubuntu-setup.md for Ubuntu or README.md for other Linux hosts.")
    if "podman" not in missing and "podman-compose" not in missing:
        try:
            def output(*args):
                return subprocess.check_output(args, text=True, timeout=20, stderr=subprocess.DEVNULL).strip()
            version = output("podman-compose", "--version")
            if "podman-compose version 1.6.0" not in version.splitlines():
                if assisted:
                    problems.append("Assisted setup needs podman-compose 1.6.0. Check docs/ubuntu-setup.md.")
                else:
                    print("This guide was tested with podman-compose 1.6.0. Check compatibility before setup.")
            info = output("podman", "info", "--format", "{{.Host.Security.Rootless}} {{.Store.VolumePath}}")
            rootless, folder = info.split(" ", 1)
            check(rootless == "true", "Use a rootless Podman account.")
            path = Path(folder)
            if not path.is_absolute():
                raise ValueError("Unexpected volume directory")
            while not path.exists():
                path = path.parent
            free_bytes = shutil.disk_usage(path).free
            print("Free classroom storage ·", "Less than 1 GiB" if free_bytes < 2**30
                  else f"{free_bytes / 2**30:.1f} GiB")
            if not returning and limits.storage_gib is None:
                check(free_bytes >= 2**30, "Less than 1 GiB free. Make room for the images, lessons and a backup.")
            if limits.storage_gib:
                check(free_bytes >= limits.storage_gib * 2**30, "Available storage is below your selected target.")
            existing = subprocess.run(["podman", "volume", "exists", "flask-and-lamp_classroom"],
                                      timeout=20, capture_output=True)
            if returning:
                check(existing.returncode == 0, "Cannot find the original classroom volume. Keep existing files.")
            else:
                tls = subprocess.run(["podman", "volume", "exists", "flask-and-lamp_classroom_tls"],
                                     timeout=20, capture_output=True)
                check(tls.returncode == 1, "Existing or unreadable classroom TLS volume. Keep it for recovery.")
                check(existing.returncode == 1, "Existing or unreadable classroom volume. Ask the owner to check option 3.")
        except (OSError, ValueError, subprocess.SubprocessError):
            problems.append("Container storage or Compose could not be checked.")
    for reason in problems:
        print("Review •", reason)
    if not problems and not returning:
        print("Default preflight passed. Check capacity for selected content and backups before installing.")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
