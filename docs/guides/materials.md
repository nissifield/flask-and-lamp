# Choose and print teaching materials

[All guides](README.md) · Family Preview RC2

Start with the skill you want to see. For example, can the learner compare two measurements and explain the difference? Choose one task, try it and decide what would help next.

## Find a printable project

1. In the extracted RC2 folder, open `docs/year-map.html`. Choose a project and week. The four ten-week projects are aimed at ages 7–10. Check the starting skill and materials before choosing by age.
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

Practise in a separate planner using the fictional file `portal/sample-provider.json`. Before using an existing planner, [back it up](recovery.md) and check [version compatibility](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/upgrade.md).

1. In **Provider library**, select the file and choose **Preview pack**. Review the publisher, edition, permissions and lesson. Preview checks the file format. Confirm the source yourself.
2. Cancel if unsure. To keep the pack, confirm and choose **Save pack locally**. Keep the original file and matching guide.
3. Open a lesson and choose **Print learner sheet**. To add it to a saved week, choose **Plan this lesson**. Check the learner, date and materials before adding it.

Educators can use the [publisher guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/provider-format.md) to prepare a pack. Keep answer keys and learner records out of it.

[Parent guide](parent.md) · [Educator guide](educator.md)
