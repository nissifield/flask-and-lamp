# Live classroom for an educator or church meeting

**For adults using invented work only.** Show a lesson, a learner’s quiz attempt and the result a coach sees. This runs a real Kolibri classroom on your computer. The sample lessons demonstrate the tools. For a short meeting without an installation, use the [offline paper bridge demonstration](educator-demo.md).

## Before sharing your screen

- **Ubuntu desktop app.** Open Flask and Lamp from Applications. [Check your version](release-candidate.md) if the buttons differ. Choose **Try a fictional example** or **Reopen fictional example**. The blank family classroom has separate records and no sample accounts.
- **Private RC9 presentation kit.** This requires the [prepared kit](portable-kit.md) with both classroom images. The GitHub source ZIP alone cannot run it. In the verified, extracted kit, choose **Open Live Classroom.sh → Run as a program** or the **Flask and Lamp RC9 Live** shortcut. Choose **Open live classroom**. After the first launch, **Add to applications** creates the shortcut. Keep the folder in place.

Wait for the separate Firefox window. Stop on any certificate warning. Keep the launcher private. Pause sharing before choosing **learner** or **parent** and **Show for 30 seconds**. Press **Escape** in the launcher to hide the password. Share only the relevant browser tab or window. Keep private planner links out of view.

Rehearse before the meeting. A submitted quiz stays submitted. To keep the first attempt available, stop before submitting it during rehearsal.

## Ten minutes with the group

| Minutes | Show | Ask |
| --- | --- | --- |
| 0–2 | Open the lesson editor tab. Try the paper bridge and preview the learner printout. Compare the levels and adult guide in the mixed-age tab. | What would a volunteer need to teach this? |
| 2–3 | Use the co-op tab to plan a gathering. Discuss shared equipment and permissions. | What can the church lend to a family without internet? |
| 3–5 | Open the planner tab. Choose Alex, record work and check the saved record. The evidence organiser is a separate tab. Use the [planner transfer](parent-planner.md#transfer-to-offline-evidence) and check the learner before selecting any evidence. | Which details should stay with the family? |
| 5–8 | In the classroom tab choose **Open classroom**. Sign in as **learner**. Open **The Good Samaritan**, finish the activity, return to the class and submit **Who is my neighbor?**. Sign out. | Which answer would you revisit? |
| 8–10 | Sign in as **parent**. Find the quiz in the Family class and show Sample Learner’s result. Sign out. | Would one teacher or ministry leader like to try this with us for 20 minutes? |

Sample Learner is a classroom account. Alex and Sam are separate planner examples. Do not copy that quiz score to either profile. The planner cannot change a router in this demonstration. Online collaboration and real network controls are outside its scope.

## Finish and return

Save work, sign out of the planner and classroom, then close all example Firefox windows. In the Ubuntu app choose **Stop example**. In the original RC9 presentation kit choose **Stop classroom**.

Stopping preserves classroom progress and the saved plan. Closing the temporary browser discards unsaved work. Check Downloads separately. The desktop family backup excludes the example. If the planner locks, close the example windows and reopen the example from the launcher.

For setup or recovery in the installed app, follow the [matching desktop guide](release-candidate.md). The instructions below apply only to the original presentation kit.

## Original RC9 presentation kit

If setup stops, keep the files. Reopen the original kit under the same account. Do not reinstall over an unfamiliar classroom. If the first lesson import stopped, choose **Open live classroom** again. The app keeps the unfinished import separately and retries. This may use extra disk space. If the lessons already finished, the app continues setup. If only one service is running, choose **Stop classroom**, then open it again. A changed certificate, missing saved service or conflicting records need a technical review. Do not remove volumes or accept a new certificate as a shortcut.

## Technical scope

The private [offline kit](portable-kit.md) includes the two container images and the project files. Use a prepared x86-64 Linux desktop with rootless Podman, Python 3.10 or newer, Tk, native Firefox, NSS certutil, curl and a shell. Allow space for extraction, images, browser profiles and saved work. On Fedora the additional desktop packages include python3-tkinter and nss-tools. Ubuntu and confined Firefox packages require separate validation. The normal blank classroom wizard is separate and still needs podman-compose.

The launcher uses a dedicated internal Podman network and HTTPS on 127.0.0.19 ports 8080 and 8081. It does not grant LAN access. Its private state under ~/.local/share/flask-and-lamp-rc9 includes generated passwords and a separate planner. Keep it out of Git, synced folders, presentations and support messages. The classroom records and certificate authority remain in separate Podman volumes. This preview does not provide a backup of that state.

Verify the original ZIP against a trusted checksum before running anything. No signed installer or redistribution approval is implied. A technical reviewer can exercise a separate fresh extracted copy with the test environment from the [handoff](handoff.md) and a free presentation address.

```sh
python3 -B tests/presentation.py --test-kit /path/to/Flask-and-Lamp
```
