"""Executed through the Kolibri 0.19.5 management shell by install.py."""
from types import SimpleNamespace

from django.db import transaction
from kolibri.core.auth.models import Classroom, DEFERRED, Facility, FacilityUser
from kolibri.core.content.models import AssessmentMetaData, ContentNode
from kolibri.core.device.utils import device_provisioned, set_device_settings, setup_device_and_facility
from kolibri.core.exams.serializers import ExamSerializer
from kolibri.core.lessons.models import Lesson, LessonAssignment


def check_empty():
    if device_provisioned() or Facility.objects.exists() or FacilityUser.objects.exists():
        raise RuntimeError("This starter is only for a new, unconfigured classroom.")


@transaction.atomic
def provision(passwords, channel, readings):
    check_empty()
    bible, reading, math, review = ContentNode.objects.filter(
        channel_id=channel, available=True, level=1).order_by("lft")
    if readings:
        helping, numbers, seed = [ContentNode.objects.get(pk=pk, available=True) for pk in readings]
    setup_device_and_facility(
        None, "Flask and Lamp", "nonformal",
        dict(learner_can_login_with_no_password=False, learner_can_sign_up=False,
             learner_can_edit_username=False, learner_can_delete_account=False,
             learner_can_edit_name=False, show_download_button_in_learn=False),
        dict(language_id="en", device_name="Flask and Lamp", allow_guest_access=False,
             allow_learner_unassigned_resource_access=False, allow_other_browsers_to_connect=True),
        "admin", passwords["admin"],
    )
    facility = Facility.objects.get()
    set_device_settings(default_facility=facility)
    classroom = Classroom.objects.create(name="Family", parent=facility)

    def account(username, name):
        return FacilityUser.objects.create_user(
            username, full_name=name, facility=facility, password=passwords[username],
            gender=DEFERRED, birth_year=DEFERRED,
        )

    coach = account("parent", "Parent Coach")
    classroom.add_coach(coach)
    classroom.add_member(account("learner", "Sample Learner"))
    if readings:
        lessons = [
            ("1 · Bible · The Good Samaritan",
             "Read Jesus’ parable in Luke 10:25–37. Then read about Zenande. How do the neighbors show mercy after the flood? Choose one way to help someone with an adult this week.",
             [bible, helping]),
            ("2 · Reading · The empty seat",
             "Read the lunchroom story. Find two clues about Sam’s feelings. Retell it from Mina’s point of view.", [reading]),
            ("3 · Math · Pack a lunch",
             "Divide 12 orange slices into equal groups. Then look for numbers in Zanele’s world. Draw a group of objects you can count at home.", [math, numbers]),
            ("4 · Science · A tiny seed",
             "Read about Wangari Maathai. Draw a seed, a seedling and a tree. With an adult, plant a seed and draw what changes over the next week.", [seed]),
        ]
    else:
        # The offline demonstration includes the existing local activities only.
        lessons = [
            ("1 · Bible · The Good Samaritan", "Read Jesus’ parable in Luke 10:25–37.", [bible]),
            ("2 · Reading · The empty seat", "Read the lunchroom story. Find two clues about Sam’s feelings. Retell it from Mina’s point of view.", [reading]),
            ("3 · Math · Pack a lunch", "Divide 12 orange slices into equal groups.", [math]),
        ]
    for title, description, nodes in lessons:
        lesson = Lesson.objects.create(
            collection=classroom, created_by=coach, title=title, description=description,
            is_active=True, resources=[dict(contentnode_id=n.id, content_id=n.content_id,
                                            channel_id=n.channel_id) for n in nodes],
        )
        LessonAssignment.objects.create(lesson=lesson, collection=classroom, assigned_by=coach)

    ids = AssessmentMetaData.objects.get(contentnode=review).assessment_item_ids
    questions = [dict(exercise_id=review.id, question_id=key, title=review.title,
                      counter_in_exercise=i) for i, key in enumerate(ids, 1)]
    quiz = ExamSerializer(context={"request": SimpleNamespace(user=coach)}, data=dict(
        title="Who is my neighbor? · Bible, reading and math", collection=classroom.id,
        draft=False, active=True, assignments=[classroom.id], instant_report_visibility=True,
        question_sources=[dict(section_title="Family review", learners_see_fixed_order=True,
                               description="Choose one answer for each question.", questions=questions)],
    ))
    quiz.is_valid(raise_exception=True)
    quiz.save()
