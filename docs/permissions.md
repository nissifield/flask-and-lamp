# Printing, sharing and contributing

## Owner decision record

On 29 December 2026 the repository owner approved the following terms for the rights they hold in Flask and Lamp. They apply from the first revision carrying these notices, including later revisions that retain them. [Issue #29](https://github.com/nissifield/flask-and-lamp/issues/29) tracks the implementation. Copyright © 2026 Flask and Lamp contributors. Individual contributors retain their rights.

| What you have | Applicable terms |
| --- | --- |
| Original software, including the portal, planner, offline tools, Android clients, classroom helpers, scripts, tests and build configuration | [GNU Affero General Public License version 3 only](../LICENSE) (`AGPL-3.0-only`) |
| Original documentation and teaching material, including lessons, questions, answer guides, worksheets, printables and original translations | [Creative Commons Attribution-ShareAlike 4.0 International](../LICENSES/CC-BY-SA-4.0.txt) (`CC-BY-SA-4.0`) |
| Project name, logos, branding and artwork, photos, screenshots, video, narration and other media | No separate permission or trademark licence granted here. Check individual notices and ask about unclear uses. |
| External software, books, fonts, scripture quotations, channels, images and other borrowed material | Each item keeps its own terms. A link, download or inclusion in a kit does not relicense it. |
| Learner work, family notes, accounts, backups and credentials | Outside the project licences. Keep private. |

In mixed files, the program code, interface markup and styles follow the software terms. The original teaching or documentation text follows the content terms, including when embedded in HTML, a data file or a generated PDF. Keep third-party credits with the relevant parts. Neither licence offers a warranty. The two licences apply to different material. They do not give a choice of terms for the same work.

## Print or adapt a lesson

You can print, copy, translate, adapt and sell the covered teaching material. When sharing, credit the creators, retain supplied notices and source links, link to [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and identify changes, including previous changes. Share adaptations under CC BY-SA 4.0 or permitted compatible terms. Do not impose extra restrictions or technological barriers to the licensed rights. Do not imply endorsement.

For example, a tutor who shortened a worksheet could include this credit.

> Adapted from *A picnic for everyone* by Flask and Lamp contributors, [original worksheet](https://github.com/nissifield/flask-and-lamp/blob/main/materials/practice/picnic-for-everyone.pdf), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Shortened the instructions and added a drawing space.

Find the edition in the [materials list](../materials/README.md). Keep the printable [credits sheet](../CREDITS.html) with individual pages that lack their own notice. Both updated kits include the sheet and both licence texts. Check the edition of any quoted text and embedded fonts separately. For uncertain items, [ask about the title, page and intended use](https://github.com/nissifield/flask-and-lamp/issues/116). Omit names and private records.

## Use or provide the software

You can run the original software privately, including on a family network. Get source from the [repository](https://github.com/nissifield/flask-and-lamp) at the exact revision used. In a checkout, run `git rev-parse HEAD` to identify it. Keep your own changes and build instructions with the source. A moving branch link alone cannot identify a modified build.

- When sharing software, preserve the required notices and licence. Mark modifications and dates. License covered modifications under AGPLv3. When distributing binaries, provide Corresponding Source in a way allowed by section 6, including required scripts and, where applicable, installation information.
- If you modify the program and users interact with it remotely over a network, prominently offer those users the Corresponding Source of your version over the network at no charge under section 13. Include a working source link for that version. Do not include private data, secrets or household settings in the source.
- Paid support and hosting are possible. Check the [full terms](../LICENSE), including source obligations, before offering a service, app or appliance. Review other components separately.

## Before accepting a contribution

Identify the contributor’s own parts, the applicable licence for each part and any employer, publisher or co-author approval needed. Contributions are welcome under the applicable project terms. No copyright assignment or additional commercial relicensing right is requested. See [GitHub’s contribution terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#6-contributions-under-repository-license).

Record third-party creators, revisions, permissions, changes, attribution and any AI assistance on the pull request. Check older contributions separately. Keep sensitive documents private. Hold or omit material with unresolved rights and seek qualified advice for unclear combinations.

## Check a distribution

For [#116](https://github.com/nissifield/flask-and-lamp/issues/116), record the branch, commit, package and intended use. Compare the final bytes with the reviewed sources, list notices and source obligations, and have another reviewer repeat the check. If one permission is missing, hold that route or exclude the affected item and retest.

- **Offline packs and print.** Compare each ZIP with the same revision’s files. Check credits offline, then inspect the actual printed page. The cover sheet is a source locator. Page-level notices, translation permissions and exact font versions remain under review.
- **Portable ZIP.** [Check the actual bundle](rights-register.md#check-a-portable-classroom-zip) against the reviewed revision and record each container and layer before inspecting its contents.
- **Classroom.** Review the [three downloaded books and their creators](family-appliance.md#book-dash-credits) against the installed language and edition. Distinguish a download at setup from redistributing a copy. Check the [pinned containers](../compose.yaml), their layers and nested dependencies separately.
- **Apps.** The parent build includes ZXing Core. Compare [its notice](../android/NOTICE) with the copy inside the actual APK and review the rest of the build separately.
- **Hardware.** Review the exact OS, firmware, router, image, apps, preloaded content and supplier terms. Verify that offline recipients can access the necessary notices and source. No hardware package has been cleared.

The [rights register](rights-register.md) tracks this candidate. The Australian kit differs between branches. Repeat the review for each release.

### Repeat the offline checks

From the repository root, run `python3 tests/review_inventory.py`. This uses Python and Git to check the current commit, including catalogue links, credits, licences and both ZIPs. Local edits are excluded.

For a print review, install Poppler utilities and Ghostscript on your test computer and run `python3 tests/print_editions.py`. It renders the committed sheets without sending a print job. Check each flagged page against the source. The comparison covers paper sizes, visible clearance, searchable text, embedded font families, A4 and Letter wording, week order and a sample of learner and adult separation. Different line wrapping in the year map is compared by words per page.

For the [Willow Bend correction](../materials/README.md#replacement-page-for-willow-bend), reproduce the learner pack from the [source revision](https://github.com/nissifield/flask-and-lamp/tree/6714a833af40a922b0eee92a54b3a09e5f594bc1/portal). In Chromium 161 choose the full term, learner pack, US Letter and low ink. Save a tagged PDF at actual size without browser headers, footers or background graphics. Compare page 3 against the A4 copy and keep the adult guide separate.

These checks leave physical output, screen-reader reading order, independent educational review and permission decisions open. Record the tested commit and tool versions with any findings.
