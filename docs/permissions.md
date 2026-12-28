# Printing, sharing and contributing

**Decision pending** · The project has no blanket licence for its original software or teaching materials. This page records what still needs a decision. It grants no new permissions. A public repository allows people to read and discuss the work. Check [GitHub’s licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) before assuming broader rights.

## Find a particular resource

1. Find the title, edition and paper size in the [materials list](../materials/README.md). Note the page or activity and whether you used the learner or adult copy.
2. In either new offline kit, extract the folder and open **CREDITS.html**. Print that page as a cover sheet and record the source. Older kits and individual PDFs may lack the sheet. The current [source copy](../CREDITS.html) can also be saved and opened locally.
3. Check the item’s notices and any permissions you already have. For an unclear case, [ask about the title and intended use](https://github.com/nissifield/flask-and-lamp/issues/29). Leave out names, learner work and private correspondence.

| I want to… | What to check first |
| --- | --- |
| Print a worksheet at home | Find the edition’s printing terms. Ask the rights holder if permission for your use is unclear. |
| Translate a lesson, send a pack to another family or use it in a paid class | Check permission to adapt, copy and distribute each part for that use. While waiting, point others to the public resource page. |
| Share an authorised adaptation | Keep required credits, notices, source and licence links. Identify changes and any applicable sharing terms. Check separately supplied pictures, text and fonts. |
| Offer a correction | Share the page reference and reasoning in your own words. For a patch, follow the contributor steps below. |
| Supply an app, service or preloaded device | Review the exact build and distribution method separately. Include dependencies, notices and matching source where required. |

A useful credit records **title and edition · creator and role · source · licence and link · changes**. Keep the full notice where required. A credit cannot replace permission.

## Before accepting a contribution

Review and testing can continue while terms are pending. For work proposed for inclusion, record the following against the pull request. Keep contracts, legal names where sensitive and private permissions outside GitHub.

- Identify the files and the contributor’s own parts. Separate executable code from lesson text even in one HTML file. Identify any employer, co-author, publisher or other rights holder whose approval is needed.
- For each borrowed part, record its source revision, creator, licence or permission evidence, changes and required credit. Record any AI assistance, the material reviewed and any uncertainty over rights.
- Agree which uses are permitted, including modification, distribution and commercial use. Obtain confirmation from an authorised person for each scope before merging. Record a non-sensitive decision reference, reviewer and date. Hold or remove unresolved parts.
- After a licence is adopted, check the notice applicable to that submission, any separate agreement and [GitHub’s contribution terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#6-contributions-under-repository-license). Reconcile earlier contributions separately.

## Owner decision record

| Scope | Proposed boundary | Owner decision and date |
| --- | --- | --- |
| Original software | Original executable code, tests, build scripts and technical instructions. Exclude third-party code and lesson content. | Pending |
| Original teaching material | Original activities, worksheets, assessments, adult guides and translations with confirmed rights, in source and print. | Pending |
| Other content | Branding, artwork, photos, demonstrations, narration, quotations, embedded fonts and downloaded resources. | Review individually |
| Household records | Learner work, family evidence, accounts and backups. | Excluded from project distribution |

The repository owner records the chosen terms and version, effective revision, authorised rights holder, contributor permissions, exceptions and date for each approved scope in [#29](https://github.com/nissifield/flask-and-lamp/issues/29). Git history helps locate contributions but cannot establish ownership. Get qualified advice where rights, mixed formats or conflicting conditions are unclear.

### Choices for discussion

- **Software.** [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) supports commercial redistribution, includes an express patent grant with conditions and requires preservation of relevant notices and marking changed files. [MIT](https://choosealicense.com/licenses/mit/) offers a shorter notice-based option. [GPLv3](https://choosealicense.com/licenses/gpl-3.0/) adds reciprocal licensing and corresponding-source requirements when covered software is distributed. All three allow commercial use.
- **Teaching.** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en) allow printing, adaptation and commercial sharing with attribution, change notices and other conditions. ShareAlike adds compatible licensing requirements for shared adaptations. If paid reuse should require separate permission, review the [noncommercial definition](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en) against tutoring and co-op examples first. [Creative Commons grants cannot simply be withdrawn](https://creativecommons.org/faq/) from compliant recipients.

## Check a distribution

For [#116](https://github.com/nissifield/flask-and-lamp/issues/116), record the branch, commit, package and intended use. Compare the final bytes with the reviewed sources, list notices and source obligations, and have another reviewer repeat the check. If one permission is missing, hold that route or exclude the affected item and retest.

- **Offline packs and print.** Compare each ZIP with the same revision’s files. Check credits offline, then inspect the actual printed page. The cover sheet is a source locator. Page-level notices, translation permissions and exact font versions remain under review.
- **Classroom.** Review the [three downloaded books and their creators](family-appliance.md#book-dash-credits) against the installed language and edition. Distinguish a download at setup from redistributing a copy. Check the [pinned containers](../compose.yaml), their layers and nested dependencies separately.
- **Apps.** The parent build includes ZXing Core. Compare [its notice](../android/NOTICE) with the copy inside the actual APK and review the rest of the build separately.
- **Hardware.** Review the exact OS, firmware, router, image, apps, preloaded content and supplier terms. Verify that offline recipients can access the necessary notices and source. No hardware package has been cleared.

The [development rights register](https://github.com/nissifield/flask-and-lamp/blob/development/family-roadmap/docs/rights-register.md) tracks that branch’s candidate. The Australian kit differs between branches. Repeat the review for each release.
