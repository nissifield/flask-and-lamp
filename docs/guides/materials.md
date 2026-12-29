# Choose and print teaching materials

[All guides](README.md) · Family Preview RC2

Use the sample lessons, PDFs and assessments for demonstration only. Check the files, editions and print settings with fictional work. Choose your own resources for teaching.

## Find a printable project

1. In the extracted RC2 folder, open `docs/year-map.html`. Choose a project and week. Check the starting skill and materials. The four ten-week examples suggest ages 7–10.
2. Open `materials/terms`. For the first project, choose `willow-bend-learner-a4.pdf` for the learner and `willow-bend-teaching-guide-a4.pdf` for yourself.
3. Match the activity code in both files. Preview the selected pages and print one copy. Check that questions and answer spaces fit. Keep teaching notes and answers separate.
4. If siblings are working together, try the [bridge activity](educator.md). Each learner can show a different skill. Record each response separately.

**No printer?** Read the task together. Use a notebook, drawing or spoken response. Note the date, the activity code and any help you gave.

## Prepare a paper assessment

On the running classroom’s home page, choose **Print starter review**. Choose **Questions only** if the learner already has the readings. Select **Larger type** if helpful. Choose **Print or save PDF**, match A4 or US Letter in the print settings and check the last question.

For a matching answer guide, an adult can run this command from the RC2 folder on a private computer.

```sh
python3 classroom/assessment.py
```

Open the folder shown in the terminal. Give the learner only the learner pages from `learner.html`. Open `guide.html` privately and enter the edition code from the learner’s copy. If it does not match, find the guide for that edition before marking.

The paper review does not submit a classroom quiz. A coach may have edited a digital assignment. Check the actual questions before comparing results. See [paper review options](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/assessment.md).

## Try an educator’s lesson pack

To prepare your own resource for a family, [design the learner copy and check its printout](../provider-design.md).

Start a [separate practice planner](parent.md#plan-and-adjust-next-week) and use the fictional file `portal/sample-provider.json`. Before using an existing planner, [back it up](recovery.md) and check [version compatibility](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/upgrade.md).

1. In **Provider library**, select the file and choose **Preview pack**. Review the publisher, edition, permissions and lesson. Preview checks the file format. Confirm the source yourself.
2. Choose **Clear** if unsure. To continue, tick the confirmation and choose **Save pack locally**. Keep the original file and matching guide.
3. Under **Saved packs**, open a lesson and choose **Print learner sheet**. To add it to a saved week, choose **Plan this lesson**. In RC2, copy the title and reference before changing **For whom?**. Changing the learner clears both. Check the activity, learner, reference and day before **Add to week**.

Educators can use the [publisher guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/provider-format.md) to prepare a pack. Keep answer keys and learner records out of it.

[Parent guide](parent.md) · [Educator guide](educator.md)
