# Classroom setup and reference

## Start on one computer

Use this guide with the **main branch**. [Prepare Ubuntu](ubuntu-setup.md) first. Work in the extracted project folder under your regular Linux account. On other Linux systems, check that you have Python 3.10+, rootless Podman, podman-compose 1.6.0 and curl. Keep ports 8080 and 8081 free.

**Returning?** Use the original computer, project folder and account. Follow [Return or recover](first-run.md#return-or-recover) for a guided installation. For a manual classroom use the restart steps below. A missing password file can be normal for a blank classroom.

### Install the starter classroom

To see a lesson and a parent report, [start the guided setup](first-run.md#choose-a-classroom-path). Choose **2** and confirm **START** only on a fresh installation. Stay online for the downloads. Follow [Trust this classroom](first-run.md#trust-this-classroom) before you sign in.

The sample passwords are in `~/.local/share/flask-and-lamp/accounts.json` on the server. Keep this file private. It holds only the initial passwords.

| Username | First task |
| --- | --- |
| `learner` | Open **Family** and start **The Good Samaritan**. Select **I finished this activity**, then read the book. |
| `parent` | Open **Coach → Lessons** or **Coach → Quizzes** to see the Family class reports. |
| `admin` | Open **Facility** to manage classes and accounts, or **Device** to import more materials. |

Use these fictional accounts to [check a quiz result](first-run.md#see-a-first-result). Public practice pages save no classroom progress.

### Set up a blank classroom manually instead

Choose this route to use your own materials. It creates no sample accounts or lessons. Leave the starter installer alone, even if it offers a retry.

1. Use a fresh installation with no existing accounts, volumes, certificate or custom settings. Keep the computer private. The first person to finish setup becomes the administrator.
2. Connect to the internet for the images. Run one command at a time. Stop on any error or unexpected existing data.

   ```sh
   python3 classroom/preflight.py
   podman-compose -p flask-and-lamp -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180
   python3 classroom/certificate.py
   ```

3. Look for **Verified both HTTPS ports**. [Verify and trust the certificate](first-run.md#trust-this-classroom). On the same computer, open [the portal](https://localhost:8080/) and select **Open classroom**. If you see an existing sign-in page, stop and identify the installation.
4. Follow the [parent guide](../portal/guide.html). Choose **Group learning**, **Full device** and **Create a new learning facility**. Disable guest access and self-registration. Require learner passwords. Save your administrator login privately.
5. Try a fictional learner, create a class and import one resource. Check what the learner can see before inviting anyone else.

**Pause and return.** Sign out. To pause, run `podman-compose -p flask-and-lamp -f compose.yaml -f compose.https.yaml stop`. To resume, use the same command with `start` in place of `stop`. Wait for startup and run `python3 classroom/certificate.py` again. Verify the original certificate before signing in. Return directly to the portal with your own account.

## Family hub

Open the [Family hub](https://localhost:8080/family/) to prepare a draft rule for OpenWrt, AdGuard Home or Firefox. The browser builds a file without changing the router. Review it privately.

- [Private planner](parent-planner.md) manages device schedules and website rules. Try a fictional profile first. Applying a rule to a router is a separate step.
- [Android parent app](android.md) and [My Lamp](my-lamp.md) are optional. Set up each device separately.
- [Hardware pilot](family-appliance.md) explains the limits of router rules and lists book credits. Check [permissions](permissions.md) before distributing files.

## Other devices and families

For home devices, follow [Encrypted classroom on the home LAN](classroom-https.md) to protect sign-in and embedded activities on both ports. A dedicated browser profile can trust the classroom certificate without changing system trust.

The [HTTPS guide](classroom-https.md#switch-an-existing-classroom) explains how to set the private LAN address and verify both ports. The base file alone permits only a local HTTP preview with fictional data. Keep all services off public Wi-Fi and the public internet. Never forward these ports from your router.

The assigned-only setting controls classroom browsing. On the local network, someone with an exact resource link can still retrieve an activity or quiz file without signing in. Use the quiz for practice and keep confidential materials out of the library.

Start with one class per household and [class coaches](https://kolibri.readthedocs.io/en/latest/manage/user_roles.html) assigned only to their own class. All coaches of a shared class can see its learners’ progress. Administrators have broad access. Use separate installations for households that need independent data boundaries. Sign out before handing a device to someone else.

With sign-in required, learners may still browse the shared library. For assigned materials only, an administrator can choose the [assigned-only option in Device → Settings](https://kolibri.readthedocs.io/en/latest/manage/device.html). It applies to the entire server. Coaches must also turn on [lesson visibility](https://kolibri.readthedocs.io/en/latest/coach/lessons.html). Walk through the [parent guide](https://localhost:8080/guide.html) on the host to check both settings.

## Data and maintenance

Keep the original Linux user, engine, Compose files and project name. Follow the [backup and recovery guide](recovery.md) before changing versions. Preserve the classroom volume and the separate HTTPS signing keys together. A database copy alone leaves out resources. Never delete a volume to fix a startup problem.

**Already running Docker?** Stay with the original Docker setup until you have verified a [migration plan](recovery.md#move-from-docker-to-podman). Podman and Docker have separate storage. Switching commands can open an empty classroom.

The [official Kolibri container](https://github.com/learningequality/kolibri/tree/v0.19.5/docker) and [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) are pinned by digest. Caddy serves the home page and routes requests to Kolibri. Kolibri handles all accounts. Statistics pingback and Zeroconf discovery are disabled. This also disables Kolibri update notices, so check upstream releases manually. Online imports still contact external services.

[Platform comparison](research.md) · [Resume development](handoff.md) · [Team roles](../AGENTS.md)
