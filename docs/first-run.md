# From a blank computer to a first report

The starter lessons, assessments and PDFs are demonstrations only. Use fictional records. To skip the samples, [start with your own materials](own-materials.md).

**Installed the Ubuntu app?** Follow the [published RC9.1.1 guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-install.md) or the [RC9.2 development guide](desktop-install.md). The app opens a temporary Firefox window. The setup commands and manual certificate steps below are for a separate installation from source.

## Try the offline demo

In the extracted source folder, open [docs/start-here.html](start-here.html) in a browser and choose **Try a lesson on paper**. Use twelve marks, counters or a pencil for **A picnic for everyone**. Your browser’s print command prints just the learner activity, even when the adult notes are open. You can also save a PDF. No account, internet or setup is needed.

## Decide where work belongs

| What you want to keep | Where to keep it |
| --- | --- |
| A paper attempt | Date the sheet, write an observation and file it privately. |
| An editable offline record | Follow [Record the lesson and review it](start-here.html#record). The organiser holds work in one tab. Choose **Protect or reopen a backup with pictures → Save encrypted backup**. Keep the passphrase separately and reopen the `.lamp` file in a second tab before closing the first. A PDF cannot reopen the record. |
| Goals, a week and feedback | [Open the private planner](parent-planner.md#open-a-private-session). It has its own sign-in, storage and backup. |
| A submitted digital quiz and coach report | Set up the classroom below. Practice pages and printed work never submit a quiz. |

These records stay separate. You can [compare a classroom result with paper work](parent-planner.md#compare-a-kolibri-result-with-paper-work) yourself. No cloud account, subscription, AI assistant or device controls are required.

**Setting up from source with an AI assistant?** [Copy the setup prompt](../README.md#optional-setup-with-an-ai-assistant) for a demo or blank classroom. [Check an existing installation](assisted-setup.md#if-the-check-finds-an-existing-classroom) before starting again. The menu below works without AI.

## Choose a classroom path

**Using the Ubuntu app?** Return to the [desktop instructions for your version](release-candidate.md).

**Setting up from source?** Start on one computer. Follow the [Ubuntu checklist](ubuntu-setup.md) to check memory and storage and install the tools. See the [equipment table](pilot-support.md) for what has been tested. For guided recovery use a Git checkout or a complete verified kit. A source ZIP lacks the revision history needed for that check.

- **Browser setup from source or a verified USB kit.** Follow [Open your first classroom](parent-setup.md). Choose **Try the demo** for the sample quiz or **Blank classroom** to add your own materials. The [portable ZIP](portable-kit.md) offers **Blank** only. Verify it before extraction.
- **Terminal setup.** Use the menu below for the demo classroom. Choose just one setup method.
- **Returning?** Use the original Linux account and project folder. [Reopen the wizard](parent-setup.md#come-back-tomorrow) or use menu option **3** for a guided demo or a configured blank classroom. For a [manual blank installation](setup-reference.md#set-up-a-blank-classroom-manually-instead), follow its restart instructions. Confirm the classroom works here before [adding another device](classroom-https.md).

Open Terminal in the Git checkout containing `classroom` and `docs`. Run this without `sudo`.

```sh
python3 classroom/start.py
```

| Choice | What happens |
| --- | --- |
| 1 · Paper | Find the offline lesson. No classroom checks or downloads. |
| 2 · New | Check the computer first. This starts an HTTPS classroom on this computer only. Only type `START` if this is a new classroom and there is room for the downloads and a backup. |
| 3 · Return | Check the running default classroom before opening it. An interrupted download may qualify for an explicit retry. |
| 4 · Devices | Find the optional setup guide. Device controls stay unchanged. |
| 5 · Check | Review local services, storage and separate backups. Follow [recovery](recovery.md) for items that need your attention. |

Press Enter at a choice or confirmation to cancel. Run only one setup at a time. This menu covers the default local project only. For a custom server, use the original setup instructions and owner account.

After you type `START` for option **2**, the guide starts the local classroom, checks that it responds and downloads the starter lessons and three books. Keep internet connected until it finishes. It creates three sample accounts and stores their initial passwords in `~/.local/share/flask-and-lamp/accounts.json` under the current Linux user. Use your file manager’s location bar to find that file in private. Never screen-share it. The guide prints no passwords.

## Trust this classroom

**Already trusted this classroom?** Use the original School profile. Compare the [saved public certificate](classroom-https.md#check-the-public-certificate) with the fingerprint shown in setup. If it matches and remains trusted, go to step 5. Stop if the certificate changed or the browser shows a warning.

1. Keep the setup window open. Use the certificate details in the wizard or the message **Verified both HTTPS ports** in Terminal. Find the public file `~/.local/share/flask-and-lamp/classroom.crt` and the SHA-256 fingerprint. The fingerprint is a long set of letters and numbers that identifies this classroom's public certificate.
2. In Firefox, enter `about:profiles` in the address bar. [Create a profile](https://support.mozilla.org/en-US/kb/profile-manager-create-remove-switch-firefox-profiles) named **School**, then choose **Launch profile in new browser**. Keep your usual profile as the default. Use School only for this classroom. A trusted root can issue certificates for other sites too.
3. In School, open **Settings → Privacy & Security → Certificates → View Certificates → Authorities → Import**. Select the `classroom.crt` file you just saved with **Save public certificate** in the wizard. Saving the file does not change browser trust. If you used Terminal, [find the original public certificate or make a visible copy](classroom-https.md#check-the-public-certificate).
4. View the certificate details **before** trusting it for websites. Compare every pair of SHA-256 characters with the fingerprint shown in setup. If you cannot verify an exact match, cancel and [check the certificate](classroom-https.md#check-the-public-certificate). Accept website trust only after a match.
5. In the wizard, tick the confirmation only after trusting the matching certificate in School. Choose **Open my classroom** if the wizard is in School. If you used Terminal or setup opened elsewhere, type `https://localhost:8080/` in School. Stop on any warning before entering a password. Check the address, clock, profile and [saved certificate](classroom-https.md#recovery).

For optional phone access, follow the separate pairing and certificate instructions for the [Android parent app](android.md#pair-one-parent-phone) and [My Lamp](my-lamp.md#set-up-a-home-build).

## See a first result

**Blank classroom?** [Finish the first administrator setup privately](assisted-setup.md#finish-privately). This path has no sample logins or quiz. Never run the starter installer on an existing classroom.

**Demo classroom**

1. In the School profile, choose **Open classroom** on the portal. Use the current password for each account. The private login file contains only the initial passwords.
2. Sign in as `learner`. In **Family**, finish **The Good Samaritan**, try a book and submit **Who is my neighbor? · Bible, reading and math**. Sign out.
3. Sign in as `parent`. In **Coach → Quizzes**, choose the same class and quiz. Find **Sample Learner** and check the score. Sign out. Reserve `admin` for classroom management.

Keep using fictional accounts. [Rehearse recovery](recovery.md) before relying on any saved result.

## Return or recover

For the Ubuntu app, follow [desktop troubleshooting](guides/help.md#i-cant-connect). For a source installation, keep the original classroom volume, certificate volume and login file together throughout troubleshooting. The guide never resets accounts or removes a volume.

**Account check paused?** Before suggesting a sign-in, the wizard checks for an active administrator. If `accounts.json` exists, it also checks that the original demo usernames `admin`, `parent` and `learner` are active in the same classroom. It does not read passwords or test sign-in.

Changed names or missing accounts can pause the check. Keep the records. Never rename accounts or reinstall to clear a warning. Ask the original owner to confirm the classroom and accounts. Only then use your current login in the original [trusted classroom](#trust-this-classroom).

| What you see | Next safe step |
| --- | --- |
| Existing account file, occupied ports or existing storage | Use option 3 on the original computer, from the original folder and Linux account. If the owner or service is unclear, ask the original installer to identify it before proceeding. |
| You deliberately paused this HTTPS installation | Have the owner confirm both original services are stopped and the original folder and settings match. The USB kit report can show these steps after checking both services. In the original folder and Linux account, run `timeout 180s podman-compose -f compose.yaml -f compose.https.yaml start --wait`. Allow up to three minutes. If it succeeds, choose **Check again**, reopen the launcher or use menu option **3**. If it fails, stop and keep the original files. |
| **Finish setting up** or **Parent action needed** | There are no accounts. [Continue with a blank classroom](parent-setup.md#come-back-tomorrow) only if that was your choice. If you expected a demo, stop and ask the original owner. |
| **Welcome back** or **Configured classroom found** | If you set up a blank classroom yourself, use the account you created in the browser. Keep the original certificate and School profile. If you expected demo logins, stop and check the original login file with the owner. |
| Certificate missing, changed or unverified | Keep the saved certificate and existing trust settings. Have the original owner check both volumes and [certificate recovery](classroom-https.md#recovery). Never accept a replacement to clear a warning. |
| Saved classroom identity cannot be verified | Stop. Keep the original classroom, login file and backups. Ask the owner to [check the recovery copies](recovery.md#check-the-three-copies-before-restoring). Do not create a new identity or reinstall over the old classroom. |
| Option 3 identifies an existing local HTTP preview | Use the printed loopback address only on that computer with fictional accounts. For earlier HTTP installations keep using the original start and stop commands. [Switch to HTTPS](classroom-https.md) before sharing. |
| Classroom missing, stopped unexpectedly, or storage or addresses unclear | Leave it untouched. Ask the original owner to check `podman-compose ps`, the original configuration and `podman volume ls` privately. See [recovery](recovery.md). |
| The portal reports 502 or cannot find Kolibri | Keep both volumes. Ask a helper to check Podman DNS and the host’s available file watchers. If the system reports an inotify limit, save work and close unused applications before retrying with the original configuration. Keep HTTPS enabled. |
| Download interrupted before accounts existed | Check internet and free space. Use option 3. Only type `RETRY` when offered, and only if this is your interrupted starter. The guide checks for an empty classroom and absent login file again before installation. |
| Login file exists but setup is incomplete, or accounts and storage disagree | Stop. With a trusted helper, inspect an isolated [recovery copy](recovery.md) before making changes. Keep private logs and credentials off support tickets. |
| Setup stopped after accounts were created | Use option 3. Return to sign-in only after the classroom, accounts and certificate checks pass. |

### Check the saved result after a restart

Try this with a demo classroom and fictional accounts on a spare computer. Save other work first. Plan to start the classroom yourself. We checked [manual restart on a virtual Ubuntu computer](handoff.md#ubuntu-restart-and-recovery-rehearsal). Automatic startup is unverified.

1. Note the sample quiz score, sign out of both accounts and stop the default local HTTPS classroom from its project folder.

   ```sh
   podman-compose -f compose.yaml -f compose.https.yaml stop
   ```

2. Disconnect the internet, restart the computer and sign in with the same Linux account. Stay signed in to Linux while using the classroom. Open Terminal in the original folder. The command waits up to three minutes for both services before opening the menu.

   ```sh
   timeout 180s podman-compose -f compose.yaml -f compose.https.yaml start --wait &&
   python3 -B classroom/start.py
   ```

   Keep `timeout 180s` at the start. On Ubuntu, this stops the menu from opening if the wait expires. The built-in time limit in podman-compose 1.6.0 can report success while the services are still starting.

3. If startup fails or times out, stop. Keep the original volumes and certificate and [check the installation](#return-or-recover). Once the menu opens, choose **3**. Check both HTTPS ports and compare the fingerprint with the original. In the School profile, reopen the downloaded lesson as the learner. Sign out, then use the parent account to find the same score in **Coach → Quizzes**. Sign out again.
4. If the classroom, certificate or score is missing, stop and use the table above. Keep the original volumes. Do not run a new installation.

## Manual checks for a helper

Start on one Linux computer using a regular account, Python 3.10 or later, rootless Podman and podman-compose 1.6.0. See [Ubuntu setup](ubuntu-setup.md) for the prerequisites. Keep the classroom on this computer until accounts work. Run commands from the project directory.

```sh
python3 classroom/preflight.py
```

This checks the default project only. Review the architecture, installed memory, available storage, both ports and any existing volume or account file. Allow space for selected materials, downloads and a separate recovery copy. A larger library needs its own capacity check. The x86-64 rehearsal does not establish Raspberry Pi performance.

Pass your own capacity targets with `--memory-mib` and `--storage-gib`. See the [trial budget](ubuntu-setup.md#check-the-space-and-start) for an example.

**Existing installation or custom configuration** — find the original project name, volume, Compose files and owner account. Use the existing logins. Never run a second starter or remove a volume to clear an error. For lost storage, use [recovery](recovery.md). A missing account file does not mean the classroom is empty.

## Manual installation instead of the guide

Use these steps only if you have confirmed this is an empty installation and have not run the guided setup.

1. Connect to the internet to fetch the pinned images and three books. Run the following commands one at a time. Stop on any error.

   ```sh
   podman-compose -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180
   python3 classroom/certificate.py
   COMPOSE_FILE=compose.yaml:compose.https.yaml python3 classroom/install.py
   ```

2. Save the initial logins from `~/.local/share/flask-and-lamp/accounts.json` privately. Keep administrator, coach and learner logins separate. Keep this trial to fictional data. The file contains only the initial passwords.
3. On the same computer, follow [Trust this classroom](#trust-this-classroom) and [See a first result](#see-a-first-result).
4. Try the downloaded lesson again with internet disconnected and the local server running. Public practice pages, including [the garden unit](../portal/garden.html), do not record progress.
5. Check the [parent guide](../portal/guide.html) before trying more fictional accounts. Back up and test a restore before changing the network or upgrading.

If download stops before accounts are created, check the internet connection and free space. Check for an existing facility or account file first. Retry the starter only on a confirmed unconfigured classroom. If account creation was interrupted or the state is unclear, keep the volume and account file together, stop changes and inspect a recovery copy. Do not paste logs or credentials into issues.

To pause the trial use `podman-compose -f compose.yaml -f compose.https.yaml stop`. Use the same Compose files on every restart. Repeat `python3 classroom/certificate.py` to check both ports and the saved public root. Avoid volume deletion when troubleshooting.

## Optional household controls

1. Keep the classroom working independently. Confirm the exact [router and network prerequisites](family-appliance.md). Skip device controls on untested firmware. Keep the original router administration session and a separate recovery device available.
2. Start the [private planner](parent-planner.md). Begin with a fictional profile. Use read-only device suggestions if configured. Match the current address on a spare device and reserve it. Check **Check what the router can control** for IPv6, alternate DNS and mobile connections. It uses your answers and cannot inspect the network.
3. Review the restricted router key and its device address before installation. Try one reversible pause, verify local lessons and another device, then resume. Review website rules separately. A household draft still needs approval for each device.
4. Pair the [parent app](android.md) privately. If an invitation expired, discard it and generate another. On an address or certificate mismatch, verify the server and certificate with the owner. Never share invitations or dismiss trust failures.
5. Enroll [My Lamp](my-lamp.md) on the home LAN only. Start with sharing off. Before reassigning a device, revoke the learner credential, disconnect its controls and check the old address is released. Remove unused router keys and revoke unneeded parent access separately. Confirm other device rules still match their approvals.


## Pilot scorecard for a facilitator

Before inviting anyone, follow the [candidate review](pilot-review.md) and obtain approval. Obtain the adult’s consent before a session. Use a disposable computer or isolated test installation, invented accounts and no household devices. Stop on a privacy issue or an unclear recovery step. Leave spaces blank for anything you did not observe. Avoid identifiers, screenshots, credentials and raw logs.

| Task | Active minutes | Waiting minutes | Where was help needed? | Completed independently? |
| --- | --- | --- | --- | --- |
| Open and print the paper lesson without internet | | | | |
| Start a fresh classroom and reach the first learner lesson | | | | |
| Finish the lesson, submit the quiz and find the parent report | | | | |
| Decline optional controls, sign out and stop safely | | | | |
| Restart offline and return to the lesson and saved result | | | | |

Record time from opening the folder to the first lesson and to the first report separately. Ask the adult what they would do after a failed download, whether they could return without help and which step they would change first. Keep usability observations separate from automated checks.
