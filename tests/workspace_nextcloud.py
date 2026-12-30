"""Fictional Nextcloud Files recovery lab. No external network or household volumes."""
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory

# Nextcloud 33.0.12-apache, Docker Official Image, linux/amd64.
IMAGE = "docker.io/library/nextcloud@sha256:d8020596e790bf5f20579f33e488b886547ae19026eb9d67c105cb5a4149e029"
PREPARE = """
set -eu
umask 077
test -e /run/.containerenv
test "$(ls /sys/class/net)" = lo
export HOME=/tmp NEXTCLOUD_CONFIG_DIR=/tmp/config
cat >/tmp/check.php <<'END_PHP'
""" + Path(__file__).with_suffix(".php").read_text() + """
END_PHP
check() {
    result=$(php /tmp/check.php "$1")
    test "$result" = "verified $1"
}
"""
INSTALL = """
mkdir -m 700 /tmp/config
touch /tmp/config/CAN_INSTALL
printf '<?php $CONFIG = ["logfile"=>"/tmp/lab.log","skeletondirectory"=>"","appstoreenabled"=>false,"updatechecker"=>false];' >/tmp/config/lab.config.php
php occ maintenance:install --no-interaction --database=sqlite --admin-user=lab-owner \
    --admin-pass="$(php -r 'echo bin2hex(random_bytes(25));')" --data-dir=/tmp/data >/dev/null
php occ config:app:set core shareapi_allow_links --value=no >/dev/null
check prepare
check before
"""
# No other processes write to this SQLite instance. The CLI has exited before archiving.
SAVE = "tar -czf - -C /tmp config data"
RESTORE = "tar -xzf - -C /tmp\n"


def sandbox(script, archive=b""):
    result = subprocess.run([
        "podman", "--remote=false", "run", "--rm", "-i", "--pull=never", "--network=none",
        "--http-proxy=false", "--log-driver=none", "--cap-drop=ALL", "--read-only", "--security-opt=no-new-privileges",
        "--image-volume=ignore", "--user=33:33", "--tmpfs=/tmp:rw,size=256m,mode=1777",
        "--workdir=/usr/src/nextcloud", "--entrypoint=/bin/sh", IMAGE, "-c", PREPARE + script,
    ], input=archive, capture_output=True, timeout=120)
    if result.returncode:
        raise SystemExit(f"Isolated Files check failed (Podman exit {result.returncode}). "
                         "Check the pinned image, lab dependencies and test stage.")
    return result.stdout


def gpg(home, mode, password, payload, *, reject=False):
    # Only synthetic data. Never put the passphrase on a command line or in the environment.
    result = subprocess.run([
        "gpg", "--no-options", "--homedir", home, "--batch", "--no-tty", "--no-symkey-cache",
        "--pinentry-mode", "loopback", "--passphrase-fd", "0", mode,
    ], input=password + b"\n" + payload, capture_output=True, timeout=45)
    if bool(result.returncode) != reject or result.returncode < 0:
        raise SystemExit("Unexpected encryption or decryption result")
    return b"" if reject else result.stdout


def round_trip(home, snapshot):
    password = secrets.token_hex(32).encode()
    ciphertext = gpg(home, "--symmetric", password, snapshot)
    gpg(home, "--decrypt", b"wrong", ciphertext, reject=True)
    gpg(home, "--decrypt", password, ciphertext[:len(ciphertext) // 2], reject=True)
    restored = gpg(home, "--decrypt", password, ciphertext)
    if not restored or restored != snapshot:
        raise SystemExit("Stop before restore. Snapshot bytes differ.")
    return restored


def http_sessions():
    client = Path(__file__).with_name("workspace_http.php").read_text()
    script = ("export LAMP_HTTP_LAB=1\n" + INSTALL + "cat >/tmp/http.php <<'END_HTTP'\n"
              + client + "\nEND_HTTP\nphp -d zend.exception_ignore_args=1 /tmp/http.php")
    observed = sandbox(script).decode().splitlines()
    expected = ["checked sign in and sign out", "checked file revocation in an active session",
                "checked tutor session termination", "checked restored tokens and quarantined grants",
                "checked missing, stale and out-of-scope approvals stay offline",
                "checked old sessions and new logins after restore"]
    if observed != expected:
        raise SystemExit("Incomplete HTTP test. No session result recorded.")
    for result in expected:
        print(result)
    print("HTTP on the isolated container's loopback only. No browser or mobile UI tested.")


def main():
    if sys.argv[1:] == ["--image"]:
        print(IMAGE)
        return
    if sys.argv[1:] not in ([], ["--http"]):
        raise SystemExit("Use --image, --http or no argument. No file or credential input is accepted.")
    if subprocess.check_output(["podman", "--remote=false", "info", "--format",
                                "{{.Host.Security.Rootless}} {{.Host.Arch}}"]).strip() != b"true amd64":
        raise SystemExit("This fixture requires rootless Podman on x86-64 Linux")
    if sys.argv[1:] == ["--http"]:
        http_sessions()
        return
    with TemporaryDirectory() as home:
        try:
            print("Check read-only access and preserve the first revision. Save, then revoke the tutor.")
            old = sandbox(INSTALL + SAVE + "\ncheck revoke\ncheck after\n")
            print("Quarantine the restored file and verify no access until Garden is approved again.")
            review = "check before\ncheck quarantine\ncheck pending\ncheck approve-garden\ncheck after\n"
            reconciled = sandbox(RESTORE + review + SAVE, round_trip(home, old))
            print("Restore the updated snapshot in a third isolated container.")
            if sandbox(RESTORE + "check after\n", round_trip(home, reconciled)):
                raise SystemExit("Unexpected restore output")
        finally:
            subprocess.run(["gpgconf", "--homedir", home, "--kill", "gpg-agent"], check=True)
    print("Passed. The older snapshot retained tutor access. Explicit revocation survived a new backup.")
    print("CLI file checks only. No learner access, browser sessions or communication controls approved.")


if __name__ == "__main__":
    main()
