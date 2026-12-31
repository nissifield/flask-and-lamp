# Publish an offline lesson pack

Start with [Design learning packs for paper and screen](provider-design.md) to choose a format, prepare a repository listing and check the learner copy before sharing.

Give a family a single lesson pack or a collection of units. Families can inspect the file before importing it. The [paper bridge example](../portal/sample-provider.json) is for demonstration only.

**Parents** can go straight to [reviewing a pack](#review-a-family-import). **Publishers** can use the commands below. These tools work with local files. They do not follow repositories, verify an author or handle payments.

For optional USB sharing, see [Take free resources to another computer](free-resources.md) and the [publisher and reviewer checks](free-source-review.md). These require a separate signed catalogue and local approval.

## Prepare a pilot edition

Use Python 3.10 or later. Run these commands from the project folder in the same terminal. Keep the private work folder outside Git and shared storage. Each output needs a new filename.

```sh
work=$(mktemp -d "$HOME/lesson-edition.XXXXXXXX")
cp portal/sample-provider.json "$work/source.json"
python3 classroom/provider.py inspect "$work/source.json"
python3 classroom/provider.py build "$work/source.json" "$work/paper-bridges.json"
python3 classroom/provider.py inspect "$work/paper-bridges.json"
```

For your own edition, edit the source copy before building. Use the approved publisher name and rights statement. Keep lesson IDs stable and increase the version when content changes.

**Share only the built JSON file.** Anyone holding it can read its contents. Keep private notes, guides and records out of the distribution folder.

## Schema 1

A standalone pack uses the fields below. A collection unit adds the publication details described later. Include every field. Use empty lists only where allowed. Both the UTF-8 JSON input and its compact edition must fit within 128 KiB each. Use one line of non-blank, printable text per string. Keep attachments separate.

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

Describe tutoring in general terms. Adults arrange contact separately. The validator rejects unknown fields, duplicate keys and common signs of links, markup, credentials and personal records. Ordinary names, answers and sensitive details may still pass. Ask a second adult to review the whole file before sharing.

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

Prepare a new template for the corrected file before marking that edition. Do not reuse old notes with a new file. Compare the identifiers, version and edition code on the reprinted worksheets and separate guide. The code is the SHA-256 digest of the compact, sorted-key UTF-8 unit with a trailing line break. An editor can read it using `inspect`. A parent can see it in the collection preview. Ask a known publisher representative for a separate trusted list of codes and permission terms. A matching code identifies content. Confirm the publisher independently.

## Review a family import

1. In the [private planner](parent-planner.md#open-a-private-session), choose a downloaded JSON file in **Provider library** and select **Preview pack**. Check the publisher, rights, each lesson and any changes. Select only the units you need. **Clear** cancels before saving.
2. Tick the confirmation and choose **Save pack locally**. New worksheets from a replaced unit show its new edition. Existing downloads and printouts stay unchanged. Saved work, marks and weekly references stay as recorded.
3. Use **Undo last library change** in the same session to reverse the latest library change. Keep the original files and matching guides for earlier reprints.

### If the import stops

- **Already saved.** The planner skips identical units if the collection also offers new or updated units. It rejects a file containing only duplicates.
- **Conflicting edition.** Check for reused IDs, older versions, changes to past correction notes or a different publisher or collection. Keep the current file and check with the publisher before replacing anything.
- **Library full.** The private library stores one edition per pack ID. It allows up to 12 units or packs and 256 KiB in total. Keep independent copies before removing a pack.
- **Screen review only.** A collection unit with `print` set to `false` has no print, sheet download or scheduling controls. The publisher tool also refuses printable worksheets and guides. These controls cannot prevent copying a readable file. Check permitted recipients, copy counts and reprint rights separately.

### Ask a tutor

For a saved printable lesson with tutoring, choose the learner and teaching period first. **Ask a tutor about this lesson** opens a private handover with no records selected. Select only the necessary work, check the preview and share privately through a verified adult. Record feedback as a **Reviewer comment**. Nothing is sent or graded automatically.
