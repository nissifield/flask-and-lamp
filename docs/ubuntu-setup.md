# Prepare an Ubuntu computer for the first classroom

Use this checklist once, **before creating a classroom**. If a classroom may already exist, go to [Return or recover](first-run.md#return-or-recover). Ask a trusted helper to prepare the computer if you are unfamiliar with installing software. You can [try the paper demo](first-run.md#try-the-offline-demo) while they work.

## Get the project folder

Choose one path and keep its instructions with that version.

- **Paper or offline example.** Open the [materials](../materials/README.md) or extract a source ZIP. Activity kits omit the installer. An ordinary source ZIP lacks the revision information needed for guided recovery.
- **Earlier releases.** Use the checklist for your exact tag, such as [RC5](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc5/docs/ubuntu-setup.md), [RC4](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc4/docs/ubuntu-setup.md) or [RC3](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/ubuntu-setup.md). RC3 predates the guided certificate download.
- **Earlier Family Preview RC2.** Use the [RC2 setup checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/ubuntu-setup.md). Its terminal menu predates this branch’s browser wizard.
- **Family Preview RC8.** Follow the steps below with a [verified RC8 Git checkout](release-candidate.md#review-an-exact-revision). Keep its exact revision for recovery. You can download the public repository without a GitHub account.
- **Private USB trial.** Prepare the tools below, then [check the portable kit](portable-kit.md#helper--check-the-copy-before-anyone-opens-it). Skip the Git download. Only a new blank classroom is offered.

## Choose a trial computer

- Start with Ubuntu Desktop 24.04 LTS on an x86-64 PC, a current Firefox and a regular local account with its own home folder. Keep the project folder on local storage. Always use the same account and folder.
- For a small trial, budget **4 GiB of memory visible to Linux and 20 GiB free on the classroom storage drive** after installing Ubuntu and the tools. These are planning examples. Allow more for extra books, other running programs and updates. Keep space for a protected backup on another device. For a new installation the guide stops below 1 GiB free. That check only detects a nearly full disk.
- Use internet for Ubuntu packages and the Compose tool. A Git installation also downloads [Kolibri and Caddy](../compose.yaml). Only Demo downloads three books. Keep TCP ports 8080 and 8081 free on this computer. Local use needs no Wi-Fi sharing or router changes.

The [automated checks](handoff.md#reproduce-the-family-pilot) use Ubuntu 24.04 on x86-64 and ARM64. The [offline restart and recovery trial](handoff.md#ubuntu-restart-and-recovery-rehearsal) used x86-64 virtual machines. [Issue #66](https://github.com/nissifield/flask-and-lamp/issues/66) tracks the desktop, physical reboot and Raspberry Pi checks still needed.

## Install the missing tools

Open Terminal. Run one line at a time. Stop on an error. An administrator can run these two package commands. Review the proposed changes before accepting.

```sh
sudo apt update
sudo apt install git gnupg python3 python3-venv pipx podman aardvark-dns uidmap slirp4netns curl ca-certificates openssl
```

If packages are unavailable, ask the administrator to check that Ubuntu's **Universe** repository is enabled and repeat the package check. Use [Ubuntu's Podman package](https://packages.ubuntu.com/noble/podman) with its security updates. The [Ubuntu 24.04 Compose package](https://packages.ubuntu.com/noble/podman-compose) provides version 1.0.6. For this trial install [podman-compose 1.6.0](https://pypi.org/project/podman-compose/1.6.0/) with [pipx](https://pipx.pypa.io/stable/how-to/install-pipx.html).

**Switch back to the regular classroom account.** Run all remaining commands without `sudo`. If this account already uses another Compose version, ask the owner to check its other projects before changing it.

```sh
pipx install podman-compose==1.6.0
pipx ensurepath
```

Close Terminal and open a new one. **Using a USB kit?** [Verify the ZIP and extracted folder](portable-kit.md#helper--check-the-copy-before-anyone-opens-it) and skip the Git download. For a verified kit or a trusted checkout, go to [Check the tools](#check-the-tools).

For a new Git checkout of this preview, ask the helper for the **full 40-character revision** they reviewed. Stop if it is unavailable. In a new location, run the first line and paste the revision when prompted. Then run the Git commands. Keep existing installations untouched.

```sh
printf 'Reviewed preview revision? ' && read -r PREVIEW_REVISION
git clone --no-checkout https://github.com/nissifield/flask-and-lamp.git lamp-preview &&
git -C lamp-preview checkout --detach "${PREVIEW_REVISION:?Set the reviewed revision first}" &&
cd lamp-preview
```

A “detached HEAD” notice is expected when selecting a specific revision. Check the revision below before starting the classroom.

## Check the tools

In the project folder containing `classroom` and `docs`, check the tools before starting services.

```sh
python3 --version
podman --version
command -v podman-compose
podman-compose --version
podman info --format '{{.Host.Security.Rootless}}'
```

Expect Python 3.10 or newer, Ubuntu's Podman 4.9 series, the Compose executable installed by pipx (normally under `~/.local/bin`), **podman-compose version 1.6.0** and **true**. Rootless means the classroom runs under your own account. For Git, check `git rev-parse HEAD` against your independent revision and confirm `git status --short` is empty. For a kit, first [verify the ZIP and extracted folder](portable-kit.md#helper--check-the-copy-before-anyone-opens-it). Stop on any mismatch. Keep the revision in your installation notes.

```sh
python3 -B classroom/family_restore.py check
```

This checks the revision and that GnuPG is installed. It creates no backup.

- Wrong Compose version or missing command? Use `pipx list` to check which version was installed. Sign out of Ubuntu and back in, then check the path again. Stop if another copy still takes precedence.
- Missing user mappings or a failed rootless check? Ask the administrator to check this account's [Podman user and group ranges](https://docs.podman.io/en/v4.9.3/markdown/podman.1.html#rootless-mode) in `/etc/subuid` and `/etc/subgid`. Keep the classroom under its original user.

## Check the space and start

For the example budget above, run the following from the project folder.

```sh
python3 -B classroom/preflight.py --memory-mib 4096 --storage-gib 20
```

Read each warning. Check [existing data or busy ports](first-run.md#return-or-recover) with the owner. If space is low, choose a larger drive or ask a helper to review available space. Preserve all classroom files and volumes. When the checks pass, [open the setup wizard](parent-setup.md#start-here). For a Git checkout, [terminal option 2](first-run.md#choose-a-classroom-path) is another way to start Demo. Run only one setup.
