# Resume here · two-household classroom rehearsal

## Reproduce the family pilot

On 23 December 2026 the clean Docker pilot passed. The offline learner scored 100% and the coach saw the saved result after container recreation. The paused test client reached both the local lesson and Kolibri while the adult client retained external access. Separate runs passed both 90-second expiry checks, UDP and TCP website filtering, and concurrent renewal by a temporary systemd timer after sign-out. The existing classroom passed read-only smoke checks. This rehearsal left the household router unchanged. The later physical trial is recorded below.

Use a Linux x86-64 Docker host with Compose, OpenSSH client tools, curl, Python 3.10+ and Playwright Chromium. Use a local Docker engine. The test imports books from the network, creates a random Compose project, binds only 127.0.0.9 on ports 8080 and 8081, and removes its own volume on exit. The OpenWrt containers need NET_ADMIN in their own network namespaces. Keep production data and router keys outside this test.

```sh
python3 -m venv /tmp/lamp-browser
/tmp/lamp-browser/bin/pip install playwright==1.66.1
/tmp/lamp-browser/bin/python -m playwright install --only-shell chromium
/tmp/lamp-browser/bin/python tests/pilot.py
```

The pilot checks a fresh install and removes the classroom backend’s default route. Only Caddy retains a second network to publish its loopback ports. The browser blocks nonlocal requests. A fictional learner opens a Book Dash PDF on a narrow screen, answers six questions, checks the score and signs out using keyboard navigation. The test connects this disposable portal to the router lab so the paused client can request both a lesson and Kolibri over the LAN. The browser uses the loopback proxy. The tablet and adult clients generate separate packet traffic. The final coach session checks the persisted learner result after container recreation.

- Run `python3 tests/filters.py` for policy precedence, restricted key size, review, renewal isolation and recovery. The default [local website filter](parent-planner.md#filter-websites-locally) works with ordinary OpenWrt DNS. The router test checks plain UDP and TCP queries, exceptions, surrounding domains, edits, listener failure, lease conflicts, disable and disconnect. Existing client-specific upstream policies need separate verification on physical hardware.
- Run `LAMP_CHECK_OFFLINE=1 python tests/trial.py` to wait through both actual 90-second timeouts. Run `LAMP_SYSTEMD_TEST=1 python tests/trial.py` on a disposable Linux test host with a user systemd manager to test concurrent renewals after sign-out. This variant uses a transient timer, private test home and disposable router. The standard run checks disconnect and key cleanup instead.
- `python tests/launcher.py` checks a temporary Linux application shortcut, an actual dashboard process and Chromium. SSH and xdg-open are simulated.
- During a quick exit from the PDF viewer, one run logged a null sendWithPromise error. The pilot waits for a second page before navigating away. At phone width the swipe area intercepted a center click on the navigation menu. The pilot uses Enter to open it. Touch behavior still needs a physical check.

## Fedora laptop pilot · 23 December 2026

- On a physical Fedora 45 KDE laptop, desktop validation and menu discovery passed. KDE launched the installed shortcut twice using an existing SSH host alias, the real SSH server and xdg-open. An isolated Brave profile opened the workspace. The private link disappeared from the address bar. The layout fit 320, 375 and 1280 CSS pixels. Keyboard sign-out closed the loopback tunnel and removed the temporary handoff file. The everyday browser profile was left alone.
- Across household Wi-Fi, the read-only smoke test passed on both classroom ports. Brave opened the family hub, guide, preview, five keyboard-operated lesson sections and the Kolibri sign-in screen. No learner submission was made.
- A read-only OpenWrt lease check matched the laptop’s current Wi-Fi address and IPv4 address. The router was the laptop’s gateway and DNS server. UDP and TCP lookups of `example.org` succeeded, as did a fresh external IPv4 HTTPS request. The server timer was enabled and active with linger enabled. No schedule or filter was paired.
- The owner confirmed Deco Access Point mode and opened both an external site and the local homepage on a spare phone before the trial. The planner assignment, OpenWrt lease and Wi-Fi neighbour matched. The owner reported blocked traffic. The ten-minute rule reached zero with 499 rejected packets and the planner cleared its temporary key. The adult laptop kept external IPv4, DNS and classroom access. The phone remained reachable over Wi-Fi.
- Still to confirm on the phone are local lesson access during a pause and fresh external access after expiry. Remove the matching temporary public entry in LuCI. Test website filtering separately. The household has no ongoing pairing from this trial.

## Reusable manual pauses

Use [Pause and resume on demand](parent-planner.md#pause-and-resume-on-demand) to pair without activating draft hours. Manual pauses use the existing timer and restricted weekly key. The worker reads the saved deadline across restarts. Existing weekly records without a manual deadline remain valid. Sign out and reopen an older planner session to load the new controls.

The disposable router rehearsal covers cancelled confirmation, keyboard pause and resume at narrow widths, renewal by a fresh worker, and release after advancing the test deadline. The weekly unit tests also check exact expiry, overlapping hours, stale device and pairing data, timer outages, and preservation of extra time when the router rejects a pause. The physical ten-minute trial used its own temporary key. The reusable controls still need a separate hardware trial.

## Private family planner

The [planner](parent-planner.md) runs on demand outside the public site. It uses a single owner session over loopback or SSH. It supports manual addresses, snapshots and on-demand DHCP refresh using an optional restricted key. A separate temporary test key is scoped to one MAC and IPv4 address. The browser receives only its restricted public line. No private key is sent to the browser.

- Run `python tests/parent.py` with the same Playwright environment as the hub tests. It uses an isolated home directory. Checks include origin and host handling, link reuse, sign-out, five viewport widths, overnight rules, shared lists, file import, disabled downloads, unique assignments, snapshot deletion, persistence and restart.
- A disposable OpenWrt 25.12.7 filesystem parsed three disabled entries with UCI. Enabling them in that disposable copy rendered the expected weekday, following morning and weekend ranges in firewall4. That export test had no netlink access. The separate live trial rehearsal below exercises packet forwarding.
- Run `python tests/trial.py` on a disposable Linux Docker host with Chromium and Playwright. Four temporary containers use NET_ADMIN. Two private networks simulate a learner, an adult and an external site behind OpenWrt. Dropbear, nftables, routing and ICMP are real. A stub supplies interface names because the container has no netifd. Tests verified refusal after a lease change, dry-run key validation, selective rejection, local connectivity, manual resume, original table inventory and kernel expiry. The default run shortens the expiry check. Use `LAMP_FULL_TIMERS=1` for the full ten-minute trial and 90-second interruption. A physical home-network pause remains untested.
- A live read-only lease import and a loopback sign-in succeeded on the classroom host. The planner owner selected a device and the live lease check succeeded. The lease check did not change household rules. Verify the actual Wi-Fi address on the device before any trial. Multi-device enforcement, remote subscriptions and classroom account linking remain future work.

## NextDNS and backlog

- The planner supports local list review and optional session-only API access. It creates a dedicated NextDNS profile, checks for outside edits, publishes the selected domains, verifies the result and offers one previous version. Existing router mappings stay untouched. See [NextDNS setup](parent-planner.md#publish-custom-lists-to-nextdns).
- Run `python tests/dns.py` in the Playwright environment. Seven checks use a simulated account and HTTP responses. An additional interactive rehearsal verified that a dummy key was neither echoed nor present in the browser or saved state. The public API rejected an unauthenticated request as expected. No authenticated NextDNS write or NextDNS routing change was tested.
- **Backlog** includes IPv6 enforcement. Current tests cover IPv4 only. Other remaining work includes NextDNS profile routing, more than one live device per control and subscription updates.

## Weekly schedule checks

On 22 December 2026 the isolated ten-minute trial kept the test client paused at 30, 150, 300, 450, 570 and 590 seconds. At each check the adult client still had external access and the learner could reach the LAN. Access returned after 600 seconds. A separate run confirmed recovery after 92 seconds without a weekly renewal. A clean classroom stack passed the smoke test before and after restart. All 11 weekly unit tests and the browser suites passed.

- `python3 tests/weekly.py` covers calendar boundaries, Melbourne daylight-saving transitions, clock skew, draft isolation, missing assignments and failure recovery. Run it with the standard Python library and time zone data.
- The isolated Docker rehearsal in `tests/trial.py` also checks the weekly key, real IPv4 web requests, a local lesson, controlled renewal, the extra-time override, disable, reactivation and a changed lease. The regular run invokes the worker directly with an isolated home and simulates timer availability. Set `LAMP_CHECK_OFFLINE=1` to wait for real 90-second expiry.
- A separate temporary user timer fired at 30-second intervals while the test planner was closed. The learner lost external access at the start, stayed paused through renewal and regained access at the end. The second device and LAN path remained reachable. The rehearsal used synthetic clients, real Dropbear and nftables, and simulated netifd interface lookup. Persistent scheduling on the physical network and a full host reboot remain unverified.
- Follow the [installation and recovery instructions](parent-planner.md#run-a-weekly-schedule-on-one-device). The service runs independently of the classroom containers. Disable the timer before restoring private state. Keep test credentials outside the repository.

## Family hub and hardware pilot

See [the pilot guide](family-appliance.md) for the device boundaries, kit design, credits and release checks. The hub serves public static files. It holds no router credentials or device inventory. Keep real device identifiers out of screenshots, logs and Git.

- Validated Caddy and restarted only the portal. Both loopback and LAN smoke checks passed. Signed in and out of the three starter roles. The hub links opened the coach dashboard, classes and device settings with the appropriate roles.
- Run `python tests/family.py` with Playwright 1.66.1 and Chromium installed against the local stack. Set `PORTAL_IP` to exercise a LAN address. The checks cover keyboard focus, five widths from 320 to 1440 px, all downloads, invalid inputs, reset and no network requests during edits. Both addresses passed locally.
- An isolated Firefox installation accepted the generated classroom-only policy. Classroom sign-in and the resource port were reachable, while a different host returned `NS_ERROR_BLOCKED_BY_POLICY`. AdGuard Home 1.0.3 in a disposable container matched the sample subdomain for the selected IPv4 client and left the second client unaffected in its rule checker.
- OpenWrt 25.12.7 x86-64 in an isolated container parsed the disabled download with UCI. Enabling it inside the disposable configuration produced the expected firewall4 output for two sample addresses, weekday hours and rejection toward WAN. The container lacked ubus and netlink access. No kernel rules were applied, and no household router, DNS or browser settings changed.
- The physical OpenWrt check covered leases, ordinary DNS and a one-device pause. Pi hardware, scheduled enforcement and household DNS filtering remain untested. Inspect the ARM64 and x86-64 Podman jobs on each release. Keep active control and owner pairing out of the HTTP preview.

## Podman deployment

Use rootless Podman with `podman-compose` 1.6.0. The services need separate network namespaces because they both listen on ports 8080 and 8081. The site files are mounted read-only with shared SELinux labels. Use the explicit Compose provider so Docker Compose cannot take precedence on hosts with both installed.

The [Podman rehearsal](https://github.com/nissifield/flask-and-lamp/actions/runs/50985848944) started the services, checked the routes, installed the Python starter and restored a full Podman volume into a new project. Sign-in returned after restore, with three accounts, seven resources, four lessons and a six-question quiz. The Docker fallback also passed a fresh installation and smoke checks in a disposable project. The earlier browser results below used Docker. The live server was not migrated. A Docker-to-Podman transfer and automatic startup after a reboot still need separate verification.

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

On the configured server, all three roles reached their respective pages and signed out. The test quiz attempts stayed on the disposable installations. Host checks passed for both the LAN address and loopback, including port 8081 and rejection of unknown hosts. The later Fedora pilot confirmed direct access from a second physical device. The optional `compose.lan.yaml` permits a loopback Host header when a separate host forwarder is in use. It does not create that forwarder. Keep machine addresses, login details and host service settings outside Git.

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
