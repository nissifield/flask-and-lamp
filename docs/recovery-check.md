# Did the records come back?

**Fictional recovery rehearsal only.** Use a separate test installation. Keep this sheet private. Never write passwords, personal details, network addresses or key material here. [Pilot approval and consent](family-trial.md#before-inviting-anyone) are required before involving another family.

Start with the [backup inventory](recovery.md#where-are-our-records). Use the same software revision for the copy and restore. Keep the expected and actual values on private paper. You can also [mark the 16 results offline](recovery-check.html) in your downloaded copy. Print before leaving the page if you need a record. The page saves no answers.

## Before copying

Prepare these examples on the test computer. Use the [family week](parent-planner.md#plan-a-family-week), [offline organiser](evidence-review.html) and [starter classroom](first-run.md). The two planner profiles and the classroom account are separate. For this rehearsal only, **Sample Learner** represents Alex. Sam has a separate planner profile and evidence file. No classroom link is created by the planner. Use made-up drawings. The sample lesson and quiz demonstrate recovery only.

1. Make one paper copy of this sheet per run. Check each expected value on the source and correct the **Before** column if needed. Leave **After** blank. Keep the sheet away from the computer and the backup drive.
2. Save Tuesday’s week as text **before** moving the activity. Save the changed week in the planner. Protect the original text file separately. Save a separate encrypted `.lamp` file for each learner. Include Alex’s picture. Check both copies reopen before closing the tabs. Keep the original drawing file separately.
3. If using encrypted subject or worksheet drafts, save one file of each type used. Record one expected answer per draft on private paper. For a worksheet, note the saved location and an answer from both the application and progress drafts. For the [family portfolio](educator-demo.html), choose Victoria, enter Alex as the learner reference and “Blue folder” as a private note. Save an encrypted draft. Keep passphrases separately.
4. Save two separate DOCX files, one containing “Draft A” and one containing “Draft B”. For Alex, [record both Office attempts](office-start.html#record) as **Try 1** and **Try 2** respectively. Keep both files. A planner fingerprint cannot restore either document.
5. [Check separate files](recovery.md#check-separate-files). Make one private receipt for both evidence files, the drawing, original plan, saved drafts and both Office files. Note each number, learner and attempt privately. Keep the receipt apart from the copies.
6. [Make the three encrypted copies](recovery.md#make-the-three-copies). Preserve the independent receipt, public certificate and separate files. [Verify the three copies](recovery.md#check-the-three-copies-before-restoring) before staging. Keep the original computer off and unavailable during the comparison.

## On the isolated replacement

Follow [Stage on a replacement host](recovery.md#stage-on-a-replacement-host) and [Isolated comparison](recovery.md#isolated-comparison). Stop on any failed key, trust or staging check. Mark unfinished rows **unchecked**. Never bypass a warning to complete this sheet.

Check the copied files against your independent file receipt. A missing or changed file keeps its row incomplete. A match still needs the checks below.

For each row record what actually opened, then mark **match**, **different**, **missing** or **unchecked**. The numbers follow `python3 -B classroom/family_restore.py compare`. Enter `y` for a match. For rows 14–16, check every version used. Mark **unused** and enter `y` only if you confirmed nobody used that type. Press Enter for every other result. The command does not save your answers.

| # | Before · expected on the test copy | After · found and result |
| --- | --- | --- |
| 1 | The key holder can open all three copies and both evidence files away from the old computer. | |
| 2 | Both HTTPS ports pass with the saved public certificate. | |
| 3 | Alex’s goal is to compare lengths. Sam’s is to explain a drawing. | |
| 4 | The separate text copy shows the bridge activity on Tuesday 3 March 2026. | |
| 5 | The working week shows the bridge moved to Thursday 5 March. Friday 6 March still has an unfinished walk. | |
| 6 | Alex has two paper attempts, Sketch A on 5 March and Sketch B on 6 March. | |
| 7 | Alex’s observation says “Used a ruler”. The private planner note says “Blue folder”. Neither belongs to Sam. | |
| 8 | Alex’s bridge and Sam’s drawing reopen from separate evidence files. Neither has anything selected to print. | |
| 9 | Alex’s evidence shows a small picture captioned “Folded span”. | |
| 10 | Open the full drawing referenced as `span.png` from the separate original files. A small embedded picture cannot pass this check. | |
| 11 | Sample Learner belongs to Family. The Good Samaritan activity shows completion. Open the book Zenande’s helping hands. | |
| 12 | The coach report for Sample Learner shows 50% on “Who is my neighbor?” Replace 50% with the score you observed before copying. | |
| 13 | Check access, saved logins, sessions, settings and any optional devices against the private inventory. Keep workers disabled. | |
| 14 | Reopen each `.lamp-plan` and `.lamp-state` separately. Check the saved answers and location against the private list. Record **unused** only for types you confirmed nobody used. | |
| 15 | Reopen each `.lamp-family` file separately. Check Alex, Victoria and the private note “Blue folder”. Print selections should be clear. | |
| 16 | Reopen Alex’s two editable Office files (DOCX). **Try 1** shows “Draft A” and **Try 2** shows “Draft B”. [Match each copy to its attempt](recovery.md#check-office-files). Mark **unused** only if confirmed. | |

**Any missing, different or unchecked item means incomplete recovery.** Keep the old copies. Check the cause and repeat on a fresh target. Matching all rows records what the adult checked. The owner decides separately whether to switch.

## Try one change per run

Use only disposable copies. Keep the known good set and the source untouched.

- **Missing original.** Leave `span.png` out of the replacement files. The file check must flag its number. Row 9 can pass while row 10 fails.
- **Missing portfolio.** Withhold the family draft. Mark row 15 missing even if Alex’s planner note and evidence file both opened.
- **Missing worksheet.** If a worksheet was used, withhold its copy. Mark row 14 missing even if all three encrypted copies opened.
- **Missing Office file.** Leave out the second DOCX. Check the missing receipt number. Mark row 16 **missing** even if both attempts appear in the planner.
- **Older Office file.** Put a copy of the first DOCX under the second file’s name. The receipt flags the change. Checking it against **Try 2** shows **Different version**. Mark row 16 **different**. Keep both originals.
- **Old planner.** Prepare a separate valid set before moving the activity. With its own receipt, restore that earlier set and compare it with the latest sheet. Row 5 must fail even if the plan opens.
- **Key unavailable.** Use a clean test account without access to the recovery key. Stop when staging fails. Mark row 1 missing and all later rows unchecked. Do not start the copy.

## Record the run

- Date and exact Git or verified kit revision ____________________
- OS and version ____________________
- Target · same host / clean virtual machine / replacement hardware ____________________
- Original host unavailable throughout comparison · yes / no
- Minutes elapsed ______ Human prompts ______ Was help needed? ______
- Result · incomplete / all checked by adult ______ Missing rows and next action ____________________
- Follow-up issue numbers ____________________

Sign out and [stop the isolated copy](recovery.md#isolated-comparison). Have the test owner verify the source and saved set remain unchanged. Confirm which trial files, volumes and browser profiles can be retired. Keep private working copies protected until then.
