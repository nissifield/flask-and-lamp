# Optional phones and family controls

[All guides](README.md) · Family Preview RC2

Start with paper or a browser. You can teach, record work and review it without a phone app or router controls. RC2 provides Android source code. An adult with technical experience must build and sign the apps for the household.

## Give a learner a day on a phone

Use **My Lamp** on the learner’s device. Keep the **Flask and Lamp** parent app on a trusted adult phone. The day checklist works without internet or pairing once you have the app and file.

1. In the private planner, open **Plan my week**. Under **Show**, choose one date. Under **Sheet for**, choose one learner.
2. Open **Prepare a day for My Lamp**. Select unfinished tasks. Read the titles, times and messages. Remove private details and references to other learners.
3. Choose **Save My Lamp day**. Transfer only `my-lamp-day.json` to the right phone, for example by USB. Anyone with the file can read it.
4. In My Lamp, tap **Today’s learning → Choose my day**. Open the file and check the date. Tick a task. Show the adult what you finished before leaving the screen.
5. Record progress separately in the planner. Ticks disappear when you leave or lock the phone. **Clear and close** clears the screen. Remove transferred files separately before sharing the phone.

If a task is missing, check the date, learner and unfinished tasks in the planner. Create a new file or print the sheet. See [Prepare a learning day](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/my-lamp.md#prepare-a-learning-day).

## Connect a phone only when needed

The phone connection service lets an adult open the planner over home Wi-Fi. It needs separate setup. Read the [parent app instructions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/android.md) and [child app instructions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/my-lamp.md#set-up-a-home-build) before pairing.

- Only one parent phone can be paired at a time. Sign out of the desktop planner before opening it on the phone. Keep the invitation private. Never give it to a learner.
- Screen-time sharing starts off. Discuss what to share together. Use **Screen time settings** in My Lamp to check or stop sharing. See [what the phone reports](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/my-lamp.md#share-screen-time).
- If a parent phone goes missing, [revoke its access on the server](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/android.md#access-and-recovery). **Forget this phone** only clears local access. Check the separate [child pairing](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/my-lamp.md#set-up-a-home-build) if a learner phone goes missing.

## Check an internet pause

An adult must first configure a supported OpenWrt router and the server timer. Use the [one-device instructions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#pause-and-resume-on-demand). Check the device name and address together. Never select the server, router or adult’s computer.

On a spare device with manual pauses only, choose **Pause 30 minutes**. Try a new connection and check the local classroom. Confirm another device still works. Choose **Resume now** and check again. Weekly schedules, website filters and app limits have separate rules.

Existing streams, mobile data, other networks, VPNs and IPv6 may still work. An ordinary Android phone cannot use the managed app suspension feature. Keep talking with learners about what to do if something unexpected appears.

[Administrator guide](administrator.md) · [Troubleshooting](help.md)
