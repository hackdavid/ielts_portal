import json
import re
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from attempts.models import Attempt
from attempts.services import start_pack
from catalog import seed_media
from catalog.models import Exam, MockPack, Question

User = get_user_model()


class ContentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("populate", "--demo-users", stdout=StringIO(), stderr=StringIO())

    def test_no_placeholders_and_every_key_is_answerable(self):
        for q in Question.objects.filter(is_active=True).select_related(
            "question_type"
        ):
            with self.subTest(q.title):
                self.assertNotIn("laceholder", json.dumps(q.stem))
                stem, key = q.stem, q.answer_key
                options = {
                    o["id"] for o in stem.get("options", []) if isinstance(o, dict)
                }
                if options:
                    right = key["correct"]
                    right = right if isinstance(right, list) else [right]
                    self.assertTrue(set(right) <= options)
                if stem.get("items"):
                    numbers = {str(i["n"]) for i in stem["items"]}
                    self.assertEqual(numbers, set(key["answers"]))
                    for item in stem["items"]:
                        if item.get("options"):
                            letters = {
                                o.split(" ")[0]
                                if re.match(r"([A-Z]|[ivx]+)( |$)", o) else o
                                for o in item["options"]
                            }  # fmt: skip
                            self.assertIn(key["answers"][str(item["n"])], letters)
                if "blanks" in key:
                    self.assertEqual(
                        set(re.findall(r"\{(\d+)\}", stem["text"])), set(key["blanks"])
                    )
                if "incorrect_indices" in key:
                    self.assertTrue(key["incorrect_indices"])

    def test_reading_gap_answers_come_from_the_passage(self):
        for q in Question.objects.filter(
            question_type__section="reading", exam__kind="ielts", is_active=True
        ):
            if not q.stem.get("word_limit"):
                continue
            passage = q.stem["passage"].lower()
            for answers in q.answer_key["answers"].values():
                with self.subTest(q.title, answers=answers):
                    self.assertTrue(any(a.lower() in passage for a in answers))

    def test_listening_answers_are_heard_in_the_script(self):
        for q in Question.objects.filter(
            question_type__section="listening", exam__kind="ielts", is_active=True
        ):
            script = q.scorer_meta["transcript"].lower()
            if not q.stem.get("word_limit"):
                continue
            for answers in q.answer_key["answers"].values():
                with self.subTest(q.title, answers=answers):
                    self.assertTrue(any(a.lower() in script for a in answers))

    def test_all_seed_media_is_stored(self):
        call_command("populate", stdout=(out := StringIO()), stderr=StringIO())
        self.assertRegex(out.getvalue(), r"missing media\s+0")
        for row in seed_media.manifest().values():
            self.assertTrue((seed_media.SEED_DIR / row["file"]).exists())
        listening = Question.objects.filter(
            question_type__section="listening", is_active=True
        )
        self.assertFalse(listening.filter(audio=None).exists())

    def test_admin_edits_survive_populate(self):
        q = Question.objects.filter(is_active=True).first()
        q.difficulty = 5 if q.difficulty != 5 else 1
        q.save()
        call_command("populate", stdout=StringIO(), stderr=StringIO())
        self.assertEqual(Question.objects.get(pk=q.pk).difficulty, q.difficulty)

    def test_full_mock_matches_the_published_shape(self):
        pack = MockPack.objects.get(exam__code="PTE_ACADEMIC", slug="mock-test-1")
        minutes = {r["section"]: r["duration_sec"] / 60 for r in pack.section_plan()}
        self.assertTrue(76 <= minutes["speaking"] + minutes["writing"] <= 84)
        self.assertTrue(22 <= minutes["reading"] <= 30)
        self.assertTrue(31 <= minutes["listening"] <= 39)
        speaking = sum(
            i.question.question_type.default_time_sec
            for i in pack.items.filter(section_code="speaking")
        )
        self.assertLessEqual(speaking, minutes["speaking"] * 60 * 1.05)

    def test_demo_logins_work(self):
        for name, target in (
            ("student", "/dashboard/"),
            ("teacher", "/client/"),
            ("admin", "/manage/"),
        ):
            response = self.client.post(
                reverse("accounts:password_login"),
                {"username": name, "password": f"{name}12345"},
            )
            self.assertRedirects(response, target)
            self.client.logout()


class TimingAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.admin = User.objects.create_superuser("a", "a@example.com", "x")
        cls.exam = Exam.objects.get(code="IELTS_ACADEMIC")
        cls.pack = cls.exam.mock_packs.get(slug="mock-test-1")

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse("admin:catalog_mockpack_timing", args=[self.pack.pk])

    def plan(self):
        pack = MockPack.objects.get(pk=self.pack.pk)
        return {
            r["section"]: (r["duration_sec"], r["extra_sec"])
            for r in pack.section_plan()
        }

    def test_change_one_section_then_reset(self):
        standard = self.plan()
        self.assertContains(self.client.get(self.url), "Reading")
        self.client.post(self.url, {"reading-minutes": "45", "listening-review": "5"})
        self.assertEqual(
            self.plan(),
            {**standard, "reading": (2700, 0), "listening": (1800, 300)},
        )
        self.client.post(self.url, {"reset": "1"})
        self.assertEqual(self.plan(), standard)

    def test_new_attempts_use_it_and_running_ones_keep_theirs(self):
        class Request:
            user, auth_context = self.admin, {}

        before = start_pack(Request, self.pack, "reading")
        self.client.post(self.url, {"reading-minutes": "45"})
        before.refresh_from_db()
        self.assertEqual(before.duration_sec, 3600)
        before.status = Attempt.Status.SCORED
        before.save()
        pack = MockPack.objects.get(pk=self.pack.pk)
        self.assertEqual(start_pack(Request, pack, "reading").duration_sec, 2700)

    def test_bad_values_and_permissions(self):
        for bad in ("0", "-5", "abc", "9999"):
            self.client.post(self.url, {"reading-minutes": bad})
            self.assertEqual(self.plan()["reading"][0], 3600, bad)
        staff = User.objects.create(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_exam_standard_applies_to_mocks_without_their_own_time(self):
        url = reverse("admin:catalog_exam_timing", args=[self.exam.pk])
        data = {
            f"{s}-minutes": "50"
            for s in ("listening", "reading", "writing", "speaking")
        }
        self.client.post(url, data)
        self.assertEqual(self.plan()["writing"], (3000, 0))
