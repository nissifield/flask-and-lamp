# A family classroom with an optional OpenWrt and Pi kit

A family should be able to build the whole system from public instructions, use it offline after setup and move it to new hardware. Offer the same features on a preconfigured kit. Charge for the tested hardware, assembly, onboarding, updates as a service and optional support. Publish the updates and recovery instructions for everyone. Avoid an activation service, a cloud account or a mandatory subscription.

## What you can try today

For saved drafts and reusable lists, open the separate [private family planner](parent-planner.md). It can refresh leases, control several devices independently and pair with one [Android parent phone](android.md). No external filtering account is required. The following table describes the public hub.

Use test accounts on a trusted LAN. The prototype uses plain HTTP. From the portal select **Family hub**. Sign in to Kolibri for lessons, quizzes and reports. The device tool is a public, browser-only file builder. It does not discover devices, save a family inventory, install software, check whether rules took effect or grant administrative rights.

| Family task | Choose in the hub | Enforcement boundary |
| --- | --- | --- |
| Keep local books and Bible activities available during study time | OpenWrt, one MAC address per device, same-day schedule | The draft starts disabled. Once installed and enabled, it targets new connections from the named devices through the router’s LAN to WAN path. Other paths and existing streams may continue. |
| Block a domain on one tablet | AdGuard Home, reserved private IPv4 and a list of domains | Only queries reaching this resolver from the selected address match. Check IPv6 separately. A shared DNS forwarder can hide the client. |
| Limit browsing to the classroom and approved sites | Firefox on a dedicated learner computer | A machine policy affects the entire Firefox installation. The classroom host is allowed on all web ports, including the resource server. Other browsers and apps remain independent. |

References include [OpenWrt firewall4 time examples](https://git.openwrt.org/project/firewall4/tree/tests/03_rules/09_time), [AdGuard Home client identification](https://adguard-dns.io/kb/adguard-home/clients/), [client rule syntax](https://adguard-dns.io/kb/general/dns-filtering-syntax/), [Mozilla WebsiteFilter](https://firefox-admin-docs.mozilla.org/reference/policies/websitefilter/) and [policy installation](https://firefox-admin-docs.mozilla.org/guides/policies-configuration/).

### A ten-minute pilot on a spare network

1. Reserve the server address. Open the classroom by local address on a learner device, then open a book. Keep an adult computer available to administer the router. Back up the router configuration first.
2. In the hub enter the Wi-Fi address from the learner’s current lease. Use a short daytime window. In LuCI create a disabled traffic rule using the downloaded fields. Check zone names, clock, time zone, rule order and device address. Never replace the full firewall file with the download.
3. Enable with rollback available. Test a fresh internet request before, during and after the window on both devices. During the pause, reopen a lesson and its book from the learner device. Use IPv4 for this milestone. IPv6 enforcement is in the backlog. Check behavior after reconnecting to Wi-Fi. Disable the rule after the trial.
4. Test site filtering separately. Verify that the resolver sees each device individually before applying a test domain to one address. Compare the results on both devices. Remove only the test rules and verify normal operation.
5. Repeat with the other device types. Private addresses can rotate. Mobile data, a second network, alternative DNS or a VPN can change which controls apply. Domain filtering cannot distinguish two videos on the same site. App installs, screen locks and off-network restrictions require device-specific controls.

## Proposed kit and integration sequence

**First bundle.** Pick one router model and hardware revision with maintained OpenWrt support, plus a wired Raspberry Pi 5 with a 64-bit OS, SSD, power supply and cooling. Keep DHCP, routing and basic DNS on the router. Use rootless Podman on the Pi for Caddy and Kolibri. Both pinned image indexes include Linux ARM64. Confirm the complete system on a physical unit before selling it.

**Separate family and adult access.** For the pilot keep the classroom and test devices on one LAN. For a kit, pilot a separate learner Wi-Fi network that can reach classroom services and the resolver. Restrict the management interfaces to adult devices. Adapt the firewall source zone accordingly. A dedicated learner network can carry a default policy even when a device changes its address.

**Pair locally.** The Android pilot uses certificate-pinned HTTPS and an owner-issued invitation. Check physical pairing and lost-phone recovery on kit hardware. Let the adult select current leases, give them friendly names and group them by learner or shared use. Keep associations local. A shared tablet needs an explicit profile choice. A classroom login alone cannot identify every user of a network device.

**Apply and undo.** Give the router a small authenticated interface limited to named study schedules and device groups. Show a preview, require adult confirmation, retain the previous configuration and revert if connectivity checks fail. Show the last confirmed state with a time stamp. Keep the router password out of the portal. Never accept shell commands or raw firewall files over this interface.

**Keep failures local.** Store active schedules on the router. Test internet access with the Pi off and classroom access with the WAN down. If using AdGuard Home on the Pi, pilot a second filtered resolver or a deliberate fallback on the router. Tell parents when filtering is degraded. Avoid collecting browsing histories. Test reboots, power loss, daylight saving changes, offline clock recovery, updates, encrypted backups and a restore onto replacement storage. Use fresh per-household credentials, keys and classroom identities. Never clone a configured family volume.

## Before distributing a kit

[Open source licenses permit commercial use](https://opensource.org/faq). The original project still needs a [license decision](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository). Consider [GPLv3](https://choosealicense.com/licenses/gpl-3.0/) for original software if distributed derivatives should remain open, and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the original lessons if attribution is the goal. These suggestions grant no rights by themselves.

For each release, list the exact router revision, firmware, packages, OS, containers, assets and lessons. Keep license texts, notices, matching source and reproducible build instructions. Review [OpenWrt’s terms](https://git.cdn.openwrt.org/openwrt/openwrt/tree/COPYING) and [GPLv2 section 3](https://git.cdn.openwrt.org/openwrt/openwrt/tree/?path=LICENSES%2FGPL-2.0) before distributing binaries. Check vendor firmware and each content license separately. Publish model-specific recovery images and instructions. Confirm local product, radio, electrical, warranty and support requirements for the target market before sale.

### Book Dash credits

The installer imports three English books via Kolibri. [Book Dash publishes under CC BY 4.0](https://bookdash.org/who-we-are/open-content-partners/). Retain the original credits and [license](https://creativecommons.org/licenses/by/4.0/) with any copies and identify any changes.

- [Zenande’s helping hands](https://bookdash.org/books/zenandes-helping-hands/) by Wendy Shelembe, illustrated by Sibusiso Khumalo, edited by Sarah Heron and designed by Samantha Garvie.
- [Zanele sees numbers](https://bookdash.org/books/zanele-sees-numbers/) by Laura de Lange, illustrated by Hanrie Coetzee, edited by Catherine Parkinson and designed by Arthur Attwell.
- [A Tiny Seed](https://bookdash.org/books/a-tiny-seed/) by Nicola Rijsdijk, illustrated by Maya Marshak and designed by Tarryn-Anne Anderson.
