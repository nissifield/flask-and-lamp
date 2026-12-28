# From a blank computer to a first report

## Decide whether this is a new classroom

Start on one Linux computer using a regular account, Python 3.10 or later, rootless Podman and podman-compose 1.6.0. See [installation](../README.md) for the prerequisites. Keep the classroom on this computer until accounts work. Run commands from the project directory.

```sh
python3 classroom/preflight.py
```

This checks the default project only. Review the architecture, installed memory, available storage, both ports and any existing volume or account file. Allow space for selected materials, downloads and a separate recovery copy. There is no validated minimum for the full curriculum. The x86-64 rehearsal does not establish Raspberry Pi performance.

If you have a capacity plan, pass your own minimums with `--memory-mib` and `--storage-gib`. For example, `python3 classroom/preflight.py --memory-mib 2048 --storage-gib 20` checks for 2 GiB of installed memory and 20 GiB free on the volume filesystem. These example targets are illustrative. Include room for your own imports, updates and recovery workflow.

**Existing installation or custom configuration** — find the original project name, volume, Compose files and owner account. Use the existing logins. Never run a second starter or remove a volume to clear an error. For lost storage, use [recovery](recovery.md). A missing account file does not mean the classroom is empty.

## New installation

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
