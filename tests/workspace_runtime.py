"""Lab guards without a browser, network, image downloads or running containers."""
from io import BytesIO
from pathlib import Path
import ssl
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workspace"))
from runtime import lab


class Guards(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_changed_package_stops_before_any_podman_call(self):
        (self.folder / lab.CONNECTOR).write_bytes(b"example")
        with patch.object(lab, "CACHE", self.folder), patch.object(lab, "pod") as pod:
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                lab.connector(self.folder)
            pod.assert_not_called()

    def test_credentials_and_destinations(self):
        lab.identity(self.folder)
        session = lab.Session(self.folder, "lamp-test-example")
        self.assertTrue(session.tls.check_hostname)
        self.assertEqual(session.tls.verify_mode, ssl.CERT_REQUIRED)
        self.assertFalse((self.folder / "ca.key").exists())
        for host in (lab.FILES, lab.OFFICE):
            lab.command("openssl", "verify", "-CAfile", "ca.pem", "-verify_hostname", host,
                        host + ".pem", cwd=self.folder)
        with self.assertRaises(RuntimeError):
            lab.command("openssl", "verify", "-CAfile", "ca.pem", "-verify_hostname", lab.OFFICE,
                        lab.FILES + ".pem", cwd=self.folder)
        with patch.object(lab.Loopback, "connect") as dial:
            with self.assertRaises(ValueError):
                session.request("GET", "/", user="river", editor=True)
            for name in ("", "..", "/home/private", "a/b", "a\\b"):
                with self.assertRaises(ValueError):
                    session.share(name)
                with self.assertRaises(ValueError):
                    session.upload(name, b"")
            with self.assertRaises(ValueError):
                session.share("example.docx", target="external")
            dial.assert_not_called()
        with patch.object(session, "request", return_value=(412, b"")) as request:
            with self.assertRaises(RuntimeError):
                session.upload("example.docx", b"")
            self.assertEqual(request.call_args.kwargs["headers"], {"If-None-Match": "*"})

    def test_private_container_files(self):
        with tarfile.open(fileobj=BytesIO(lab.prepared({"example": b"x"}))) as archive:
            self.assertEqual(archive.getmember("example").mode, 0o600)

    def test_material_is_withheld_on_an_unexpected_port_binding(self):
        session = object.__new__(lab.Session)
        session.name = "lamp-test-example"
        with patch.object(lab, "pod", side_effect=[b"example", b"18443/tcp -> 0.0.0.0:18443"]) as pod:
            with self.assertRaisesRegex(RuntimeError, "port binding"):
                session.start("proxy", lab.PROXY, "10.0.0.10", "10.0.0.10", {}, b"")
            self.assertEqual([c.args[0] for c in pod.call_args_list], ["run", "port"])

    def test_stop_and_cleanup_if_network_is_external(self):
        def pod(*args, **kwargs):
            if args[0] == "info":
                return b"true amd64"
            if args[:2] == ("network", "inspect"):
                return b'[{"internal":false}]'
            return b""

        with patch.object(lab, "pod", side_effect=pod) as mocked, patch.object(lab, "connector", return_value=b""):
            with self.assertRaisesRegex(RuntimeError, "isolated network"):
                with lab.running():
                    self.fail("Opened a workspace")
            calls = [c.args for c in mocked.call_args_list]
            self.assertFalse(any(c[0] == "run" for c in calls))
            self.assertEqual(calls[-1][:2], ("network", "rm"))
            self.assertEqual(calls[-1][2], next(c[-1] for c in calls if c[:2] == ("network", "create")))


if __name__ == "__main__":
    unittest.main()
