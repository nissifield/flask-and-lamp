# Resume here · two-household classroom rehearsal

## Family hub and hardware pilot

See [the pilot guide](family-appliance.md) for the device boundaries, kit design, credits and release checks. The hub serves public static files. It holds no router credentials or device inventory. Keep real device identifiers out of screenshots, logs and Git.

- Validated Caddy and restarted only the portal. Both loopback and LAN smoke checks passed. Signed in and out of the three starter roles. The hub links opened the coach dashboard, classes and device settings with the appropriate roles.
- Run `python tests/family.py` with Playwright 1.66.1 and Chromium installed against the local stack. Set `PORTAL_IP` to exercise a LAN address. The checks cover keyboard focus, five widths from 320 to 1440 px, all downloads, invalid inputs, reset and no network requests during edits. Both addresses passed locally.
- An isolated Firefox installation accepted the generated classroom-only policy. Classroom sign-in and the resource port were reachable, while a different host returned `NS_ERROR_BLOCKED_BY_POLICY`. AdGuard Home 1.0.3 in a disposable container matched the sample subdomain for the selected IPv4 client and left the second client unaffected in its rule checker.
- OpenWrt 25.12.7 x86-64 in an isolated container parsed the disabled download with UCI. Enabling it inside the disposable configuration produced the expected firewall4 output for two sample addresses, weekday hours and rejection toward WAN. The container lacked ubus and netlink access. No kernel rules were applied, and no household router, DNS or browser settings changed.
- Physical OpenWrt and Pi hardware, actual traffic enforcement and mixed client devices remain untested. Inspect the ARM64 and x86-64 Podman jobs on each release. Keep active control and owner pairing out of the HTTP preview.

## Podman deployment

Use rootless Podman with `podman-compose` 1.6.0. The services need separate network namespaces because they both listen on ports 8080 and 8081. The site files are mounted read-only with shared SELinux labels. Use the explicit Compose provider so Docker Compose cannot take precedence on hosts with both installed.

The [Podman rehearsal](https://github.com/nissifield/flask-and-lamp/actions/runs/50985848944) started the services, checked the routes, installed the Python starter and restored a full Podman volume into a new project. Sign-in returned after restore, with three accounts, seven resources, four lessons and a six-question quiz. The Docker fallback also passed a fresh installation and smoke checks in a disposable project. The earlier browser results below used Docker. The live server was not migrated. A Docker-to-Podman transfer, a physical Fedora client and automatic startup after a reboot still need separate verification.

## Prototype walkthrough · 22 December 2026

The [16-screen tour](../portal/preview/index.html) uses a fresh test install with fictional accounts. Its screenshots are public, so keep live classroom screens and credentials out of this directory. Open the tour through the portal at `/preview/`. The actual classroom uses `/redirectuser/`.

| Check | Observed result |
| --- | --- |
| Fresh installation | Created three roles, two channels, four lessons and one quiz. The installer refused a second run. |
| Learner | Opened each self-check and completed the three HTML activities and three 18-page books. All four lessons showed Completed. Five correct answers out of six gave 83%. |
| Coach | Saw the same 83% and four completions. Hiding the Bible lesson removed it from the learner’s class. Restoring visibility brought it back. |
| Administrator | Viewed channels, settings, users and classes. Created a second test class. The original coach still saw only Family. |
| Sign-out and small screens | Back after learner sign-out returned to sign-in. At 375 px, the signed-in math activity fit, expanded and allowed sign-out through keyboard navigation. Public pages passed keyboard, touch or mouse and overflow checks at 320, 375, 768, 1024 and 1440 px. |
| Recovery | Stopped the disposable server, archived its volume and restored it into an empty project with no external route for Kolibri. A new browser session reopened the science book and Bible lesson. Both the restored copy and restarted original retained all four completions and the same quiz score. Removed both trial projects and volumes. |
| Deployment | A separate Docker bridge client reached both LAN ports. The initial live backup passed archive integrity checks, SQLite integrity and foreign key checks on 16 databases and 10 file checksum checks. The live classroom was not restored over or used for test submissions. |

The PDF viewer sometimes logged a null `classList` error while constructing the accessibility tree. The pages still rendered. Fast scrolling left the first book at 13 of 18 pages. Revisiting the missing pages and allowing progress to save corrected it. No screen reader, physical Fedora client, cross-host restore or full machine reboot was tested.

Guest access and self-registration are disabled in the starter classroom. A client on the network could still retrieve activity files and the quiz package directly with their exact resource URLs. Treat this as a family practice quiz. The assigned-only setting controls what learners see in the interface and does not make content files confidential.

## Starter classroom

The optional [installer](../classroom/install.py) targets the pinned Kolibri 0.19.5 image. It packages three illustrated HTML5 lessons from the portal and six original Perseus questions as a local schema 5 channel, imports three Book Dash titles and provisions the Family class. It requires a fresh classroom. Editing the practice pages does not change previously imported copies. A later release should version the channel and test updates with existing learner records.

Two disposable projects exercised installation. Chromium confirmed that a learner could open the Bible lesson, submit the review and see 100% for six correct answers. The class coach saw the score and completion. The first run exposed an issue with the embedded completion button. After switching to the parent frame’s SCORM API, a fresh installation showed **Resource completed** and **Move on** opened the illustrated book. Practice pages passed keyboard and viewport checks from 320 to 1280 CSS pixels.

On the configured server, all three roles reached their respective pages and signed out. The test quiz attempts stayed on the disposable installations. Host checks passed for both the LAN address and loopback, including port 8081 and rejection of unknown hosts. Direct access from a second physical device still needs confirmation. The optional `compose.lan.yaml` permits a loopback Host header when a separate host forwarder is in use. It does not create that forwarder. Keep machine addresses, login details and host service settings outside Git.

The portal, parent guide and three starter activities run with Kolibri 0.19.5. Follow the [quick start](../README.md) to start a fresh classroom. No real accounts or classroom data are included.

## Evidence at this checkpoint

- Ran the official amd64 containers. Completed group setup with a temporary administrator in Chromium. Recreated both containers and confirmed a new browser reached sign-in with the existing volume.
- Checked the home page, keyboard expansion of activities, guide and classroom sign-in at 320, 375, 768 and 1280 CSS pixels. These were browser viewports on one host.
- The smoke test covers public pages, classroom routing, both ports and rejection of unknown hostnames. The agent team reviewed the platform choice, family workflow and deployment.

## Two-household exercise

- Used a disposable Compose project with one fictional facility, an administrator and two classes. Created one class coach and one learner per class using Kolibri's management shell. Used the built-in import commands for the Book Dash channel and one English PDF, *Sbu’s Special Shoes* (747 KB with thumbnail). No book or account data belongs in Git.
- In Chromium, the first coach created a lesson, added the book and saved it. The learner initially saw no assignment. Enabling visibility made the lesson appear. Reading all pages yielded **Completed by 1 of 1** in the class lesson report. Each coach saw only their own class in the tested views. Back after sign-out returned to sign-in. These are ordinary interface checks, not an authorization audit.
- With guest access off, the other learner could still see the shared library channel. The administrator selected [assigned materials only](https://kolibri.readthedocs.io/en/latest/manage/device.html). Library then showed classes for that learner, with no assignment. The restriction applies device-wide.
- Stopped the original before [restoring a full archive](recovery.md) into a fresh Compose volume. Kolibri had no external route. A fresh browser context allowed localhost requests only. The original learner reopened the PDF and the first coach saw the saved completion. The second coach created a new visible lesson offline. The other learner finished it and the second report showed **Completed by 1 of 1**. Restarting the original preserved its first report without the trial changes.
- At 375 CSS pixels, the slide-out menu's swipe zone intercepted a center click. The button's right edge and keyboard activation worked. Fast scrolling through the PDF could miss pages. Zooming in and revisiting pages completed it. The updated guide fit 320, 375, 768 and 1280 CSS pixels with visible keyboard focus. The smoke test checks guide text and routing. Classroom interactions were tested separately.

## Next session

1. Repeat the family walkthrough on a physical phone. Check touch targets, sign-out, zoom, assistive technology and translated guidance. Verify importing through the administrator interface.
2. Before using personal data, test encrypted access, protected backup storage and recovery on a separate host. Review privacy defaults. Confirm a license for the original project files before accepting contributions.
3. With families, decide which parental controls are useful, including resource approvals, schedules and individual guardian access. Keep learners informed about what adults see.
4. For redundancy, define acceptable downtime and data loss. Test recovery to a replacement host before adding automatic failover. Simulate a failed primary and a network partition. Verify only one writer, content availability, progress integrity and safe return of the original host.

Additional parental controls and automatic failover remain planned. The current deployment has one server and one persistent classroom volume.
