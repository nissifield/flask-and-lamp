"""Exercise setup with a temporary home and simulated classroom checks."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import wizard


def ok():
    return subprocess.CompletedProcess([], 0, "Verified")


class Wizard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, HOME=temp.name)
        env.start()
        self.addCleanup(env.stop)
        self.server = wizard.create_server()
        self.addCleanup(self.server.server_close)
        self.server.timeout = 1
        self.session = self.server.session
        self.session.portable = False
        mock = patch.object(wizard, "run", Mock(return_value=ok()))
        self.run_setup = mock.start()
        self.addCleanup(mock.stop)

    def request(self, path, status=200, **headers):
        server = self.server
        worker = threading.Thread(target=server.handle_request)
        worker.start()
        client = HTTPConnection(server.address, timeout=2)
        try:
            defaults = {"X-Setup-Key": server.key, "Origin": "http://" + server.address}
            client.request("POST", "/" + path, headers=defaults | headers)
            response = client.getresponse()
            self.assertEqual(response.status, status)
            data = response.read()
            if data:
                return json.loads(data)["stage"]
        finally:
            client.close()
            worker.join()

    def test_only_local_authorized_session(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.request("check", 403, Origin="null")
        self.request("check", 403, Host="elsewhere.example")
        self.request("check", 403, **{"X-Setup-Key": "wrong"})
        self.request("blank", 409)
        self.request("anything", 409)
        with self.session.lock:
            self.request("check", 409)
        self.session.last -= wizard.IDLE
        self.request("check", 410)
        self.run_setup.assert_not_called()

    def test_once(self):
        self.assertEqual(self.request("check"), "choose")
        self.assertEqual(self.request("demo"), "ready")
        self.request("blank", 409)
        self.request("check", 409)
        self.assertEqual(self.request("finish"), "done")
        self.request("check", 410)
        self.assertEqual(self.run_setup.call_count, 2)

    def test_existing(self):
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True)
        cert.touch()
        self.assertEqual(self.request("check"), "ready")
        self.request("blank", 409)
        self.run_setup.assert_called_once_with("classroom/start.py", "--check")

    def test_offline(self):
        self.session.portable = True
        self.assertEqual(self.request("check"), "choose")
        self.request("demo", 409)
        self.assertEqual(self.request("blank"), "ready")
        self.assertEqual([item.args for item in self.run_setup.call_args_list][-2:],
                         [("classroom/portable.py", "load"), ("classroom/start.py", "--create", "blank")])

    def test_corrupt_source_never_offers_install(self):
        self.session.portable = True
        self.run_setup.side_effect = [ok(), subprocess.CompletedProcess([], 1)]
        self.assertEqual(self.request("check"), "paused")
        self.request("blank", 409)
        self.run_setup.assert_called_with("classroom/portable.py", "verify")

    def test_damaged_kit(self):
        self.session.portable = True
        self.run_setup.side_effect = [ok(), ok(), ok(), subprocess.CompletedProcess([], 1)]
        self.request("check")
        self.assertEqual(self.request("blank"), "paused")
        self.request("blank", 409)
        self.run_setup.assert_called_with("classroom/portable.py", "load")

    def test_retry_requires_recheck(self):
        self.run_setup.side_effect = [ok(), OSError(), ok()]
        self.request("check")
        self.assertEqual(self.request("demo"), "paused")
        self.request("demo", 409)
        self.assertEqual(self.request("check"), "choose")


if __name__ == "__main__":
    unittest.main()
