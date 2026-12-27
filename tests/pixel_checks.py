"""Offline safety checks for the attended runner. Never contacts a phone."""
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pixel


def control(label):
    return [(label, (1, 1, 101, 61), True, "android.widget.Button")]


class PixelChecks(unittest.TestCase):
    def test_requires_explicit_target(self):
        for serial in ("", "192.168.1.2:5555"):
            with patch.dict(os.environ, ANDROID_SERIAL=serial), patch("pixel.subprocess.run") as run:
                with self.assertRaises(pixel.Blocked):
                    pixel.preflight(None)
                run.assert_not_called()

    def test_wrong_model_and_wrong_apk_stop_before_launch(self):
        for replies in (["device", "usb:1", "Other"],
                        ["device", "usb:1", "Pixel 6 Pro", "raven",
                         "package:/data/app/example/base.apk", "different"]):
            with patch("pixel.adb", side_effect=replies) as adb:
                with self.assertRaises(pixel.Blocked):
                    pixel.preflight(Path(__file__))
                self.assertFalse(any("start" in c.args for c in adb.call_args_list))

    def test_foreground_loss_blocks_tap(self):
        with patch("pixel.adb", return_value="mCurrentFocus=Window{abc u0 other/.MainActivity}") as adb:
            with self.assertRaises(pixel.Blocked):
                pixel.tap(control(pixel.REFRESH), pixel.REFRESH)
            adb.assert_called_once_with("shell", "dumpsys", "window")

    def test_ambiguous_disabled_or_foreign_controls(self):
        with self.assertRaises(pixel.Blocked):
            pixel.button(control(pixel.UNLOCK)*2, pixel.UNLOCK)
        node = ('<hierarchy><node package="{}" class="android.widget.Button" enabled="false" '
                'clickable="true" bounds="[1,1][101,61]" text="Sign out"/></hierarchy>')
        self.assertIsNone(pixel.button(pixel.parse_screen(node.format(pixel.PACKAGE)), "Sign out"))
        with self.assertRaises(pixel.Blocked):
            pixel.parse_screen(node.format("other"))

    def test_preserve_existing_pairing_and_never_rescan_on_relaunch(self):
        lab = Mock()
        lab.paired.return_value = False
        with patch("pixel.tap") as tap:
            with self.assertRaises(pixel.Blocked):
                pixel.enter(control(pixel.UNLOCK), lab, True)
            with self.assertRaises(pixel.Blocked):
                pixel.enter(control("Scan invitation"), lab, False)
            tap.assert_not_called()
            lab.invite.assert_not_called()

    def test_fresh_status_required(self):
        old = control("Updated at 10:00:00. No new suggestions.")
        def verify(check):
            self.assertFalse(check(old))
            self.assertFalse(check(control("Showing the previous list.")))
            self.assertTrue(check(control("Updated at 10:05:00. No new suggestions.")))
        with patch("pixel.find_refresh", return_value=old), patch("pixel.tap"), \
                patch("pixel.wait_screen", side_effect=verify) as wait:
            pixel.refresh()
            wait.assert_called_once()

    def test_physical_transport_excludes_vpn_and_unvalidated_links(self):
        wifi = "NetworkAgentInfo{ Transports: WIFI Capabilities: INTERNET&VALIDATED }"
        cellular = wifi.replace("WIFI", "CELLULAR")
        vpn = wifi.replace("WIFI", "CELLULAR|VPN")
        self.assertEqual(pixel.android_transport(wifi + "\n" + vpn), "WIFI")
        self.assertEqual(pixel.android_transport(cellular + "\n" + vpn), "CELLULAR")
        self.assertEqual(pixel.android_transport(cellular + "\n" + wifi), "UNKNOWN")
        self.assertEqual(pixel.android_transport(cellular.replace("&VALIDATED", "")), "UNKNOWN")
        self.assertEqual(pixel.android_transport(vpn), "UNKNOWN")

    def test_tailnet_launcher_requires_the_separate_package(self):
        name = pixel.BASE + ".tailtest"
        focus = "mCurrentFocus=Window{abc u0 " + name + "/" + pixel.BASE + ".MainActivity}"
        with patch("pixel.PACKAGE", name), patch("pixel.ACTIVITY", name + "/" + pixel.BASE + ".MainActivity"):
            with patch("pixel.adb", return_value=focus):
                self.assertTrue(pixel.foreground())
            with patch("pixel.adb", return_value=focus.replace(".tailtest", "")):
                with self.assertRaises(pixel.Blocked):
                    pixel.foreground()

    def test_restore_gateway_when_adb_disconnects(self):
        lab = Mock()
        with patch("pixel.find_refresh", return_value=control(pixel.REFRESH)), \
                patch("pixel.tap", side_effect=pixel.Blocked):
            with self.assertRaises(pixel.Blocked):
                pixel.refresh(lab, offline=True)
        self.assertFalse(lab.offline)


if __name__ == "__main__":
    unittest.main()
