from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.services import get_profile
from analytics import adaptive
from analytics.models import SkillState
from attempts.models import Attempt, AttemptItem
from catalog.models import Exam, PracticeMode, Question


class AdaptiveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.exam = Exam.objects.get(code="PTE_ACADEMIC")
        cls.user = get_user_model().objects.create(username="s", email="s@example.com")
        profile = get_profile(cls.user)
        profile.onboarded_at = timezone.now()
        profile.primary_exam, profile.target_score = cls.exam, 65
        profile.save()

    def setUp(self):
        self.client.force_login(self.user)

    def answer(self, code, share, times=1):
        for question in self.exam.questions.filter(question_type__code=code)[:times]:
            attempt = Attempt.objects.create(
                user=self.user, exam=self.exam, mode="question",
                status=Attempt.Status.SCORED, submitted_at=timezone.now(),
            )  # fmt: skip
            AttemptItem.objects.create(
                attempt=attempt, order=1, question=question, score_status="scored",
                section_code=question.question_type.section,
                item_score={"raw": share, "max_raw": 1, "scaled": share * 100, "flags": []},
            )  # fmt: skip
        adaptive.rebuild_skills(self.user, self.exam)

    def session(self, **kwargs):
        return adaptive.build_session(
            self.user, self.exam, Question.objects.all(), **{"minutes": 20, **kwargs}
        )

    def test_mastery_moves_with_results_and_rebuild_is_repeatable(self):
        self.answer("RO", 1, 3)
        self.answer("MCS_R", 0, 3)
        skill = {s.question_type.code: s.mastery for s in SkillState.objects.all()}
        self.assertGreater(skill["RO"], 60)
        self.assertLess(skill["MCS_R"], 35)
        adaptive.rebuild_skills(self.user, self.exam)
        again = {s.question_type.code: s.mastery for s in SkillState.objects.all()}
        self.assertEqual(skill, again)

    def test_new_student_gets_a_mix_of_skills_within_the_time(self):
        rows = self.session()
        self.assertGreaterEqual(
            len({r["question"].question_type.section for r in rows}), 3
        )
        self.assertLessEqual(sum(r["seconds"] for r in rows), 20 * 60 * 1.1)
        self.assertTrue(all(r["question"].pool == "practice" for r in rows))

    def test_weak_types_are_chosen_and_strong_ones_rest(self):
        for qtype in self.exam.question_types.all():
            self.answer(qtype.code, 0 if qtype.code in ("RO", "WFD") else 1, 3)
        codes = [r["question"].question_type.code for r in self.session(minutes=10)]
        self.assertIn("RO", codes)
        self.assertIn("WFD", codes)

    def test_level_follows_ability(self):
        self.assertLess(adaptive.wanted_level(25, 70), adaptive.wanted_level(85, 70))

    def test_seen_questions_come_last(self):
        first = {r["question"].pk for r in self.session(section="reading", minutes=5)}
        response = self.client.post(
            reverse("analytics:smart_start"), {"section": "reading", "minutes": 5}
        )
        attempt = Attempt.objects.get(user=self.user)
        self.assertRedirects(response, reverse("attempts:play", args=[attempt.pk]))
        self.assertEqual(attempt.mode, PracticeMode.ADAPTIVE)
        self.assertEqual({i.question_id for i in attempt.items.all()}, first)
        self.assertEqual(len(attempt.meta["reasons"]), attempt.items.count())
        fresh = {r["question"].pk for r in self.session(section="reading", minutes=5)}
        self.assertFalse(first & fresh)

    def test_smart_session_end_to_end_updates_skills(self):
        self.client.post(reverse("analytics:smart_start"), {"section": "reading"})
        attempt = Attempt.objects.get(user=self.user)
        for item in attempt.items.all():
            key = item.answer_key_snapshot
            if "order" in key:
                answer = {"order": key["order"]}
            elif "blanks" in key:
                answer = {k: v[0] for k, v in key["blanks"].items()}
            else:
                answer = {"answer": key["correct"]}
            url = reverse("attempts:autosave", args=[attempt.pk, item.order])
            self.client.post(url, {"response": answer}, content_type="application/json")
        self.client.post(reverse("attempts:submit", args=[attempt.pk]))
        page = self.client.get(reverse("attempts:done", args=[attempt.pk]))
        self.assertContains(page, "100%")
        self.assertContains(page, 'data-testid="session-items"')
        self.assertTrue(all(s.mastery > 45 for s in SkillState.objects.all()))
        insights = self.client.get(reverse("analytics:insights"))
        self.assertContains(insights, 'data-testid="type-skills"')
        review = self.client.get(reverse("attempts:review", args=[attempt.pk]))
        self.assertContains(review, "New to you")

    def test_blank_section_is_ignored(self):
        self.client.post(reverse("analytics:smart_start"), {"section": "reading"})
        attempt = Attempt.objects.get(user=self.user)
        self.client.post(reverse("attempts:submit", args=[attempt.pk]))
        self.assertFalse(SkillState.objects.exists())

    def test_insights_exam_filter(self):
        page = self.client.get(
            reverse("analytics:insights"), {"exam": "ielts-academic"}
        )
        self.assertEqual(page.context["exam"].code, "IELTS_ACADEMIC")
