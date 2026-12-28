# From a blank computer to a first report

## Teach now, even offline

From the extracted project folder, double-click [start-here.html](start-here.html) inside **docs**. Open it in a browser. Try **A picnic for everyone** with twelve marks, counters or a pencil. Print or save the page as a PDF for a learner. The adult notes stay off the worksheet even when open. This path needs no terminal, internet or account and saves no progress.

## Choose a classroom path

For progress reports, use a regular Linux account with Python 3.10 or later, rootless Podman, podman-compose 1.6.0, a shell and curl. See [installation](../README.md) or ask someone you trust to prepare those tools. From the extracted folder containing `classroom` and `docs`, open a terminal and run one command.

```sh
python3 classroom/start.py
```

| Choice | What happens |
| --- | --- |
| 1 · Paper | Find the offline lesson. No classroom checks or downloads. |
| 2 · New | Check the computer first. Read the results. Only type `START` if this is a new classroom and there is room for the downloads and a backup. |
| 3 · Return | Check the running default classroom before opening it. An interrupted download may qualify for an explicit retry. |
| 4 · Devices | Find the optional setup guide. Device controls stay unchanged. |

Press Enter at a choice or confirmation to cancel. Run only one setup at a time. Use this guide with the default local project only. For a custom server, use the original setup instructions and owner account.

After confirmation, the guide starts the local classroom, checks that it responds and downloads the starter lessons and three books. Keep internet connected until it finishes. It creates three sample accounts and stores their initial passwords in `~/.local/share/flask-and-lamp/accounts.json` under the current Linux user. Use your file manager’s location bar to find that file in private. Never screen-share it. The guide prints no passwords.

Open [the classroom](http://127.0.0.1:8080/) on that computer after the checks pass. Choose **Open classroom**. As `learner`, finish **The Good Samaritan**, try a book and submit the quiz. Sign out. As `parent`, check **Coach → Quizzes** for **Sample Learner** and sign out. Keep `admin` for managing the classroom. The login file does not track password changes. Test with fictional accounts and make a recovery copy before real use.

## Return or recover

Keep the original volume and login file. Never delete either to get past a check. The guide never resets accounts or removes a volume.

| What you see | Next safe step |
| --- | --- |
| Existing account file, occupied ports or existing storage | Use option 3 on the original computer, from the original folder and Linux account. If the owner or service is unclear, ask the original installer to identify it before proceeding. |
| You deliberately paused this default installation with `podman-compose stop` | From the same directory, use `podman-compose start` to restart those existing containers. Wait for startup, then use option 3. |
| Classroom missing, stopped unexpectedly, or storage or addresses unclear | Leave it untouched. Ask the original owner to check `podman-compose ps`, the original configuration and `podman volume ls` privately. See [recovery](recovery.md). |
| Download interrupted before accounts existed | Check internet and free space. Use option 3. Only type `RETRY` when offered, and only if this is your interrupted starter. The guide checks for an empty classroom and absent login file again before installation. |
| Login file exists but setup is incomplete, or accounts and storage disagree | Stop. With a trusted helper, inspect an isolated [recovery copy](recovery.md) before making changes. Keep private logs and credentials off support tickets. |
| Setup stopped after accounts were created | Use option 3. If the classroom and login file are present, it directs you back to sign-in without reinstalling. |

To rehearse an offline return, finish the first lesson online, sign out of both accounts and run `podman-compose stop`. Disconnect internet, start the existing containers as above and use option 3. Reopen the downloaded lesson and check the recorded result. Keep the classroom running while you use it.

## Manual checks for a helper

Start on one Linux computer using a regular account, Python 3.10 or later, rootless Podman and podman-compose 1.6.0. See [installation](../README.md) for the prerequisites. Keep the classroom on this computer until accounts work. Run commands from the project directory.

```sh
python3 classroom/preflight.py
```

This checks the default project only. Review the architecture, installed memory, available storage, both ports and any existing volume or account file. Allow space for selected materials, downloads and a separate recovery copy. There is no validated minimum for the full curriculum. The x86-64 rehearsal does not establish Raspberry Pi performance.

If you have a capacity plan, pass your own minimums with `--memory-mib` and `--storage-gib`. For example, `python3 classroom/preflight.py --memory-mib 2048 --storage-gib 20` checks for 2 GiB of installed memory and 20 GiB free on the volume filesystem. These example targets are illustrative. Include room for your own imports, updates and recovery workflow.

**Existing installation or custom configuration** — find the original project name, volume, Compose files and owner account. Use the existing logins. Never run a second starter or remove a volume to clear an error. For lost storage, use [recovery](recovery.md). A missing account file does not mean the classroom is empty.

## Manual installation instead of the guide

Use these steps only if you have confirmed this is an empty installation and have not run the guided setup.

1. Connect to the internet to fetch the pinned images and three books. Run the following commands one at a time. Stop on any error.

   ```sh
   podman-compose up -d --wait --wait-timeout 180
   sh tests/smoke.sh
   python3 classroom/install.py
   ```

2. Save the initial logins from `~/.local/share/flask-and-lamp/accounts.json` privately. Keep administrator, coach and learner logins separate. Change passwords before real use. The file contains only the initial passwords.
3. On the same computer, open [the portal](http://127.0.0.1:8080/) and choose **Open classroom**. Sign in as the sample learner. Open **The Good Samaritan**, try a book and submit the review quiz. Sign out.
4. Sign in as the parent. Open the quiz and find **Sample Learner**. Compare completion and the score with the attempt. Sign out. Try the downloaded lesson again with internet disconnected and the local server running. Public practice pages, including [the garden unit](../portal/garden.html), do not record progress.
5. Check the [parent guide](../portal/guide.html) before adding real accounts. Back up and test a restore before changing the network or upgrading.

If download stops before accounts are created, check the internet connection and free space. Check for an existing facility or account file first. Retry the starter only on a confirmed unconfigured classroom. If account creation was interrupted or the state is unclear, keep the volume and account file together, stop changes and inspect a recovery copy. Do not paste logs or credentials into issues.

To pause the trial use `podman-compose stop`. To remove just the default containers and network use `podman-compose down`. Both preserve the classroom volume. Restart with the original Compose command, then repeat the smoke test. Avoid volume deletion when troubleshooting.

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
