"""Check Fedora selection, RPM repair safeguards and signed-release link conventions."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import fedora
import fedora_offline as usb
import offline
from ubuntu import bootstrap


class FedoraDesktop(unittest.TestCase):
    def test_platform(self):
        config = dict(platform="fedora-45", revision="a"*40, size=1, extracted=1, url=None,
                      upstream=True, image_bytes=200)
        with tempfile.TemporaryDirectory() as temp, patch.object(bootstrap, "BASE", Path(temp)/"local/opt/app"), \
                patch("os.getuid", return_value=1000), patch("platform.machine", return_value="x86_64"), \
                patch("platform.freedesktop_os_release") as system, patch("shutil.which") as firefox, \
                patch("shutil.disk_usage") as storage:
            storage.return_value.free = 30 * 2**30
            system.return_value = dict(ID="fedora", VERSION_ID="45")
            self.assertIn("Fedora Linux 45", bootstrap.preflight(config))
            with self.assertRaisesRegex(ValueError, "Ubuntu Desktop"):
                bootstrap.preflight({k:v for k,v in config.items() if k != "platform"})
            with patch("platform.machine", return_value="aarch64"), self.assertRaisesRegex(ValueError, "x86-64"):
                bootstrap.preflight(config)
            firefox.return_value = None
            with self.assertRaisesRegex(ValueError, "Firefox"):
                bootstrap.preflight(config)
            for distro, version in [("ubuntu", "24.04"), ("fedora", "44"), ("fedora", "46")]:
                system.return_value = dict(ID=distro, VERSION_ID=version)
                with self.assertRaisesRegex(ValueError, "Fedora Linux 45"):
                    bootstrap.preflight(config)

    def test_preinstall(self):
        spec = fedora.spec("a"*40, hashlib.sha256(b"original").hexdigest())
        self.assertIn("system-release(45)", spec)
        self.assertIn("ExclusiveArch: x86_64", spec)
        self.assertNotIn("%post", spec)
        body = spec.split("\n%pre\n")[1].split("\n%files")[0].replace("%%", "%")
        with tempfile.TemporaryDirectory() as temp:
            app = Path(temp)/"app"
            script = body.replace("app=/usr/lib/" + fedora.PACKAGE, 'app="$PWD/app"')
            def allow(count):
                return subprocess.run(["sh","-c",script,"script",str(count)],cwd=temp,
                                      capture_output=True).returncode == 0
            self.assertTrue(allow(1))
            self.assertFalse(allow(2))
            app.mkdir()
            self.assertFalse(allow(1))
            release = app/"release.json"
            release.write_text("original")
            self.assertTrue(allow(2))
            release.write_text("different")
            self.assertFalse(allow(2))
            release.rename(app/"copy")
            release.symlink_to("copy")
            self.assertFalse(allow(1))


class FedoraOffline(unittest.TestCase):
    def test_reject_wrong_os_and_architecture_before_running_any_command(self):
        for system, version, arch in (("ubuntu", "24.04", "x86_64"), ("fedora", "44", "x86_64"),
                                      ("fedora", "45", "aarch64")):
            with patch("platform.freedesktop_os_release", return_value={"ID": system, "VERSION_ID": version}), \
                    patch("platform.machine", return_value=arch), patch("subprocess.run") as call:
                self.assertEqual(offline.fedora_install({}), 1)
                call.assert_not_called()

    def test_check_every_signature_and_restrict_dnf(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(offline, "ROOT", Path(tmp)), \
                patch("platform.freedesktop_os_release", return_value={"ID": "fedora", "VERSION_ID": "45"}), \
                patch("platform.machine", return_value="x86_64"), patch.object(offline, "ready", return_value=True), \
                patch.object(offline, "firefox_blocked", return_value=False), \
                patch("subprocess.run") as run:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            vendor = repo / "dependency.rpm"
            vendor.touch()
            self.assertEqual(offline.fedora_install({}), 0)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertEqual(commands[0][:3], ["/usr/bin/rpm", "-V", "--noscripts"])
            imports = [cmd for cmd in commands if "--import" in cmd]
            self.assertEqual([cmd[-1].name for cmd in imports], ["fedora.asc", "application.asc"])
            self.assertNotEqual(imports[0][2], imports[1][2])
            checks = [cmd for cmd in commands if "--checksig" in cmd]
            self.assertEqual([cmd[-1] for cmd in checks], [vendor, Path(tmp) / "application.rpm"])
            for command in checks + imports:
                self.assertIn("--dbpath", command)
                self.assertIn("_pkgverify_level all", command)
            cmd = commands[-1]
            for option in ("/usr/bin/dnf5", "--no-plugins", "--repo=lamp-local",
                           f"--repofrompath=lamp-local,{repo.as_uri()}", "--setopt=lamp-local.pkg_gpgcheck=1"):
                self.assertIn(option, cmd)
            self.assertNotIn("--no-gpgchecks", cmd)
            self.assertNotIn("--allowerasing", cmd)
            self.assertEqual(cmd[-2:], ["install", str(Path(tmp) / "application.rpm")])
            for fail in range(len(commands)):
                run.reset_mock()
                run.side_effect = [None] * fail + [subprocess.CalledProcessError(1, commands[fail])]
                self.assertEqual(offline.fedora_install({}), 1)
                self.assertEqual(run.call_count, fail + 1)

    def test_codec_check_before_any_installation(self):
        script = usb.spec("a" * 40).split("\n%pre\n")[1].split("\n%files")[0]
        script = script.replace("/usr/lib/", "./").replace("/usr/bin/rpm -q --quiet ", "test -e ")
        cases = [((), True), (("noopenh264",), True), (("openh264",), False),
                 (("openh264", "firefox"), True), (("openh264", "mozilla-openh264"), True)]
        for installed, expected in cases:
            with self.subTest(installed=installed), tempfile.TemporaryDirectory() as folder:
                for package in installed:
                    (Path(folder) / package).touch()
                proc = subprocess.run(["sh", "-ec", script], cwd=folder, capture_output=True, text=True)
                self.assertEqual(proc.returncode == 0, expected)
                if not expected:
                    self.assertIn(offline.FIREFOX_REQUIRED, proc.stderr)
                def query(argv, **kwargs):
                    return subprocess.CompletedProcess(argv, int(argv[-1] not in installed))
                with patch("subprocess.run", side_effect=query):
                    self.assertEqual(offline.firefox_blocked(), not expected)

    def test_reject_existing_release_and_incomplete_runtime(self):
        spec = usb.spec("c" * 40)
        self.assertNotIn("%post", spec)
        self.assertIn("system-release(45)", spec)
        self.assertIn("ExclusiveArch: x86_64", spec)
        script = spec.split("\n%pre\n")[1].split("\n%files")[0]
        with tempfile.TemporaryDirectory() as temp:
            script = script.replace("/usr/lib/", "./").replace("/usr/bin/rpm -q --quiet ", "test -e ")

            def allow():
                return subprocess.run(["sh", "-ec", script], cwd=temp, capture_output=True).returncode == 0
            self.assertTrue(allow())
            for name in [offline.PACKAGE, offline.PACKAGE + "-offline"]:
                path = Path(temp) / name
                path.symlink_to("missing")
                self.assertFalse(allow())
                path.unlink()
            with patch("subprocess.check_output", return_value=""):
                with self.assertRaisesRegex(ValueError, "Missing required Fedora"):
                    usb.inventory(Path(temp))

    def test_runtime_rejects_restricted_codecs_and_missing_python_pair(self):
        names = {d.split()[0] for d in fedora.DEPENDENCIES if not d.startswith(("/", "(", "system-release"))}
        names.update(["curl", "gnupg2-verify", "pinentry-gnome3"])

        def inventory(names):
            with tempfile.TemporaryDirectory() as folder:
                for name in names:
                    (Path(folder) / (name + ".rpm")).touch()
                rows = "".join(f"{name}\t1.0\tx86_64\n" for name in sorted(names))
                with patch("subprocess.check_output", return_value=rows):
                    return usb.inventory(Path(folder))

        with self.assertRaisesRegex(ValueError, "Missing required"):
            inventory(names)
        names.add("python-unversioned-command")
        self.assertIn("python-unversioned-command", inventory(names))
        for codec in ("openh264", "mozilla-openh264", "gstreamer1-plugin-openh264"):
            with self.assertRaisesRegex(ValueError, "Unexpected Fedora"):
                inventory(names | {codec})

    def test_packaging_modes(self):
        self.assertIn("/usr/bin/gpgv", fedora.DEPENDENCIES)
        self.assertIn("gobject-introspection", fedora.DEPENDENCIES)
        spec = fedora.spec("1" * 40, "a" * 64, offline=True)
        self.assertNotIn("downloads pinned", spec)
        self.assertIn("Includes both classroom images", spec)


if __name__ == "__main__":
    unittest.main()
