"""Guide a family through the default local classroom without handling passwords."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import os
import shutil
import stat
import subprocess
import sys

import certificate
from certificate import PROJECT, run
from install import MANAGE
import preflight
import portable
import family_status
import family_restore


PREVIEW = ("podman-compose", "-f", "compose.yaml", "-p", PROJECT)
COMPOSE = ("podman-compose", "-f", "compose.yaml", "-f", "compose.https.yaml", "-p", PROJECT)
ACCOUNT = "~/.local/share/flask-and-lamp/accounts.json"
RECOVERY = ("Keep the classroom, certificates and login file together. Follow Return or recover in "
            "docs/first-run.md with the original owner.")
STOPPED = ("The default classroom is not running. We could not confirm both services are present. "
           "Never run setup again to restart. " + RECOVERY)
STOPPED_KIT = """Both classroom containers are stopped. Nothing was started.
Unexpected stop or unsure why? Leave them stopped. Ask the original owner to check Return or recover in docs/first-run.md.

Only if you deliberately paused this classroom
1. Use the original Linux account. In Files, open the original kit folder containing Start Flask and Lamp.sh. Choose Open in Terminal.
2. Run this one line to start the existing pair. Allow up to three minutes.

timeout 180s podman-compose -f compose.yaml -f compose.https.yaml start --wait

3. If it succeeds, check again before signing in. We still need to verify your certificate and classroom.
If it fails or times out, stop and keep your files. Never run setup again to restart."""
# Inspect booleans only. Neither account names nor credentials leave the classroom.
STATUS = """
from kolibri.core.auth.constants import role_kinds
from kolibri.core.auth.models import Facility, FacilityUser, Role
from kolibri.core.device.models import DevicePermissions
from kolibri.core.device.utils import device_provisioned
active = FacilityUser.get_is_active_q()
superusers = DevicePermissions.objects.filter(active, is_superuser=True)
admin = superusers.exists() or Role.objects.filter(active, kind=role_kinds.ADMIN).exists()
flags = (device_provisioned(), Facility.objects.exists(), FacilityUser.objects.exists(), admin)
state = 'LAMP_READY' if all(flags) else 'LAMP_PARTIAL' if any(flags) else 'LAMP_EMPTY'
"""
# A private file can be left over from a different classroom. Do not open it or
# attempt a login. Check the original three accounts together in one facility.
STARTER = """
users = FacilityUser.objects
homes = superusers.filter(user__username="admin").values_list("user__facility_id", flat=True)
coaches = users.filter(username="parent", facility_id__in=homes).values_list("facility_id", flat=True)
matches = users.filter(username="learner", facility_id__in=coaches).exists()
state = 'LAMP_CHANGED' if state == 'LAMP_READY' and not matches else state
"""


def stop(message):
    print(message)
    return 1


def login_file():
    # lexists alone cannot distinguish missing files from unreadable paths.
    try:
        info = preflight.account_file().lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or not info.st_size:
        raise ValueError("Check file permissions")
    return True


def classroom_state(secure, *, starter=False):
    compose = COMPOSE if secure else PREVIEW
    query = STATUS + (STARTER if starter else "") + "print(state)\n"
    reply = run(*compose, "exec", "-T", "kolibri", *MANAGE, "shell",
                data=query, capture=True, timeout=90)
    return checked_state(reply)


def checked_state(reply):
    results = [line for line in reply.splitlines() if line.startswith("LAMP_")]
    if len(results) != 1 or results[0] not in ("LAMP_READY", "LAMP_EMPTY"):
        if results == ["LAMP_PARTIAL"]:
            print("Could not confirm a complete classroom with an administrator. Keep your files and ask the owner for help.")
        elif results == ["LAMP_CHANGED"]:
            print("Could not match the original demo accounts to this classroom. They may have changed.")
            print("Keep your current passwords and ask the owner to check the original installation. Do not reinstall.")
        raise ValueError("Inconclusive classroom state")
    return results[0]


def check_classroom(secure, *, allow_first=False):
    # Never direct a parent to an unrelated service on these ports.
    users = run("podman", "ps", "-a", "--filter", "volume=" + PROJECT + "_classroom",
                "--format", "{{.Names}}", capture=True)
    if users != PROJECT + "_kolibri_1":
        raise ValueError("Unconfirmed classroom volume")
    name = certificate.portal(PROJECT, "127.0.0.1")
    state = None
    if secure:
        try:
            output = certificate.default_output()
            # A manually configured classroom has no starter login file. Only
            # an empty classroom can still need its first public certificate.
            if allow_first and not os.path.lexists(output) and not login_file():
                state = classroom_state(True)
                if state != "LAMP_EMPTY" or login_file():
                    raise ValueError("Missing original certificate")
            certificate.verify(name, "localhost", output, require_saved=state is None)
        except (OSError, ValueError, subprocess.SubprocessError):
            print("HTTPS verification failed. Stop before signing in. Keep existing trust settings.")
            print("Check both ports and the saved public certificate. See Recovery in docs/classroom-https.md.")
            raise
    else:
        if os.path.lexists(certificate.default_output()) or not certificate.legacy_preview(name):
            raise ValueError("Unexpected classroom mode")
        run("sh", "tests/smoke.sh", timeout=90)
    if state is not None:
        return state
    starter = login_file()
    state = classroom_state(secure, starter=starter)
    if starter != login_file():
        raise ValueError("Login file changed during the classroom check")
    return state


def browser_steps(secure):
    if secure:
        print("Before signing in, use a separate Firefox profile for school. Browser trust is manual.")
        print("First visit in this profile? Open Settings → Privacy & Security → View Certificates.")
        print("Choose Authorities → Import. Select the public classroom.crt file shown above.")
        print("Compare the entire SHA-256 fingerprint with this terminal before trusting it for websites.")
        print("Cancel if you cannot confirm a match. See Trust this classroom in docs/first-run.md.")
        print("Stop on any certificate warning. Never enter a password while a warning remains.")
        print("Open https://localhost:8080/ on this computer and choose Open classroom.")
    else:
        print("Existing local HTTP preview only. Keep this on the same computer with fictional accounts.")
        print("Open http://127.0.0.1:8080/ on this computer and choose Open classroom.")


def first_report(secure):
    browser_steps(secure)
    print("Use your existing passwords. The starter’s initial logins are in", ACCOUNT)
    print("Open this file privately. Never paste it into chat or a support ticket.")
    print("1. As learner, open The Good Samaritan. Finish the activity, try the quiz and sign out.")
    print("2. As parent, open Coach → Quizzes. Find Sample Learner’s result and sign out.")
    print("3. Try the downloaded lesson offline while the classroom is running.")
    print("Sign out before pausing. See Return or recover in docs/first-run.md.")
    return 0


def running_project():
    return run("podman", "ps", "--filter", "label=io.podman.compose.project=" + PROJECT,
               "--format", "{{.Names}}", capture=True)


def new_project_available():
    return not login_file() and not run(
        "podman", "ps", "-a", "--filter", "label=io.podman.compose.project=" + PROJECT,
        "--format", "{{.ID}}", capture=True)


def checked_kit():
    try:
        return portable.verify()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        print("Kit check failed. Keep your classroom and trust settings. Check the original ZIP in docs/portable-kit.md.")
        return False


def stopped_kit():
    """Offer manual steps only for the local HTTPS pair from this folder."""
    template = ('{{index .Config.Labels "com.docker.compose.project.working_dir"}}\n'
                '{{index .Config.Labels "com.docker.compose.project.config_files"}}\n'
                '{{json .HostConfig.PortBindings}}')
    local = {f"{port}/tcp": [{"HostIp": "127.0.0.1", "HostPort": port}] for port in ("8080", "8081")}
    for service, allowed in (("kolibri", (None, {})), ("portal", (local,))):
        folder, files, ports = run("podman", "container", "inspect", "--format", template,
                                   f"{PROJECT}_{service}_1", capture=True).splitlines()
        if (folder != str(certificate.ROOT) or files != "compose.yaml,compose.https.yaml"
                or json.loads(ports) not in allowed):
            return stop("Cannot confirm the original folder and local HTTPS settings. " + RECOVERY)
    return stop(STOPPED_KIT)


def kit_services(manifest):
    """Match kit image IDs, states and named mounts. Never recreate containers."""
    states = set()
    for service, directory, suffix in (("kolibri", "/kolibri", "classroom"), ("portal", "/data", "classroom_tls")):
        volume = f"{PROJECT}_{suffix}"
        name = f"{PROJECT}_{service}_1"
        template = ('{{.Image}} {{.State.Status}} {{range .Mounts}}{{if eq .Destination "'
                    + directory + '"}}{{.Name}}{{end}}{{end}}')
        details = run("podman", "container", "inspect", "--format", template, name, capture=True).split()
        if len(details) != 3 or details[0] != manifest["images"][service]["id"] or details[2] != volume:
            raise ValueError("Unexpected classroom container")
        run("podman", "volume", "exists", volume)
        states.add(details[1])
    if states <= {"stopped", "exited"}:
        return stopped_kit()
    if states != {"running"}:
        return stop("The classroom is only partly available. " + RECOVERY)
    return 0


def recovery_advice(kit):
    """Keep temporary trials available even when recovery cannot identify this build."""
    identified = True
    if not kit:
        try:
            family_restore.revision()
        except (OSError, ValueError, subprocess.SubprocessError):
            identified = False
            print("Temporary trial only. We could not check the Git history needed for guided backup and recovery.")
            print("For a lasting classroom, use a trusted Git checkout or verified USB kit. See docs/ubuntu-setup.md.")
    gpg = bool(shutil.which("gpg"))
    if not gpg:
        print("Install GnuPG for guided backup and recovery. Ask a helper to follow docs/ubuntu-setup.md.")
    print("Setup makes no backup. Keep a separate drive and test recovery with fictional records.")
    return identified, gpg


def configured_classroom():
    print("Configured classroom found. Use your existing administrator account.")
    print("If you expected demo logins, stop and review docs/first-run.md.")
    print("After checking browser trust, open https://localhost:8080/ in your School profile.")
    return 0


def assisted_check(*, details=None):
    kit = portable.present(certificate.ROOT)
    if kit:
        manifest = checked_kit()
        if not manifest:
            return 1
    # Never guess that an empty classroom is an interrupted demo, or save a
    # replacement certificate during a check. Keep setup and checking separate.
    if os.path.lexists(certificate.default_output()):
        if preflight.main([], returning=True, assisted=True):
            return stop(RECOVERY)
        if kit:
            try:
                if kit_services(manifest):
                    return 1
            except (OSError, ValueError, subprocess.SubprocessError):
                return stop("Could not match both classroom images and volumes to this kit. " + RECOVERY)
        elif not running_project():
            return stop(STOPPED)
        state = check_classroom(True)
        if state == "LAMP_EMPTY":
            if login_file():
                return stop("The login file and classroom disagree. " + RECOVERY)
            if details is not None:
                details["classroom"] = "empty"
            print("Parent action needed. No classroom accounts yet.")
            print("For a blank classroom, finish the private setup in docs/assisted-setup.md.")
            if not kit:
                print("For an interrupted demo, keep the files and see Return or recover in docs/first-run.md.")
            return 0
        starter = login_file()
        if details is not None:
            details["classroom"] = "demo" if starter else "configured"
        if not starter:
            return configured_classroom()
        print("Existing local classroom verified. Keep your current logins private.")
        print("After checking browser trust, open https://localhost:8080/ on this computer.")
        return 0
    if preflight.main([], assisted=True):
        return stop("Setup paused. Review the checks above with the owner. See docs/assisted-setup.md.")
    if not new_project_available():
        return stop(RECOVERY)
    identified, gpg = recovery_advice(kit)
    if details is not None:
        details.update(recovery=identified, gpg=gpg)
    print("Ready for a new local classroom. Nothing has been installed.")
    if kit:
        print("Use the setup wizard to check this kit and install a blank classroom.")
        return 0
    print("Demo downloads three books and creates fictional accounts. Blank leaves account setup to you.")
    print("Both download software and use HTTPS on this computer only. Confirm your choice before creating one.")
    return 0


def guide(returning, *, create=None):
    kit = portable.present(certificate.ROOT)
    if kit and returning:
        # A blank kit never has an interrupted demo to retry. Returning must
        # not create a certificate, download books or provision accounts.
        if not os.path.lexists(certificate.default_output()):
            return stop("Cannot find the original classroom certificate. " + RECOVERY)
        return assisted_check()
    if kit:
        if create != "blank":
            return stop("Use the portable setup wizard for a new blank classroom. See docs/portable-kit.md.")
        if not checked_kit():
            return 1
    if preflight.main([], returning=returning, assisted=create is not None):
        if create is not None:
            return stop("No classroom created. Keep existing files. Run python3 classroom/start.py --check.")
        return stop(RECOVERY if returning else "Setup stopped before installation. Try option 1 for a paper lesson.")
    secure = True
    if not returning:
        recovery_advice(kit)
        if create is None:
            print("This creates a classroom on this computer only. Internet is needed for the software and three books.")
            print("It enables HTTPS on ports 8080 and 8081 and exports a public certificate.")
            print("You decide whether to trust it in a dedicated browser profile.")
            print("It creates sample accounts and stores their initial passwords privately in", ACCOUNT)
            print("Allow space for downloads and backups. Keep this terminal open until setup finishes.")
            if input("Type START to continue, or press Enter to cancel. ").strip() != "START":
                print("Cancelled before installation.")
                return 0
            # Repeat the gates after the user has had time to read the prompt.
            if preflight.main([]):
                return stop(RECOVERY)
        if not new_project_available():
            return stop(RECOVERY)
        print("Starting the classroom. Downloads may take several minutes.", flush=True)
        try:
            run(*COMPOSE, "up", "-d", "--wait", "--wait-timeout", "180", timeout=1200)
        except (OSError, subprocess.SubprocessError):
            return stop("The classroom did not finish starting. Check the connection, available space and Podman "
                        "networking before continuing. " + RECOVERY)

    print("Checking the local classroom and account setup.", flush=True)
    if returning:
        # A stopped classroom needs the original configuration. Do not recreate containers here.
        if not running_project():
            return stop(STOPPED)
        secure = not certificate.legacy_preview(certificate.portal(PROJECT, "127.0.0.1"))
    state = check_classroom(secure, allow_first=True)
    if state == "LAMP_READY":
        if returning and login_file():
            return first_report(secure)
        if returning and secure:
            return configured_classroom()
        return stop("A classroom already exists. " + RECOVERY)
    if login_file():
        return stop("A login file exists but setup is incomplete. " + RECOVERY)
    if create == "blank":
        print("Blank classroom started. No sample accounts, lessons or books were installed.")
        browser_steps(True)
        print("Finish setup privately now. The first person to finish becomes administrator.")
        print("Follow the Parent guide for Group learning. See docs/assisted-setup.md.")
        return 0
    if returning:
        print("This running classroom has no accounts or facility and no initial login file.")
        print("Retry only if this is your interrupted starter. It downloads three books, creates")
        print("sample accounts on this computer and stores the initial logins privately in", ACCOUNT)
        if input("Type RETRY to finish, or press Enter to leave it untouched. ").strip() != "RETRY":
            print("No changes made.")
            return 0
        if preflight.custom_config() or check_classroom(secure) != "LAMP_EMPTY" or login_file():
            return stop(RECOVERY)
    print("Preparing lessons and initial accounts. Keep this terminal open.", flush=True)
    environment = dict(os.environ, COMPOSE_PROJECT_NAME=PROJECT, COMPOSE_PATH_SEPARATOR=":",
                       COMPOSE_FILE="compose.yaml:compose.https.yaml" if secure else "compose.yaml")
    try:
        run(sys.executable, "classroom/install.py", timeout=1800, env=environment)
    except (OSError, subprocess.SubprocessError):
        return stop("The lesson download or account setup stopped. Keep existing files. "
                    "Follow Return or recover in docs/first-run.md before retrying.")
    if not login_file() or check_classroom(secure) != "LAMP_READY":
        return stop(RECOVERY)
    return first_report(secure)


def wizard_check():
    """Report the same check to the local wizard without interpreting translated instructions."""
    details = dict(classroom=None, recovery=None, gpg=None)
    output = StringIO()
    try:
        with redirect_stdout(output):
            code = assisted_check(details=details)
    except (EOFError, KeyboardInterrupt, OSError, ValueError, subprocess.SubprocessError):
        print(output.getvalue(), end="")
        raise
    if code:
        print(output.getvalue(), end="")
    else:
        print(json.dumps(dict(message=output.getvalue(), **details)))
    return code


def assisted(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true",
                        help="check a new installation or verify a running local HTTPS classroom without installing")
    action.add_argument("--wizard-check", action="store_true", help=argparse.SUPPRESS)
    action.add_argument("--create", action="append", choices=("demo", "blank"),
                        help="create a new local HTTPS classroom after the owner chooses demo or blank")
    args = parser.parse_args(argv)
    if args.create and len(args.create) != 1:
        parser.error("Choose either demo or blank once.")
    try:
        if args.wizard_check:
            return wizard_check()
        if args.check:
            return assisted_check()
        return guide(False, create=args.create[0])
    except (EOFError, KeyboardInterrupt, OSError, ValueError, subprocess.SubprocessError):
        return stop("Could not confirm setup. Do not retry installation or change browser trust. " + RECOVERY)


def main(argv=()):
    if argv:
        return assisted(argv)
    print("Flask and Lamp")
    print("1  Try a ten-minute paper lesson offline")
    print("2  Set up a new local HTTPS classroom")
    print("3  Return to a classroom or check an interrupted setup")
    print("4  Learn about optional phone and router controls")
    print("5  Check classroom, storage and backups without making changes")
    try:
        choice = input("Choose 1–5, or press Enter to stop. ").strip()
        if choice == "1":
            print("Open docs/start-here.html in your browser. Choose Try a lesson on paper.")
            print("Use twelve marks to share a picnic between three people, then four.")
        elif choice in ("2", "3"):
            return guide(returning=choice == "3")
        elif choice == "4":
            print("Lessons work without device controls. Read Optional household controls in docs/first-run.md.")
        elif choice == "5":
            return family_status.main([])
        elif choice:
            return stop("Choose a number from 1 to 5 next time. No changes made.")
        return 0
    except (EOFError, KeyboardInterrupt):
        return stop("Stopped. If setup started, use option 3 before retrying.")
    except (OSError, ValueError, subprocess.SubprocessError):
        return stop("Setup could not be confirmed. " + RECOVERY)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
