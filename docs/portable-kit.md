# Bring the classroom home on a USB drive

**Check the file type first.** This guide covers the portable classroom ZIP. For an Ubuntu `.deb`, including the private RC10.2 offline test package, follow the [desktop guide](desktop-install.md).

This developer preview prepares a **new blank classroom** on a Linux computer that
already has the required tools. It does not move family records, install Linux,
download learning channels or set up optional services. Keep the original ZIP
on the drive. Run the classroom from an extracted copy on the computer.

Already have a kit? [Check the copy](#helper--check-the-copy-before-anyone-opens-it) before opening the launcher. [Return after a restart](#come-back-after-a-restart) or [prepare a replacement](#what-to-keep-for-a-replacement-computer) if you have an existing classroom. The ordinary source ZIP and printed activity kits do not include classroom images.

## Before you start

- Follow the [Ubuntu checklist](ubuntu-setup.md#install-the-missing-tools) while online. Prepare Python 3.10 or later, rootless Podman, podman-compose 1.6.0, curl, OpenSSL, a shell, a ZIP extractor and Firefox. Install GnuPG for guided recovery. The kit includes the two classroom images. It does not install these tools.
- Match the computer's processor to the kit. Local testing covers Linux x86-64.
  ARM64 still needs a separate build and a real device test.
- Leave room for the ZIP, extracted files, installed images, lessons and backups.
  Confirm the free space in both the installation folder and Podman's storage.
- This is a private rehearsal. Do not publish or redistribute the bundle until
  the [rights review](permissions.md) covers the final ZIP, container layers,
  credits and corresponding source. This ZIP has no installer signature.

## Helper — make the kit

Use a trusted, reviewed Git revision. Inspect the files to be distributed first.
Only committed project files go into the ZIP. Never commit family data or secrets.
Check that both images pinned in `compose.yaml` are already available
locally under your own rootless Podman account. Use a clean checkout and a new ZIP filename. Leave enough temporary space for both image archives. The builder never pulls missing images.

```sh
python3 -B classroom/portable.py build ../classroom-kit.zip
```

Check the reported ZIP and extracted sizes before copying the kit. The extracted size includes both image archives and the manifest. It excludes the extra disk space Podman needs to import the images. Leave room for lessons and backups too.

Save the printed revision, processor type and SHA-256 value separately. Send the
value to the receiving adult through an independently trusted channel. The
manifest inside the ZIP lists file hashes, original registry pins and local
image IDs. These checks detect damage. They cannot establish who made the ZIP.

For release review, [check the ZIP against the reviewed source](rights-register.md#check-a-portable-classroom-zip)
before extraction. Record the results privately. This step leaves the software
and notices inside container layers for separate review.

## Helper — check the copy before anyone opens it

Compare the **whole** value below to the one obtained separately. Stop if it
differs or the source is uncertain. Do this before extracting or running code.

```sh
sha256sum classroom-kit.zip
```

After the checksum matches, extract the whole ZIP into a new, empty folder on the computer. Keep the original ZIP outside it.

Use the verifier from a trusted copy of this preview. **Only have the checked ZIP?** From that ZIP, extract just `Flask-and-Lamp/classroom/portable.py` into a second empty folder for the helper. This standalone verifier needs only Python. Keep it separate from the installation you are checking.

In the helper folder, open Terminal in the directory containing `portable.py`. Replace both paths below. Use the full 64-character SHA-256 from the builder’s separate message.

```sh
python3 -I -B portable.py verify --folder "/path/to/Flask-and-Lamp" \
  --kit "/path/to/classroom-kit.zip" TRUSTED_SHA256
```

This reads the ZIP and extracted files without running the other folder’s
code. It checks the exact manifest, revision, processor type, every packaged
file and both image archives. A modified manifest can agree with modified
files. The trusted ZIP comparison catches that change. A normal check without
`--kit` uses only the local manifest and ignores `.pyc` files in `__pycache__`.

With `--kit`, expect **Original ZIP checksum, manifest and all files match**. On a mismatch, leave the original untouched and check a fresh extraction with the helper.

Keep the folder unchanged. Even an extra Python cache file or a local network `.env` override can fail the check. Run Python with `-B` to avoid writing cache files. For example, start the [separate planner](parent-planner.md#open-a-private-session) with `python3 -B parent/dashboard.py` from the checked folder. Keep downloads, notes and configuration files elsewhere.

For a new classroom, open the extracted folder and follow the
[setup wizard](parent-setup.md). Choose **Blank classroom**. The wizard checks the local manifest and loads both images. It does not compare with the original ZIP. Skip the numbered Demo installer. Keep using the extracted **Flask-and-Lamp** folder. Running the ordinary source copy separately can try to download the images again.

For a recovery rehearsal, skip the wizard. A helper can run this command from the checked folder.

```sh
python3 -B classroom/portable.py load --kit "/path/to/classroom-kit.zip" TRUSTED_SHA256
```

Loading checks the complete kit first. It imports only the two local images.
It never starts services, removes a volume or creates a login. Compose uses the
exact local image IDs with downloads disabled. Use the same regular Linux
account for the setup guide. If a copy fails, check free space, verify the ZIP
again and extract into a new folder. Keep existing classroom files and volumes.
Do not reset them or set up another classroom over them.

## Come back after a restart

Open **Flask and Lamp Classroom** in Applications, or open **Start Flask and Lamp.sh**
from the original folder and choose **Check this computer**. Keep the same
Linux account. The check reads the kit files and both image archives. With an
existing certificate it also checks the classroom and portal image IDs and
the names of their data volumes. It does not start stopped containers.

- If you stopped both services yourself, ask the original owner to
  [restart the existing containers](first-run.md#return-or-recover). Check
  again before signing in. Keep the original browser profile and certificate.
- If one service is missing, either image differs, or a certificate warning
  appears, stop. Keep the original kit, both volumes and trust settings. Ask
  the owner to check the previous working version. Never choose **Blank** to
  repair an installation.
- After signing in, check a known lesson and result. Use the
  [kit comparison](upgrade.md#compare-two-portable-kits) before planning an update.

## What to keep for a replacement computer

The installer restores no records. A complete, independently checked kit can
identify the source revision for guided backup and recovery without Git.
From the extracted folder, run `python3 -B classroom/family_restore.py check`
and match the revision to the one you saved separately. Keep the entire
folder unchanged, including both image archives. If anything is missing,
stop and check a fresh extraction. An ordinary GitHub source ZIP cannot do this.

For a replacement, compare the original kit ZIP to its trusted checksum before
running any code. Use the same processor type. Verify and load the kit as above,
then [stage the backups](recovery.md#stage-on-a-replacement-host) without starting the new-classroom wizard.
The separate backup keys, receipt and public certificate are still required.

Keep these items away from the original computer.

- Keep the matching ZIP and its trusted checksum, plus a record of the operating
  system, processor, Podman and Compose versions. Retain the host installers
  and their dependencies separately where their terms allow.
- Save protected copies of the classroom volume, HTTPS volume and private `plan.json`. Check the [separate files](recovery.md#where-are-our-records), including `.lamp`, `.lamp-plan`, `.lamp-state`, `.lamp-family`, work samples and original photos. Keep private recovery keys and passphrases away from the drive.
- Keep a paper recovery checklist. Record a few dates and lesson results to
  compare after restoring. Confirm the restored classroom, planner and evidence
  agree before relying on the new computer.

A missing image needs a verified replacement. A missing decryption key can
make its protected data unrecoverable. Keep the last good copy untouched.

## How to check a build

From the Git checkout, run `python3 -B tests/portable.py` and `python3 -B tests/portable_rights_test.py` for the fixture tests. The [ZIP review](rights-register.md#check-a-portable-classroom-zip) also checks local files linked from the guides and offline pages. For a real rehearsal,
use a disposable computer with empty rootless Podman storage, registry access
blocked and no household data. Verify the copied ZIP, extract and load it.
Check the printed revision, both image IDs and the processor in portable.json.
Run the blank setup. Check the classroom with [the smoke test](../tests/smoke.sh)
on both ports with the original public certificate. For the default local HTTPS classroom, run this from its folder.

```sh
PORTAL_SCHEME=https PORTAL_IP=localhost CURL_CA_BUNDLE="$HOME/.local/share/flask-and-lamp/classroom.crt" sh tests/smoke.sh
```

[Restart and check again](#come-back-after-a-restart). Record the build and devices used.

The initial Linux x86-64 rehearsal used Podman 6.2.1 and podman-compose
1.6.0 with empty, isolated rootless storage. The two registries were blocked
during import and startup. HTTP, HTTPS and a second HTTPS start with the same
certificate passed the smoke test on loopback ports 28070 and 28071. The host
was still connected to its network.

A second trial of revision `fc79fdb` verified the 252 files in the integrated
kit. The launcher used a fresh rootless store with both registries blocked.
The setup endpoint refused Demo, created Blank, refused repeat creation and
verified the same classroom on reopening. Both HTTPS origins passed the
smoke test. The certificate differed from the first test classroom's.
The automated checks also build and load a kit using the runner’s image
cache. That check alone cannot establish offline operation.

A later [Ubuntu rehearsal](handoff.md#ubuntu-restart-and-recovery-rehearsal) loaded a kit on a second virtual machine offline and recovered the lesson, book and fictional score. Both machines ran on one laptop. Physical USB transfer, recovery on separate hardware and an independent adult trial still need testing.
