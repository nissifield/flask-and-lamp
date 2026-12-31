# What families can try and what still needs testing

For a first lesson, use the [offline activity](start-here.html). For saved progress on one computer, use the [published RC9.1.1 installer](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-install.md). For a manual setup, follow [first run](first-run.md). The classroom works independently of the phone apps and router controls. Keep a paper copy ready if a device is unavailable.

[Match your download to its guide](release-candidate.md). The [RC4 review](https://github.com/nissifield/flask-and-lamp/pull/206) and [support checks](https://github.com/nissifield/flask-and-lamp/issues/66) cover the versions named below. See [RC5 Office results](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc5) and [RC6 setup checks](https://github.com/nissifield/flask-and-lamp/issues/226) separately.

## Will my computer work?

- **For paper and offline tools**, download the complete folder before disconnecting. Open the HTML files in a current browser. Use a PDF reader for printouts. Keep a separate copy of saved work.
- **For the installed app**, use a fresh Ubuntu Desktop 24.04 LTS x86-64 test computer with Firefox, 4 GiB of memory and 20 GiB free for a small trial. Allow extra space for backups. Stay online through first setup. The example can then run offline.
- **For a manual classroom trial**, start with [Ubuntu Desktop 24.04 LTS on x86-64](ubuntu-setup.md), a regular account, Python 3.10 or newer, rootless Podman, podman-compose 1.6.0 and current Firefox. Budget 4 GiB of memory and 20 GiB free after setup, plus room for extra books, updates and a backup on a different drive. These are planning figures. We have not established a minimum.
- **For another device on a manual setup**, use the same trusted home network and [set up HTTPS](classroom-https.md). Check both ports, 8080 and 8081. The host must stay on. A local classroom can serve installed lessons without internet. Getting software, downloading new content and following external links may need internet.

## Where the evidence applies

### RC9 desktop trials

[RC9.1.1 desktop recovery](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-recovery.md) requires the same release. [RC9.2](desktop-install.md) is a private development build with checks for earlier backups. Read the [desktop review and limitations](handoff.md#review-this-development-copy) before testing. The following sections record earlier work.

### RC6 setup and recovery

Use [the RC6 test record](https://github.com/nissifield/flask-and-lamp/issues/226) to match a result to a build. The [live setup test](../tests/wizard_live.py) needs an empty, disconnected KVM or QEMU guest. It interrupts setup and changes fictional accounts. **Never run it on a family computer.**

During [recovery testing](https://github.com/nissifield/flask-and-lamp/issues/107), a copied browser trust database failed on a fresh Ubuntu guest. Importing the verified public certificate in a new test profile worked. The learner reopened a completed lesson and book, and the coach saw the original 50% score. This was an automated test with [RC5](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc5), with the source classroom removed. Independent families and physical replacement hardware still need separate checks.

### Private RC4 review · 30 December 2026

The team tested [2db4eda](https://github.com/nissifield/flask-and-lamp/tree/2db4edaa1e45a143690896bff8b4a725ed66f7d6) with fictional accounts. The [Android build and Ubuntu x86-64 and ARM64 checks](https://github.com/nissifield/flask-and-lamp/actions/runs/52660779388) passed. The ARM64 kit and a physical Raspberry Pi still need testing.

For the classroom trial, Ubuntu Server 24.04.5 LTS virtual machines shared one Fedora 45 laptop. Each had three x86-64 virtual CPUs and 5 GiB memory. Rootless Podman 4.9.3 and podman-compose 1.6.0 were already installed. The laptop browser used local port forwarding and a temporary trust profile. An independent parent still needs to try Ubuntu Desktop, certificate setup and a physical USB drive.

| Family task | What the team checked | What to do or check next |
| --- | --- | --- |
| Start offline | The [private kit](https://github.com/nissifield/flask-and-lamp/issues/173) set up a blank classroom without internet or cached images. The ZIP was 240.1 MiB and extracted to 244.7 MiB. | [Prepare the tools first](portable-kit.md#before-you-start). Allow extra space for imported images, lessons and backups. |
| Return after a restart | After an [offline reboot](https://github.com/nissifield/flask-and-lamp/issues/111) the team restarted the demo manually. The lesson, book and 50% quiz result were still available. | [Start the existing classroom](first-run.md#check-the-saved-result-after-a-restart). Automatic startup is unverified. If the certificate differs, [stop and check](first-run.md#return-or-recover). |
| Recover work | With the first virtual machine off, an [offline replacement](https://github.com/nissifield/flask-and-lamp/issues/107) rejected an old plan. A matching restore recovered both learners, two attempts, the original certificate and quiz score. | [Compare the records](recovery-check.md) on separate hardware. Keep photos, drafts and paper separately. |
| Use the browser or a screen reader | The extracted review copy passed 15 test suites in each of Chromium, Firefox and WebKit. On Fedora, Firefox 162.0.2 and Orca 51.2 announced [successful and failed evidence imports](https://github.com/nissifield/flask-and-lamp/issues/219) with automatic page reading off. | A person still needs to [listen and check reading order](family-trial.md#observer-checks). |
| Use a phone | On a physical Pixel 6 Pro with Android 17 and WebView 159, scripted tests in temporary apps covered rotation, paperwork, record selection and Android Files. | [Independent checks](https://github.com/nissifield/flask-and-lamp/issues/131) remain for TalkBack, browser downloads and the on-screen keyboard. |
| Print a review | The team checked 336 pages in 51 PDFs. A printer driver rendered five A4 or Letter pages, including a selected review. No paper was printed. | Check [real printouts](weekly-pilot.md), both sides, page order and private details before sharing. |

### Earlier development checks

The [development build b030c6f](https://github.com/nissifield/flask-and-lamp/tree/b030c6f353ca0051cef5ab580a686de441a60fd1) passed the [Ubuntu x86-64 and ARM64 jobs](https://github.com/nissifield/flask-and-lamp/actions/runs/52622415322) on 30 December 2026. These jobs do not establish performance on a physical Raspberry Pi.

The test laptop was a Dell XPS 13 9310 running Fedora 45, x86-64, Python 3.15.3, Podman 6.2.1 and podman-compose 1.6.0. The [preflight check](../classroom/preflight.py) reported eight logical processors, 15.3 GiB memory and 353 GiB free. It passed the trial budget and flagged both limits when asked for 32 GiB memory and 500 GiB free. This checks the warnings only. A low-memory computer still needs a real trial.

| Family task | What passed | What to check or do next |
| --- | --- | --- |
| Start the classroom | On the laptop, the private 240 MiB kit supplied both images to an empty Podman store. The extracted folder used 244.6 MiB before image import. The classroom restarted with the same certificate. | Allow extra space for imported images and records. A clean computer and a physical USB transfer still need testing. [First run](first-run.md) |
| Recover work | From that extracted kit, a separate project reopened the plan, the original certificate and a 50% quiz result. An older planner copy stopped the restore before staging. | The test used one laptop. [Rehearse on separate hardware](recovery.md) and open original photos and offline files too. |
| See a saved score on a phone | On a Pixel 6 Pro with Android 17 and WebView 159, the learner saw 50% before and after a classroom restart. Closing and reopening returned to sign-in. The adult saw the same result on the laptop. | This used USB forwarding and a temporary app with the test certificate. Check home Wi-Fi and the signed builds separately. [Test details](handoff.md#earlier-combined-build-review) |
| Select one learner’s work | At [384e5b9](https://github.com/nissifield/flask-and-lamp/commit/384e5b9cc01d891ca8d31ad304c7815a201d7c2c) the Pixel planner retained a draft through rotation. The preview excluded feedback until chosen. Changing learners removed the choice. | The planner used fictional replies. Review the [selected copy](parent-planner.md) before sharing. Check the learner and remove private notes. |
| Reopen a family draft | In a test WebView the Pixel recovered an encrypted copy in memory and omitted private notes in the preview. At b030c6f three updated tools passed passphrase error and focus checks at 200% text in both orientations. | Try an actual saved file on a second device. Keep the original and passphrase separately. [Recover a draft](educator-demo.md) |
| Read and print | The Pixel rendered 336 pages in 51 PDFs. Desktop checks covered 13 edition pairs and found at least 14 points of clearance. | Check physical A4 and Letter sheets, duplex order and readability. Turn off browser headers and footers. [Paper workflow](weekly-pilot.md) |
| Use My Lamp | The [Android Files rehearsal](my-lamp.md#try-android-files-with-a-fictional-day) opened a temporary day file on the Pixel. The app and sample folder were removed. | An adult still needs to locate and delete a file independently. Check TalkBack, battery limits and [signed upgrades](android-upgrade.md) separately. |

### Returning after a restart

In a [separate Ubuntu Server rehearsal](handoff.md#ubuntu-restart-and-recovery-rehearsal) at `b708196`, we restarted the test computer without internet and started the classroom by hand. The completed lesson, book and score were still there. A second virtual computer recovered the same work with the first one off. Both ran on one laptop.

Follow the [manual restart steps](first-run.md#check-the-saved-result-after-a-restart). Keep your [offline files](recovery-check.md) separately. We still need an independent trial on Ubuntu Desktop with physical storage and a different computer.

### Optional controls and remote access

| Family task | Evidence and limits | If something goes wrong |
| --- | --- | --- |
| Pause or filter one device | **Physical.** A [short OpenWrt trial](https://github.com/nissifield/flask-and-lamp/blob/a703989ea0376216cbf3a87ee7784d159c634c20/docs/handoff.md#021-pilot--27-december-2026) used one spare phone and an unaffected laptop. **Isolated.** [Two clients](../tests/multi_router.py) with simulated router interface discovery. **Untested.** Concurrent physical sibling and guest use through a reboot. | [Resume or disconnect](parent-planner.md#pause-and-resume-on-demand), then [check ordinary DNS](parent-planner.md#failure-and-recovery) and the local classroom separately. |
| Keep learning away from home | **Isolated.** [Gateway tests](../tests/phone_lifecycle.py) covered interruption and reconnection. **Untested.** A complete home-to-independent-network transition on the candidate phones. **Unsupported.** Enrolling a new learner remotely. | Return to trusted Wi-Fi. Reopen the lesson and sign in again. [Review connection choices](android.md#enable-both-connections). |

**Limits on internet controls.** A home pause targets new IPv4 connections through the selected router. Existing streams, IPv6, another network, mobile data or a VPN can still work. DNS filtering covers queries reaching the selected resolver. Encrypted or alternate DNS may give different results. A working remote classroom does not extend home router enforcement. See [the coverage checks](parent-planner.md#first-test-on-one-spare-device).

## Repeat the check on spare equipment

Use this sequence only for an authorised, isolated rehearsal. Use fictional accounts, a spare phone, an isolated router with a saved configuration, a separate recovery computer, and independent sibling and guest clients. Keep the household network out of the test. Skip any unavailable equipment and mark that row **untested**. Stop if the wrong device changes, information leaks or you lose the recovery path.

1. **Establish a baseline.** Record the candidate ID, host type, OS, router model and firmware privately. Check all clients can open the local lesson and reach a permitted test site. Repeat the classroom steps on a physical Raspberry Pi with a separate test volume. Record storage, startup time and any errors. Leave unsupported firmware unchanged.
2. **Separate the roles.** On the [disposable classroom](first-run.md), sign in as the learner, complete a lesson and submit the quiz. Record the fictional score and sign out. As parent, find that same attempt and sign out. Confirm Back does not reopen either account. Try keyboard only, 200% zoom, screen reader and TalkBack. Check focus, error messages, spoken status and the printed learner copy.
3. **Check the phones.** Use the [attended parent flow](android.md#attended-pixel-6-pro-check) and a separate [learner enrollment](my-lamp.md#set-up-a-home-build) on the test LAN. Start with sharing off. Deny optional usage and notification permissions. Confirm the lesson still opens, no totals appear and the parent can check requests directly. With permission, test alerts again under battery restrictions. Record late or missing alerts.
4. **Pause one learner.** Follow the [spare-device steps](parent-planner.md#test-one-device-on-openwrt). Compare fresh IPv4 connections, local lessons and a test DNS lookup on learner, sibling and guest before, during and after. Check manual resume and natural expiry separately. Try [one time request](my-lamp.md#ask-for-more-time), decline it, then approve a new one. Verify only the intended device changes and filtering remains separate.
5. **Interrupt and recover.** Test [renewal loss](parent-planner.md#if-the-server-or-router-goes-offline), restart the test phone and host, and recheck normal access and saved choices. Record IPv6, alternate and encrypted DNS separately. If an independent network is authorised, switch away and back. Check reconnection, sign-out and duplicate requests. A simulated route change counts only as a simulation.
6. **Prove recovery.** Sign everyone out and follow [backup and restore](recovery.md) into a fresh isolated volume. Reopen the lesson offline. Verify the recorded quiz score as parent and sign out. A working homepage alone cannot establish restored progress.
7. **Remove the trial.** Release app limits first. Disable and disconnect both router controls, remove only matching test keys, revoke test pairings and stop test workers. Recheck all clients against the baseline. Remove temporary permissions, apps, certificates, profiles, exports, test volumes and test backups under the agreed retention plan. Record unresolved cleanup privately and keep the trial closed until checked.

Use one row for each device and step. Keep identifiers, credentials, addresses, screenshots and logs out of shared copies.

| Candidate and date | Device class and step | Physical, isolated or simulated | Expected and observed | Pass, fail or untested | Recovery and cleanup confirmed |
| --- | --- | --- | --- | --- | --- |
| | | | | | |
