"""Every page × every role, isolation between clients, and what a client controls."""

from datetime import timedelta
from io import StringIO

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import get_resolver, reverse
from django.utils import timezone

from analytics import levels
from analytics.models import DailyTask, LearnerProgress, SkillSnapshot, XpEvent
from analytics.tests.test_app_pages import User, make_user
from attempts.models import Attempt, AttemptItem
from catalog.models import Exam, MockPack, Question
from clients import builder
from clients.models import MockAssignment, PracticeRule
from plans.models import Entitlement
from tenancy.models import AccessInvite, Membership, Tenant
from tenancy.services import default_client, join, remove


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)
        cls.a = Tenant.objects.create(name="Alpha", slug="alpha", seat_limit=5)
        cls.b = Tenant.objects.create(name="Beta", slug="beta")
        cls.boss = make_user("boss@a.test", cls.a, "org")
        cls.rival = make_user("boss@b.test", cls.b, "org")
        cls.kid = make_user("kid@a.test", cls.a)
        cls.pal = make_user("pal@a.test", cls.a)
        cls.other = make_user("kid@b.test", cls.b)
        cls.direct = make_user("web@x.test", default_client())
        cls.admin = User.objects.create_superuser("root", "root@x.test", "pw")
        cls.exam = Exam.objects.get(code="IELTS_ACADEMIC")
        for user in (cls.kid, cls.pal, cls.other, cls.direct):
            type(user.profile).objects.filter(user=user).update(primary_exam=cls.exam)

    def build(self, title="Week 1", tenant=None, **plan):
        plan = plan or {"reading": (13, 20, "any")}
        rows = [
            {"section": s, "questions": q, "minutes": m, "level": lv}
            for s, (q, m, lv) in plan.items()
        ]
        return builder.create(tenant or self.a, self.exam, title, rows, seed=1)

    def scored(self, user, tenant, pack=None, mode="section"):
        return Attempt.objects.create(
            user=user, tenant=tenant, exam=self.exam, mode=mode, pack=pack,
            status=Attempt.Status.SCORED, submitted_at=timezone.now(),
            started_at=timezone.now(),
        )  # fmt: skip

    def as_admin_of(self, tenant):
        self.client.force_login(self.admin)
        self.client.post(reverse("manage:open", args=[tenant.pk]))


class MatrixTests(Base):
    def urls(self, namespace, args):
        resolver = get_resolver().namespace_dict[namespace][1]
        names = {k for k in resolver.reverse_dict if isinstance(k, str)}
        return {n: reverse(f"{namespace}:{n}", args=args.get(n, [])) for n in names}

    def setUp(self):
        pack = self.build()
        given = MockAssignment.objects.create(tenant=self.a, pack=pack)
        invite = AccessInvite.objects.create(tenant=self.a, email="w@a.test")
        attempt = self.scored(self.kid, self.a)
        self.client_urls = self.urls(
            "clients",
            {
                "student_detail": [self.kid.pk],
                "student_rule": [self.kid.pk],
                "mock": [pack.pk],
                "mock_edit": [pack.pk],
                "question": [pack.items.first().question_id],
                "unassign": [given.pk],
                "attempt": [attempt.pk],
                "recording": [attempt.pk, 1],
                "revoke": [invite.pk],
            },
        )
        self.manage_urls = self.urls(
            "manage", {"client": [self.a.pk], "open": [self.a.pk]}
        )
        self.post_only = {
            "student_rule", "mock_edit", "assign", "unassign", "revoke",
            "default_rule", "open", "leave",
        }  # fmt: skip

    def check(self, urls, expected, methods=("get", "post")):
        """expected: (status, start of the redirect address or '')."""
        for name, url in urls.items():
            for method in methods:
                with self.subTest(page=name, method=method):
                    r = getattr(self.client, method)(url)
                    if method == "get" and name in self.post_only:
                        self.assertEqual(r.status_code, 405)
                        continue
                    self.assertEqual(r.status_code, expected[0])
                    if expected[1]:
                        self.assertTrue(r["Location"].startswith(expected[1]))

    def test_anonymous_goes_to_login(self):
        everything = {**self.client_urls, **self.manage_urls}
        self.check(everything, (302, "/accounts/login/"))

    def test_students_are_refused(self):
        for user in (self.kid, self.direct):
            self.client.force_login(user)
            self.check({**self.client_urls, **self.manage_urls}, (403, ""))

    def test_clients_are_refused_in_the_admin_area(self):
        self.client.force_login(self.boss)
        self.check(self.manage_urls, (403, ""))
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        for name in ("dashboard", "path", "insights", "results"):
            r = self.client.get(reverse(f"analytics:{name}"))
            self.assertRedirects(r, "/client/", fetch_redirect_response=False)

    def test_client_opens_all_its_pages(self):
        self.client.force_login(self.boss)
        for name, url in self.client_urls.items():
            with self.subTest(name):
                want = 405 if name in self.post_only else 200
                want = 404 if name == "recording" else want  # nothing recorded
                self.assertEqual(self.client.get(url).status_code, want)

    def test_other_client_finds_nothing(self):
        self.client.force_login(self.rival)
        about_a = {
            "student_detail", "student_rule", "mock", "mock_edit",
            "unassign", "attempt", "recording", "revoke",
        }  # fmt: skip
        for name in about_a:
            for method in ("get", "post"):
                with self.subTest(page=name, method=method):
                    r = getattr(self.client, method)(self.client_urls[name])
                    self.assertIn(r.status_code, (404, 405))
        for name in ("console", "students", "results", "access", "mocks"):
            page = self.client.get(self.client_urls[name])
            self.assertNotContains(page, "kid@a.test")
            self.assertNotContains(page, "Week 1")
        self.assertEqual(MockAssignment.objects.count(), 1)
        self.assertTrue(AccessInvite.objects.get(email="w@a.test").is_active)

    def test_admin_enters_a_client_first(self):
        self.client.force_login(self.admin)
        self.check(self.client_urls, (302, "/manage/"), ("get",))
        for name in ("overview", "onboard", "client"):
            self.assertEqual(self.client.get(self.manage_urls[name]).status_code, 200)
        self.as_admin_of(self.a)
        page = self.client.get(reverse("clients:students"))
        self.assertContains(page, "kid@a.test")
        self.assertContains(page, "You are viewing <strong>Alpha</strong>")
        self.client.post(reverse("manage:leave"))
        r = self.client.get(reverse("clients:students"))
        self.assertRedirects(r, "/manage/", fetch_redirect_response=False)

    def test_client_cannot_enter_another_client(self):
        self.client.force_login(self.boss)
        session = self.client.session
        session["acting_client"] = self.b.pk  # even with a forged session value
        session.save()
        page = self.client.get(reverse("clients:students"))
        self.assertContains(page, "kid@a.test")
        self.assertNotContains(page, "kid@b.test")

    def test_paused_client_locks_everyone_out(self):
        self.client.force_login(self.admin)
        url = reverse("manage:client", args=[self.a.pk])
        self.client.post(url, {"action": "toggle"})
        homes = {"analytics:dashboard": self.kid, "clients:console": self.boss}
        for name, user in homes.items():
            self.client.force_login(user)
            r = self.client.get(reverse(name))
            self.assertRedirects(r, reverse("accounts:paused"))
        self.client.force_login(self.admin)
        home = default_client()
        self.client.post(reverse("manage:client", args=[home.pk]), {"action": "toggle"})
        home.refresh_from_db()
        self.assertTrue(home.is_active)


class MembershipTests(Base):
    def test_one_active_client_per_person(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Membership.objects.create(tenant=self.b, user=self.kid)
        join(self.kid, self.b, "student")
        self.assertEqual(self.kid.memberships.get(is_active=True).tenant, self.b)

    def test_removed_student_becomes_a_direct_student(self):
        row = AccessInvite.objects.create(tenant=self.a, email=self.kid.email)
        self.scored(self.kid, self.a)
        remove(row)
        self.client.force_login(self.kid)
        self.client.get(reverse("analytics:dashboard"))
        member = self.kid.memberships.get(is_active=True)
        self.assertEqual(member.tenant, default_client())
        self.client.force_login(self.boss)
        self.assertNotContains(
            self.client.get(reverse("clients:results")), self.kid.email
        )


class MockControlTests(Base):
    def setUp(self):
        self.client.force_login(self.boss)

    def post(self, **changes):
        data = {"title": "Batch A", "exam": self.exam.pk}
        for s in ("listening", "reading", "writing", "speaking"):
            data |= {f"{s}_questions": 0, f"{s}_minutes": 30, f"{s}_level": "any"}
        return self.client.post(reverse("clients:mock_new"), data | changes)

    def test_builder_follows_the_counts_times_and_levels(self):
        r = self.post(
            reading_questions=20, reading_minutes=25, reading_level="easy",
            listening_questions=10, listening_minutes=12, writing_questions=1,
        )  # fmt: skip
        pack = MockPack.objects.get(title="Batch A")
        self.assertRedirects(r, reverse("clients:mock", args=[pack.pk]))
        self.assertEqual(pack.tenant, self.a)
        times = {s.section: s.duration_sec for s in pack.sections.all()}
        self.assertEqual(times, {"listening": 720, "reading": 1500, "writing": 1800})
        items = list(pack.items.select_related("question"))
        for section, want in (("reading", 20), ("listening", 10), ("writing", 1)):
            rows = [i.question for i in items if i.section_code == section]
            self.assertAlmostEqual(sum(map(builder.size, rows)), want, delta=3)
        levels_used = {
            i.question.difficulty for i in items if i.section_code == "reading"
        }
        self.assertLessEqual(max(levels_used), 2)

    def test_builder_refuses_bad_input(self):
        self.assertContains(self.post(), "at least one question", status_code=400)
        r = self.post(reading_questions=10, reading_minutes="")
        self.assertContains(r, "Set the minutes for Reading", status_code=400)
        self.assertEqual(self.post(reading_questions=999).status_code, 400)
        self.assertFalse(MockPack.objects.filter(tenant=self.a).exists())

    def test_locked_premium_questions_stay_out(self):
        paid = MockPack.objects.filter(tenant=None, is_free=False, exam=self.exam)
        self.assertTrue(paid.exists())
        ids = set(builder.bank(self.a, self.exam).values_list("pk", flat=True))
        used = set(paid.values_list("items__question", flat=True))
        self.assertFalse(ids & used)
        Entitlement.objects.create(tenant=self.a, key="unlimited", source="institute")
        ids = set(builder.bank(self.a, self.exam).values_list("pk", flat=True))
        self.assertTrue(used <= ids)

    def test_edit_swap_add_remove_rename_delete(self):
        pack = self.build(reading=(13, 20, "any"), listening=(10, 10, "any"))
        url = reverse("clients:mock_edit", args=[pack.pk])
        item = pack.items.first()
        before, n = item.question_id, pack.items.count()
        self.client.post(url, {"action": "swap", "item": item.pk})
        item.refresh_from_db()
        self.assertNotEqual(item.question_id, before)
        add = {"action": "add", "section": "writing", "level": "any"}
        self.client.post(url, add)
        self.assertEqual(pack.items.count(), n + 1)
        self.assertTrue(pack.sections.filter(section="writing").exists())
        self.client.post(url, {"action": "remove", "item": item.pk})
        self.assertEqual(pack.items.count(), n)
        times = {f"minutes_{s.section}": 33 for s in pack.sections.all()}
        self.client.post(url, {"action": "details", "title": "New", **times})
        pack.refresh_from_db()
        self.assertEqual(pack.title, "New")
        self.assertEqual(pack.sections.first().duration_sec, 33 * 60)
        self.client.post(url, {"action": "delete"})
        pack.refresh_from_db()
        self.assertFalse(pack.is_active)

    def test_platform_mocks_cannot_be_edited(self):
        pack = MockPack.objects.filter(tenant=None).first()
        url = reverse("clients:mock_edit", args=[pack.pk])
        r = self.client.post(url, {"action": "delete"})
        self.assertEqual(r.status_code, 404)

    def test_mock_per_student(self):
        pack = self.build()
        detail = reverse("catalog:mock_detail", args=[pack.pk])
        due = timezone.localdate() + timedelta(days=3)
        self.client.post(
            reverse("clients:assign"),
            {"packs": pack.pk, "students": self.kid.pk, "due_on": due, "note": "Go"},
        )
        for user, status in ((self.kid, 200), (self.pal, 404), (self.other, 404)):
            self.client.force_login(user)
            with self.subTest(user=user.email):
                self.assertEqual(self.client.get(detail).status_code, status)
        start = reverse("catalog:mock_start", args=[pack.pk])
        self.assertEqual(self.client.post(start).status_code, 404)
        self.client.force_login(self.kid)
        page = self.client.get(reverse("analytics:dashboard"))
        self.assertContains(page, "Assigned to you")
        self.assertIn("/attempts/", self.client.post(start)["Location"])
        self.client.force_login(self.boss)
        self.client.post(
            reverse("clients:unassign", args=[MockAssignment.objects.get().pk])
        )
        self.client.force_login(self.kid)
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_only_assigned_mocks(self):
        Tenant.objects.filter(pk=self.a.pk).update(mock_access="assigned")
        free = MockPack.objects.filter(tenant=None, is_free=True, exam=self.exam)[0]
        url = reverse("catalog:mock_detail", args=[free.pk])
        self.client.force_login(self.kid)
        self.assertEqual(self.client.get(url).status_code, 404)
        MockAssignment.objects.create(tenant=self.a, pack=free)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.direct)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_cannot_assign_foreign_students_or_mocks(self):
        mine, theirs = self.build(), self.build("Secret", tenant=self.b)
        locked = MockPack.objects.filter(tenant=None, is_free=False).first()
        url = reverse("clients:assign")
        for pack, student in (
            (mine, self.other),
            (mine, self.direct),
            (theirs, self.kid),
            (locked, self.kid),
        ):
            self.client.post(url, {"packs": pack.pk, "students": student.pk})
        self.assertFalse(MockAssignment.objects.exists())

    def test_answers_preview(self):
        for question in Question.objects.filter(tenant=None, is_active=True):
            if not question.pack_items.filter(pack__is_free=True).exists():
                continue
            url = reverse("clients:question", args=[question.pk])
            with self.subTest(question.title):
                self.assertContains(self.client.get(url), "Answers")


class PracticeRuleTests(Base):
    def rule(self, url, **changes):
        self.client.force_login(self.boss)
        data = {"min_level": 1, "max_level": 5, **changes}
        return self.client.post(url, data, follow=True)

    def session(self, user):
        self.client.force_login(user)
        self.client.post(
            reverse("analytics:smart_start"), {"exam": self.exam.slug, "minutes": 45}
        )
        attempt = user.attempts.filter(mode="adaptive").latest("started_at")
        return [
            (i.section_code, i.question.difficulty)
            for i in attempt.items.select_related("question")
        ]

    def test_level_and_counts_reach_the_session(self):
        own = reverse("clients:student_rule", args=[self.kid.pk])
        self.rule(
            own, min_level=1, max_level=2, use_counts=1,
            reading=3, listening=2, writing=0, speaking=0,
        )  # fmt: skip
        self.rule(reverse("clients:default_rule"), min_level=3)
        items = self.session(self.kid)
        sections = [s for s, _ in items]
        self.assertEqual(sections.count("reading"), 3)
        self.assertEqual(sections.count("listening"), 2)
        self.assertEqual(len(sections), 5)
        self.assertLessEqual(max(d for _, d in items), 2)
        self.assertGreaterEqual(min(d for _, d in self.session(self.pal)), 3)
        page = self.client.get(reverse("analytics:dashboard"))
        self.assertContains(page, "Alpha")
        self.rule(own, clear=1)
        self.assertFalse(PracticeRule.objects.filter(student=self.kid).exists())

    def test_bad_rules_are_refused(self):
        url = reverse("clients:default_rule")
        r = self.rule(url, min_level=4, max_level=2)
        self.assertContains(r, "be above the highest")
        r = self.rule(url, use_counts=1, reading=0)
        self.assertContains(r, "at least one skill")
        self.assertFalse(PracticeRule.objects.exists())


class SettingsAndExportTests(Base):
    def test_branding(self):
        self.client.force_login(self.boss)
        url = reverse("clients:settings")
        data = {"name": "Alpha 2", "primary_color": "#0f766e", "mock_access": "all"}
        bad = SimpleUploadedFile("x.png", b"<svg onload=alert(1)>", "image/png")
        self.assertContains(
            self.client.post(url, {**data, "logo": bad}), "PNG, JPG", status_code=400
        )
        pale = self.client.post(url, {**data, "primary_color": "#ffff00"})
        self.assertContains(pale, "too light", status_code=400)
        self.assertRedirects(self.client.post(url, data), url)
        self.client.force_login(self.kid)
        page = self.client.get(reverse("analytics:dashboard"))
        self.assertContains(page, "--brand:#0f766e")

    def test_client_cannot_change_admin_only_fields(self):
        self.client.force_login(self.boss)
        self.client.post(
            reverse("clients:settings"),
            {"name": "Alpha", "primary_color": "#0f766e", "mock_access": "all",
             "seat_limit": 999, "is_active": "", "premium": "unlimited"},
        )  # fmt: skip
        self.a.refresh_from_db()
        self.assertEqual(self.a.seat_limit, 5)
        self.assertFalse(Entitlement.objects.filter(tenant=self.a).exists())

    def test_csv_is_safe_and_scoped(self):
        profiles = type(self.kid.profile).objects.filter(user=self.kid)
        profiles.update(display_name="=HYPERLINK(1)")
        self.scored(self.kid, self.a)
        self.scored(self.other, self.b)
        self.client.force_login(self.boss)
        r = self.client.get(reverse("clients:results"), {"format": "csv"})
        text = r.content.decode()
        self.assertIn("'=HYPERLINK", text)
        self.assertNotIn(",',", text)  # empty cells stay empty
        self.assertNotIn("kid@b.test", text)


class OnboardingTests(Base):
    data = {
        "name": "Everest Consultancy", "kind": "consultancy", "seat_limit": 30,
        "contact_name": "Maya", "primary_color": "#0f766e", "mock_access": "all",
        "admins": "maya@everest.test", "students": "s1@e.test s2@e.test",
        "premium": "unlimited", "make_login": "1",
    }  # fmt: skip

    @override_settings(PASSWORD_LOGIN=True)
    def test_onboard_to_first_login(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("manage:onboard"), self.data)
        client = Tenant.objects.get(name="Everest Consultancy")
        self.assertEqual(client.slug, "everest-consultancy")
        page = self.client.get(r["Location"])
        login = page.context["new_login"]
        self.assertContains(page, login["password"])
        self.assertContains(page, "Joined")
        self.assertRegex(  # shown as chosen, so saving again keeps it
            page.content.decode(), r'value="unlimited"[^>]*checked'
        )
        again = self.client.get(r["Location"])
        self.assertNotContains(again, login["password"])
        self.client.logout()
        r = self.client.post(reverse("accounts:password_login"), login)
        self.assertRedirects(r, "/client/")
        self.assertEqual(
            AccessInvite.objects.filter(tenant=client, role="student").count(), 2
        )

    def test_bad_onboarding_creates_nothing(self):
        self.client.force_login(self.admin)
        for change in (
            {"admins": ""}, {"admins": "nope"}, {"seat_limit": 1},
            {"students": "maya@everest.test"},
        ):  # fmt: skip
            r = self.client.post(reverse("manage:onboard"), {**self.data, **change})
            self.assertEqual(r.status_code, 400)
        self.assertFalse(Tenant.objects.filter(name="Everest Consultancy").exists())


class LevelTests(Base):
    def answer(self, user, codes, share=1.0, mode="question", tenant=None):
        attempt = self.scored(user, tenant or self.a, mode=mode)
        for n, code in enumerate(codes, 1):
            q = Question.objects.filter(
                exam=self.exam, question_type__code=code
            ).first()
            AttemptItem.objects.create(
                attempt=attempt, question=q, order=n,
                section_code=q.question_type.section, stem_snapshot=q.stem,
                item_score={"raw": 10 * share, "max_raw": 10, "flags": []},
            )  # fmt: skip
        from analytics.adaptive import rebuild_skills

        rebuild_skills(user, self.exam)
        levels.record_attempt(attempt)
        return attempt

    def test_level_curve(self):
        self.assertEqual(levels.level_from(0)["level"], 1)
        self.assertEqual(levels.level_from(99)["level"], 1)
        self.assertEqual(levels.level_from(100)["level"], 2)
        self.assertEqual(levels.level_from(250)["level"], 3)

    def test_repeats_earn_less_and_marking_twice_pays_once(self):
        first = self.answer(self.kid, ["R_TFNG"])
        paid = XpEvent.objects.get(key=f"attempt:{first.pk}").amount
        second = self.answer(self.kid, ["R_TFNG"])
        repeat = XpEvent.objects.get(key=f"attempt:{second.pk}").amount
        self.assertLess(repeat, paid)
        total = levels.total_xp(self.kid, self.exam)
        levels.record_attempt(first)
        self.assertEqual(levels.total_xp(self.kid, self.exam), total)

    def test_one_easy_type_cannot_raise_the_stage(self):
        for _ in range(12):
            self.answer(self.kid, ["R_TFNG"])
        self.assertEqual(levels.journey(self.kid, self.exam)["stage"], "Starter")
        self.assertGreater(levels.journey(self.kid, self.exam)["level"], 1)

    def test_stage_rises_and_never_falls(self):
        types = [
            str(c)
            for c in self.exam.question_types.filter(questions__is_active=True)
            .distinct()
            .values_list("code", flat=True)
        ]
        for _ in range(4):
            last = self.answer(self.kid, types)
        top = LearnerProgress.objects.get(user=self.kid).stage
        self.assertGreaterEqual(top, 2)
        self.assertIn("progress", last.meta)
        for _ in range(6):
            self.answer(self.kid, types, share=0)
        self.assertEqual(LearnerProgress.objects.get(user=self.kid).stage, top)
        self.assertEqual(SkillSnapshot.objects.filter(user=self.kid).count(), 1)

    def test_daily_tasks_complete_and_pay(self):
        tasks = levels.plan_day(self.kid, self.exam)
        self.assertEqual(len(tasks), 3)
        self.assertEqual(levels.plan_day(self.kid, self.exam), tasks)
        by_type = next(t for t in tasks if t.kind == DailyTask.Kind.TYPE)
        self.answer(self.kid, [by_type.question_type.code])
        by_type.refresh_from_db()
        self.assertTrue(by_type.complete)
        self.assertTrue(XpEvent.objects.filter(key=f"task:{by_type.pk}").exists())

    def test_assigned_mock_is_a_task(self):
        pack = self.build()
        tasks = levels.plan_day(self.pal, self.exam, [pack])
        self.assertIn(pack.pk, [t.pack_id for t in tasks])
        later = levels.plan_day(self.pal, self.exam)  # unassigned meanwhile
        self.assertNotIn(pack.pk, [t.pack_id for t in later])

    def test_pages(self):
        self.answer(self.kid, ["R_TFNG", "L_MCQ"], share=0.4)
        self.client.force_login(self.kid)
        page = self.client.get(reverse("analytics:dashboard"))
        for text in ("daily-tasks", "next-stage", "suggestions", "Explorer"):
            self.assertContains(page, text)
        self.assertContains(self.client.get(reverse("analytics:path")), "Milestones")


class DemoClassTests(TestCase):
    def test_demo_class_fills_the_dashboards_once(self):
        call_command("populate", "--demo-users", verbosity=0, stdout=StringIO())
        call_command("populate", "--demo-users", verbosity=0, stdout=StringIO())
        teacher = User.objects.get(username="teacher")
        self.client.force_login(teacher)
        page = self.client.get(reverse("clients:console"))
        self.assertEqual(page.context["student_count"], 6)
        self.assertEqual(page.context["states"]["overdue"], 1)
        self.assertContains(page, "1 overdue mock")
        graph = levels.learning_graph(
            User.objects.get(username="anjali"),
            Exam.objects.get(code="IELTS_ACADEMIC"),
        )
        self.assertGreater(graph["count"], 5)


@override_settings(PASSWORD_LOGIN=True)
class ClassroomLoginTests(TestCase):
    def sign_in(self, name, password):
        data = {"username": name, "password": password}
        status = self.client.post(reverse("accounts:password_login"), data).status_code
        self.client.logout()
        return status

    def test_whole_class_can_sign_in_but_guessing_is_blocked(self):
        cache.clear()
        names = [f"pupil{n}" for n in range(12)]
        for name in names:
            User.objects.create_user(name, password="right-pass-1")
        for name in names:
            self.assertEqual(self.sign_in(name, "right-pass-1"), 302)
        for _ in range(10):
            self.sign_in("pupil0", "wrong")
        self.assertEqual(self.sign_in("pupil0", "right-pass-1"), 400)
        self.assertEqual(self.sign_in("pupil1", "right-pass-1"), 302)
