# From a blank computer to a first report

The starter lessons, assessments and PDFs are demonstrations only. Use fictional records. To skip the samples, [start with your own materials](own-materials.md).

## Try the offline demo

From the extracted project folder, double-click [start-here.html](start-here.html) inside **docs**. Open it in a browser. Try **A picnic for everyone** with twelve marks, counters or a pencil. Print or save the page as a PDF for a learner. The adult notes stay off the worksheet even when open. This path needs no terminal, internet or account and saves no progress.

## Decide where work belongs

After the picnic, follow **Record the lesson and review it** on the [offline start page](start-here.html#record). The observation stays in that tab until you save a file. Reopen a test copy before closing the original. A printed sheet stays on paper. The classroom holds submitted digital lessons. The [private planner](parent-planner.md) has its own sign-in and storage. None requires a cloud account, subscription, AI assistant or household device controls.

**Using an AI assistant?** [Copy the setup prompt](../README.md#optional-setup-with-an-ai-assistant) for a demo or blank classroom. [Check an existing installation](assisted-setup.md#if-the-check-finds-an-existing-classroom) before starting again. The menu below works without AI.

## Choose a classroom path

**First time?** Start on this computer only. For guided recovery use the Git checkout below or a [complete verified portable kit](portable-kit.md). An ordinary source ZIP cannot identify the software revision. Follow the [Ubuntu 24.04 x86-64 checklist](ubuntu-setup.md) to check memory and disk space and install the tools. It uses a regular Linux account, Python 3.10 or newer, rootless Podman, podman-compose 1.6.0 and curl. See the [equipment table](pilot-support.md) for the results so far.

**Coming back?** Use the same Linux account and project folder. For a guided demo classroom, choose **3**. For a [manual installation](setup-reference.md#set-up-a-blank-classroom-manually-instead), use its restart instructions instead. For another household device, first confirm a lesson works here, then follow the [home network guide](classroom-https.md).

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

Press Enter at a choice or confirmation to cancel. Run only one setup at a time. Use this guide with the default local project only. For a custom server, use the original setup instructions and owner account.

After confirmation, the guide starts the local classroom, checks that it responds and downloads the starter lessons and three books. Keep internet connected until it finishes. It creates three sample accounts and stores their initial passwords in `~/.local/share/flask-and-lamp/accounts.json` under the current Linux user. Use your file manager’s location bar to find that file in private. Never screen-share it. The guide prints no passwords.

## Trust this classroom

1. Keep the terminal open at **Verified both HTTPS ports**. Find the public file `~/.local/share/flask-and-lamp/classroom.crt` and the SHA-256 fingerprint. The fingerprint is a long set of letters and numbers that identifies this classroom's public certificate.
2. In Firefox, enter `about:profiles` in the address bar. [Create a profile](https://support.mozilla.org/en-US/kb/profile-manager-create-remove-switch-firefox-profiles) named **School**, then choose **Launch profile in new browser**. Keep your usual profile as the default. Use School only for this classroom. A trusted root can issue certificates for other sites too.
3. In School, open **Settings → Privacy & Security → Certificates → View Certificates → Authorities → Import**. Select only `classroom.crt`. If the folder is hidden, [make a visible copy of the public certificate](classroom-https.md#check-the-public-certificate).
4. View the certificate details **before** trusting it for websites. Compare every pair of SHA-256 characters with the terminal. If you cannot verify an exact match, cancel and [check the certificate](classroom-https.md#check-the-public-certificate). Accept website trust only after a match.
5. Open [the classroom](https://localhost:8080/) in School. Stop on any warning before entering a password. Check the address, clock, profile and [saved certificate](classroom-https.md#recovery).

For optional phone access, follow the separate pairing and certificate instructions for the [Android parent app](android.md#pair-one-parent-phone) and [My Lamp](my-lamp.md#set-up-a-home-build).

## See a first result

After trust is set up, open the classroom. Choose **Open classroom**. As `learner`, finish **The Good Samaritan**, try a book and submit the quiz. Sign out. As `parent`, check **Coach → Quizzes** for **Sample Learner** and sign out. Keep `admin` for managing the classroom. The login file does not track password changes. Test with fictional accounts and make a recovery copy before real use.

## Return or recover

Keep the original classroom volume, certificate volume and login file together throughout troubleshooting. The guide never resets accounts or removes a volume.

| What you see | Next safe step |
| --- | --- |
| Existing account file, occupied ports or existing storage | Use option 3 on the original computer, from the original folder and Linux account. If the owner or service is unclear, ask the original installer to identify it before proceeding. |
| You deliberately paused this HTTPS installation | From the same directory, use `podman-compose -f compose.yaml -f compose.https.yaml start` to restart those existing containers. Wait for startup, then use option 3. |
| Certificate missing, changed or unverified | Keep the saved certificate and existing trust settings. Have the original owner check both volumes and [certificate recovery](classroom-https.md#recovery). Never accept a replacement to clear a warning. |
| Option 3 identifies an existing local HTTP preview | Use the printed loopback address only on that computer with fictional accounts. For earlier HTTP installations keep using the original start and stop commands. [Switch to HTTPS](classroom-https.md) before sharing. |
| Classroom missing, stopped unexpectedly, or storage or addresses unclear | Leave it untouched. Ask the original owner to check `podman-compose ps`, the original configuration and `podman volume ls` privately. See [recovery](recovery.md). |
| The portal reports 502 or cannot find Kolibri | Keep both volumes. Ask a helper to check Podman DNS and the host’s available file watchers. If the system reports an inotify limit, save work and close unused applications before retrying with the original configuration. Keep HTTPS enabled. |
| Download interrupted before accounts existed | Check internet and free space. Use option 3. Only type `RETRY` when offered, and only if this is your interrupted starter. The guide checks for an empty classroom and absent login file again before installation. |
| Login file exists but setup is incomplete, or accounts and storage disagree | Stop. With a trusted helper, inspect an isolated [recovery copy](recovery.md) before making changes. Keep private logs and credentials off support tickets. |
| Setup stopped after accounts were created | Use option 3. If the classroom and login file are present, it directs you back to sign-in without reinstalling. |

### Check the saved result after a restart

Try this with fictional accounts on a spare computer. Save other work first. Automatic startup after a reboot is unverified.

1. Note the sample quiz score, sign out of both accounts and stop the default local HTTPS classroom from its project folder.

   ```sh
   podman-compose -f compose.yaml -f compose.https.yaml stop
   ```

2. Disconnect the internet, restart the computer and sign in with the same Linux account. Open Terminal in the same folder. Start the existing containers and wait for the classroom to become ready.

   ```sh
   podman-compose -f compose.yaml -f compose.https.yaml start
   python3 classroom/start.py
   ```

3. Choose **3**. Check both HTTPS ports and compare the fingerprint with the original. In the School profile, reopen the downloaded lesson as the learner. Sign out, then use the parent account to find the same score in **Coach → Quizzes**. Sign out again.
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

2. Save the initial logins from `~/.local/share/flask-and-lamp/accounts.json` privately. Keep administrator, coach and learner logins separate. Change passwords before real use. The file contains only the initial passwords.
3. On the same computer, follow [Trust this classroom](#trust-this-classroom), open [the portal](https://localhost:8080/) and choose **Open classroom**. Sign in as the sample learner. Open **The Good Samaritan**, try a book and submit the review quiz. Sign out.
4. Sign in as the parent. Open the quiz and find **Sample Learner**. Compare completion and the score with the attempt. Sign out. Try the downloaded lesson again with internet disconnected and the local server running. Public practice pages, including [the garden unit](../portal/garden.html), do not record progress.
5. Check the [parent guide](../portal/guide.html) before adding real accounts. Back up and test a restore before changing the network or upgrading.

If download stops before accounts are created, check the internet connection and free space. Check for an existing facility or account file first. Retry the starter only on a confirmed unconfigured classroom. If account creation was interrupted or the state is unclear, keep the volume and account file together, stop changes and inspect a recovery copy. Do not paste logs or credentials into issues.

To pause the trial use `podman-compose -f compose.yaml -f compose.https.yaml stop`. Use the same Compose files on every restart. Repeat `python3 classroom/certificate.py` to check both ports and the saved public root. Avoid volume deletion when troubleshooting.

## Optional household controls

1. Keep the classroom working independently. Confirm the exact [router and network prerequisites](family-appliance.md). Skip device controls on untested firmware. Keep the original router administration session and a separate recovery device available.
2. Start the [private planner](parent-planner.md). Begin with a fictional profile. Use read-only device suggestions if configured. Match the current address on a spare device and reserve it. Check **Check what the router can control** for IPv6, alternate DNS and mobile connections. It uses your answers and cannot inspect the network.
3. Review the restricted router key and its device address before installation. Try one reversible pause, verify local lessons and another device, then resume. Review website rules separately. A household draft still needs approval for each device.
4. Pair the [parent app](android.md) privately. If an invitation expired, discard it and generate another. On an address or certificate mismatch, verify the server and certificate with the owner. Never share invitations or dismiss trust failures.
5. Enroll [My Lamp](my-lamp.md) on the home LAN only. Start with sharing off. Before reassigning a device, revoke the learner credential, disconnect its controls and check the old address is released. Remove unused router keys and revoke unneeded parent access separately. Confirm other device rules still match their approvals.


## Pilot scorecard for a facilitator

Obtain the adult’s consent before a session. Use a disposable computer or isolated test installation, invented accounts and no household devices. Stop on a privacy issue or an unclear recovery step. Leave spaces blank for anything you did not observe. Avoid identifiers, screenshots, credentials and raw logs.

| Task | Active minutes | Waiting minutes | Where was help needed? | Completed independently? |
| --- | --- | --- | --- | --- |
| Open and print the paper lesson without internet | | | | |
| Start a fresh classroom and reach the first learner lesson | | | | |
| Finish the lesson, submit the quiz and find the parent report | | | | |
| Decline optional controls, sign out and stop safely | | | | |
| Restart offline and return to the lesson and saved result | | | | |

Record time from opening the folder to the first lesson and to the first report separately. Ask the adult what they would do after a failed download, whether they could return without help and which step they would change first. Keep usability observations separate from automated checks.
