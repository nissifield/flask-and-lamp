# Fedora offline kit for maintainers

This is a private engineering trial for [issue 276](https://github.com/nissifield/flask-and-lamp/issues/276). Use fictional records and disposable computers. Keep the kit private until [distribution review](https://github.com/nissifield/flask-and-lamp/issues/116) is complete. For family instructions see [Private USB trial](fedora-install.md#private-usb-trial).

## What the computer supplies

Use a traditional Fedora Workstation 45 x86-64 desktop with DNF5, Fedora signing keys, RPM, Python 3, GTK 3 Python bindings and gobject-introspection, pkexec and a working administrator prompt. Keep SELinux enforcing. The classroom runs under an ordinary user with rootless container support. Allow 4 GiB RAM and 20 GiB free. Use a clean system separate from any existing RC10.1 installation.

Keep Firefox on the test computer. The Fedora RPMs can supply Firefox where Fedora’s standard noopenh264 library meets its dependencies. If Cisco OpenH264 is installed but both Firefox and mozilla-openh264 are missing, the kit stops before unpacking. It never supplies Cisco codecs or requests their removal. Use stock Workstation with Firefox already configured.

## What the kit supplies

The signed outer RPM contains an offline setup launcher, the signed desktop RPM with the two pinned classroom images, and a local repository of Fedora-signed runtime packages. This includes Podman, Firefox, GnuPG and desktop dependencies. DNF selects only required packages and can update system libraries. The exact inventory, licences in each RPM and source obligations need review for each build. Family records and optional provider resources stay outside both RPMs.

## Build on a trusted Fedora 45 machine

Use a clean, committed checkout, RPM build and signing tools, GnuPG, createrepo_c, rootless Podman and the approved podman-compose 1.6.0 wheel. Use a separate private signing home and a disposable test key. Set `KIT` to a complete classroom ZIP built with `python3 -B classroom/portable.py build`, `WHEEL` to the wheel file, `SIGNER` to the full test key fingerprint, and `OUT` to an empty staging folder. Only dependency collection needs network access once the build inputs are present.

```sh
sh installer/collect-fedora-runtime.sh "$OUT/runtime"
python3 -B installer/fedora_offline.py --kit "$KIT" --compose-wheel "$WHEEL" \
  --runtime "$OUT/runtime" --signer "$SIGNER" --output "$OUT/private.rpm"
```

The collector enables only Fedora and Updates. It includes python-unversioned-command alongside Python and Tk so a stock version lock can move with the selected Python packages. Check upgrades on the intended desktop image before sharing a result. The builder checks the Fedora 45 primary key fingerprint, vendor signatures, package inventory, classroom manifest and image identities. It checks both RPM signatures before returning the final digest. The folder `/usr/lib/flask-and-lamp-rc101-offline/` inside the outer RPM contains `PACKAGES.txt` and `offline-files.json` with the individual dependency and classroom hashes.

## Verify on a disconnected guest

Check the signed kit inventory first. Obtain the test key fingerprint independently. Use an isolated key database and an authenticated ASCII public key. Replace the two example paths with the actual files. Never import a test key into the system keyring.

```sh
rpmfile="$PWD/private.rpm"
keyfile="$PWD/test-key.asc"
db=$(mktemp -d)
rpmkeys --dbpath "$db" --import "$keyfile" &&
rpmkeys --dbpath "$db" --list &&
rpmkeys --dbpath "$db" --define '_pkgverify_level all' --checksig --verbose "$rpmfile"
```

Stop unless the expected fingerprint and successful signature and digest checks are present. A helper can install the verified package from local storage with `sudo dnf5 --no-plugins --disable-repo='*' install "$rpmfile"`. Review the transaction before approving. For local files DNF can report that it skipped an additional check for `@commandline`. The independent RPM signature checks are essential. Keep package policy enabled and stop if the system refuses the file.

Remove the drive and follow the [offline setup steps](fedora-install.md#private-usb-trial). Setup verifies the installed wrapper files, checks the vendor and application signatures against separate temporary keyrings, then restricts DNF to the local repository. For unattended guest testing only, the second installation step is `sudo /usr/lib/flask-and-lamp-rc101-offline/offline.py --install`. Test the normal graphical approvals separately.

Record system edition, build, signature results, package changes, any retries and the result after restart. Distinguish virtual runs from physical USB and native desktop tests. Do not include household files or passwords.
