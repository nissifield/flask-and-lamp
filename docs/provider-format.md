# Publish an offline curriculum

An educator can prepare one small JSON file, check it locally and distribute it directly to a family. The family can inspect it before importing it. No hosted account, marketplace, payment system or contact with a tutor is needed to use the file. The [paper bridge example](../portal/sample-provider.json) contains two fictional lessons.

## Prepare a pilot edition

Use Python 3.10 or later. Run from the project folder. The following commands create a new private folder and leave existing files intact.

```sh
work=$(mktemp -d "$HOME/lesson-edition.XXXXXXXX")
cp portal/sample-provider.json "$work/source.json"
python3 classroom/provider.py inspect "$work/source.json"
python3 classroom/provider.py build "$work/source.json" "$work/paper-bridges.json"
python3 classroom/provider.py inspect "$work/paper-bridges.json"
```

For your own edition, edit the source copy before building. Replace the fictional publisher and rights statement with your organisation’s approved wording. Pilot a complete lesson without devices or specialist materials. Check the goal, instructions, expected work and feedback. Keep lesson IDs stable between editions. Increment the version whenever you change content and give each exported file a distinct name.

Only the **built curriculum JSON** is for distribution. Choose a trusted distribution channel and verify the publisher independently. The publisher field is supplied by the author. The format does not authenticate an organisation or check distribution rights. Anyone holding the file can read the content.

## Schema 1

A standalone pack uses the fields below. A collection unit adds the publication details described later. Supply every list even when empty. Use UTF-8 JSON, at most 128 KiB for both the input and its compact edition. All text is printable single-line plain text. Keep each handbook, file attachment, private answer guide and learner record separate.

| Curriculum field | Expected content |
| --- | --- |
| `schema` | Integer 1 |
| `id` | Stable ID beginning with a lowercase ASCII letter, followed by lowercase ASCII letters, digits or hyphens. Up to 64 characters |
| `version` | Three non-negative numbers separated by dots, such as `1.0.0`. Up to six digits each, with no leading zeroes |
| `publisher` | Provider name, up to 100 characters |
| `title` | Curriculum name, up to 160 characters |
| `rights` | Approved attribution and terms for use, printing and sharing, up to 500 characters |
| `lessons` | Ordered list of 1–100 lessons |
| `tutoring` | Up to 12 optional descriptions, each up to 400 characters |

| Lesson field | Expected content |
| --- | --- |
| `id` | Unique within the curriculum. Same ID rules as above |
| `title` | Up to 160 characters |
| `objective` | Observable learning outcome, up to 400 characters |
| `instructions` | A self-contained task with any offline fallback, up to 4,000 characters |
| `materials` | Up to 30 descriptions of needed supplies, each up to 200 characters |
| `assessment` | Up to 25 learner-facing prompts in fixed order, each up to 600 characters |

Describe optional tutoring in general terms. Adults arrange any contact through an independently verified channel. The format carries no scheduling, payment, advertising or tracking code. Validation rejects unknown fields, duplicate keys, malformed values and common signs of markup, links, contact information, secrets and labelled learner records. Ordinary names, unlabelled answers and sensitive prose can still pass validation. Have a second adult read the entire file before sharing.

## Make a private marking guide

Generate an empty response template from the exact edition. Keep the file outside Git and the portal.

```sh
python3 classroom/provider.py template "$work/paper-bridges.json" "$work/private-answers.json"
```

In the private file, leave the edition identifier and lesson IDs unchanged. Fill each empty string with a worked solution or marking criterion in prompt order. Use up to 1,200 characters per note. For a question about the stronger bridge, a useful marking note might be “Look for a comparison between two counts and one condition kept the same.” Leave empty lists unchanged for lessons with no questions. Keep the entire private file within 128 KiB.

```sh
python3 classroom/provider.py guide "$work/paper-bridges.json" "$work/private-answers.json" "$work/guide.html"
```

Open the resulting HTML on a trusted adult computer. Print it separately and store it with the matching edition. Changed prompts or a mismatched edition will fail validation. This comparison checks that the template matches the content. It does not verify author identity. Never give learners the private template or completed guide.

Run `python3 tests/provider.py` to rehearse validation, revision handling, guide generation and refusal to overwrite an existing file.

## Publish and correct a collection

The [original bridge collection](../portal/sample-collection.json) and [correction](../portal/sample-collection-correction.json) are a fictional pair. Each is one UTF-8 file within the same 128 KiB input and compact size limits. Older standalone schema 1 files still work. Use the [five-minute rehearsal](provider-pilot.md) with invented work only.

| Field | Contract |
| --- | --- |
| Collection | Exactly `schema` set to `"collection-1"`, stable `id`, `publisher`, `title` and ordered `units`. Use the same text limits and ID rules as a standalone pack. |
| Units | 1–12 schema 1 packs with distinct IDs, the same publisher and one extra `publication` object each. Each has its own version, rights, lessons and optional tutoring descriptions. |
| Publication | Exactly `collection` matching the collection ID, `prerequisites` listing unique earlier unit IDs, `print` as a Boolean and `changes` as an ordered list of 1–30 entries. A prerequisite is advice. The family can already have covered it elsewhere. |
| Changes | Each entry has exactly `version` and a plain-text `note` of up to 240 characters. Increase version numbers and append a note with each change. Preserve the earlier history. End with the supplied unit version. |

Keep unit and lesson IDs stable. For a correction, edit the affected unit, increment its version and append a clear note. Leave the other units alone. Keep original files and guides under separate filenames. Example commands use the private work folder created above.

```sh
python3 classroom/provider.py build portal/sample-collection.json "$work/original.json"
python3 classroom/provider.py build portal/sample-collection-correction.json "$work/corrected.json"
python3 classroom/provider.py inspect "$work/original.json"
python3 classroom/provider.py inspect "$work/corrected.json"
python3 classroom/provider.py template "$work/original.json" "$work/notes-100.json" --unit bridge-evidence
```

Fill the private notes **by hand** as above. To reprint the earlier edition after a correction, run both commands against the original file. Use a fresh destination for each run. The planner stays on the new version.

```sh
python3 classroom/provider.py worksheet "$work/original.json" "$work/learner-100.html" --unit bridge-evidence
python3 classroom/provider.py guide "$work/original.json" "$work/notes-100.json" "$work/adult-100.html" --unit bridge-evidence
```

Prepare a new template for the corrected file before marking that edition. Do not reuse old notes with a new file. Compare the identifiers, version and edition code on the reprinted worksheets and separate guide. The code is the SHA-256 digest of the compact, sorted-key UTF-8 unit with a trailing line break. An editor can read it using `inspect`. A parent can see it in the collection preview. Ask a known publisher representative for a separate trusted list of codes and permission terms. A matching code identifies content. The name in the file cannot establish authorship.

## Review a family import

In **Provider library** preview the collection, examine each lesson and its history, and select only the units needed. Review any changed fields or removed lessons. All worksheets in a replaced unit gain the new edition label. Identical saved units are skipped when other units are available. Duplicate-only files, older or conflicting editions, changes to past notes and publisher or collection conflicts are rejected. Select **Clear** to cancel before saving. The library holds up to 12 units or packs and 256 KiB in the private planner. The latest library change can be undone in the same signed-in session. The planner leaves prior work, marks and weekly activity references as recorded.

For screen-only editions, set `print` to `false`. The planner hides lesson printing, sheet saving and scheduling, and the publisher tool refuses printable worksheets and guides. These controls cannot prevent copying the original file. Even when printing is enabled, the adult must check permitted recipients, copy counts, reprints and distribution terms.

Where a saved printable lesson offers tutoring, choose the learner and teaching period first. **Ask a tutor about this lesson** prepares a single question in the private handover. No evidence is selected initially. Select the minimum necessary records, check the preview for identifying free text and share only through an independently verified, supervised arrangement. Record any returned paper feedback manually as **Reviewer comment**. Nothing is sent or graded by the planner.
