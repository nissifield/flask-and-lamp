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

## Pilot hardware decision · 29 December 2026

**Start with a classroom on an existing supported computer and leave the family router alone.** Use [first run](first-run.md) and [the recovery drill](recovery.md) to measure where families actually need help. Defer any appliance purchase until an independent family can teach and recover without the developer. The designs below remain unvalidated.

### Australian price check

These are reference prices in AUD, before unquoted parts and service costs. Check actual hardware revisions, availability, tax and delivered prices before any decision.

| Candidate | Listed components | Indicative subtotal | Key uncertainty |
| --- | --- | ---: | --- |
| Classroom only | [Core Electronics CE09889](https://core-electronics.com.au/official-raspberry-pi-5-desktop-kit-4gb.html), Pi 5 4 GB desktop kit including case, power, cables and 32 GB card | $278.37 incl GST | Confirm cooling, Linux image, capacity and separate backup drive. The card is a starting point for a trial only. |
| Combined gateway and host | Same kit plus [Pi Australia PCIe Ethernet HAT](https://piaustralia.com.au/products/pcie-to-gigabit-ethernet-and-usb-3-2-gen1-hat-for-raspberry-pi-5) at $42.80 | $321.17 | Check enclosure, ports, radio and storage compatibility. A PCIe network board competes with SSD expansion. No tested combined software image. |
| Separate router and host | Same kit plus [GL-MT3000 AU listing](https://emega.com.au/shop/gl-inet-gl-mt3000-beryl-ax-pocket-sized-wi-fi-6-wireless-travel-gigabit-router-connect-public-hotel-wi-fi-captive-portal-cybersecurity-tethering-rv-parental-control-au-plug/) at $152.89 | $431.26 | Confirm exact revision, supply, supported firmware, cabling and vendor recovery. No entitlement to repackage is assumed. |

These subtotals exclude Ethernet leads, additional cooling, larger or replacement storage, separate recovery media and any extra access point. Allow for a screen during provisioning. The reference host had tracked delivery from $6, the add-on from $7 and the router listing showed $2.99 delivery. Quote actual postcode, GST and warranty terms first. A reused host avoids the new kit cost. A $50 rise in replacement storage raises each new-host scenario by $50. The $110.09 difference between split and combined configurations disappears if combined setup requires that much extra support or equipment.

### Failure and ownership checks

| Scenario | Single combined device | Separate router or existing network |
| --- | --- | --- |
| First lesson | Requires a network cutover if installed as gateway. Measure downtime and restore the old gateway on failure. | Start on one host, verify trust, then add one client. Leave optional controls disconnected. |
| Failed disk or update | Potential loss of classroom and routing together. Keep an independent recovery computer and the original router. | Internet may remain usable. Restore the host off-network and verify the score and evidence before switching. |
| Router failure or no internet | Check whether local files and paper remain accessible. Avoid relying on a working gateway for recovery instructions. | With WAN down test local teaching. With router down use downloaded material or host-local access. |
| Return, repair or retirement | Remove family storage, revoke trust and device credentials and restore the previous gateway before shipping anything. | Replace only the failed unit. Keep protected copies with the family. Test revocation and expiry independently. |

Before a pilot the operator must quote setup minutes, expected monthly support time, update windows and support lifetime per configuration. The seller must identify the warranty and returns contact, replacement stock, turnaround and secure disposal process. Keep assistance parent-initiated and local. No permanent remote access. Include a restore and a second adult’s cost check. Record actual timings, outage and support incidents under [#117](https://github.com/nissifield/flask-and-lamp/issues/117). Check [distribution rights](rights-register.md) for each candidate image. Stop if a failed update strands the household, recovery needs the original machine or licensing is unresolved.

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
