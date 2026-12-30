"""Guide a first visit, interruption and return with fictional tools in a temp home."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'classroom'))
import certificate
import install
import start
import wizard


class ManagementIdentity(unittest.TestCase):
    """Run the in-container launcher with a fictional ID and a stand-in for Kolibri."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.node = self.root / '.node_id'
        self.example = b'11111111-1111-4111-8111-111111111111'
        command = self.root / 'kolibri'
        command.write_text("""#!/bin/sh
set -eu
test "$MORANGO_NODE_ID" = "$EXPECTED"
test "$MORANGO_SYSTEM_ID" = "$EXPECTED"
test "$#" = 3 && test "$1" = manage && test "$2" = shell && test "$3" = 'two words; $literal' || exit 2
IFS= read -r line
test "$line" = 'fictional input'
echo 'Simulated command failure' >&2
exit 9
""")
        command.chmod(0o700)

    def invoke(self):
        with patch.object(install, 'execute') as execute:
            install.manage('shell', 'two words; $literal', stdin='fictional input\n')
        argv, options = execute.call_args
        self.assertEqual(argv[:len(install.MANAGE)], install.MANAGE)
        self.assertEqual(argv[0], 'python')
        self.assertEqual(install.MANAGE[-1], '/kolibri/.node_id')
        command = [sys.executable, *argv[1:]]
        command[len(install.MANAGE) - 1] = str(self.node)
        env = dict(PATH=str(self.root), EXPECTED=self.example.decode(),
                   MORANGO_SYSTEM_ID='wrong', MORANGO_NODE_ID='wrong')
        return subprocess.run(command, input=options['stdin'].encode(), env=env,
                              capture_output=True, timeout=5)

    def test_supplies_saved_identity_and_preserves_stdin_arguments_and_errors(self):
        for contents in (self.example, self.example + b'\n'):
            self.node.write_bytes(contents)
            result = self.invoke()
            self.assertEqual(result.returncode, 9)
            self.assertEqual(result.stdout, b'')
            self.assertEqual(result.stderr, b'Simulated command failure\n')
            self.assertEqual(self.node.read_bytes(), contents)

    def test_missing_or_bad_identity_stops_without_fallback(self):
        def refused():
            result = self.invoke()
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b'')
            self.assertIn(b'saved classroom identity', result.stderr)
            self.assertNotIn(self.example, result.stderr)

        refused()
        self.assertFalse(self.node.exists())
        for contents in (b'', b'invalid', self.example[:-1], self.example.replace(b'4111', b'1111'),
                         self.example + b'\nmore',
                         self.example + b'\n\n', self.example + b'\xff'):
            self.node.write_bytes(contents)
            refused()
            self.assertEqual(self.node.read_bytes(), contents)
        self.node.unlink()
        other = self.root / 'other'
        other.write_bytes(self.example)
        self.node.symlink_to(other)
        refused()
        self.node.unlink()
        os.mkfifo(self.node)
        refused()


class Guide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Disposable public CA fixtures. No private keys are retained.
        cls.roots = [subprocess.check_output([
            "openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-keyout", os.devnull, "-nodes", "-subj", "/CN=Test classroom",
            "-addext", "basicConstraints=critical,CA:TRUE"
        ], text=True, stderr=subprocess.DEVNULL) for _ in range(2)]

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = home.name
        self.volume = 1  # podman volume exists returns 1 for absent, 0 for present
        self.service = ''
        self.state = 'LAMP_EMPTY'
        self.ca = self.roots[0]
        self.https = True
        self.verified = []
        self.portal = "flask-and-lamp_portal_1"
        self.extra_volume = 1
        self.address = '127.0.0.1'
        self.interrupt = None
        self.actions = []
        for mock in (
            patch.dict(os.environ, {'HOME': self.home}, clear=True),
            patch('platform.system', return_value='Linux'),
            patch('platform.machine', return_value='x86_64'),
            patch('shutil.which', return_value='/fake/bin/tool'),
            patch('start.preflight.free', return_value=True),
            patch('subprocess.check_output', side_effect=self.inspect),
            patch('subprocess.run', side_effect=self.fake),
        ):
            mock.start()
            self.addCleanup(mock.stop)
        self.file = start.preflight.account_file()
        self.cert = certificate.default_output()

    def inspect(self, args, **kwargs):
        if args == ('podman-compose', '--version'):
            return 'podman-compose version 1.6.0'
        self.assertEqual(args[:2], ('podman', 'info'))
        return 'true ' + self.home

    def fake(self, command, **kwargs):
        if command[:3] == ['podman', 'volume', 'exists']:
            return SimpleNamespace(returncode=self.extra_volume if command[-1].endswith("_tls") else self.volume)
        self.assertEqual(kwargs['stderr'], subprocess.DEVNULL)
        value = ''
        if command == ("git", "rev-parse", "--show-toplevel"):
            # An extracted ZIP can also sit inside an unrelated repository.
            root = certificate.ROOT
            value = str(root if (root / ".git").exists() else root.parent)
        elif command == ("git", "rev-parse", "--verify", "HEAD"):
            value = "a" * 40
        elif command[:2] == ('podman', 'ps'):
            value = self.portal if "label=com.docker.compose.service=portal" in command else self.service
        elif command[:3] == ("podman", "exec", self.portal):
            if command[3:5] == ("sh", "-c"):
                value = "disable_redirects" if self.https else ""
            else:
                self.assertEqual(command[3:], ("cat", certificate.PUBLIC_CA))
                value = self.ca
        elif command[:2] == ('podman', 'port'):
            value = self.address + ':' + command[-1].split('/')[0]
        elif command == (*start.COMPOSE, 'up', '-d', '--wait', '--wait-timeout', '180'):
            self.actions.append('start')
            self.volume = 0
            self.service = 'flask-and-lamp_kolibri_1'
        elif command == ('sh', 'tests/smoke.sh'):
            env = kwargs["env"] or {}
            if self.https:
                self.assertEqual(env["PORTAL_SCHEME"], "https")
                self.assertIn(env["PORTAL_IP"], ("localhost", self.address))
                self.assertEqual(Path(env["CURL_CA_BUNDLE"]).read_text(), self.ca)
            else:
                self.assertNotIn("PORTAL_SCHEME", env)
            self.verified.append(env.get("PORTAL_SCHEME", "http"))
            if self.interrupt == 'conflict':
                self.cert.write_text(self.roots[1])
            if self.interrupt == 'smoke':
                raise subprocess.CalledProcessError(1, command, stderr='secret-fixture')
        elif command == (*(start.COMPOSE if self.https else start.PREVIEW), 'exec', '-T', 'kolibri', *install.MANAGE, 'shell'):
            expected = start.STATUS + (start.STARTER if self.file.exists() else "") + "print(state)\n"
            self.assertEqual(kwargs['input'], expected)
            value = 'secret-fixture\n' + self.state
        elif command == (sys.executable, 'classroom/install.py'):
            self.assertEqual(kwargs['stdout'], subprocess.DEVNULL)
            self.actions.append('install')
            self.assertEqual(kwargs["env"]["COMPOSE_FILE"], "compose.yaml:compose.https.yaml"
                             if self.https else "compose.yaml")
            if self.interrupt == 'before':
                raise subprocess.TimeoutExpired(command, 1, output='secret-fixture')
            self.file.parent.mkdir(parents=True, exist_ok=True)
            install.save_accounts(self.file, {'fictional': 'secret-fixture'})
            if self.interrupt == 'between':
                raise KeyboardInterrupt
            self.state = 'LAMP_READY'
            if self.interrupt == 'after':
                raise KeyboardInterrupt
        else:
            self.fail(command)
        return SimpleNamespace(stdout=value)

    def visit(self, choices, expected=0):
        self.actions.clear()
        log = StringIO()
        with (patch('builtins.input', side_effect=choices), redirect_stdout(log), redirect_stderr(log)):
            result = start.main()
        self.assertEqual(result, expected, log.getvalue())
        self.assertNotIn('secret-fixture', log.getvalue())
        return log.getvalue()

    def assistant(self, *args, expected=0):
        log = StringIO()
        self.actions.clear()
        with (patch('builtins.input', side_effect=AssertionError('Unexpected menu prompt')),
              redirect_stdout(log), redirect_stderr(log)):
            result = start.main(list(args))
        self.assertEqual(result, expected, log.getvalue())
        self.assertNotIn('secret-fixture', log.getvalue())
        return log.getvalue()

    def assert_verified(self, report):
        digest = hashlib.sha256(certificate.public_root(self.ca)).digest().hex(":").upper()
        self.assertEqual(wizard.public_copy(report), (self.ca, digest))

    def test_check_only_reports_what_it_verified(self):
        # The test suite also runs from GitHub's ZIP. Give this case a known
        # checkout identity, then cover the missing history separately below.
        with patch("start.family_restore.revision", return_value="a" * 40):
            first = json.loads(self.assistant('--wizard-check'))
        self.assertIsNone(first["classroom"])
        self.assertIs(first["recovery"], True)
        self.assertIs(first["gpg"], True)
        self.assertIn("Ready for a new", first["message"])
        self.assertFalse(self.actions)
        self.assistant("--create", "blank")
        original = self.cert.read_bytes()
        for state, expected in [("LAMP_EMPTY", "empty"), ("LAMP_READY", "configured")]:
            self.state = state
            data = json.loads(self.assistant("--wizard-check"))
            self.assertEqual(data["classroom"], expected)
            self.assertIsNone(data["recovery"])
            self.assertIsNone(data["gpg"])
            self.assert_verified(data["message"])
            self.assertFalse(self.file.exists())
            self.assertFalse(self.actions)
        self.state = "LAMP_PARTIAL"
        self.assertIn("administrator", self.assistant("--wizard-check", expected=1))
        self.assertEqual(original, self.cert.read_bytes())
        self.assertFalse(self.actions)

    def test_assisted_check_and_demo(self):
        self.assertIn('Ready for a new', self.assistant('--check'))
        self.assertEqual(os.listdir(self.home), [])
        self.assertFalse(self.actions)
        report = self.assistant('--create', 'demo')
        self.assertIn('Coach', report)
        self.assert_verified(report)
        self.assertEqual(self.actions, ['start', 'install'])
        original = self.file.read_bytes()
        original_open = Path.open

        def private_open(path, *args, **kwargs):
            self.assertNotEqual(path, self.file)
            return original_open(path, *args, **kwargs)

        with patch.object(Path, 'open', private_open):
            report = self.assistant('--check')
            self.assertIn('Existing local classroom verified', report)
            self.assert_verified(report)
            data = json.loads(self.assistant("--wizard-check"))
            self.assertEqual(data["classroom"], "demo")
            self.assert_verified(data["message"])
        self.assertFalse(self.actions)
        for choice in ('blank', 'demo'):
            self.assistant('--create', choice, expected=1)
            self.assertFalse(self.actions)
        self.assertEqual(original, self.file.read_bytes())

    def test_assisted_blank_and_manual_account(self):
        log = self.assistant('--create', 'blank')
        self.assertEqual(self.actions, ['start'])
        self.assertEqual(self.verified, ['https'])
        self.assert_verified(log)
        self.assertIn('first person', log)
        self.assertNotIn('The Good Samaritan', log)
        self.assertFalse(self.file.exists())
        self.assertIn('Parent action needed', self.assistant('--check'))
        self.assertFalse(self.actions)
        self.state = 'LAMP_READY'
        self.assertIn('administrator account', self.assistant('--check'))
        self.assertFalse(self.actions)
        self.assertFalse(self.file.exists())
        self.assistant('--create', 'demo', expected=1)
        self.assertFalse(self.actions)

    def test_changed_starter_never_gives_sign_in_or_provisions_accounts(self):
        self.assistant("--create", "demo")
        original = self.file.read_bytes(), self.cert.read_bytes()
        self.state = "LAMP_CHANGED"
        report = self.assistant("--wizard-check", expected=1)
        self.assertIn("Could not match the original demo accounts", report)
        self.assertNotIn("Existing local classroom verified", report)
        self.assertFalse(self.actions)
        self.assertEqual((self.file.read_bytes(), self.cert.read_bytes()), original)

    def test_assisted_interruption_never_retries(self):
        self.interrupt = 'before'
        self.assistant('--create', 'demo', expected=1)
        self.assertIn('interrupted demo', self.assistant('--check'))
        self.assertFalse(self.actions)
        install.save_accounts(self.file, {'fictional': 'secret-fixture'})
        self.assertIn('disagree', self.assistant('--check', expected=1))
        self.assertFalse(self.actions)

    def test_assisted_check_preserves_trust_and_storage(self):
        self.assistant('--create', 'demo')
        self.ca = self.roots[1]
        self.assistant('--check', expected=1)
        self.assertEqual(self.cert.read_text(), self.roots[0])
        self.assertFalse(self.actions)
        self.ca = self.roots[0]
        self.service = ''
        paused = self.assistant('--check', expected=1)
        self.assertIn("not running", paused)
        self.assertIn("Never run setup again", paused)
        self.assertNotIn("start --wait", paused)
        self.assertNotIn("https://localhost:8080/", paused)
        self.assertFalse(self.actions)
        self.service = 'flask-and-lamp_kolibri_1'
        self.address = '0.0.0.0'
        self.assistant('--check', expected=1)
        self.cert.unlink()
        self.assistant('--check', expected=1)
        self.assertFalse(self.cert.exists())
        self.assertFalse(self.actions)
        self.assertEqual(self.verified, ['https', 'https'])

    def test_assisted_creation_rechecks_conflicts(self):
        self.assistant('--check')
        self.service = 'pre-existing-project'
        for args in (('--check',), ('--create', 'demo'), ('--create', 'blank')):
            self.assistant(*args, expected=1)
            self.assertFalse(self.actions)
        self.service = ''
        with patch('shutil.which', return_value=None):
            self.assertIn('Missing podman', self.assistant('--check', expected=1))
        with patch.dict(os.environ, {'PORTAL_IP': '192.0.2.10'}):
            self.assertIn('Custom', self.assistant('--create', 'blank', expected=1))
        with patch('subprocess.check_output', side_effect=['wrong version', 'true ' + self.home]):
            self.assertIn('1.6.0', self.assistant('--create', 'demo', expected=1))
        self.assertFalse(self.actions)

    def test_assisted_arguments_are_explicit(self):
        for args in (['--c', 'demo'], ['--create'], ['--create', 'other'],
                     ['--check', '--create', 'blank'], ['--create', 'blank', '--create', 'demo']):
            with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                start.main(args)
        self.assertFalse(self.actions)

    def test_offline_and_optional(self):
        with patch('shutil.which', side_effect=AssertionError('should not need installed tools')):
            self.assertIn('start-here.html', self.visit(['1']))
            self.assertIn('Optional household', self.visit(['4']))
            self.visit([''])
        self.assertEqual(os.listdir(self.home), [])

    def test_status_only(self):
        with patch("start.family_status.main", return_value=0) as report:
            self.visit(["5"])
            report.assert_called_once_with([])
        self.assertFalse(self.actions)

    def test_extracted_source_warns_before_installation(self):
        with patch.object(certificate, "ROOT", Path(self.home)):
            log = self.visit(["2", ""])
            self.assertIn("guided backup and recovery", log)
            self.assertIn("docs/ubuntu-setup.md", log)
            self.assertIn("Cancelled before installation", log)
            self.assertFalse(self.actions)
            # A linked Git worktree has a .git file instead of a directory.
            (Path(self.home) / ".git").touch()
            self.assertNotIn("Temporary trial only", self.visit(["2", ""]))

    def test_assisted_source_zip_warns_before_choice_and_during_creation(self):
        with patch.object(certificate, "ROOT", Path(self.home)):
            report = self.assistant("--check")
            data = json.loads(self.assistant("--wizard-check"))
            self.assertIs(data["recovery"], False)
            self.assertIs(data["gpg"], True)
            self.assertIn("Temporary trial only", report)
            self.assertIn("verified USB kit", report)
            self.assertFalse(self.actions)
            self.assertEqual(os.listdir(self.home), [])
            self.assertIn("Temporary trial only", self.assistant("--create", "blank"))
            self.assertEqual(self.actions, ["start"])

    def test_assisted_missing_recovery_tools_keep_temporary_setup_available(self):
        with patch("start.family_restore.revision", side_effect=FileNotFoundError), \
                patch("shutil.which", side_effect=lambda tool: None if tool == "gpg" else "tool"):
            report = self.assistant("--check")
            self.assertIn("Temporary trial only", report)
            self.assertIn("Install GnuPG", report)
            data = json.loads(self.assistant("--wizard-check"))
            self.assertIs(data["recovery"], False)
            self.assertIs(data["gpg"], False)
            self.assertIn("Setup makes no backup", report)
            self.assertFalse(self.actions)

    def test_portable_menu_keeps_demo_off(self):
        with patch.object(certificate, "ROOT", Path(self.home)):
            (Path(self.home) / "portable-images").mkdir()
            self.assertIn("portable setup wizard", self.visit(["2"], expected=1))
            self.assertFalse(self.actions)

            self.assertIn("portable setup wizard", self.assistant("--create", "demo", expected=1))
            self.assertFalse(self.actions)
            with patch("start.portable.verify", side_effect=ValueError):
                self.assertIn("Kit check failed", self.assistant("--create", "blank", expected=1))
                self.assertFalse(self.actions)
            with patch("start.portable.verify") as verify:
                self.assistant("--create", "blank")
                verify.assert_called_once_with()
                self.assertEqual(self.actions, ["start"])

    def test_portable_return_preserves_blank_and_manual_accounts(self):
        self.assistant("--create", "blank")
        original = self.cert.read_bytes()
        with patch.object(start.portable, "present", return_value=True), \
                patch.object(start.portable, "verify", return_value={"revision": "fixture"}) as verify, \
                patch.object(start, "kit_services", return_value=0) as services:
            self.assertIn("No classroom accounts", self.visit(["3"]))
            self.assertFalse(self.actions)
            self.state = "LAMP_READY"
            self.assertIn("existing administrator", self.visit(["3"]))
            self.assertIn("existing administrator", self.assistant("--check"))
            self.assertEqual(verify.call_count, 3)
            self.assertEqual(services.call_count, 3)
            self.assertFalse(self.actions)
            self.assertFalse(self.file.exists())
            self.assertEqual(self.cert.read_bytes(), original)
            self.cert.unlink()
            self.assertIn("original classroom certificate", self.visit(["3"], expected=1))
            self.assertFalse(self.cert.exists())

    def test_damaged_kit_stops_before_service_checks(self):
        self.assistant("--create", "blank")
        original = self.cert.read_bytes()
        with patch.object(start.portable, "present", return_value=True), \
                patch.object(start.portable, "verify", side_effect=ValueError), \
                patch.object(start.preflight, "main", side_effect=AssertionError):
            self.assertIn("Kit check failed", self.assistant("--check", expected=1))
            self.assertIn("Kit check failed", self.visit(["3"], expected=1))
            self.assertFalse(self.actions)
            self.assertEqual(self.cert.read_bytes(), original)

    def test_portable_stopped_changed_or_partial(self):
        self.assistant("--create", "blank")
        original = self.cert.read_bytes()
        manifest = {"images": {"kolibri": {"id": "a" * 64}, "portal": {"id": "b" * 64}}}
        folder = f"{certificate.ROOT}\ncompose.yaml,compose.https.yaml\n"
        ports = json.dumps({f"{port}/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(port)}]
                            for port in (8080, 8081)})
        for state, image, volume, expected in [
            ("stopped", "b", "classroom_tls", "Both classroom containers are stopped"),
            ("running", "b", "classroom_tls", "only partly available"),
            ("exited", "c", "classroom_tls", "Could not match"),
            ("exited", "b", "other_volume", "Could not match"),
        ]:
            details = ["a" * 64 + " exited flask-and-lamp_classroom", "",
                       image * 64 + f" {state} flask-and-lamp_{volume}", "", folder + "{}", folder + ports]
            with patch.object(start.portable, "present", return_value=True), \
                    patch.object(start.portable, "verify", return_value=manifest), \
                    patch.object(start, "run", side_effect=details) as commands:
                report = self.assistant("--wizard-check", expected=1)
                self.assertIn(expected, report)
                self.assertEqual("start --wait" in report, state == "stopped")
                self.assertNotIn("https://localhost:8080/", report)
                for call in commands.call_args_list:
                    self.assertIn(call.args[:3], [("podman", "volume", "exists"),
                                                 ("podman", "container", "inspect")])
            self.assertEqual(self.cert.read_bytes(), original)
            self.assertFalse(self.actions)

        for kolibri, portal in [
            ("different folder\ncompose.yaml,compose.https.yaml\n{}", folder + ports),
            (folder + "{}", folder.replace(",compose.https.yaml", "") + ports),
            (folder + ports, folder + ports),
            (folder + "null", folder + ports.replace("127.0.0.1", "0.0.0.0")),
            (folder + "{}", folder + "{}"),
            (folder + "{}", "unknown"),
            (folder + "{}", subprocess.CalledProcessError(1, "inspect")),
        ]:
            details = ["a" * 64 + " exited flask-and-lamp_classroom", "",
                       "b" * 64 + " stopped flask-and-lamp_classroom_tls", "", kolibri, portal]
            with patch.object(start.portable, "present", return_value=True), \
                    patch.object(start.portable, "verify", return_value=manifest), \
                    patch.object(start, "run", side_effect=details):
                report = self.assistant("--check", expected=1)
                self.assertIn("original owner", report)
                self.assertNotIn("start --wait", report)
                self.assertNotIn("https://localhost:8080/", report)
                self.assertEqual(self.cert.read_bytes(), original)
                self.assertFalse(self.actions)

    def test_new_and_return(self):
        self.visit(['2', ''])
        self.assertFalse(self.actions)
        log = self.visit(['2', 'START'])
        self.assertIn("Coach", log)
        self.assertIn("https://localhost:8080/", log)
        digest = hashlib.sha256(certificate.public_root(self.ca)).digest().hex(":").upper()
        self.assertIn("SHA-256 fingerprint: " + digest, log)
        self.assertIn("separate Firefox profile", log)
        self.assertIn("Authorities", log)
        self.assertLess(log.index(digest), log.index("Compare the entire SHA-256"))
        self.assertLess(log.index("Stop on any certificate warning"), log.index("https://localhost:8080/"))
        self.assertIn("classroom.crt", log)
        self.assertEqual(self.cert.read_text(), self.ca)
        self.assertFalse(self.cert.stat().st_mode & 0o077)
        self.assertEqual(self.verified, ["https", "https"])
        self.assertIn("compose.https.yaml", start.COMPOSE)
        self.assertEqual(self.actions, ['start', 'install'])
        original = self.file.read_bytes()
        self.visit(['2'], 1)
        self.assertFalse(self.actions)
        self.assertIn('Sample Learner', self.visit(['3']))
        self.assertFalse(self.actions)
        self.assertEqual(self.file.read_bytes(), original)

    def test_menu_return_to_configured_blank(self):
        self.assistant("--create", "blank")
        self.state = "LAMP_READY"  # The parent finished setup in the browser.
        original = self.cert.read_bytes()
        output = self.visit(["3"])
        self.assertIn("existing administrator account", output)
        self.assertIn("https://localhost:8080/", output)
        self.assertIn("expected demo logins", output)
        self.assertNotIn("RETRY", output)
        self.assertNotIn("Sample Learner", output)
        self.assertFalse(self.actions)
        self.ca = self.roots[1]
        mismatch = self.visit(["3"], 1)
        self.assertIn("HTTPS verification failed", mismatch)
        self.assertNotIn("https://localhost:8080/", mismatch)
        self.assertEqual(self.cert.read_bytes(), original)
        self.assertFalse(self.file.exists())
        self.assertFalse(self.actions)

    def test_menu_cannot_publish_a_replacement_for_manually_configured_accounts(self):
        self.assistant("--create", "blank")
        self.cert.unlink()
        for self.state in ("LAMP_READY", "LAMP_PARTIAL", ""):
            with self.subTest(state=self.state):
                output = self.visit(["3"], 1)
                self.assertIn("HTTPS verification failed", output)
                self.assertNotIn("https://localhost:8080/", output)
                self.assertNotIn("SHA-256 fingerprint:", output)
                self.assertFalse(self.cert.exists())
                self.assertFalse(self.file.exists())
                self.assertFalse(self.actions)

    def test_missing_prerequisites_together(self):
        with patch("shutil.which", return_value=None):
            log = self.visit(["2"], 1)
        for hint in ("Missing curl.", "Missing sh.", "Missing podman.", "Missing podman-compose.",
                     "1.6.0", "docs/ubuntu-setup.md", "option 1"):
            self.assertIn(hint, log)
        self.assertNotIn("Use option 3", log)
        self.assertFalse(self.actions)
        self.assertFalse(os.listdir(self.home))

    def test_return_with_lost_public_certificate(self):
        self.visit(["2", "START"])
        self.cert.unlink()
        log = self.visit(["3"], 1)
        self.assertIn("HTTPS verification failed", log)
        self.assertIn("docs/classroom-https.md", log)
        self.assertNotIn("https://localhost:8080/", log)
        self.assertFalse(self.cert.exists())
        self.assertFalse(self.actions)

    def test_preserve_existing_certificate_and_tls_volume(self):
        self.extra_volume = 0
        self.assertIn("TLS volume", self.visit(["2"], 1))
        self.extra_volume = 1
        self.cert.parent.mkdir(parents=True)
        self.cert.symlink_to("missing")
        self.assertIn("Existing classroom certificate", self.visit(["2"], 1))
        self.assertFalse(self.actions)

    def test_verify_before_publishing(self):
        self.interrupt = "smoke"
        self.visit(["2", "START"], 1)
        self.assertFalse(self.cert.exists())
        self.assertEqual(self.verified, ["https"])
        self.assertEqual(self.actions, ["start"])
        self.interrupt = None
        for self.ca in ("bad", "".join(self.roots), self.roots[0] + "secret-fixture"):
            self.visit(["3"], 1)
            self.assertFalse(self.cert.exists())
        self.assertEqual(self.verified, ["https"])
        # A verified starter interrupted before any logins still permits a first export.
        self.ca = self.roots[0]
        self.visit(["3", ""])
        self.assertEqual(self.cert.read_text(), self.ca)
        self.assertFalse(self.actions)

    def test_concurrent_certificate_export(self):
        self.interrupt = "conflict"
        self.assertIn("HTTPS verification failed", self.visit(["2", "START"], 1))
        self.assertEqual(self.cert.read_text(), self.roots[1])
        self.assertEqual(self.actions, ["start"])

    def test_no_downgrade_or_silent_replacement(self):
        self.visit(["2", "START"])
        self.ca = self.roots[1]
        self.visit(["3"], 1)
        self.assertEqual(self.cert.read_text(), self.roots[0])
        self.https = False
        self.visit(["3"], 1)
        self.assertEqual(self.verified, ["https", "https"])
        self.assertFalse(self.actions)

    def test_saved_public_root_needs_a_trusted_file(self):
        self.visit(["2", "START"])
        self.cert.chmod(0o666)
        self.visit(["3"], 1)
        held = self.cert.rename(self.cert.with_suffix(".saved"))
        held.chmod(0o600)
        self.cert.symlink_to(held)
        self.visit(["3"], 1)
        self.assertTrue(self.cert.is_symlink())
        self.assertEqual(held.read_text(), self.ca)
        self.assertEqual(self.verified, ["https", "https"])

    def test_existing_loopback_preview(self):
        self.volume = 0
        self.service = "flask-and-lamp_kolibri_1"
        self.https = False
        output = self.visit(["3", "RETRY"])
        self.assertIn("Existing local HTTP preview", output)
        self.assertEqual(self.actions, ["install"])
        self.assertFalse(self.cert.exists())
        self.assertEqual(self.verified, ["http"] * 3)
        self.assertIn("http://127.0.0.1:8080/", self.visit(["3"]))
        self.assertFalse(self.actions)

    def test_lan_export_matches_portal(self):
        self.address = "192.168.1.42"
        with patch.object(sys, "argv", ["certificate.py", "--host", self.address]), redirect_stdout(StringIO()):
            certificate.main()
            certificate.main()
            self.assertEqual(self.cert.read_text(), self.ca)
            self.portal = "unrelated_portal_1"
            with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                certificate.main()
        self.assertEqual(self.verified, ["https", "https"])

    def test_existing_or_unknown_storage(self):
        for self.volume in (0, 125):
            self.visit(['2'], 1)
            self.assertFalse(self.actions)
        self.volume = 0
        self.assertIn('not running', self.visit(['3'], 1))
        self.service = 'different-volume-owner'
        self.visit(['3'], 1)
        self.assertFalse(self.actions)
        self.service = 'flask-and-lamp_kolibri_1'
        for self.state in ('LAMP_PARTIAL', 'LAMP_READY', '', 'LAMP_EMPTY\nLAMP_READY'):
            self.visit(['3'], 1)
            self.assertFalse(self.actions)

    def test_wrong_host_or_services(self):
        with patch('platform.machine', return_value='armv7l'):
            self.assertIn('ARM64', self.visit(['2'], 1))
        with patch('start.preflight.free', return_value=False):
            self.assertIn('8080', self.visit(['2'], 1))
        with patch('shutil.which', return_value=None):
            self.visit(['2'], 1)
        with patch.dict(os.environ, {'PORTAL_IP': '192.0.2.10'}):
            self.assertIn('Custom', self.visit(['2'], 1))
        self.address = '0.0.0.0'
        self.visit(['2', 'START'], 1)
        self.assertEqual(self.actions, ['start'])
        self.address = '127.0.0.1'
        self.interrupt = 'smoke'
        self.visit(['3'], 1)
        self.assertFalse(self.actions)

    def test_state_changes_while_deciding(self):
        def unexpected_file():
            yield '2'
            self.file.parent.mkdir(parents=True, exist_ok=True)
            install.save_accounts(self.file, {'fictional': 'secret-fixture'})
            yield 'START'
        self.visit(unexpected_file(), 1)
        self.assertFalse(self.actions)
        self.file.unlink()
        self.volume = 0
        self.service = 'flask-and-lamp_kolibri_1'

        def another_adult_finishes():
            yield '3'
            self.state = 'LAMP_READY'
            yield 'RETRY'
        self.visit(another_adult_finishes(), 1)
        self.assertFalse(self.actions)

    def test_interrupted_demo_cannot_lose_the_certificate_during_retry(self):
        self.interrupt = 'before'
        self.visit(['2', 'START'], 1)
        self.interrupt = None

        def lost_while_waiting():
            yield '3'
            self.cert.unlink()
            yield 'RETRY'

        self.assertIn('HTTPS verification failed', self.visit(lost_while_waiting(), 1))
        self.assertFalse(self.cert.exists())
        self.assertFalse(self.actions)

    def test_interrupted_before_credentials(self):
        self.interrupt = 'before'
        self.visit(['2', 'START'], 1)
        self.assertFalse(self.file.exists())
        self.visit(['3', ''])
        self.assertFalse(self.actions)
        self.interrupt = None
        self.assertIn('Coach', self.visit(['3', 'RETRY']))
        self.assertEqual(self.actions, ['install'])

    def test_interrupted_after_file(self):
        self.interrupt = 'between'
        self.visit(['2', 'START'], 1)
        original = self.file.read_bytes()
        self.assertIn('incomplete', self.visit(['3'], 1))
        self.assertFalse(self.actions)
        self.assertEqual(self.file.read_bytes(), original)

    def test_interrupted_after_provision(self):
        self.interrupt = 'after'
        self.visit(['2', 'START'], 1)
        original = self.file.read_bytes()
        self.assertIn('Coach', self.visit(['3']))
        self.assertFalse(self.actions)
        self.assertEqual(self.file.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
