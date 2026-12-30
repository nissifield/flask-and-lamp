# Repeat the desktop checks

Use a disposable Ubuntu 24.04 x86-64 account without family records. Run these checks as an ordinary user from the repository root.

1. Follow the setup steps in the [desktop job](../.github/workflows/check.yml). For a local run, set `RUNNER_TEMP` to an empty temporary directory first. Check that `podman info` works without sudo.
2. Run `BROWSER_PYTHON="$RUNNER_TEMP/desktop-tests/bin/python" sh tests/desktop-regression.sh`. The command stops at the first failure.
3. Record the commit, Ubuntu version and failing test. Use fictional data and remove names and private paths from any shared logs.

The suite checks installer safeguards, desktop startup, interrupted recovery, backup checks, the window at two display scales, classroom links and the offline download checker. It uses virtual displays, temporary data and simulated services for some failures.

## Before distributing an installer

Test the packaged build on a clean Ubuntu desktop. Follow the [installation guide](desktop-install.md) in App Center. Check first use, closing and reopening offline. Repeat with an earlier installation present and confirm that its launcher still works. Try a fictional backup from each supported version in a separate clean account. Compare the restored records with the originals. Record which checks used real hardware and which used virtual machines. Keep independent parent feedback separate from engineering results.
