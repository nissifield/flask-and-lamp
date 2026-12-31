# Android parent app

Use this app on an **adult’s phone** to open the private planner, review requests and manage optional home internet rules. The child uses [My Lamp](my-lamp.md). Neither app is required for the classroom.

- **First use** — [Install the pilot](#install-the-pilot), then [pair one parent phone](#pair-one-parent-phone).
- **Already paired** — [Choose how to unlock](#unlock-options) or [turn request alerts on or off](#request-notifications).
- **Preparing paperwork?** You can [choose a guide](parent-planner.md#choose-a-paperwork-guide) on the phone. Sign out, then use the [browser planner](parent-planner.md#open-a-blank-worksheet) to open worksheets, follow official links or print.
- **Lost a phone or changed networks?** Start with [access and recovery](#access-and-recovery). Keep invitations, screen captures and account details out of [support requests](private-sharing.md).
- **Testing the app** — The [attended phone checks](#attended-pixel-6-pro-check) and [build steps](#build-and-test) are for testers.

## Install the pilot

This is an optional setup from the source folder. The Ubuntu desktop installer does not install the phone service. The fictional example cannot pair a phone or control a router.

For an existing installation, [compare the signed update with the installed APK](android-upgrade.md) before changing anything on the phone.

Use Android 9 or newer with a current Android System WebView and a screen lock. The APK is locally signed and has no automatic updates. Use a build from your trusted server. From the laptop, replace the account and folder with yours.

```sh
scp adult@server:flask-and-lamp/android/build/Flask-and-Lamp.apk .
```

Transfer the APK to the adult phone over USB, open it and follow Android’s installer prompts. If you enable installation from your file manager, turn that permission off again afterwards. Keep the signing key for updates. The code and APK contain no household credentials.

## Pair one parent phone

The examples use `192.168.1.42` for the server at home and `100.64.1.2` on Tailscale. Check and substitute your own addresses before running any commands.

1. For local pairing, connect the phone to your home Wi-Fi. For remote pairing, follow the Tailscale steps below. Use the same server account as the [private planner](parent-planner.md). Finish any ten-minute trial and sign out of the laptop planner first. Both clients use the same one-owner lock.
2. In a private terminal on the server, run the following command from the project folder. Replace the example address with the classroom server’s reserved LAN IPv4 address. The script prepares the QR library in a private environment, installs the per-user phone service and prints an invitation. It requires Python’s venv support on a fresh system.

```sh
android/pair.sh 192.168.1.42
```

3. In the app choose **Scan invitation** if the terminal shows a QR code. Camera access is optional. You can paste the whole line starting with `FL1:` instead. Keep invitations private. Do not put them into chat, issue reports, shared screenshots or the classroom. Invitations expire in five minutes.
4. Verify the displayed server address, select **Pair** and unlock with Android’s screen lock. Choose **Refresh devices**. For router controls follow the [device pairing guide](parent-planner.md#manage-several-devices). Pairing the parent phone gives it access to the planner. It does not assign the phone to a learner.
5. Choose **Sign out** when done. Next time choose **Unlock planner**. A session lasts up to an hour. Leaving the app for a minute locks the planner. If a connection drops, wait up to three minutes for the server to release the laptop lock, or restart the phone service. Previously approved controls have their own timer.

For a fresh QR invitation, use the private environment created during setup. For a text-only invitation, use `python3 parent/phone.py invite`.

```sh
~/.local/share/flask-and-lamp/qr/bin/python parent/phone.py invite
```

## Unlock options

After pairing, choose **Unlock options** on the parent home screen and confirm the Android screen lock. Select the phone PIN, pattern or password, a separate 6–12 digit app PIN entered twice, or enrolled strong biometrics on Android 11 and later. The [Android authentication prompt](https://developer.android.com/identity/sign-in/biometric-auth) handles system credentials and biometrics. **Use phone lock** remains available for recovery. Anyone who knows the phone credential can recover access. Choose a trusted adult phone.

The app PIN verifier is protected by Android Keystore and tied to the current pairing. After three failed attempts the delay is 30 seconds, then 60 seconds after four. After five use the phone lock. Choose **Unlock options** to reset a forgotten app PIN. Changing the method preserves the pairing.

## Request notifications

Choose **Request notifications**, confirm the phone lock, select **Start** and grant [notification permission](https://developer.android.com/develop/ui/views/notifications/notification-permission). A visible [foreground service](https://developer.android.com/develop/background-work/services/fgs/service-types) listens for changes over a private HTTPS long poll. A separate, limited credential receives opaque markers only. Each new request prompts a generic notification. Open the app and unlock to review or decide. Ignore or deny permission to use the planner inbox alone.

Keep the paired network route available. Android power saving and network outages can delay delivery or cause a request to expire before it arrives. During an outage the listener withdraws its request notification and retries the connection. When the server responds again, the listener restores a withdrawn alert only if work is still pending. A dismissed alert stays dismissed unless a new request arrives. Starting needs a working connection. Choose **Request notifications → Stop** to end it. Start it again after a restart or process termination. Signing out closes the planner independently of the listener. Forgetting the phone stops both.

## Use Google Family Link alongside the planner

Choose **Family Link guide** on the parent home screen before or after pairing. It works offline. Choose **Back to planner** to skip it at any time.

- **Already using Family Link?** Choose **Open Family Link** and select your child in Google’s app. Without the app, Android tries the [Family Link website](https://families.google/familylink/). **Get it on Google Play** opens the [Google LLC listing](https://play.google.com/store/apps/details?id=com.google.android.apps.kids.familylink) in Play or a browser.
- **Setting up supervision?** Check [compatible devices](https://families.google/familylink/device-compatibility/). For an [existing Google Account](https://support.google.com/families/answer/9055704?hl=en), the parent needs their own account and must meet Google’s adult age requirement. Parent and child must live in the same country. Have the child and device nearby for consent. For a [new child account](https://support.google.com/families/answer/7103338?hl=en), follow Google’s age and eligibility guidance. You can keep using the planner if setup is unavailable.
- **Still blocked after extra time?** A local approval can lift the home internet pause. Check local website rules in the planner and check device locks, app limits and Google content filters in Family Link. Each service keeps its own rules. Changes in one do not update the other.

The app asks before leaving. Choose **Stay here** to cancel. **Continue** starts an external app or opens a fixed public address outside the planner. No child identifiers, household details, settings or pairing keys travel in the link. Google may see your network address and use your signed-in account. Sign in only with Google. Return with Android Back or switch back to Flask and Lamp. The guide never changes pairing, saved rules, accounts or supervision. If a link fails, check your connection and browser or visit the website later.

### Developer checks

Google’s [API directory](https://developers.google.com/apis-explorer) and [OAuth scopes](https://developers.google.com/identity/protocols/oauth2/scopes) did not establish a public API for reading or changing Family Link rules. [Play Age Signals](https://developer.android.com/google/play/age-signals/overview) covers age information and approvals for eligible apps. It grants no documented access to manage household restrictions. No supported child-specific settings link was verified. The guide requests no Google account permission, collects no Google credentials and uses no private API or sync.

Android [package visibility](https://developer.android.com/training/package-visibility/declaring) is scoped to the Family Link package for the [launcher intent](https://developer.android.com/reference/android/content/pm/PackageManager#getLaunchIntentForPackage(java.lang.String)). Installation uses [Google Play’s documented link](https://developer.android.com/distribute/marketing-tools/linking-to-google-play). Before web links, `ACCESS_NETWORK_STATE` lets the app check [Android’s validated network status](https://developer.android.com/develop/connectivity/network-ops/reading-network-state) without sending a probe. This is a snapshot. A browser or network can still fail after handoff.

The Java test below simulates app and browser availability, cancellation, offline access and overlapping restrictions. On a disposable Android 15 emulator without Family Link, cancellation and return from Chrome kept a fictional invitation intact. The Play and existing-account links resolved to Chrome. No Google sign-in, live supervision or installed Family Link session was tested.

## Pair over Tailscale

**At home**, connect to the trusted home Wi-Fi and unlock the planner. **Away from home**, connect to your private Tailscale network and unlock. The updated parent and [child apps](my-lamp.md) try home Wi-Fi first. Each gateway has its own pinned certificate. A failed connection can use the other address. A denied request stays denied. If you switch networks during a planner session, unlock again. Check the current status before retrying an interrupted change.

### Enable both connections

On an existing Linux server, update the gateway and schedule worker files together. Finish any open trial and close the planner. With Tailscale running, use the same owner account to restart the gateway with both routes enabled.

```sh
python3 parent/phone.py install --dual
```

Keep both addresses stable. Allow only trusted family devices to reach TCP 8843 through the home network and the server’s Tailscale interface. The Tailscale CLI and kernel networking are required. Keep public port forwarding off. The classroom uses its [own optional Tailscale setup](classroom-https.md). Adding a route does not extend router pauses or website filtering to other networks.

- **New pairing.** For a fresh installation use `android/pair.sh 192.168.1.42 --dual` with your server’s LAN address. The printed code is for home Wi-Fi. To pair over Tailscale instead, run `~/.local/share/flask-and-lamp/qr/bin/python parent/phone.py invite --tailscale`. Verify the displayed address against `tailscale ip -4` on the server. Each invitation is valid for five minutes on its selected network only.
- **Existing pairing.** Update the app in place. The stock app needs one successful unlock using the original connection. The authenticated gateway supplies both addresses and pins. They are encrypted separately so the original pairing and app PIN remain valid. No need to revoke or scan a second code. On a fresh unlock the app tries the LAN first.
- **Existing phone without its original connection.** An owner can build a private update with both public certificate fingerprints. Use the command below, substituting the actual addresses and public certificate files obtained via a trusted channel. Sign `android/build/household/Flask-and-Lamp-unsigned.apk` with the original key. The bundled routes work only if the saved address and pin match. Keep the household APK private.

```sh
android/build.sh --unsigned --routes 192.168.1.42 /private/lan.crt 100.64.1.2 /private/tail.crt
```

The server retains one parent pairing. Revoking it disables both connections and the limited alert credential. Never assign the parent phone or server to a learner. The server cannot infer the parent’s home Wi-Fi address from its VPN address.

### Single-network compatibility

`python3 parent/phone.py install --tailscale` retains the older configuration with two listeners, one permitted network per parent pairing and LAN-only child access. Omitting both flags returns the gateway to LAN only. A remote-only pairing then needs a new LAN invitation after revocation. If a server address or certificate changes, verify the change and replace the affected pairing or private build. Keep the previous certificates and keys backed up privately.

## Access and recovery

The default service listens on TCP 8843 at the specified private address. It requires Python 3.10+, Linux user systemd and OpenSSL. Limit access to the trusted LAN and optional tailnet. Leave internet port forwarding off. A guest network or Wi-Fi isolation may prevent connection. The classroom’s public HTTP ports do not serve the phone API. NextDNS publishing stays in the desktop planner.

The invitation carries a server certificate fingerprint and a single-use secret. The app checks the full fingerprint, certificate dates and HTTPS hostname. The server keeps a hash of the paired phone token. The app encrypts its copy with a device-local [Android Keystore key](https://developer.android.com/privacy-and-security/keystore). The planner interface is bundled in the APK. Only local assets are available to the [WebView bridge](https://developer.android.com/privacy-and-security/risks/insecure-webview-native-bridges). SSH identities and the long-lived phone token stay outside the page. QR processing uses [ZXing Core](https://github.com/zxing/zxing) locally.

If you lose the phone, immediately revoke access on the server. Revocation also invalidates outstanding invitations. **Forget this phone** only deletes the local copy. If pairing was interrupted after the server saved it, revoke and invite again.

```sh
python3 parent/phone.py revoke
```

To stop mobile access completely, also run the following command. The independent schedule worker continues to apply approved rules.

```sh
systemctl --user disable --now flask-and-lamp-phone.service
```

For a changed server IP or expiring two-year certificate, revoke and stop mobile access first. Move the entire owner-only `~/.local/share/flask-and-lamp/parent/phone` directory to protected backup storage. Run installation and pairing again at the new address. Forget the previous pairing on the phone. The same setup permits a single paired parent phone.

## Check gateway recovery locally

The remote listener watches its [Linux socket binding](https://man7.org/linux/man-pages/man7/socket.7.html) through the [server polling hook](https://docs.python.org/3/library/socketserver.html#socketserver.BaseServer.service_actions). If the interface disappears or is renamed, the gateway closes that listener and retries. It preserves the LAN listener, certificate and pairing. After a successful bind, the next retry starts at five seconds. A changed Tailscale address still requires the recovery procedure above.

Run `python3 tests/phone_lifecycle.py` as an ordinary Linux user. It needs unprivileged user and network namespaces, dummy interfaces, iproute2, util-linux, OpenSSL and systemd-analyze. It verifies the generated unit and exercises delayed startup, replacement of a simulated interface, session continuity, process restart and saved pairing. The test uses a private home, fake Tailscale and systemctl commands, and real TLS. It leaves the host network and service manager alone.

## Rehearse planner colours and sign-out

On a development computer with the [Android build tools](../android/build.sh) and ADB, connect one unlocked test phone. Leave the household apps alone. From the project folder run

```sh
android/build.sh --unsigned
tests/parent_device/run.sh
```

The script checks the packaged planner against the checkout. It installs a separate test app with no permissions and a fictional reply, then removes it on exit. If interrupted, check for **Planner rehearsal** before trying again. Use `tests/parent_device/run.sh --build-only` to check the test package without a phone.

Look for `milestone_checks=passed`. The rehearsal chooses an unfinished goal from the current teaching year, rules out dates after its review and previews a week with a start time and materials. Editing the supplies must clear the old preview. The test cancels the selection before switching learners. It does not save to a classroom or test a live connection.

On 30 December 2026 a Pixel 6 Pro on Android 17 with WebView 159 kept the draft name and Dark theme in landscape and portrait. The paperwork guide showed the Victorian household choice and a separate note about optional NAPLAN. Previewing a Philippine school programme showed the source warning without opening a website. Undo brought back the Victorian choice.

The planner preview left feedback, next steps, scores, references and private notes out by default. Choosing feedback added just that item. Switching learners cleared the choice and the preview. The test requests rotation only in the rehearsal app. Use a phone that supports both orientations.

On 29 December 2026 a Pixel 6 Pro running Android 17 passed with the planner from `1103b4c`. Screen capture protection was set on entry. Olive was the default. Dark, White and Olive kept a draft name and fitted the screen. Signing out removed the planner view. The [My Lamp rehearsal](my-lamp.md#rehearse-the-screens-without-pairing) also passed on this phone with simulated replies. Both temporary packages were removed. Pairing, device authentication, TalkBack, battery restrictions and managed enforcement still need separate tests.

## Attended Pixel 6 Pro check

Use a dedicated Pixel with a screen lock, the trusted signed APK installed and the same home Wi-Fi as the laptop. Keep the APK file for comparison. On the phone enable **Developer options → USB debugging**, plug in a data cable and approve the laptop. File transfer works. Leave tethering off. Unlock the phone and leave the app closed or signed out. Keep the screen in portrait.

The test uses [ADB device selection](https://developer.android.com/tools/adb) and [UI Automator](https://developer.android.com/training/testing/other-components/ui-automator) labels. This keeps Android authentication with the owner and preserves screen capture protection. The tradeoff is an attended run with English controls. Use a private terminal and choose the exact USB serial locally. Keep device identifiers out of saved output.

On Fedora, use Python 3.10+, OpenSSL, ADB and a desktop with PySide6 available to system Python. Prepare a private environment once. The QR packages are needed only for the first lab pairing.

```sh
tools="$HOME/.cache/flask-and-lamp/pixel-tools"
python3 -m venv --system-site-packages "$tools"
"$tools/bin/python" -m pip install 'qrcode==8.2'
```

Use the signed APK that matches the installed build. Set `apk` below to its actual path. From the project directory in Bash, replace the example address with the laptop's private LAN IPv4 address. The phone needs access to TCP 8843 on that address. Keep using the same address for this test pairing.

```bash
adb devices -l
read -rs -p 'Test Pixel USB serial? ' ANDROID_SERIAL && echo
export ANDROID_SERIAL
apk="$HOME/Downloads/Flask-and-Lamp.apk"
~/.cache/flask-and-lamp/pixel-tools/bin/python tests/pixel.py --apk "$apk" --lab 192.168.1.42
```

1. The runner checks the authorized USB model and compares the installed package byte for byte by SHA-256 with the trusted APK. It never installs, resets or uninstalls the app.
2. On an unpaired test phone, choose **Scan invitation**, grant camera access, scan the laptop dialog and verify the address before selecting **Pair**. Complete Android authentication each time it appears. Leave the app in the foreground and let the runner control the planner.
3. Each of two runs checks refresh, sign-out, relaunch, saved pairing and another refresh. The lab then drops test connections, verifies the app reports the interruption, restores connectivity and retries. Each run ends signed out. A successful refresh must show a new update message and, in the lab, write a fresh lease snapshot.
4. The lab serves only pairing, open, refresh and logout. It feeds a fictional tablet to a separate dashboard. The certificate, pairing digest and test state stay under the owner-only `~/.local/share/flask-and-lamp/pixel-test/` for repeat visits. The listener stops on exit. The Pixel remains paired with this lab and can connect only while it runs. Disable USB debugging when finished.

**Recovery.** On a blocked step, stop with Ctrl+C if needed, sign out if the planner is still open, unlock the Pixel and check the USB authorization, APK, Wi-Fi and host address. Rerun the same command. Closing the QR dialog cancels an unused invitation. If only one side has pairing data, stop and verify the phone and lab directory before proceeding. Never reset the household pairing for a lab check.

**Existing household phone only.** For an owner-confirmed paired Pixel, sign out on the laptop and substitute `--paired` for `--lab 192.168.1.42`. This reads real leases and updates the normal planner snapshot. It skips the outage test and never requests an invitation. For a legacy remote-only pairing, leave Tailscale connected. The lab Pixel cannot use this mode to reach the household planner.

Run `python3 tests/pixel_checks.py` to exercise the runner safeguards without a phone.

### Separate Tailscale test on the Pixel

Leave the signed LAN pilot and its pairing in place. The **Lamp Tailnet Test** build has a different Android package and its own storage. Its test gateway uses only the laptop's Tailscale interface, with its own certificate and phone slot under `~/.local/share/flask-and-lamp/pixel-tailnet-test/`. The household server is not involved.

Use the USB setup and QR environment above. Connect the laptop and the Pixel to the same tailnet. The Pixel needs [Tailscale for Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn). Check that the tailnet permits the phone to reach the laptop on TCP 8843. If the laptop reports offline, check `tailscale status` privately. [Other VPNs can interfere with Tailscale](https://tailscale.com/docs/reference/faq/other-vpns). Keep the owner's network protections in place unless they approve a change.

Build once with the [Android toolchain](#build-and-test) and install only on the explicitly selected test Pixel. Keep the matching APK for subsequent runs. Skip this step when already installed.

```bash
android/build.sh --tailnet-test
adb -s "${ANDROID_SERIAL:?Select the test Pixel first}" install --user current --no-incremental android/build/tailnet-test/Flask-and-Lamp.apk
```

For a direct mobile data test use an active SIM or eSIM, turn off Wi-Fi on the Pixel and leave USB connected. Run from the project folder.

```sh
~/.cache/flask-and-lamp/pixel-tools/bin/python tests/pixel.py --tailnet-test --require-cellular --apk android/build/tailnet-test/Flask-and-Lamp.apk
```

Use **Lamp Tailnet Test** when scanning the private invitation. The runner checks the validated physical network before the run and after each sign-out. For a Tailscale test over Wi-Fi or another phone's hotspot, omit `--require-cellular` and record Wi-Fi as the Pixel's transport. An independent hotspot can exercise off-home access. It cannot verify the Pixel's own cellular connection. The gateway closes on exit and the two app pairings remain separate.

## Build and test

Use JDK 17 and the Android SDK with platform 35 and Build Tools 35.0.0. Set `ANDROID_HOME` and put JDK tools on PATH. The build downloads a checksum-verified copy of ZXing Core 3.5.3 from Maven Central. Its Apache 2.0 notice ships in the APK. Original Android code uses [AGPL-3.0-only](../LICENSE). Check [package notices and corresponding source](permissions.md#check-a-distribution) before distributing any build.

```sh
android/build.sh
python3 tests/phone.py
classes=$(mktemp -d)
javac -d "$classes" android/src/org/flaskandlamp/parent/ServerAddress.java tests/ServerAddressTest.java
java -cp "$classes" org.flaskandlamp.parent.ServerAddressTest
javac -d "$classes" android/src/org/flaskandlamp/parent/FamilyLink.java tests/FamilyLinkTest.java
java -cp "$classes" org.flaskandlamp.parent.FamilyLinkTest
```

To compile on a different workstation, use `android/build.sh --unsigned`. Transfer the aligned unsigned APK to the signing host and sign with the existing pilot key. Verify the signer against the previous APK before installing an update.

The script builds and [verifies the signature](https://developer.android.com/tools/apksigner) on `android/build/Flask-and-Lamp.apk`. Preserve `~/.local/share/flask-and-lamp/android-signing/` privately, including its password file. Rebuild after planner UI changes. The APK contains that build’s interface.

The optional end-to-end test needs the container engine and Chromium dependencies from the [pilot](handoff.md#reproduce-the-family-pilot), ADB and a disposable Android 15 emulator. Use a fresh 760 × 1600 emulator with density 320, English locale and test PIN 384195, already unlocked. Set `ANDROID_SERIAL` to its emulator serial. The command installs the APK and clears only this app’s test data before and after the test. Set `LAMP_TEST_APK` to select an alternate signed build. The runner checks the bundled scripts and styles against the working tree. It uses a loopback gateway and a disposable OpenWrt lab.

```sh
FLASK_LAMP_ENGINE=podman LAMP_DISPOSABLE_AVD=yes python tests/android.py
```
