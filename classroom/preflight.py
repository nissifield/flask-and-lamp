"""Check a default loopback Podman installation without changing it."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess

import certificate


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


def main(argv=None, *, returning=False):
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

    arch = platform.machine()
    print(platform.system(), arch)
    check(platform.system() == "Linux" and arch in ("x86_64", "aarch64", "arm64"),
          "This guide targets Linux on x86-64 or ARM64.")
    if platform.system() == "Linux":
        memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        print(f"Installed memory {memory / 2**30:.1f} GiB")
        if limits.memory_mib:
            check(memory >= limits.memory_mib * 2**20, "Installed memory is below your selected target.")
    if not returning:
        for port in (8080, 8081):
            check(free(port), f"Loopback port {port} unavailable. Check for an existing server.")
        check(not os.path.lexists(account_file()),
              "Existing account file. Check the original installation before continuing.")
        check(not os.path.lexists(certificate.default_output()),
              "Existing classroom certificate. Check the original installation before continuing.")
    if custom_config():
        print("Custom configuration detected. Check the project, volume and network addresses manually.")
        return 1
    for tool in ("podman", "podman-compose"):
        check(shutil.which(tool), "Missing " + tool + ". Follow installation in README.md, then retry.")
    if shutil.which("podman") and shutil.which("podman-compose"):
        try:
            def output(*args):
                return subprocess.check_output(args, text=True, timeout=20, stderr=subprocess.DEVNULL).strip()
            version = output("podman-compose", "--version")
            if "podman-compose version 1.6.0" not in version.splitlines():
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
            print(f"Free volume storage {free_bytes / 2**30:.1f} GiB")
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
                check(tls.returncode == 1, "Existing or unreadable classroom TLS volume. Check before setup.")
                check(existing.returncode == 1, "Existing or unreadable classroom volume. Check before setup.")
        except (OSError, ValueError, subprocess.SubprocessError):
            problems.append("Container storage or Compose could not be checked.")
    for reason in problems:
        print("Review •", reason)
    if not problems and not returning:
        print("Default preflight passed. Check capacity for selected content and backups before installing.")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
