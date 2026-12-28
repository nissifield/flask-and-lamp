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

Each object must contain exactly the fields below. Supply every list even when empty. Use UTF-8 JSON, at most 128 KiB for both the input and its compact edition. All text is printable single-line plain text. Keep each handbook, file attachment, private answer guide and learner record separate.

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
