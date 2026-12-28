"""Check a new, default loopback Podman installation without changing it."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess


def free(port):
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def main(argv=None):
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
    for port in (8080, 8081):
        check(free(port), f"Loopback port {port} unavailable. Check for an existing server.")
    credentials = Path.home() / ".local/share/flask-and-lamp/accounts.json"
    check(not credentials.exists() and not credentials.is_symlink(),
          "Existing account file. Check the original installation before continuing.")
    check(not (Path(__file__).resolve().parents[1] / ".env").exists()
          and not any(os.getenv(k) for k in ("COMPOSE_PROJECT_NAME", "COMPOSE_FILE", "PORTAL_IP")),
          "Custom configuration detected. Check the project, volume and network addresses manually.")
    for tool in ("podman", "podman-compose"):
        check(shutil.which(tool), "Missing " + tool)
    if shutil.which("podman") and shutil.which("podman-compose"):
        try:
            def output(*args):
                return subprocess.check_output(args, text=True, timeout=20).strip()
            print(output("podman-compose", "--version"))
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
            if limits.storage_gib:
                check(free_bytes >= limits.storage_gib * 2**30, "Available storage is below your selected target.")
            existing = subprocess.run(["podman", "volume", "exists", "flask-and-lamp_classroom"], timeout=20)
            check(existing.returncode == 1, "Existing or unreadable classroom volume. Check before setup.")
        except (OSError, ValueError, subprocess.SubprocessError):
            problems.append("Container storage or Compose could not be checked.")
    for reason in problems:
        print("Review •", reason)
    if not problems:
        print("Default preflight passed. Check capacity for selected content and backups before installing.")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
