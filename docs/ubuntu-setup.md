# Prepare an Ubuntu computer for the first classroom

Use this checklist once, **before creating a classroom**. If a classroom may already exist, go to [Return or recover](first-run.md#return-or-recover). Ask a trusted helper to prepare the computer if you are unfamiliar with installing software. You can [try the paper demo](first-run.md#try-the-offline-demo) while they work.

## Get the project folder

**For paper or an offline lesson**, use the [materials](../materials/README.md) or extract a project ZIP. The activity kits omit the installer. A ZIP also lacks the revision history used by guided backup.

**For this classroom trial**, install the tools below and use a Git checkout. Git records the source version needed for recovery. You can download the public repository without creating a GitHub account. Keep the same checkout for future sessions.

## Choose a trial computer

- Start with Ubuntu Desktop 24.04 LTS on an x86-64 PC, a current Firefox and a regular local account with its own home folder. Keep the project folder on local storage. Always use the same account and folder.
- For a small trial, budget **4 GiB of memory visible to Linux and 20 GiB free on the classroom storage drive** after installing Ubuntu and the tools. These are planning examples. Allow more for extra books, other running programs and updates. Keep space for a protected backup on another device. For a new installation the guide stops below 1 GiB free. That check only detects a nearly full disk.
- Connect to the internet for Ubuntu packages, the Python tool, the [pinned Kolibri and Caddy images](../compose.yaml) and three books. Keep TCP ports 8080 and 8081 free on this computer. Local use needs no Wi-Fi sharing or router changes.

The [automated checks](../.github/workflows/check.yml) use Ubuntu 24.04 on x86-64 and ARM64. [Issue #66](https://github.com/nissifield/flask-and-lamp/issues/66) tracks the tested equipment. This desktop procedure, capacity, physical reboot and Raspberry Pi performance still need independent trials.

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

Close Terminal and open a new one. If you already have this candidate’s checkout, open Terminal in that folder and skip the download. Otherwise use a new folder and run these commands once.

```sh
git clone --single-branch --branch family-preview-rc2 https://github.com/nissifield/flask-and-lamp.git lamp-rc2
cd lamp-rc2
```

Git may display a “detached HEAD” notice. This is expected when you select a specific release tag.

## Check the tools

In the project folder containing `classroom` and `docs`, check the tools before starting services.

```sh
python3 --version
podman --version
command -v podman-compose
podman-compose --version
podman info --format '{{.Host.Security.Rootless}}'
python3 -B classroom/family_restore.py check
```

Expect Python 3.10 or newer, Ubuntu's Podman 4.9 series, the Compose executable installed by pipx (normally under `~/.local/bin`), **podman-compose version 1.6.0** and **true**. Rootless means the classroom runs under your own account. The last command checks Git and GnuPG and shows the project revision. Compare it with the source revision in the [RC2 release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2) and keep it with your installation notes. Stop if it differs. No backup has been made yet.

- Wrong Compose version or missing command? Use `pipx list` to check which version was installed. Sign out of Ubuntu and back in, then check the path again. Stop if another copy still takes precedence.
- Missing user mappings or a failed rootless check? Ask the administrator to check this account's [Podman user and group ranges](https://docs.podman.io/en/v4.9.3/markdown/podman.1.html#rootless-mode) in `/etc/subuid` and `/etc/subgid`. Keep the classroom under its original user.

## Check the space and start

For the example budget above, run the following from the project folder.

```sh
python3 classroom/preflight.py --memory-mib 4096 --storage-gib 20
```

Read each warning. Check [existing data or busy ports](first-run.md#return-or-recover) with the owner. If space is low, choose a larger drive or ask a helper to review available space. Preserve all classroom files and volumes. When the checks pass, [start the local classroom](first-run.md#choose-a-classroom-path) and choose **2**.
