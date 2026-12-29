# Bring the classroom home on a USB drive

This developer preview prepares a **new blank classroom** on a Linux computer that
already has the required tools. It does not move family records, install Linux,
download learning channels or set up optional services. Keep the original ZIP
on the drive. Run the classroom from an extracted copy on the computer.

## Before you start

- Use the [Linux setup guide](ubuntu-setup.md) to prepare the computer with
  Python 3.10 or later, rootless Podman, podman-compose 1.6.0, curl and a shell.
  You also need a ZIP extractor and a browser. Preparing them may require internet access.
- Match the computer's processor to the kit. Local testing covers Linux x86-64.
  ARM64 still needs a separate build and a real device test.
- Leave room for the ZIP, extracted files, installed images, lessons and backups.
  Confirm the free space in both the installation folder and Podman's storage.
- This is a private rehearsal. Do not publish or redistribute the bundle until
  the [rights review](permissions.md) covers the final ZIP, container layers,
  credits and corresponding source. No signed installer is available.

## Helper — make the kit

Use a trusted, reviewed Git revision. Inspect the files to be distributed first.
Only committed project files go into the ZIP. Never commit family data or secrets.
Check that the two exact images pinned in compose.yaml are already available
locally under your own Podman account. The builder never pulls missing images.

```sh
python3 -B classroom/portable.py build ../classroom-kit.zip
```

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

Extract into a new, empty folder on the computer. Keep the original ZIP
outside it. For a stronger check, a helper can run this command from an
already trusted release. Replace the paths and the final placeholder with the
64-character SHA-256 supplied separately by the builder.

```sh
python3 -B classroom/portable.py verify --folder "/path/to/Flask-and-Lamp" \
  --kit "/path/to/classroom-kit.zip" TRUSTED_SHA256
```

This reads the ZIP and extracted files without running the other folder’s
code. It checks the exact manifest, revision, processor type, every packaged
file and both image archives. A modified manifest can agree with modified
files. The trusted ZIP comparison catches that change. A normal check without
`--kit` uses only the local manifest and ignores generated Python bytecode.
The stronger check requires a clean extraction. If it stops, keep existing
files untouched and check a fresh copy with the helper.

For a new classroom, open the extracted folder and follow the
[setup wizard](parent-setup.md). Choose **Blank**. For a recovery rehearsal,
a helper can instead run this command from the checked folder.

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
then follow the recovery guide without starting the new-classroom wizard.
The separate backup keys, receipt and public certificate are still required.

Before replacing a computer, have a helper
use the [recovery guide](recovery.md). Keep the following items independently
of the original computer.

- Keep the matching ZIP and its trusted checksum, plus a record of the operating
  system, processor, Podman and Compose versions. Retain the host installers
  and their dependencies separately where their terms allow.
- Save protected copies of the classroom and HTTPS volumes. Store planner
  exports, evidence files, work samples and photo originals separately. Keep
  private recovery keys and passphrases away from the drive.
- Keep a paper recovery checklist. Record a few dates and lesson results to
  compare after restoring. Confirm the restored classroom, planner and evidence
  agree before relying on the new computer.

A missing image needs a verified replacement. A missing decryption key can
make its protected data unrecoverable. Keep the last good copy untouched.

## How to check a build

Run `python3 -B tests/portable.py` for the fixture tests. For a real rehearsal,
use a disposable computer with empty rootless Podman storage, registry access
blocked and no household data. Verify the copied ZIP, extract and load it.
Check the printed revision, both image IDs and the processor in portable.json.
Run the blank setup. Check the classroom with [the smoke test](../tests/smoke.sh)
on both origins. Restart, check again and record the build and devices used.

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

Testing on a disconnected replacement
computer, restoring progress from fictional records and an independent adult
trial are still pending.
