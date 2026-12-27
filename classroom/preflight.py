"""Check a new, default loopback Podman installation without changing it."""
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


def main():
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
    for port in (8080, 8081):
        check(free(port), f"Loopback port {port} unavailable. Check for an existing server.")
    check(not (Path.home() / ".local/share/flask-and-lamp/accounts.json").exists(),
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
            print(f"Free volume storage {shutil.disk_usage(path).free / 2**30:.1f} GiB")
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
