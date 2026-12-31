# Repeat the desktop checks

Use a disposable Ubuntu 24.04 x86-64 account without family records. Run these checks as an ordinary user from the repository root.

1. In a source checkout, set `RUNNER_TEMP` to an empty temporary directory. Follow the setup steps in the desktop job in `.github/workflows/check.yml`. Check that `podman info` works without sudo.
2. Run `BROWSER_PYTHON="$RUNNER_TEMP/desktop-tests/bin/python" sh tests/desktop-regression.sh`. The command stops at the first failure.
3. Record the commit, Ubuntu version and failing test. Use fictional data and remove names and private paths from any shared logs.

The suite checks installer safeguards, desktop startup, interrupted recovery, backup checks, the window at two display scales, classroom links and the offline download checker. It uses virtual displays, temporary data and simulated services for some failures.

## Before distributing an installer

Test the packaged build on a clean Ubuntu desktop. Follow the [installation guide](desktop-install.md) in App Center. Check first use, closing and reopening offline. Repeat with an earlier installation present and confirm that its launcher still works. Try a fictional backup from each supported version in a separate clean account. Compare the restored records with the originals. Record which checks used real hardware and which used virtual machines. Keep independent parent feedback separate from engineering results.

### Packaged desktop rehearsal

Use `tests/desktop_guest.py` only in a disposable VM. Install the actual Ubuntu package and supply the test tools separately. Use a regular account with an empty Podman store and Python assertions enabled.

1. Confirm the marker file `/run/lamp-disposable-guest` exists in the VM. Run the script under Xvfb with `--disposable-guest --revision` followed by the full Git revision.
2. The script drives **Install and open**, checks a blank classroom, opens the fictional example, saves a planner goal and checks the learner and coach result.
3. Keep the installed app. Detach the installer media and all network adapters, then reboot. The VM must see only the loopback interface.
4. Recreate the marker in the VM. Repeat the command in the same account with `--reboot` added. Record App Center and human trials separately.

When testing recovery, check that both classroom services remain stopped and neither classroom address is listening until the parent chooses **Reopen classroom**. Repeat with an interruption, a failed account check and a failed save. Keep the original records and confirm they still verify.
