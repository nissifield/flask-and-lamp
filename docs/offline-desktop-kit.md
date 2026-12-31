# Set up from an offline drive

This private test build uses fictional records. The published RC10.2 installers still need internet during initial setup. This kit installs Flask and Lamp on a computer that already runs a supported desktop. It cannot install the operating system.

## Before you start

Use a clean 64-bit Intel or AMD test computer with an administrator available, 4 GiB of memory and 20 GiB free. Keep earlier installations and backups separate. Installing dependencies can update system libraries.

| Desktop | What should already be installed | What to open |
| --- | --- | --- |
| Ubuntu Desktop 24.04 LTS | Firefox, APT, gpgv, Python 3, GTK 3 with Python bindings and pkexec | Ubuntu-24.04-amd64.deb |
| Fedora Workstation 45 | Firefox, DNF5, RPM with Fedora keys, gpgv, Python 3, GTK 3 with Python bindings, gobject-introspection and pkexec | Fedora-45-x86_64.rpm |

Keep Firefox installed on Fedora, especially if using Cisco OpenH264. The kit does not carry Cisco codecs. Keep SELinux enforcing. Atomic desktops and ARM are outside this trial.

## Try it

1. Ask the person who prepared the drive to verify the signed inventory and give you the manifest checksum separately. Copy the whole **Installers** folder locally. Copy any optional resource folders separately. Eject the drive and disconnect the network.
2. Open the copied **START-HERE.html**. Choose your operating system. Check the file for your system. Stop on a mismatch, a missing signature, an unexpected software removal or an existing classroom.
3. Open that installer with the desktop software installer. Approve the changes privately. Open **Set up Flask and Lamp RC10.2 offline**, then **Install offline**. If you stopped between these steps, reopen that setup app.
4. Choose **Open Flask and Lamp RC10.2**, then **Install and open**. Start blank or try the fictional example. Check a learner result and saved goal after restarting without the drive.
5. To [include free resources](free-resources.md), keep them outside **Installers** and use only an independently approved source. You can skip this entirely.

If the graphical installer cannot check the file or asks to go online, stop. Ask your reviewer to confirm the matching desktop, dependency inventory and available storage. Never delete records to retry.

## Prepare a private test kit

Build both offline packages from exactly the same full classroom ZIP and trusted checkout. Use a separate test signing key. See the [Fedora packaging steps](fedora-usb.md) and [USB test plan](desktop-testing.md). Use the Ubuntu runtime collected from authenticated archives with `installer/collect-runtime.sh`. Include the classroom images when building the application DEB, then use `installer/offline_build.py` to assemble the signed local APT repository. Keep all private keys, workspaces and test logs off the drive.

On the build machine, use Python 3, ar, tar, rpm2cpio, cpio, GnuPG and sha256sum. Set the three variables below to the two reviewed offline packages and the full test signing fingerprint. Choose a new local folder.

```sh
python3 -B installer/usb_kit.py --deb "$OFFLINE_DEB" --rpm "$OFFLINE_RPM" \
  --signer "$TEST_FINGERPRINT" --output Installers
```

Reserve at least 2 GiB on the drive for this build and check the actual size before copying. Copy the finished folder, never the parent build directory. Keep the reported SHA-256 for SHA256SUMS separately. Check the copied files again on the receiving computer. From inside the local Installers folder, compare the first command’s full result with your independent record before continuing.

```sh
sha256sum SHA256SUMS
gpgv --keyring ./review.gpg SHA256SUMS.gpg SHA256SUMS
sha256sum --strict --check SHA256SUMS
```

All checks must pass. A key provided only by the drive cannot establish its origin. Confirm the signing fingerprint independently. Review the system-specific package lists, preserve licence notices and keep distribution private pending [rights review](https://github.com/nissifield/flask-and-lamp/issues/116). The issuer of the software kit cannot approve a resource repository by adding a key to the drive.
