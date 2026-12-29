# Use your own learning materials

The included lessons, worksheets, PDFs and assessments demonstrate the software. Use made-up learner records to try the preview. Choose your own material for teaching and grading.

| What you have | Where to use it |
| --- | --- |
| A book, worksheet or PDF | [Plan on paper](#start-on-paper) or [add a reference](#start-with-an-empty-week). Keep the original file separately. |
| A provider’s lesson pack or collection | [Import the JSON file](#import-a-lesson-pack) into the private planner. |
| A Kolibri channel | [Add digital resources](#start-with-an-empty-digital-classroom) to the classroom. |

## Start on paper

Print the [blank family week](../materials/planning/family-week.pdf). Write down a goal, your activities, what you need and when to review the work. No installation or login is needed.

## Start with an empty week

The weekly planner and lesson importer are in [Family Preview RC2](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2) and this development preview. You can try the planner without a classroom.

1. Use a separate test computer or Linux account. A different folder alone can still open existing plans. For RC2, extract the [whole ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc2.zip).
2. With Python 3.10 or newer, run `python3 parent/dashboard.py` from the project folder. Keep the terminal open. Open the private link within five minutes.
3. Under **Household**, enter a made-up profile name and choose **Add profile**. Open **Plan my week → Set dates and choose a starting plan**.
4. Set the dates, choose **Empty week**, then **Preview week**. **Save this week** replaces the working week for the whole household. Back up any plan you want to keep first.
5. Open **Add an activity or record a new experience**. Choose **For whom?** first. Enter your activity. Under **Materials or resource reference**, enter a title and page number. Choose a day and **Add to week**.

An empty week leaves the sample plans available in the menu. It does not change classroom resources.

## Import a lesson pack

Use **Provider library** in the private planner. The importer accepts compatible JSON files up to 128 KiB. Download the file first. It cannot import a repository address, folder, ZIP or PDF.

1. Obtain a [compatible file](provider-format.md) from a trusted source. On GitHub, open the JSON file and choose **Download raw file**. For practice, use `portal/sample-provider.json` in the project folder.
2. Choose the file or paste its contents. Choose **Preview pack**. Check the edition, lessons and permissions. Confirm the publisher independently. A format check cannot verify identity.
3. For a collection, tick only the units you want. Choose **Clear** to cancel. To continue, tick the confirmation and choose **Save pack locally**. Keep the original and its matching private guide.
4. Expand the pack and lesson under **Saved packs**. For a printable edition, choose **Print learner sheet** in a browser or **Plan this lesson**. Check the learner, title, reference and day before **Add to week**.
5. Check the week, then **Sign out**. Everyone with access to the planner can see saved packs.

**Changing learners.** In RC2, changing **For whom?** clears the activity title and reference. Copy both first. In this development preview, an unchanged pack title and reference stay together when you switch learners. Editing either field before switching clears both on the switch.

**Replacing a pack.** Keep the original file for earlier reprints. The library stores one edition per ID, up to 12 packs or units and 256 KiB in total. Use **Undo last library change** in the same session if needed.

## Start with an empty digital classroom

Use [blank classroom setup](setup-reference.md#set-up-a-blank-classroom-manually-instead) on a fresh installation. This skips starter accounts and lesson imports. The public examples remain visible. Import channels in Kolibri under **Device → Channels → Import**. The classroom and private planner have separate libraries.
