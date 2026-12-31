# Set up a classroom with an AI assistant

**Using the Ubuntu desktop installer?** [Choose the matching desktop guide](release-candidate.md) and open the app from Applications. These commands are for a separate Git installation. Running them in the same account can conflict with the installed classroom.

Use the [copyable prompt](../README.md#optional-setup-with-an-ai-assistant) in an assistant you trust on the Linux computer that will run the classroom. If the assistant cannot run commands, it can guide you one step at a time. [Set up without AI](first-run.md#choose-a-classroom-path) at any time. The classroom works without an AI account.

Use a [trusted Git checkout](ubuntu-setup.md#get-the-project-folder) for these commands. Keep [the instructions for that revision](release-candidate.md) with it. For a [portable kit](portable-kit.md), verify it first and use the local wizard. That wizard loads the bundled software before starting Blank.

## Choose what to try

| What you want | What happens |
| --- | --- |
| **Demo** · See how it works | Downloads three books and creates sample accounts, lessons and a quiz. Use fictional records. The example materials demonstrate the software. |
| **Blank** · Start with your own materials | Opens the classroom setup wizard. You create the first administrator and choose resources. No starter accounts or lessons are imported. Public demonstration pages remain available. |
| **Paper only** · Skip installation | Open the [blank weekly sheet](../materials/planning/family-week.pdf) or [picnic demonstration](../materials/practice/picnic-for-everyone.pdf). No server or login needed. |

Both classroom choices download software and keep access on this computer. The private parent planner has [separate setup and storage](parent-planner.md). Phone apps, router controls and access from other devices are optional and outside these steps.

**Used Flask and Lamp before?** Say so before setup, even if the old copy is stopped or belongs to another account. Use the original folder and Linux account. A check cannot find every installation on a computer.

## Instructions for the assistant

1. Confirm you are on the intended computer with the parent’s regular Linux account. For a new install, use the [reviewed revision in a fresh Git folder](ubuntu-setup.md#install-the-missing-tools). Confirm it contains this guide and `python3 -B classroom/start.py --help` lists both `--check` and `--create`. Keep it for future visits. Do not change an existing checkout, replace files or switch versions. If this guide or the options below are missing, stop and use the matching version’s manual instructions.
2. From the project folder, check first. Use Python 3.10 or newer. The check needs no keyboard input. Compare the reported memory and free space with the [trial budget](ubuntu-setup.md#choose-a-trial-computer).

   ```sh
   python3 -B classroom/start.py --check
   ```

3. Give the parent a short summary. If tools are missing, follow [Ubuntu preparation](ubuntu-setup.md#install-the-missing-tools) or the [Linux instructions](setup-reference.md#start-on-one-computer). Explain the proposed packages together and ask before installing. The parent enters any administrator password privately. Never run the classroom as root. Recheck after changes.
4. Only **Ready for a new local classroom** permits a new installation. Explain both choices above and get one decision if the parent has not already chosen. Run **only the command they chose**. These commands start immediately and repeat the safety checks. Keep the terminal open while downloads finish.

   **Demo**

   ```sh
   python3 -B classroom/start.py --create demo
   ```

   **Blank**

   ```sh
   python3 -B classroom/start.py --create blank
   ```

5. After success, repeat `--check`. Check for **Verified both HTTPS ports** and read the next message too. A successful command may still report **Parent action needed** for Blank. Report which step succeeded, what remains and how to reopen the classroom. Stop before sign-in. Do not request credentials, read account files, open private planner links, collect logs, change trust or expose the classroom to the network.

### If the check finds an existing classroom

| Message | Next step |
| --- | --- |
| **Existing local classroom verified** or **Configured classroom found** | Skip installation. Use the original login. If a demo login file is unexpectedly missing, ask the original owner to check recovery. |
| **Parent action needed** | There are no accounts. For a deliberate blank setup, finish the wizard below. For an interrupted demo, follow [Return or recover](first-run.md#return-or-recover) with the owner. Never guess which one was intended. |
| **Anything failed or looks unfamiliar** | Stop. Preserve files, volumes and certificates. A port may still be busy just after shutdown. Check with the owner before trying again. Use [recovery instructions](first-run.md#return-or-recover). Never reset, reinstall or bypass a warning. |

## Finish privately

End screen sharing and pause the assistant’s access before handling passwords. Ask the assistant to leave the project folder open in Terminal. If you need the fingerprint again, run `python3 -B classroom/start.py --check` there yourself.

1. **Check browser trust.** [Follow the Firefox instructions](first-run.md#trust-this-classroom) in a separate School profile. Compare every pair in the public certificate fingerprint with your own terminal. Stop on a mismatch or browser warning.
2. **Open [your classroom](https://localhost:8080/)** on this computer. Bookmark it in the School profile.
3. **Demo** · In Files, press Ctrl+L, enter `~/.local/share/flask-and-lamp/` and open `accounts.json` privately. It contains initial passwords only. Try the learner quiz, sign out and [check the result as the parent](first-run.md#see-a-first-result).
4. **Blank** · The first person to complete setup becomes administrator. Finish now on a private computer. Open **Parent guide**, then **Open classroom**. Choose **Group learning**, create a facility, disable guest access and self-registration, and require learner passwords. Save the administrator password privately. Use **Device → Channels → Import** to choose resources.

On a later visit, use the bookmark while the classroom is running. For Blank, use `--check` again as needed. The terminal menu’s retry is for an interrupted Demo only. For a deliberately stopped default HTTPS classroom, follow [the restart steps](first-run.md#return-or-recover) and run `--check` again. A blank classroom never needs the starter installer.
