# Optional phones and family controls

[All guides](README.md) · Development preview

Start with paper or a browser. You can teach, record work and review it without a phone app or router controls. The desktop installer includes the checks below. Android apps and the home phone service need separate setup.

## Try the desktop checks

Open **Phones and family controls** on the desktop. Choose a check from the list. You can do this without a phone, internet access or a router connection.

- **Try family filters** compares a fictional tablet, sibling and guest. Choose **Allow books.games.example**, then **Compare devices**. Try a pause and compare again. This only previews the rules.
- **Check a My Lamp day** checks the file format, date, number of tasks and total time. On a small or magnified display, paste the full local file path. A file can pass this check and still contain a name or a message intended for another learner.
- **Plan parent phone setup** shows a command for your server’s private home address. It cannot check who owns the address. Confirm it on the server first. Only running the command starts setup. Read the [parent app instructions](../android.md#pair-one-parent-phone) before doing that.
- **Restore access** suggests a next step based on what you see. Confirm the result on the device itself.

## Give a learner a day on a phone

Use **My Lamp 0.2.3 or later** on the learner’s device. Keep the **Flask and Lamp** parent app on a trusted adult phone. The day checklist works without internet or pairing once you have the app and file.

1. In the private planner, open **Plan my week**. Under **Show**, choose one date. Under **Sheet for**, choose one learner.
2. Open **Prepare a day for My Lamp**. Select unfinished tasks. Under **What the child will see**, check titles, durations and messages. Remove private details and references to other learners. Tick the confirmation.
3. Choose **Save My Lamp day**. Check the saved `my-lamp-day.json` in **Phones and family controls**. The browser may add a number to the name. Confirm the date and task count. A full plan, backup or PDF will not work. Transfer only the reviewed file to the right phone, for example by USB. Anyone with the file can read it.
4. In My Lamp, tap **Today’s learning → Choose my day**. Open the file and check the date. Tick a task. Show the adult what you finished before leaving the screen.
5. Record progress separately in the planner. Leaving the screen or locking the phone clears the ticks. Reopen the original file to see the tasks again. **Clear and close** leaves the downloaded file on the phone. Remove it before sharing the phone.

If a task is missing, check the date, learner and unfinished tasks in the planner. For a paper copy, choose **Print a short day sheet** in the browser, select up to three tasks and check the materials for private details. See [Prepare a learning day](../my-lamp.md#prepare-a-learning-day).

## Connect a phone only when needed

The parent app can open your private planner over home Wi-Fi. Ask a trusted adult with technical experience to set this up.

1. Get a **separate source copy of the same release**. Building inside the desktop application folder adds files that can prevent it reopening. Follow the [parent build instructions](../android.md#build-and-test) to build and sign the app. [Check any upgrade](../android-upgrade.md) before installing.
2. For [parent pairing](../android.md#pair-one-parent-phone), use a private terminal on the Linux server under the account that runs your planner. Start in the separate source folder containing `android/pair.sh`. Keep that folder in place because the service runs from it. Setup requires Python virtual environment support and may download tools.
3. For a learner, follow the [My Lamp home build instructions](../my-lamp.md#set-up-a-home-build). The signed app uses your household’s server address and certificates. Once installed, the day checklist works without a live phone connection.

- Pair only one parent phone at a time. Sign out of the desktop planner before opening it on the phone. Keep the invitation private. Never give it to a learner.
- Screen-time sharing starts off. Discuss what to share together. Use **Screen time settings** in My Lamp to check or stop sharing. See [what the phone reports](../my-lamp.md#share-screen-time).
- If a parent phone goes missing, [revoke its access on the server](../android.md#access-and-recovery). **Forget this phone** only clears local access. Check the separate [child pairing](../my-lamp.md#set-up-a-home-build) if a learner phone goes missing.

## Check an internet pause

An adult must first configure a supported OpenWrt router and the server timer. Use the [one-device instructions](../parent-planner.md#pause-and-resume-on-demand). Check the device name and address together. Never select the server, router or adult’s computer.

On a spare device with manual pauses only, choose **Pause 30 minutes**. Try a new connection and check the local classroom. Confirm another device still works. Choose **Resume now** and check again. Weekly schedules, website filters and app limits have separate rules.

Existing streams, mobile data, other networks, VPNs and IPv6 may still work. An ordinary Android phone cannot use the managed app suspension feature. Keep talking with learners about what to do if something unexpected appears.

## If access does not return

- **Internet pause** — Check the last router response. Use **Resume now** for a manual pause or **Disable schedule** for weekly hours. If you cannot reach the planner, follow the [offline recovery steps](../parent-planner.md#if-the-server-or-router-goes-offline). Website filters have a separate **Disable filter** button.
- **Missing reply** — In My Lamp, **Retry** checks the same request. Wait for confirmation before asking again.
- **Paused app** — On a managed test device, **Stop sharing** requests local release. Once connected, clear the app selection and apply the change. Check that the app opens. If access stays blocked, contact the administrator. See [My Lamp](../my-lamp.md) for limits and recovery.

[Administrator guide](administrator.md) · [Troubleshooting](help.md)
