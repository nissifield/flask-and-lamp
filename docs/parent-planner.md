# Plan a child's study time

Use a fictional profile first. The planner saves profiles, device assignments, internet pauses and domain lists. You can check how a new connection would behave and review OpenWrt drafts and plain domain lists. No router access or API key is required to open the planner. Schedules start as drafts. An owner can use [manual pauses](#pause-and-resume-on-demand) and weekly hours on one paired device or run a separate ten-minute trial. Use the [local website filter](#filter-websites-locally) without a subscription. NextDNS publishing is optional.

![An example tablet with a weekday bedtime and a games list](parent-planner.png)

## Open a private session

If the browser and planner are on the **same computer**, run this from the repository with Python 3.10 or newer. No SSH tunnel is needed.

```sh
python3 parent/dashboard.py
```

If the planner runs on a **separate server**, open a fresh terminal on the laptop where you browse. Run the following command there. If the prompt shows the server hostname, you are already logged in remotely. Running this command inside that session makes SSH and the planner compete for the same port. Replace the account, host and repository path with your own. The SSH account controls the planner. Keep it exclusive to a trusted adult.

```sh
ssh -t -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 adult@server 'python3 ~/flask-and-lamp/parent/dashboard.py'
```

Open the entire link printed in the terminal within five minutes. Use a fresh tab and keep the terminal open. The link works once. The session lasts up to one hour. Choose **Sign out** before leaving the device. If you reload the page or close the tab, stop the old process with Ctrl+C and run the command again.

The HTTP listener is restricted to loopback. The remote connection travels inside SSH. Keep the listener off public networks and out of the classroom proxy. A Kolibri login alone cannot open the planner. Avoid shared operating system accounts, shared browser profiles and saved links. Anyone with access to the server account can read its files.

### Linux laptop shortcut

On an adult’s Fedora or other Linux laptop with Python 3, OpenSSH and xdg-open, copy the launcher once from your trusted server and install it as your own user. Replace the host, account and project folder with yours. The folder is relative to the server home directory.

```sh
scp adult@server:flask-and-lamp/parent/launcher.py ./lamp-launcher.py
python3 ./lamp-launcher.py adult@server --folder flask-and-lamp --install
```

Choose **Flask and Lamp Planner** in the applications menu. Use your normal SSH authentication. The shortcut selects a free local port, starts the private planner and opens the browser. Keep the terminal open and sign out in the browser when finished. It stores the server name and folder in the shortcut. The single-use link passes through a temporary file in a private directory for up to 30 seconds. Use the manual SSH command above if the browser cannot open local files. Use the manual command with the extra flag below for optional NextDNS publishing.

## Try a weekday bedtime

1. Add a profile called Sam. Under **Assign a device**, enter a fictional address such as `02:00:00:00:00:01` and a friendly name. Use invented addresses only for practice. Remove this profile before preparing any files for real devices.
2. Add a weekday pause from 20:00 until 07:00. A Friday pause finishes on Saturday. Check Friday at 21:00 and Saturday at 07:00.
3. Choose **Create list**, name it Games, select **Block** and enter `games.example`. Save, then tick **Block · Games** on Sam’s profile. A list can be shared. Editing it changes every linked draft.
4. Check `play.games.example` during and outside the pause. A pause takes precedence. An allow entry overrides a block in the simulation. Unmatched domains still depend on the real resolver. An allow list alone does not restrict browsing to just those sites.
5. Open **Review files for this profile**. The two domain downloads are plain text for manual review. Subscriptions and automatic uploads are outside this preview. Use the separate review workflow below to publish manually. The OpenWrt download requires an assigned device and a pause. Every rule starts disabled. Check for overlapping allow and block entries before using any list. Any existing connection may continue when a pause starts.

For a text import, use one plain ASCII domain per line. Empty lines and lines beginning with a hash are ignored. Subdomains match automatically. URLs, wildcards, hosts-file prefixes and browser filter syntax are rejected. A list supports 5,000 domains, an import supports 500 KB and the complete save request must fit within 1 MiB. These are local planner limits.

## Filter websites locally

The standard setup uses the DNS service already running on OpenWrt. A family can use the router’s normal settings without opening another account. On a network that already uses NextDNS, leave the household profile in place. Allowed lookups go back through the router. Rules specific to the original client can behave differently because the router forwards the request. Check a known household restriction on the spare device before relying on the result.

### First test on one spare device

1. Have the router owner set up [device suggestions](#optional-device-suggestions) and [the server timer](#prepare-the-server-once). Run the installer again if it predates website filtering. Use an OpenWrt router with dnsmasq, Dropbear and nftables. A mesh in access point mode must pass individual device addresses through. A Deco acting as the only router is outside this pilot.
2. Choose **Refresh devices**. Match the spare tablet’s current Wi-Fi address, assign it to a profile and reserve its IPv4 address. Use a different computer for the planner. Confirm that both computers normally use the OpenWrt LAN address for DNS. Leave whole-house DHCP and DNS settings alone.
3. Choose **Create list**, name it Trial and block one harmless domain that normally opens on both devices, such as `example.org`. Select the list in the profile. Under **Filter on your router**, choose **Filter sites for** the tablet. Check its address, blocks and exceptions. Each domain includes subdomains. Allow entries remove local blocks only. A local exception cannot override a block upstream.
4. Copy the full restricted line into LuCI under **System → Administration → SSH-Keys**. Preserve existing keys. **Verify filter** checks the lease, syntax and firewall transaction. Confirm the address and choose **Apply website filter** to start it. Use one filter device at a time. The independent weekly schedule can use this same device.
5. Check a fresh lookup of the blocked site on each device. Expect a failed lookup on the tablet and the usual answer on the adult computer. Check an unrelated site and the local classroom on both. If the result differs, choose **Disable filter**. Existing connections, cached DNS, encrypted or alternate DNS, mobile data, IPv6 and VPNs may bypass this control. The status panel reports the last router response. It cannot see the browser’s traffic.
6. Choose **Review website changes** to apply a revised draft. **Disable filter** restores ordinary lookups while keeping the pairing. **Disconnect filter** also removes the private key from the server after the router confirms removal. Delete the matching `flask-lamp-sites-…` public line in LuCI. Disconnect and pair again if the address changes.

### Failure and recovery

The server renews the approved list every 30 seconds. New IPv4 DNS flows to the primary LAN address on port 53 match both the device address and its lease. A separate [dnsmasq instance](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html) on a high port returns a negative answer for blocked sites. The [nftables redirect](https://wiki.nftables.org/wiki-nftables/index.php/Performing_Network_Address_Translation_(NAT)) leaves other devices on the normal resolver. The planner stores the approved domains locally and sends them only to the router. It keeps no browsing log. The existing resolver may have its own logging settings.

If the server disappears, the redirect stops matching new flows within 90 seconds of the last successful renewal. A failed filter can interrupt lookups on the selected device during this interval. Existing tracked flows and cached results can last longer. The separate listener and files in router memory can remain until a successful disable or router reboot. A failed disconnect stops renewals and keeps the key for another removal attempt. The [emergency timer stop](#if-the-server-or-router-goes-offline) affects both filters and weekly schedules. Remove only the corresponding restricted public key if revoking access from the router.

## Publish custom lists to NextDNS

Expand **Optional · NextDNS** and open **Review NextDNS lists** under the selected profile. A normal planner session works offline for this review. It shows the proposed additions and removals relative to the last saved publication. Expand **Check exceptions** to see overlapping domains. NextDNS applies the [Allowlist and Denylist](https://docs.nextdns.io/api-reference/profiles/domain-lists) to subdomains as well. An allow takes precedence over a matching block.

### Connect for one session

Sign out of the current session first. To publish from the laptop, use the same SSH tunnel with the extra flag.

```sh
ssh -t -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 adult@server 'python3 ~/flask-and-lamp/parent/dashboard.py --nextdns'
```

Replace the login and repository path with your own. On the server itself, run `python3 parent/dashboard.py --nextdns`. Use the [NextDNS account page](https://my.nextdns.io/account) to find your API key. Enter it only at the hidden terminal prompt. The server uses it in memory for that session. Keep the key out of chat, command arguments, browser fields, source files and screenshots. The key can have broad account access. Use only a trusted server.

### Review and publish

1. Assign the desired shared lists to the person. Select **Review NextDNS lists** and check all changes. Only selected domain entries are submitted with a generated label and profile settings. Family names, list names, IP addresses and Wi-Fi addresses stay local.
2. Tick the confirmation and choose **Create NextDNS profile**. The planner requests [a new dedicated profile](https://docs.nextdns.io/api-reference/profiles/create) with DNS query logging off. Other options start at NextDNS defaults. The household profile is never chosen as a destination. Review protections on the new profile before routing any devices to it.
3. **Check published lists** compares the stored version to NextDNS. Use **Publish changes** to replace both domain lists after reviewing additions and removals. Empty lists clear the corresponding entries. Other settings remain unchanged. A review expires in three minutes or when the local plan changes.
4. If a name or domain entry was changed in NextDNS, the planner stops before updating. Avoid simultaneous edits in the NextDNS console. The check and update are separate API requests. After a timeout, inspect the account and the profile label before retrying, especially if creating a new profile.
5. **Review previous version** allows a confirmed rollback of one update. **Unlink** forgets the local association and history. It leaves the remote profile and routing untouched. Unlink before renaming or deleting a linked profile. If moving to another profile, check device routing first.

### Routing is separate

Publishing does not send router commands. Rules apply to **every device already using that NextDNS profile**. For per-device routing, review the suggested [NextDNS conditional profile](https://github.com/nextdns/nextdns/wiki/Conditional-Profile) entries under **Device setup**. Confirm that OpenWrt sees each address individually, preserve the current default and other mappings, and keep the dedicated profile off shared devices. These are configuration fragments, not standalone commands.

The server saves profile IDs, generated labels, the last published lists and one previous version in owner-only `nextdns.json`. Back this file up privately with the plan. The API key is never stored in this file.

## Optional device suggestions

Select **Refresh devices** to read the current IPv4 DHCP leases from OpenWrt. When you have a profile selected, the **Assign a device** panel opens. New unassigned addresses appear first with a **New** label. A reconnecting device may already have a lease and appear farther down. Verify its Wi-Fi address before assigning it. A failed refresh keeps the previous list. The planner never assigns devices automatically.

### One-time setup for a router owner

Use a dedicated OpenSSH key on the server and a [Dropbear forced command](https://github.com/mkj/dropbear/blob/DROPBEAR_2025.89/manpages/dropbear.8) on the router. The extra restrictions disable terminal and forwarding access. This credential continues to work until revoked. The example assumes OpenWrt with Dropbear, SSH port 22 and dnsmasq writing to `/tmp/dhcp.leases`. Replace both example addresses below. Run once on the server as the planner owner, with an empty router directory.

```sh
umask 077
dir="$HOME/.local/share/flask-and-lamp/parent/router"
mkdir -p "$dir"
ssh-keygen -t ed25519 -N '' -C flask-lamp-leases -f "$dir/leases_ed25519"
printf '%s\n' '{"host":"192.168.4.1","port":22,"exclude":["192.168.4.30"]}' > "$dir/config.json"
ssh-keyscan -t ed25519 192.168.4.1 > "$dir/known_hosts"
ssh-keygen -lf "$dir/known_hosts"
printf 'command="/bin/cat /tmp/dhcp.leases",no-port-forwarding,no-agent-forwarding,no-X11-forwarding,no-pty %s\n' "$(cat "$dir/leases_ed25519.pub")" > "$dir/lease-access.txt"
```

Verify the host fingerprint independently against a trusted login or console before continuing. Check that the full line in `lease-access.txt` starts with the command restrictions. Using an existing administrator login, append that single line to the router's `/etc/dropbear/authorized_keys`. Keep the private key on the server. Installing the bare public key would grant broader access. Remove the entire dedicated entry from the router to revoke the permission. **Forget router suggestions** deletes only the snapshot. The planner reads the server configuration on each click. No credentials or network destinations come from the browser.

### Manual import without a router key

While the planner is stopped, pipe an authorised dnsmasq lease export into the importer. This example omits the router and classroom server. Substitute their actual addresses.

```sh
python3 parent/dashboard.py --leases --exclude 192.168.4.1 --exclude 192.168.4.30 < /private/path/to/dhcp.leases
```

A suggestion reflects a past lease. Compare it with the address displayed on the learner's device for the current Wi-Fi network. Check whether [Deco uses access point mode](https://www.tp-link.com/us/support/faq/1842/) and whether OpenWrt sees separate addresses before considering a trial. If several devices share one address, stop. Avoid selecting network infrastructure or an adult's management device. A shared tablet needs one shared profile. A changed private address needs a new assignment.

The importer keeps the MAC address, IP, expiry and a simple host name. Expired leases are hidden when the planner opens. A snapshot more than 24 hours old is deleted on the next sign-in. Use **Forget router suggestions** to delete it earlier. Assigned names and addresses remain in the plan. There is no background refresh.

## Pause and resume on demand

For a one-time check, use the [ten-minute trial](#test-one-device-on-openwrt). For everyday use, set up the [read-only lease key](#optional-device-suggestions) and [server timer](#prepare-the-server-once). The trial key cannot be reused. Remove its matching public line after the trial ends.

1. In the private planner, assign the device to a profile. Under **Internet pauses**, choose **Pair for manual pauses** beside its name. Weekly hours can stay in draft.
2. Match the displayed Wi-Fi address and IP with the device itself. Reserve the address in OpenWrt. Keep the parent computer, server, mesh units and router out of this pairing.
3. Choose **Copy full line**. In OpenWrt under **System → Administration → SSH-Keys**, add the full restricted line. Preserve existing keys. The new key authorizes checks, short pause renewals and release for this device. It remains paired across planner sessions.
4. Choose **Verify device**, confirm the address and select **Enable manual pauses**. Look for **Ready to pause**. This leaves internet access on.
5. Choose **Pause 30 minutes** and confirm the device name and IP. The planner checks the current lease again. New IPv4 connections through the main internet route pause. Local lessons stay available. Existing streams, IPv6, VPNs and mobile data may continue.
6. Choose **Resume now** to finish early. Otherwise the server releases the pause at the first timer check after the deadline, even after sign-out. **Disable controls** stops pauses but retains the pairing. **Disconnect** removes the server key. Remove the matching public line in OpenWrt afterwards.

To add weekly hours, edit the draft and choose **Review changes**. The same pairing works for both. When a weekly schedule is enabled, **Allow 30 minutes** resumes access and gives 30 minutes of extra time. A new manual pause replaces extra time. If weekly hours overlap the end of a manual pause, access stays paused until those hours end. Applying a reviewed change clears any extra time or manual pause. Website filters operate independently.

## Run a weekly schedule on one device

A schedule works after you close the browser. The Linux classroom server checks approved hours every 30 seconds, using the time zone read from OpenWrt during verification. Every pause applies only to new IPv4 connections that match the selected Wi-Fi or Ethernet address, its current IPv4 address and the route from LAN to the main WAN. Local lessons on the same LAN remain available. Existing streams, IPv6, VPNs and mobile data may continue.

### Prepare the server once

Install Python 3.10 or later with system time zone data, OpenSSH and a working user systemd manager. From the project directory as the same account that runs the planner, run the following commands once.

```sh
python3 parent/install_timer.py
systemctl --user status flask-and-lamp-schedule.timer
loginctl show-user "$USER" -p Linger
```

The installer registers a user service and a [calendar timer](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html). With neither a schedule nor a website pairing, the service skips execution. For operation across logouts and reboots, the system needs to keep that user's manager running. If linger is off, discuss enabling it with the server administrator. Moving the repository or changing the Python environment requires running the installer again.

### Pair and enable

1. Configure the read-only lease key described above. Confirm the test device's address on the device itself. Check that the router sees it individually. Avoid the gateway, mesh stations, adult computer and server. Reserve a stable address for the device when possible.
2. Assign the device, add at least one pause, then choose **Set schedule for** below the hours. If a profile has several devices, only the selected one is enrolled.
3. Compare the name, Wi-Fi address, IP and hours. Choose **Copy full line**. In LuCI, open **System → Administration → SSH-Keys** and add the entire line including its restrictions. Keep the read-only key. Never install a bare public key. The weekly key has persistent permission for a dry run, a 90-second pause renewal and removal on this single address pair. It has no general shell command option. The approved hours live on the server.
4. Choose **Verify schedule**. The server rechecks the device, tests the rule with `nft -c`, and compares the clock and time zone. Confirm the displayed time zone and whether a pause would begin now. Only **Enable weekly schedule** starts enforcement. You can cancel and remove the proposed key instead.
5. Check the live panel for the approved hours, last router check and next transition. You can sign out. Editing a draft does not change approved hours. Choose **Review changes**, verify again and confirm to apply updates. The same pairing works while both addresses stay the same.
6. **Allow 30 minutes** restores access immediately and suspends scheduled pauses for 30 minutes. Website filters still apply. **Disable schedule** stops renewals and requests immediate removal while keeping the pairing. **Disconnect** also removes the weekly key from the server. Remove the corresponding `flask-lamp-week-…` line from LuCI afterwards. Disconnect before deleting a paired device or enrolling another one.

### If the server or router goes offline

The rule uses a kernel timeout. If the server stops renewing, it stops matching within 90 seconds of the last successful renewal. Under normal conditions transitions can lag by one timer interval plus connection time. An incorrect or expired lease prevents renewal. An IP change requires a new pairing. Missing credentials and service failures can leave the device online during study time. A router reboot clears the temporary rule. The next successful renewal can restore it during an approved pause. An idle table can remain without any matching devices until a successful release or reboot.

If the dashboard is unavailable, stop the worker from the server account and wait 90 seconds after the last renewal.

```sh
systemctl --user disable --now flask-and-lamp-schedule.timer
systemctl --user stop flask-and-lamp-schedule.service
```

The saved controls remain enabled until disabled or disconnected in the planner. Review them before re-enabling the timer. If the server is unavailable, revoke the weekly key in LuCI and allow any short pause to expire. Keep the separate lease key if you still want suggestions. No global firewall restart or changes to the DNS resolver are required.

## Test one device on OpenWrt

Start from a separate adult computer. Keep a local book open and check internet access on both devices before the test. Confirm the router sees the test device directly. Never choose a shared gateway, Deco unit, server or management computer. The test checks a current lease against one saved assignment and excludes the configured router, excluded addresses and the current SSH client address when available. These checks cannot identify every shared connection.

1. Select **Test pause** beside a spare device. Verify the displayed MAC against the Wi-Fi settings of that device. The planner rechecks the assignment and IP address before starting.
2. Choose **Copy full line**. In LuCI under **System → Administration → SSH-Keys**, add the complete line, including the command and forwarding restrictions. Keep the separate read-only lease key. Never install an unrestricted test key. The new key can start the one-device test for 15 minutes after preparation. Close setup and generate a new line if this window expires.
3. Select **Verify key**. OpenWrt checks the rule with `nft -c`. Traffic is unchanged. Only after checking the device, tick the confirmation and choose **Pause this device for 10 minutes**.
4. Try a new IPv4 connection on each device and reopen a local lesson. The test matches the specific source MAC and IPv4 address, the LAN interface, the main WAN interface and new connections. The counter measures rejected packets. It does not identify websites or tell you which apps were open. Existing sessions, other uplinks, IPv6, mobile data and some VPN traffic may continue.
5. Choose **Resume now** to end early, or wait for the timer. The dashboard checks status about every five seconds and attempts removal if it loses contact. Verify access on both devices again. Remove the matching `flask-lamp-test-…` entry in LuCI after each trial, including cancelled setups.

The [Dropbear forced command](https://github.com/mkj/dropbear/blob/DROPBEAR_2025.89/manpages/dropbear.8) permits only a rule check, start, status and removal for the generated table. The test uses [nftables set timeouts](https://netfilter.org/projects/nftables/manpage.html). The router expires the matching element after 600 seconds independently of the server. Losing the session may leave an inert table until reboot and a one-use marker under `/tmp`. Removing the public key during a test prevents early resume. The timer still expires. No firewall reload, permanent schedule or DNS change is required.

## Storage and recovery

`~/.local/share/flask-and-lamp/parent/` on the server contains owner-only files. Profile and schedule data are plain JSON. The router directory also contains private SSH identities. Keep these files outside the web root and version control. Stop the planner before copying `plan.json` to protected backup storage. To restore, keep a copy of the current file, restore the previous version with mode 0600 in the same directory and reopen the planner. The optional `leases.json` can be discarded. Disconnect both controls before a migration or restore. Restoring an active `schedule.json` or `filters.json` with a valid key and timer can restart enforcement. Prefer restoring drafts and pairing the intended device again. The classroom volume backup does not include these files. Keep downloads, device suggestions and backups outside version control.

See the [pilot checklist](family-appliance.md) before testing actual network changes. Check the router's time zone, daylight saving transitions and access to local books. IPv6 enforcement is in the backlog. The router must see individual clients for [NextDNS conditional profiles](https://github.com/nextdns/nextdns/wiki/Conditional-Profile). Compare generated schedules to [OpenWrt's firewall4 time examples](https://github.com/openwrt/firewall4/blob/master/tests/03_rules/09_time). Keep a separate adult connection and a way to recover access.
