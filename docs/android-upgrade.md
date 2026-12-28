# Check an Android update before installing

Use this check when a family wants to keep an existing pairing. It compares one signed candidate with the installed app or with a trusted copy of its installed APK. Run it once per app and device. It cannot authorise a release, verify the household configuration or prove that a pairing will survive.

| Choose | App | Required package |
| --- | --- | --- |
| `parent` | Flask and Lamp on an adult device | `org.flaskandlamp.parent` |
| `child` | My Lamp on a learner device | `org.flaskandlamp.child` |

## Prepare privately

Use a trusted Linux computer, Python 3, JDK 17 on `PATH` and an absolute `ANDROID_HOME` with Android SDK Build Tools 35.0.0. The device option also needs SDK Platform Tools. Follow the [release review](review.md#upgrade-and-reversal) and [planner backup checks](upgrade.md) first. Verify the candidate’s origin and approved checksum independently. Keep the signed files and signing credentials outside Git. The check never needs a signing key or password.

Use a private terminal and set `TMPDIR` to an existing owner-only directory on encrypted storage. APKs can contain household addresses and certificates. The helper creates a private temporary folder there and removes it on normal completion or handled failure. After a forced shutdown, check that storage for leftover `lamp-check-` folders. Keep paths and serials out of tickets, shell history and shared logs.

## Compare offline

Choose **one** command. Replace the example paths with the signed candidate and an unchanged copy of the APK actually installed on the intended device. This option makes no device queries. If the saved baseline is uncertain, use the device check.

```sh
python3 -B android/upgrade.py parent /private/new-parent.apk --installed /private/installed-parent.apk
python3 -B android/upgrade.py child /private/new-child.apk --installed /private/installed-child.apk
```

## Compare with a connected device

With the device owner’s agreement, use an already authorised USB connection. Verify the current Android user and intended phone privately. Use its explicit serial, or a disposable local emulator serial. Set the appropriate variable in your private terminal before running the matching command. Do not put a parent APK on a learner device.

```sh
python3 -B android/upgrade.py parent /private/new-parent.apk --device "$ADULT_SERIAL"
python3 -B android/upgrade.py child /private/new-child.apk --device "$LEARNER_SERIAL"
```

The helper checks the candidate before contacting [Android Debug Bridge](https://developer.android.com/tools/adb). It asks for the current Android user and the named package’s path, pulls only its base APK to the private folder, then checks that the user and path stayed the same. It never opens the app, reads its data directory, installs, uninstalls, clears storage or changes device settings. ADB can start its local host service. Disconnect and return debugging access to the owner’s agreed state after the check.

## Interpret the result

| Exit | Meaning | Action |
| --- | --- | --- |
| 0 | Both APKs verify, match the chosen package, have the same single signing certificate and the candidate has a higher version code. | Continue the release review. Nothing was installed. |
| 1 | The comparison failed or could not be completed. | Stop. Keep the existing app and its data. Check the files and tools privately. |
| 2 | The arguments are incomplete or ambiguous. | Run `python3 -B android/upgrade.py --help` and choose one source. |
| 130 | The operator interrupted the check. | Repeat the full comparison before proceeding. |

The helper uses [apksigner](https://developer.android.com/tools/apksigner) with warnings treated as errors and compares the SHA-256 certificate digests internally. It reads package and [version code](https://developer.android.com/studio/publish/versioning) from the compiled manifests with AAPT2. Version names and certificate display names are insufficient. Output omits serials, paths, signing identities, digests and raw tool diagnostics.

- **Same or lower code**. Check that the approved release has a strictly higher integer code. The helper deliberately stops on a same-code rebuild.
- **Signer or package mismatch**. Return to the original signing host or verify the trusted release records. A tailnet test package is separate. Keep the installed app. Uninstalling or clearing storage can lose the pairing.
- **Missing app, ambiguous path or verification failure**. Confirm the device, Android user, SDK and exact signed files. This check covers regular single release APKs up to 128 MiB, with ordinary version codes and familiar installation paths. Split, multi-signer, rotated-key, test and debug builds need separate review. A missing installation is outside this update check.

Before any separately approved installation, confirm the candidate has not changed, that the device supports the release and that the matching server and recovery material are ready. Afterwards verify the adult can unlock the existing planner or the child can refresh the existing status, as appropriate. Recheck classroom access and approved controls with the owner. Record only the role, codes and outcome in the private release notes.

## Rehearse without a phone

With the same JDK and SDK plus Android platform 35, run `python3 -B tests/android_upgrade.py`. The test generates small synthetic APKs and two short-lived test keys in a temporary folder. A simulated ADB executable supplies fictional installed files. No household builds, devices, signing keys or credentials are used. A successful rehearsal demonstrates the comparison and refusal paths. It leaves installation and pairing continuity for a separately approved device check.
