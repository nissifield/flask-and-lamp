# My Lamp for a child’s Android phone

**My Lamp** shows a day of learning chosen by an adult and this device’s home internet time. **Flask and Lamp** is the separate parent app.

## Before handing over the phone

Use a fictional learner first. Keep the parent app on an adult’s device. Screen-time sharing is optional. Tell the learner what you plan to share before turning it on. After a lesson, sign out of the classroom, then close the screen before another child uses the device.

## What a child sees

- **Today’s learning** opens a private checklist from a local file. You can use it without pairing or internet.
- **Internet is on** shows the time until the next scheduled pause. With no upcoming pause, look for **No scheduled pause** if there is a daily budget, or **No time limit set** otherwise. A parent can still pause access manually.
- **Internet paused** shows the expected return time or **No end time set**. The server applies changes on the router, so the transition may take another timer cycle. If the current state cannot be verified, the app reports it as unavailable.
- **Open classroom** opens the local Kolibri sign-in screen. Use a learner account. The classroom stays reachable during a home internet pause. Sign out in Kolibri before closing. Closing clears the app’s classroom cookies. This does not install a certificate in Android’s global trust store.
- **Today’s screen time** shows minutes left when a daily budget is set. Website settings, categories, domains and counts stay in the parent planner. The router continues filtering during approved extensions.

The internet status screen refreshes every 15 seconds while open. Tap **Refresh** to check immediately. Home internet pauses affect new connections through the home router. Mobile data, other networks and offline apps are outside that control.

## Prepare a learning day

With My Lamp 0.2.3 or later, an adult can give a child a single day of work without sharing a planner login. The checklist works on its own. It does not fetch records, send ticks to the planner or assign marks.

1. In the private planner, open **Plan my week**. Choose one date under **Show** and one learner under **Sheet for**. Open **Prepare a day for My Lamp**.
2. Select unfinished activities. The file includes titles and estimated minutes. Start times and materials stay in the planner. Add any details the learner needs to the reminder. Review every line for names, contact details, marks, links and details about other learners. The text checks cannot identify all private information.
3. Check the preview, tick the privacy confirmation and choose **Save My Lamp day**. Keep the plain-text `my-lamp-day.json` private. Transfer only that file to the correct device, for example by USB. Anyone who can open the file can read it. Never put the parent planner, its backup or a marking guide on a shared learner phone.
4. Together, tap **Today’s learning** then **Choose my day**. In Android Files select the local day file. Check the date and first task together. The day file has no learner ID, so a date alone cannot tell you whose file it is. If the file is rejected, prepare a fresh copy in the planner or use a printed sheet.
5. Tick each activity as you go. Untick a task to change it or use **Clear ticks** to start again. Tell your adult what you finished. The adult can record that separately in the planner.
6. Tap **Clear and close** before passing the phone to someone else. Leaving the screen, including switching apps or locking the phone, clears the day and ticks. Reopen the file to see the original tasks again. The app keeps no saved copy or lasting file permission. Delete the original and any transferred copies separately, including copies in Downloads or trash.

The day file allows one date, 1–60 tasks with a title and estimated minutes, and two optional messages. It has no field for an account, learner ID, device, URL, answer key, score or private records. My Lamp requests a local document through Android’s picker without a storage permission. Choose files from a trusted adult. The app checks the format and cannot verify who wrote the text. The existing internet and screen-time features operate separately.

## Share screen time

The main screen tells you whether sharing is off, paused because Android Usage access is off, limited to a daily total or set to include selected apps. A count describes what you selected. It does not confirm the server has received a report. When permission is missing, your choices stay on this device until you choose **Stop sharing**. Restoring permission lets reporting resume.

Sharing starts off. In **Screen time settings**, review the explanation together, choose any apps to share, and grant Android [Usage access](https://developer.android.com/reference/android/app/usage/UsageStatsManager). An empty selection shares only total screen-on minutes. The phone counts interactive screen time, including the classroom, and keeps raw events local. Selected apps include their labels, package IDs and foreground minutes. Reports also indicate whether app suspension is supported and confirmed. The server stores the latest daily summary in private device state. The running timer clears it at the next router-local day. A time-zone mismatch can make totals unavailable around midnight.

My Lamp also requests a [periodic background update](https://developer.android.com/reference/android/app/job/JobInfo.Builder#setPeriodic(long)) about every 15 minutes while sharing. Android can delay it. A report needs access to the home gateway. **Stop sharing** ends collection and requests release of local suspensions. The next successful status update clears shared totals. The parent can revoke the child pairing to clear the summary and app permissions immediately on the server.

## Ask for more time

During a pause or within 30 minutes of a scheduled pause, tap **Ask for more time**. One request may be pending per device. Requests expire after 15 minutes. In the [parent app](android.md) or desktop planner, look for **Extra time requests**. The panel checks all profiles while open. Parents can also [turn on private alerts](android.md#request-notifications). Choose **Approve 30 minutes** or **Decline**.

Approval resumes a manual pause immediately. For a scheduled pause the extension starts at the pause boundary or, if already paused, at approval. Regular rules then resume. A decline keeps the rules in place and waits five minutes before another request. Website filters remain unchanged. A fresh manual pause, reapproval of hours, or disabling the control cancels the old request.

With My Lamp 0.2.2 and the updated gateway, a second countdown tells you how long your parent has to reply, when to check again after a decline, or when approved extra time starts and ends. A request can expire before internet access returns. The two timers answer different questions. With an older gateway, you still see your request status without a countdown.

If a reply goes missing, tap **Retry**. This only checks the status. Wait for **Ask for more time** to return before sending another request. If the timer ends while disconnected, the app waits for confirmation. You can still try **Open classroom**.

## Set up a home build

The examples use `192.168.1.42` for the server, `192.168.1.51` for the child’s device and `100.64.1.2` for the server on Tailscale. Check and substitute your own addresses before running any commands.

First set up the [HTTPS classroom](classroom-https.md), a LAN [phone gateway](android.md) and [manual or weekly controls](parent-planner.md) for the child's own reserved Wi-Fi address. Pair on home Wi-Fi. An enrolled phone can check home internet status, share the optional activity summary and request extra time on either network when the [gateway supports both](android.md#enable-both-connections). The home router still enforces its rules only on the home network. An approval requires a verified Wi-Fi lease. Away from home, use Tailscale to reach the household server. Local access needs no VPN.

For a dual build, enable both gateway connections and [both classroom origins](classroom-https.md) first. Append the Tailscale address and its separate public gateway certificate to the build command. Use your own server’s values.

```sh
child/build.sh 192.168.1.42 /private/lan.crt /private/classroom.crt 100.64.1.2 /private/tail.crt
```

[Check the signed update against the installed APK](android-upgrade.md) before installing it over the existing app to preserve the child pairing. The classroom checks the home address first and can open over Tailscale even if the phone gateway is unavailable. When switching networks during a lesson, reopen the classroom and sign in again. The app keeps each origin’s sign-in separate.

Use JDK 17 and Android SDK 35 as in the [Android build instructions](android.md#build-and-test). Obtain the gateway’s public LAN certificate and classroom public CA from the trusted server over authenticated SSH. Verify the fingerprints. Supply the server’s private address and the two public files, replacing the examples below.

```sh
child/build.sh 192.168.1.42 /private/location/server.crt /private/location/classroom.crt
```

Sign `child/build/My-Lamp-unsigned.apk` on the trusted signing host. Keep the signed build private to this home. It contains the server address and public certificates. A changed address, replaced gateway certificate or new classroom authority requires a matching build. Use the same signing key and package for an in-place update.

Install the signed app over USB. Verify the learner phone’s current lease and that its Wi-Fi address is reserved. While holding that phone, run the following on the server with the **child device’s** address. Open the app or tap **Retry** within 90 seconds.

```sh
python3 parent/child_access.py arm 192.168.1.51
```

The first pairing request from the matching address claims that short window. Enroll only on a trusted LAN and phone. The app generates a private bearer and encrypts it with Android Keystore. The server stores a digest bound to the existing approved device tag and address. No parent invitation or password is shared. To revoke access or replace a lost pairing, run the following on the server.

```sh
python3 parent/child_access.py revoke 192.168.1.51
```

Revoking the app does not disable router controls. Removing the pause pairing also removes the child credential. Before handing over the phone, check for adult accounts or sensitive files, disable USB debugging and remove any installation permissions granted for setup.

### Check or remove an app limit

Open **Screen time settings** to see whether My Lamp can pause apps on this device. On a managed device the dialog shows how many pauses Android currently confirms for My Lamp. A saved selection alone does not count. On ordinary phones, use Android’s own Digital Wellbeing controls.

On a managed test device, compare the parent's saved selection with **Suspended at last sync**. A pending change needs a fresh report. To undo it, clear the app selection, apply to that device, reconnect My Lamp and confirm the app opens. Do this before removing management. An internet extension changes only internet access.

If a reply is lost during suspension, My Lamp schedules a release before the change. It retries failed releases and temporary package-query errors. Android can delay alarms. After reboot check the app again, including with sharing disabled. If it remains blocked, contact the device administrator and check for another policy. Avoid resetting a household phone for this test.

## Rehearse the screens without pairing

Use an unlocked Android test phone with USB debugging, JDK 17, OpenSSL and Android SDK 35 with build tools 35.0.0. Set `ANDROID_HOME` and connect one device. From the project root, run `tests/child_device/run.sh`. The script builds a temporary, separately signed test app with no permissions, uses invented gateway replies and removes it on exit. If the cable is disconnected during the run, remove only **My Lamp rehearsal** (`org.flaskandlamp.test.childscreen`) from the device.

To check just the rehearsal build and its empty permission list without a device, run `tests/child_device/run.sh --build-only`. Run the standalone file checks with JDK 17 from the project root.

```sh
classes=$(mktemp -d)
javac -encoding UTF-8 -d "$classes" child/src/org/flaskandlamp/child/LearningDay.java tests/LearningDayTest.java
java -cp "$classes" org.flaskandlamp.child.LearningDayTest
```

The [test](../tests/child_device/ChildScreenTest.java) supplies fictional picker results from memory. It checks cancellation, missing and malformed documents, tasks, reminders, feedback and clearing ticks. A delayed file finishes after the child leaves and returns. The screen must stay blank until the child chooses another file. The test also checks task positions, tick states, headings and the progress announcement setting. Other checks cover request timing, lost replies, an offline classroom, restart, missing Usage access and stopping sharing. It uses Android accessibility controls for selected actions. It cannot establish real gateway delivery, successful classroom sign-in, spoken TalkBack output, battery behaviour or managed-device enforcement.

### Try Android Files with a fictional day

Run `tests/child_device/run.sh --files` on an unlocked test phone with the standard Android Files picker. Leave the phone alone while the test runs. It opens a second learner’s checklist from a temporary folder in Downloads, checks that the first learner’s feedback has gone and ticks a task. The test removes its file, folder and test app on exit. If the cable comes out, check the temporary folder named by the script. Leave any unrelated files alone.

The Pixel 6 Pro on Android 17 passed this check on 30 December 2026. The picker opened in the test folder. Navigating to a file independently, deleting it by hand and listening with TalkBack still need a person to check them.
