"""One command to fill the local database: content, stored media, demo accounts."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.services import get_profile
from analytics import levels
from attempts.models import Attempt
from catalog.demo import seed
from catalog.models import Exam, PortalSettings
from clients import demo_class
from plans.models import Entitlement
from scoring.services import ensure_default_configs
from tenancy.models import AccessInvite, Tenant
from tenancy.services import default_client, join

ACCOUNTS = [  # username, password, name, email
    ("admin", "admin12345", "Site Admin", "admin@example.com"),
    ("student", "student12345", "Sita Sharma", "student@example.com"),
    ("teacher", "teacher12345", "Ram Thapa", "teacher@example.com"),
    ("learner", "learner12345", "Bikash Gurung", "learner@example.com"),
]


class Command(BaseCommand):
    help = "Load the question bank, stored audio/images and settings (safe to re-run)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--demo-users",
            action="store_true",
            help="Also create local demo logins. Never use on a public server.",
        )

    def handle(self, *args, demo_users=False, **options):
        counts = seed()
        counts["scoring_configs"] = ensure_default_configs()
        default_client()
        if not PortalSettings.objects.exists():
            PortalSettings().save()
        for name, value in counts.items():
            self.stdout.write(f"  {name.replace('_', ' '):16} {value}")
        if counts["missing_media"]:
            self.stderr.write(
                self.style.WARNING(
                    f"{counts['missing_media']} recording(s)/image(s) have no stored "
                    "file. Run `manage.py build_seed_media`, then populate again."
                )
            )
        if demo_users:
            self._accounts()
        self._levels()
        self.stdout.write(self.style.SUCCESS("Ready."))

    def _levels(self):
        """Give results from before the level system their XP, stage and graph."""
        pairs = Attempt.objects.filter(status=Attempt.Status.SCORED)
        User = get_user_model()
        for user_id, exam_id in set(pairs.values_list("user", "exam")):
            levels.rebuild(User.objects.get(pk=user_id), Exam.objects.get(pk=exam_id))

    def _accounts(self):
        User = get_user_model()
        users = {}
        for username, password, name, email in ACCOUNTS:
            user = User.objects.filter(username=username).first()
            if user is None:
                taken = User.objects.filter(email__iexact=email).exists()
                user = User(username=username, email="" if taken else email)
                user.is_staff = user.is_superuser = username == "admin"
                user.set_password(password)
                user.save()
                self.stdout.write(f"  created login     {username} / {password}")
            users[username] = user
            profile = get_profile(user)
            profile.display_name = profile.display_name or name
            if username != "admin" and profile.onboarded_at is None:
                profile.onboarded_at = timezone.now()
                profile.primary_exam = (
                    profile.primary_exam
                    or Exam.objects.filter(
                        code="PTE_ACADEMIC"
                        if username == "learner"
                        else "IELTS_ACADEMIC"
                    ).first()
                )
                target = 65 if username == "learner" else 7
                profile.target_score = profile.target_score or target
            profile.save()
        tenant, _ = Tenant.objects.get_or_create(
            slug="kathmandu-demo",
            defaults={
                "name": "Kathmandu Demo Institute",
                "kind": Tenant.Kind.INSTITUTE,
                "seat_limit": 25,
            },
        )
        for username, role in (("teacher", "org"), ("learner", "student")):
            user, now = users[username], timezone.now()
            join(user, tenant, role)
            if user.email:
                AccessInvite.objects.get_or_create(
                    tenant=tenant,
                    email=user.email,
                    defaults={"role": role, "accepted_by": user, "accepted_at": now},
                )
        if not users["student"].memberships.filter(is_active=True).exists():
            join(users["student"], default_client(), "student")
        if n := demo_class.build(tenant, users["teacher"]):
            self.stdout.write(f"  demo class        {n} students")
        Entitlement.objects.get_or_create(
            tenant=tenant,
            user=None,
            key="unlimited",
            defaults={"source": Entitlement.Source.INSTITUTE},
        )
