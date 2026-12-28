"""Guide a first visit, interruption and return with fictional tools in a temp home."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'classroom'))
import install
import start


class Guide(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = home.name
        self.volume = 1  # podman volume exists returns 1 for absent, 0 for present
        self.service = ''
        self.state = 'LAMP_EMPTY'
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

    def inspect(self, args, **kwargs):
        if args == ('podman-compose', '--version'):
            return 'podman-compose version 1.6.0'
        self.assertEqual(args[:2], ('podman', 'info'))
        return 'true ' + self.home

    def fake(self, command, **kwargs):
        if command[:3] == ['podman', 'volume', 'exists']:
            return SimpleNamespace(returncode=self.volume)
        self.assertEqual(kwargs['stderr'], subprocess.DEVNULL)
        value = ''
        if command[:2] == ('podman', 'ps'):
            value = self.service
        elif command[:2] == ('podman', 'port'):
            value = self.address + ':' + command[-1].split('/')[0]
        elif command == (*start.COMPOSE, 'up', '-d', '--wait', '--wait-timeout', '180'):
            self.actions.append('start')
            self.volume = 0
            self.service = 'flask-and-lamp_kolibri_1'
        elif command == ('sh', 'tests/smoke.sh'):
            if self.interrupt == 'smoke':
                raise subprocess.CalledProcessError(1, command, stderr='secret-fixture')
        elif command == (*start.COMPOSE, 'exec', '-T', 'kolibri', 'kolibri', 'manage', 'shell'):
            self.assertEqual(kwargs['input'], start.STATUS)
            value = 'secret-fixture\n' + self.state
        elif command == (sys.executable, 'classroom/install.py'):
            self.assertEqual(kwargs['stdout'], subprocess.DEVNULL)
            self.actions.append('install')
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

    def test_offline_and_optional(self):
        with patch('shutil.which', side_effect=AssertionError('should not need installed tools')):
            self.assertIn('start-here.html', self.visit(['1']))
            self.assertIn('Optional household', self.visit(['4']))
            self.visit([''])
        self.assertEqual(os.listdir(self.home), [])

    def test_new_and_return(self):
        self.visit(['2', ''])
        self.assertFalse(self.actions)
        self.assertIn('Coach', self.visit(['2', 'START']))
        self.assertEqual(self.actions, ['start', 'install'])
        original = self.file.read_bytes()
        self.visit(['2'], 1)
        self.assertFalse(self.actions)
        self.assertIn('Sample Learner', self.visit(['3']))
        self.assertFalse(self.actions)
        self.assertEqual(self.file.read_bytes(), original)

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
