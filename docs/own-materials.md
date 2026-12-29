# Use your own learning materials

The included lessons, worksheets, PDFs and assessments demonstrate the software. They are not intended for teaching or grading. Use fictional learners and practice records in the preview.

## Start on paper

Print the [blank family week](../materials/planning/family-week.pdf). Write down a goal, your own activities, what you need and when to review the work. No installation or login is needed.

## Start with an empty week

The weekly planner and lesson pack importer are in [Family Preview RC2](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2). The copy on `main` does not include these tools. You can try the planner without setting up a classroom.

1. Use a separate test computer or Linux account with no existing planner data. Extract the [RC2 ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc2.zip). A different folder alone does not separate saved plans.
2. In the extracted folder, run `python3 parent/dashboard.py` with Python 3.10 or newer. Keep the terminal open. Open the private link printed in the terminal within five minutes. [More about private sessions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#open-a-private-session).
3. Under **Household**, enter a fictional name and choose **Add profile**. Open **Plan my week → Set dates and choose a starting plan**.
4. Choose your dates and **Empty week**, then **Preview week**. Check the sheet before choosing **Save this week**. Saving a new week replaces the working week. Keep a copy first if you need it.
5. Open **Add an activity or record a new experience**. Choose who it is for first. Enter your activity and a reference such as a book title and page number. Choose a day and **Add to week**.

The sample plans remain available in the menu. An empty week adds none of their activities.

## Import a lesson pack

Use the RC2 planner above. A pack is a small JSON file containing lesson instructions, goals, materials and optional questions.

1. Get a [compatible JSON pack](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/provider-format.md) from an educator you trust. If it is in a GitHub repository, open the JSON file and choose **Download raw file**. You can also [try the fictional sample](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/portal/sample-provider.json).
2. In **Provider library**, choose the file or paste its contents. Choose **Preview pack**. Nothing is added to your library yet.
3. Check the source, edition, permissions and every lesson. The format check cannot verify the author. Choose **Clear** to cancel, or tick the confirmation and choose **Save pack locally**.
4. Under **Saved packs**, expand the pack and a lesson. Choose **Print learner sheet** or **Plan this lesson**. The latter fills in a draft for shared work. Check the learner, title, reference and day before choosing **Add to week**. Changing **For whom?** clears the title and reference, so copy them first.
5. Check the week, then **Sign out**. Everyone with access to this planner can see its saved packs. Keep learner records and private answer guides out of pack files.

The planner reads compatible files up to 128 KiB. It does not sync a repository or import a folder, ZIP, PDF or web address. For an ordinary worksheet, keep the file separately and put its title and page in **Materials or resource reference**.

## Start with an empty digital classroom

Follow [blank classroom setup](setup-reference.md#set-up-a-blank-classroom-manually-instead) on a fresh installation. This skips starter accounts and imported lessons. The public examples remain visible. Kolibri uses its own channels. Saving a pack in the planner does not add it to Kolibri.
