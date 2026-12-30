# Live classroom for an educator or church meeting

RC9 development build · Private adult rehearsal · Use invented work only.

This opens a real local Kolibri classroom. It keeps its own records on this computer. The three demonstration lessons and six-question quiz come from the existing local resources. There is no online book download. The sample material illustrates the tools and is not a complete curriculum.

## Before sharing your screen

1. For the separate **blank family classroom**, use **Start Flask and Lamp.sh** and choose the blank option. For this **fictional presentation**, in the verified, extracted kit choose **Open Live Classroom.sh** and **Run as a program**, or use the installed **Flask and Lamp RC9 Live** shortcut. Keep this folder in place.
2. Select **Open live classroom**. Wait for Firefox. The app checks the package and opens a temporary browser profile for this classroom. Never continue through a certificate warning. After the first successful launch, **Add to applications** creates a personal shortcut. Skip this if you already have one.
3. Keep the sign-in window private. Choose **learner**, **parent** or **admin** and show the password briefly. Escape hides it. Share the browser window only. Sign out between roles. Do not share the login panel, private planner links or desktop.
4. Try the whole flow before the meeting. A submitted quiz stays submitted. To preserve a fresh attempt for a meeting, rehearse the lesson and stop before submitting or use a separate fictional learner. Keep other people's information out of the example.

## Ten minutes with the group

| Minutes | Show | Ask |
| --- | --- | --- |
| 0–2 | Open the lesson editor tab. Try the paper bridge and preview the learner printout. Compare the levels and adult guide in the mixed-age tab. | What would a volunteer need to teach this? |
| 2–3 | Use the co-op tab to plan a gathering. Discuss shared equipment and permissions. | What can the church lend to a family without internet? |
| 3–5 | Open the planner tab. Choose Alex, record work and check the saved record. The evidence organiser is a separate tab. Bring a file across manually and check the learner before selecting any evidence. | Which details should stay with the family? |
| 5–8 | In the classroom tab choose **Open classroom**. Sign in as **learner**. Open **The Good Samaritan**, finish the activity, return to the class and submit **Who is my neighbor?**. Sign out. | Which answer would you revisit? |
| 8–10 | Sign in as **parent**. Find the quiz in the Family class and show Sample Learner’s result. Sign out. | Would one teacher or ministry leader like to try this with us for 20 minutes? |

Keep the digital quiz and paper activity distinct. Classroom results do not automatically populate the planner. The planner uses separate example profiles and cannot change a router. Online collaboration and real network controls are outside this demonstration.

## Finish and return

Save work, sign out of both tools and close all demo Firefox windows. Choose **Stop classroom** in the launcher. Reopening keeps classroom progress and the plan. Downloaded files stay on the computer. Unsaved browser work disappears when you close the temporary profile. If the planner locks, reopen the presentation.

If setup stops, keep the files. Reopen the original kit under the same account. Do not reinstall over an unfamiliar classroom. If the first lesson import stopped, choose **Open live classroom** again. The app keeps the unfinished import separately and retries. This may use extra disk space. If the lessons already finished, the app continues setup. If only one service is running, choose **Stop classroom**, then open it again. A changed certificate, missing saved service or conflicting records need a technical review. Do not remove volumes or accept a new certificate as a shortcut.

## Technical scope

The private [offline kit](portable-kit.md) includes the two container images and the project files. Use a prepared x86-64 Linux desktop with rootless Podman, Python 3.10 or newer, Tk, native Firefox, NSS certutil, curl and a shell. Allow space for extraction, images, browser profiles and saved work. On Fedora the additional desktop packages include python3-tkinter and nss-tools. Ubuntu and confined Firefox packages require separate validation. The normal blank classroom wizard is separate and still needs podman-compose.

The launcher uses a dedicated internal Podman network and HTTPS on 127.0.0.19 ports 8080 and 8081. It does not grant LAN access. Its private state under ~/.local/share/flask-and-lamp-rc9 includes generated passwords and a separate planner. Keep it out of Git, synced folders, presentations and support messages. The classroom records and certificate authority remain in separate Podman volumes. This preview does not provide a backup of that state.

Verify the original ZIP against a trusted checksum before running anything. No signed installer or redistribution approval is implied. A technical reviewer can exercise a separate fresh extracted copy with the test environment from the [handoff](handoff.md) and a free presentation address.

```sh
python3 -B tests/presentation.py --test-kit /path/to/Flask-and-Lamp
```
