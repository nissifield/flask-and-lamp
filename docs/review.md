# Family review before release

This worksheet covers issues #26 and #28–32. It records the boundaries of a pilot. A reviewer still needs to make the release decision.

## Upgrade and reversal

1. Record the current commit, pinned Compose digests, configuration overlays, enabled timers, volume names and app versions privately. Verify the candidate against the reviewed commit and artifacts against independently approved checksums. Use `apksigner verify --print-certs` to compare each signed APK with the last trusted build of the same package. Stop on a mismatch. Preserve signing keys separately and keep household builds private.
2. Export and [restore a classroom copy](recovery.md). Save matching private planner state and keys separately, including DNS links, router keys, service configuration and approval records. Record a fictional lesson, quiz result and two devices' existing approvals. Keep the restored system isolated from household devices and the production router.
3. Stop writes. Use the candidate checkout on the copy with the same project name and configuration. Start the classroom, run `sh tests/smoke.sh`, sign in, compare the recorded work, sign out and restart. Verify an interrupted startup recovers before allowing writes.
4. Upgrade planner, gateway and timer workers together before enabling new controls. Older validators cannot read goals, household scope or Social. Test with matching parent assets. Existing restricted router keys may lack the new commands. Re-pair only on a spare device after documenting and removing its prior rules. Check a second device, ordinary DNS, exceptions, local lessons, approval status and disconnect. Never let two active workers renew one device.
5. If any check fails, keep writes stopped. Stop the candidate without deleting its volumes, retain a protected failure snapshot, then use the prior checkout and its matching pre-upgrade data and keys. Avoid opening migrated data with older binaries. Recheck the score, planner, both devices and credentials before resuming. Resolve changes since the snapshot with the owner. Restoring stale keys can undo revocations. Do not assume Android permits a downgrade or erase app data to force one.

### Check the unsigned parent package

After `android/build.sh --unsigned`, run `python3 tests/parent_package.py` on the reviewed checkout. It compares the packaged planner, bridge, branding and QR decoder notice byte for byte with source. It rejects unexpected entries, including household routes. CI also exercises this rejection on a disposable household build. The printed digest identifies the unsigned input for independent comparison before signing. Keep household Android packages private, including the child build with its certificates.

This check does not verify compiled code, establish copyright permissions or approve a signer. Recheck the signed file separately against the approved certificate and the final distribution checksum. Never publish a household build as the generic pilot.

## Private review

| Boundary | Review with invented data | Retention and recovery |
| --- | --- | --- |
| Portal and classroom | Public practice pages must reveal no personal information. A coach can see every learner in a class. Check two classes and sign out on shared screens. | Keep logins, books, sessions and progress in protected storage. Test both account removal and backup expiry. |
| Parent planner and apps | All authorized parents can see all profiles. Try expired invitations, revocation, lost connectivity, wrong certificates, late responses after sign-out and duplicate requests. | Check private file permissions and locks. Delete old exports independently. Revoke lost credentials before restoring access. |
| Learner app | Enrollment is local. Check an unrelated device cannot act for a learner. Verify no policy details in responses and no app totals with sharing off. | Check withdrawal of permission, stale reports and release of any app suspensions before device reassignment. |
| Router and DNS | Compare addresses, restricted keys, scope, query logging, resolver binding and independent devices. Review what optional cloud services receive before publishing any lists. | Disconnect controls, verify removal and retire unused keys. Retain no query history for the pilot. |
| Delivery and backups | Inventory bundled files, update origins, signing continuity, private routes and encrypted restore. Run a secret scan and inspect the final artifact separately. | Keep recovery keys independent. Check journals, screenshots, temporary files and support exports for disclosures. |

Have a second reviewer record pass, fail or untested for each row. Keep detailed findings and reproductions private, retest fixes and publish only a sanitized decision. A successful automated test does not constitute independent review.

## Source and rights inventory

| Component | Evidence in this build | Remaining review |
| --- | --- | --- |
| Project code, SVG and lessons | No root project license. Original channel entries lack license metadata. | Owner to choose terms separately for software, educational work and artwork. Record authors and permissions before distribution. |
| Classroom and web server | [Kolibri 0.19.5 MIT](https://github.com/learningequality/kolibri/blob/v0.19.5/LICENSE) and [Caddy 2.11.9 Apache 2.0](https://github.com/caddyserver/caddy/blob/v2.11.9/LICENSE) images fetched by digest | Inventory image layers, notices and dependencies before shipping an appliance image. |
| Parent QR decoder | [ZXing Core 3.5.3 Apache 2.0](https://github.com/zxing/zxing/blob/zxing-3.5.3/LICENSE) and [bundled notice](../android/NOTICE) | Compare the packaged notice with the source on every build. |
| Optional domain feeds | [HaGeZi upstream GPL v3](https://github.com/hagezi/dns-blocklists/blob/main/LICENSE), fetched on the server | Keep feeds out of the APK. Check provenance, modifications and distribution obligations before packaging any feed. |
| Three downloaded books | Starter metadata attributes *A Tiny Seed*, *Zanele sees numbers* and *Zenande’s helping hands* to [Book Dash](https://bookdash.org/) under CC BY | Verify exact editions, creators, illustrations and license versions from each book. Keep attribution with any extracts or translations. |
| Screenshots, banners and demo | Portal preview, documentation images, captioned film and any separate working media | Check embedded artwork, voice, soundtrack, font and publication permissions item by item. Unreleased film folders stay separate. |

The above is an inventory for review. It grants no new permissions.

## Independent family pilot

Invite an adult volunteer only after approval. Explain the tasks, the right to stop without giving a reason, the proposed anonymous notes and when notes will be deleted. Obtain agreement before starting. Use a disposable classroom, fictional learners and a spare test device. No children need participate. Collect no names, photographs, audio, screen recordings, account details, addresses or logs.

1. Ask the volunteer to use [first run](first-run.md) without coaching. Have them find the first lesson, submit an answer, check progress and explain the difference between a missing attempt and a low score.
2. Ask them to add and revise a milestone, inspect a second profile, sign out, reopen the classroom and explain who can see the result. Repeat with keyboard only, 200% zoom, narrow display, a screen reader and Android TalkBack where available. Check focus order, announcements and error recovery.
3. Ask which devices a proposed rule would affect and what happens away from home. Use the isolated router or leave it as a draft. Ask them to find recovery instructions and verify one restored score.
4. Record only task, completed unaided or with help, confusing wording, access barriers and suggested change. Stop on any privacy or safety concern. On withdrawal discard notes. At the end remove test apps, credentials, rules, exports, test volumes and temporary keys. Confirm unrelated devices are unchanged.
5. Let the volunteer review the anonymous summary before sharing. Obtain permission to publish it. Prioritize privacy, recovery and access failures ahead of convenience improvements.
