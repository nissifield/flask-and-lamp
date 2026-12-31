"""Installed desktop checks with fictional state and no real Podman operations."""
import copy
import errno
import json
import os
import socket
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import desktop_family as family
import live_demo as demo


class NetworkReadiness(unittest.TestCase):
    def test_probe_releases_the_watcher_and_only_reports_exhaustion(self):
        with patch.object(family.preflight.ctypes, "CDLL") as libc, \
                patch.object(family.preflight.ctypes, "get_errno") as error, \
                patch.object(os, "close") as close:
            init = libc.return_value.inotify_init1
            init.return_value = 7
            family.preflight.check_file_watchers()
            init.assert_called_once_with(os.O_CLOEXEC)
            close.assert_called_once_with(7)
            init.return_value = -1
            for code in (errno.EMFILE, errno.ENFILE):
                error.return_value = code
                with self.assertRaisesRegex(ValueError, "close unused apps"):
                    family.preflight.check_file_watchers()
            error.return_value = errno.ENOSYS
            family.preflight.check_file_watchers()
            close.assert_called_once_with(7)

    def test_exhausted_watchers_leave_example_unstarted(self):
        with tempfile.TemporaryDirectory() as home, \
                patch.object(demo, "verify_host"), patch.object(demo, "check_ports"), \
                patch.object(demo.portable, "verify", return_value={"images": {}}), \
                patch.object(demo.preflight, "check_file_watchers", side_effect=ValueError("file watchers")), \
                patch.object(demo, "pod") as pod:
            folder = Path(home) / "example"
            with self.assertRaisesRegex(ValueError, "file watchers"):
                demo.start(progress=lambda _: None, folder=folder)
            self.assertFalse((folder / "pending.json").exists())
            pod.assert_not_called()


class ReturnPorts(unittest.TestCase):
    def test_reuse_after_close_but_refuse_an_active_listener(self):
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            listener.listen(1)
            self.assertFalse(family.port_available(port))
            with socket.create_connection(listener.getsockname(), timeout=2) as client:
                connection, _ = listener.accept()
                connection.close()
                self.assertEqual(client.recv(1), b"")
        self.assertTrue(family.port_available(port))

    def test_retry_brief_shutdown_and_refuse_continuing_conflict(self):
        with patch.object(family.time, "sleep") as pause, \
                patch.object(family, "port_available", side_effect=[False, True, True]):
            family.wait_for_ports()
            pause.assert_called_once()
        with patch.object(family.time, "sleep"), patch.object(family, "port_available", return_value=False):
            with self.assertRaisesRegex(ValueError, "busy"):
                family.wait_for_ports()


class Household(unittest.TestCase):
    def replace(self, module, name, **kwargs):
        change = patch.object(module, name, **kwargs)
        self.addCleanup(change.stop)
        return change.start()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = patch.dict(os.environ, HOME=tmp.name)
        self.addCleanup(home.stop)
        home.start()
        self.home = Path(tmp.name)
        self.kit = dict(revision="1" * 40, images={"kolibri": {"id": "2" * 64}, "portal": {"id": "3" * 64}})
        self.replace(family, "verified_kit", return_value=self.kit)
        self.replace(family, "issuer", return_value="4" * 64)
        self.replace(family.certificate, "run")
        self.watchers = self.replace(family.preflight, "check_file_watchers")
        self.replace(family, "wait_for_ports")
        self.replace(family.subprocess, "run", return_value=subprocess.CompletedProcess([], 1))
        self.replace(family.wizard, "public_copy")
        details = dict(classroom="configured", recovery=None, gpg=None, message="Verified")
        self.check = self.replace(family.wizard, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(details)))
        self.services = []
        self.actions = []
        self.replace(family, "pod", side_effect=self.pod)

    def fixture(self):
        self.services = []
        for n, service in enumerate(family.SERVICES):
            ports = {f"{p}/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(p)}] for p in (8080, 8081)} if n else {}
            mounts = [{"Destination": "/data" if n else "/kolibri",
                       "Name": "flask-and-lamp_classroom_tls" if n else "flask-and-lamp_classroom"}]
            if n:
                for src, dest in (("Caddyfile", "/etc/caddy/Caddyfile"),
                                  ("classroom/portal.sh", "/etc/caddy/portal.sh"), ("portal", "/srv")):
                    mounts.append({"Destination": dest, "Source": str(family.ROOT / src), "RW": False})
            self.services.append(dict(
                Id=str(n + 5) * 64, State={"Status": "running"}, Name=f"flask-and-lamp_{service}_1",
                Image=self.kit["images"][service]["id"], Mounts=mounts, HostConfig={"PortBindings": ports},
                Config={"Labels": {"com.docker.compose.project.working_dir": str(family.ROOT),
                                   "com.docker.compose.project.config_files": "compose.yaml,compose.https.yaml",
                                   "com.docker.compose.service": service}}))

    def pod(self, *args):
        if args[0] == "ps":
            return "\n".join(o["Name"] for o in self.services)
        if args[0] == "inspect":
            return json.dumps(self.services)
        if args[0] == "volume" and args[1] == "exists":
            return ""
        if args[0] in ("start", "stop"):
            self.actions.append(args)
            entry, = [o for o in self.services if o["Id"] == args[1]]
            entry["State"]["Status"] = {"start": "running", "stop": "exited"}[args[0]]
            return ""
        raise AssertionError(args)

    def install(self):
        self.fixture()
        with family.exclusive():
            family.remember(self.kit)

    def restored_fixture(self):
        self.fixture()
        for obj in self.services:
            obj["State"]["Status"] = "created"
        family.private_folder(family.record_path().parent)
        family.restore_path().touch()

    def test_private_restore_query_and_stopped_registration(self):
        self.restored_fixture()

        def probe(*args, **kwargs):
            if args[0] != "run":
                return self.pod(*args)
            self.assertIn("--network=none", args)
            self.assertIn("--entrypoint=python", args)
            self.assertIn("--pull=never", args)
            self.assertEqual(args[args.index("--volume")+1], "flask-and-lamp_classroom:/kolibri")
            self.assertEqual(args[-1], "shell")
            self.assertEqual(kwargs["stdin"], family.guided.STATUS + "print(state)\n")
            return "LAMP_EMPTY"

        with patch.object(family, "pod", side_effect=probe):
            state, record = family.inspect_restore()
            self.assertEqual(state, "LAMP_EMPTY")
            family.remember_restored(record)
            self.assertEqual(family.current(self.kit)[1], ["created", "created"])
        self.assertFalse(self.actions)

    def test_reject_changed_or_started_restore(self):
        self.restored_fixture()
        record = family.stopped_restore(self.kit)
        self.services[1]["Id"] = "7"*64
        with self.assertRaises(ValueError):
            family.remember_restored(record)
        self.services[0]["State"]["Status"] = "running"
        with self.assertRaises(ValueError):
            family.inspect_restore()
        self.assertFalse(family.record_path().exists())
        self.assertFalse(self.actions)

    def test_fresh_and_interrupted(self):
        self.assertEqual(family.state(), "missing")
        self.assertFalse(family.record_path().parent.exists())
        with self.assertRaises(ValueError):
            family.start(notify=lambda _: None, existing=True)
        self.assertFalse(family.record_path().exists())
        self.assertFalse(self.check.called)
        family.save(family.pending_path(), {"folder": "elsewhere", "revision": "1" * 40})
        self.assertEqual(family.state(), "interrupted")
        with self.assertRaises(ValueError):
            family.start(notify=lambda _: None)
        self.assertFalse(self.actions)

    def test_exhausted_watchers_pause_before_setup_without_blocking_return(self):
        self.watchers.side_effect = ValueError("file watchers")
        with patch.object(family.wizard, "Setup") as setup:
            with self.assertRaisesRegex(ValueError, "file watchers"):
                family.start(notify=lambda _: None)
            setup.assert_not_called()
        self.assertFalse(family.pending_path().exists())
        self.install()
        family.stop()
        self.assertEqual(family.start(existing=True, notify=lambda _: None), "configured")
        self.watchers.assert_called_once_with()

    def test_fresh_installer_records_owner_and_empty_plan(self):
        def setup(action):
            if action == "check":
                wizard.stage = "choose"
            else:
                self.assertEqual(action, "blank")
                self.assertTrue(family.pending_path().exists())
                self.fixture()
                wizard.stage = "ready"
        with patch.object(family.wizard, "Setup") as setup_type:
            wizard = setup_type.return_value
            wizard.portable = True
            wizard.perform.side_effect = setup
            self.assertEqual(family.start(notify=lambda _: None), "configured")
        self.assertTrue(family.record_path().exists())
        self.assertFalse(family.pending_path().exists())
        plan = family.record_path().parent / "parent/plan.json"
        self.assertEqual(json.loads(plan.read_text()), {"people": [], "lists": []})
        self.assertEqual(plan.stat().st_mode & 0o777, 0o600)
        plan.write_text('{"people": [], "lists": [], "prior": true}')
        family.ensure_plan()
        self.assertTrue(json.loads(plan.read_text())["prior"])

    def test_stopped_household_reopens_only_bound_pair(self):
        self.install()
        self.assertEqual(family.state(), "running")
        family.stop()
        self.assertEqual(family.state(), "stopped")
        self.assertEqual(family.start(notify=lambda _: None, existing=True), "configured")
        self.assertEqual(family.state(), "running")
        self.assertEqual(self.actions, [("stop", "6" * 64), ("stop", "5" * 64),
                                        ("start", "5" * 64), ("start", "6" * 64)])
        self.check.assert_called_once_with("classroom/start.py", "--wizard-check")

    def test_failed_https_check_returns_to_stopped(self):
        self.install()
        family.stop()
        self.check.side_effect = subprocess.TimeoutExpired("check", 30)
        with self.assertRaises(subprocess.TimeoutExpired):
            family.start(notify=lambda _: None, existing=True)
        self.assertEqual(family.state(), "stopped")
        self.assertEqual(self.actions[-2:], [("stop", "6"*64), ("stop", "5"*64)])

    def test_busy_port_fails_before_any_start(self):
        self.install()
        family.stop()
        family.wait_for_ports.side_effect = ValueError("busy")
        with self.assertRaisesRegex(ValueError, "busy"):
            family.start(notify=lambda _: None)
        self.assertEqual(family.state(), "stopped")
        self.assertFalse(self.check.called)

    def test_partial_pair_restarts_only_verified_stopped_service(self):
        self.install()
        self.services[1]["State"]["Status"] = "exited"
        self.assertEqual(family.state(), "partial")
        family.start(notify=lambda _: None)
        self.assertEqual(self.actions, [("start", "6" * 64)])

    def test_mismatches_are_preserved(self):
        self.install()
        original = self.services
        before = family.record_path().read_bytes()
        for mutate in (
            lambda: self.services[0].update(Id="8" * 64),
            lambda: self.services[1].update(Image="bad"),
            lambda: self.services[0]["Mounts"][0].update(Name="other"),
            lambda: self.services[1]["Mounts"][1].update(RW=True),
            lambda: self.services[0]["Config"]["Labels"].clear(),
            lambda: self.services[1]["HostConfig"]["PortBindings"]["8080/tcp"][0].update(HostIp="0.0.0.0"),
            lambda: self.services.pop(),
        ):
            self.services = copy.deepcopy(original)
            mutate()
            with self.assertRaises(ValueError):
                family.start(notify=lambda _: None)
            with self.assertRaises(ValueError):
                family.stop()
            self.assertEqual(family.record_path().read_bytes(), before)
        self.services = original
        family.issuer.return_value = "replaced"
        with self.assertRaises(ValueError):
            family.start(notify=lambda _: None)
        self.assertEqual(self.actions, [])
        self.assertFalse(self.check.called)

    def test_no_adoption_of_unknown_pair_or_planner(self):
        self.fixture()
        with self.assertRaises(ValueError):
            family.start(notify=lambda _: None)
        self.services = []
        plan = family.record_path().parent / "parent/plan.json"
        plan.parent.mkdir(parents=True, mode=0o700)
        plan.write_text("existing plan")
        with self.assertRaises(ValueError):
            family.start(notify=lambda _: None)
        self.assertEqual(plan.read_text(), "existing plan")
        self.assertFalse(self.actions)

    def test_old_volume_and_competing_sessions_block_changes(self):
        family.subprocess.run.return_value = subprocess.CompletedProcess([], 0)
        with self.assertRaises(ValueError):
            family.state()
        with family.exclusive():
            with self.assertRaisesRegex(ValueError, "other family session"):
                family.start(notify=lambda _: None)


if __name__ == "__main__":
    unittest.main()
