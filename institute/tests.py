from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.services import apply_invitations
from analytics.tests.test_app_pages import make_user
from attempts.models import Attempt, FeedbackNote
from catalog.models import Exam
from tenancy.models import AccessInvite, Membership, Tenant
from tenancy.services import seats_used


class InstituteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)
        cls.a = Tenant.objects.create(name="A", slug="a", seat_limit=2)
        cls.b = Tenant.objects.create(name="B", slug="b")
        cls.boss = make_user("boss@a.test", cls.a, Membership.Role.ORG)
        cls.rival = make_user("boss@b.test", cls.b, Membership.Role.ORG)
        cls.kid = make_user("kid@a.test", cls.a)
        cls.exam = Exam.objects.get(code="IELTS_ACADEMIC")

    def setUp(self):
        self.client.force_login(self.boss)
        self.access = reverse("institute:access")

    def attempt(self, tenant):
        return Attempt.objects.create(
            user=self.kid, tenant=tenant, exam=self.exam, mode="section",
            status=Attempt.Status.SCORED, submitted_at=timezone.now(),
            started_at=timezone.now(),
        )  # fmt: skip

    def test_invite_respects_seats(self):
        self.client.post(self.access, {"emails": "One@a.test"})
        self.assertEqual(seats_used(self.a), 2)
        full = self.client.post(self.access, {"emails": "two@a.test"})
        self.assertContains(full, "0 of 2 seats left", status_code=400)
        bad = self.client.post(self.access, {"emails": "nonsense"})
        self.assertContains(bad, "not an email address", status_code=400)

    def test_invited_student_joins_on_sign_in(self):
        self.client.post(self.access, {"emails": "new@a.test"})
        user = make_user("new@a.test")
        apply_invitations(user)
        self.assertTrue(user.memberships.filter(tenant=self.a, is_active=True).exists())

    def test_no_seat_at_sign_in(self):
        AccessInvite.objects.create(tenant=self.a, email="x1@a.test", role="student")
        AccessInvite.objects.create(tenant=self.a, email="x2@a.test", role="student")
        first, second = make_user("x1@a.test"), make_user("x2@a.test")
        for user in (first, second):
            apply_invitations(user)
        self.assertTrue(first.memberships.exists())
        self.assertFalse(second.memberships.exists())

    def test_remove_access(self):
        self.client.post(self.access, {"emails": "gone@a.test"})
        user = make_user("gone@a.test")
        apply_invitations(user)
        row = AccessInvite.objects.get(email="gone@a.test")
        self.client.post(reverse("institute:revoke", args=[row.pk]))
        self.assertFalse(user.memberships.get().is_active)
        self.client.force_login(self.rival)
        other = AccessInvite.objects.create(tenant=self.a, email="z@a.test")
        denied = self.client.post(reverse("institute:revoke", args=[other.pk]))
        self.assertEqual(denied.status_code, 404)

    def test_teacher_reviews_own_institute_only(self):
        mine, private = self.attempt(self.a), self.attempt(None)
        url = reverse("institute:attempt", args=[mine.pk])
        self.client.post(url, {"body": "Good use of examples."})
        self.assertEqual(FeedbackNote.objects.get().author, self.boss)
        self.assertContains(self.client.get(url), "Good use of examples.")
        hidden = reverse("institute:attempt", args=[private.pk])
        self.assertEqual(self.client.get(hidden).status_code, 404)
        self.client.force_login(self.rival)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.kid)
        self.assertEqual(self.client.get(url).status_code, 403)
        seen = self.client.get(reverse("attempts:review", args=[mine.pk]))
        self.assertContains(seen, "Good use of examples.")

    def test_student_page_shows_only_work_done_here(self):
        mine, private = self.attempt(self.a), self.attempt(None)
        page = self.client.get(reverse("institute:student_detail", args=[self.kid.pk]))
        self.assertContains(page, str(mine.pk))
        self.assertNotContains(page, str(private.pk))
        self.assertEqual(page.context["member"].attempt_count, 1)
