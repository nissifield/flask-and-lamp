# Choosing a classroom

This is a record of the original software choice. For current installation steps, [choose the guide for your version](README.md). Recheck each project’s terms before distributing anything.

The priority for the first version is getting from a clean installation to a lesson with feedback on shared household hardware. We compared setup effort, offline content, parent permissions and ongoing maintenance. Only Kolibri was run locally.

| Project | Best fit | Cost for families |
| --- | --- | --- |
| [Kolibri](https://github.com/learningequality/kolibri) · MIT | [Offline library](https://kolibri.readthedocs.io/en/latest/manage/resources.html), managed accounts, browser lessons, quizzes and reports. One classroom service stores data locally. | An adult chooses content and configures accounts. [Class coaches](https://kolibri.readthedocs.io/en/latest/manage/user_roles.html) can see the class roster and results. |
| [Moodle](https://github.com/moodle/moodle) · GPLv3 | More granular supervision. The [parent role](https://docs.moodle.org/503/en/Parent_role) links a parent to an individual learner in a shared course. | Requires role configuration and individual relationships. The linked guide describes limits on viewing activities in the mobile app. |
| [OurSchool](https://github.com/DGAzr/ourschool) · AGPLv3 | Household administration, attendance, journals and grading. | Program admins see all students. The documented workflow centers on keeping school records. Adding it would introduce another account system. |

**Decision.** Run unmodified Kolibri behind one web address. Keep the family guide and starter activities local and free of account data. Review Moodle again if a guardian must see only one child in a mixed class. Evaluate OurSchool if attendance and records become priorities. Each imported resource has its own terms.

[Kolibri synchronization](https://kolibri.readthedocs.io/en/latest/manage/facilities.html) can exchange facility data. Automatic recovery also needs content availability, a safe way to select the active server, redirection of clients and a tested recovery process. Do not start two writable servers with the same copied device identity.
